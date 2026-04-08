from __future__ import annotations

import hashlib
import math
from collections import defaultdict

from qdrant_client import QdrantClient
from qdrant_client.http import models

from chunker import TextChunk
from config import settings
from models.schemas import SourceItem
from utils.logging import get_logger


logger = get_logger(__name__)


class VectorStore:
    def __init__(self) -> None:
        self.client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
        self.collection = settings.qdrant_collection
        self._qdrant_available = False
        self._memory_points: list[dict[str, object]] = []
        try:
            self._ensure_collection()
            self._qdrant_available = True
        except Exception as exc:
            logger.warning("Qdrant unavailable, using in-memory vector fallback: %s", exc)

    def _ensure_collection(self) -> None:
        collections = self.client.get_collections().collections
        names = {collection.name for collection in collections}
        if self.collection in names:
            return

        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=models.VectorParams(
                size=settings.embedding_dimensions,
                distance=models.Distance.COSINE,
            ),
        )
        logger.info("Created Qdrant collection: %s", self.collection)

    def upsert_chunks(self, chunks: list[TextChunk], vectors: list[list[float]]) -> None:
        if not self._qdrant_available:
            for chunk, vector in zip(chunks, vectors, strict=True):
                self._memory_points.append(
                    {
                        "vector": vector,
                        "payload": {
                            "document_name": chunk.document_name,
                            "page_number": chunk.page_number,
                            "chunk_id": chunk.chunk_id,
                            "content": chunk.content,
                        },
                    }
                )
            logger.info("Stored %d chunks in memory fallback store", len(chunks))
            return

        points: list[models.PointStruct] = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            point_id = int(hashlib.sha256(chunk.chunk_id.encode("utf-8")).hexdigest()[:16], 16)
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "document_name": chunk.document_name,
                        "page_number": chunk.page_number,
                        "chunk_id": chunk.chunk_id,
                        "content": chunk.content,
                    },
                )
            )

        if points:
            self.client.upsert(collection_name=self.collection, points=points)
            logger.info("Upserted %d chunks into Qdrant", len(points))

    def search(self, query_vector: list[float], top_k: int) -> list[SourceItem]:
        if not self._qdrant_available:
            scored: list[tuple[float, dict[str, object]]] = []
            for item in self._memory_points:
                vector = item.get("vector")
                payload = item.get("payload")
                if not isinstance(vector, list) or not isinstance(payload, dict):
                    continue
                score = self._cosine_similarity(query_vector, [float(v) for v in vector])
                scored.append((score, payload))
            scored.sort(key=lambda pair: pair[0], reverse=True)

            items: list[SourceItem] = []
            for score, payload in scored[: max(1, top_k)]:
                items.append(
                    SourceItem(
                        document_name=str(payload.get("document_name", "")),
                        page_number=int(payload.get("page_number", 0)),
                        chunk_id=str(payload.get("chunk_id", "")),
                        score=float(score),
                        content=str(payload.get("content", "")),
                    )
                )
            logger.info("Retrieved %d chunks from in-memory vector store", len(items))
            return items

        results = self.client.search(
            collection_name=self.collection,
            query_vector=query_vector,
            limit=max(1, top_k),
            with_payload=True,
        )
        items: list[SourceItem] = []
        for hit in results:
            payload = hit.payload or {}
            items.append(
                SourceItem(
                    document_name=str(payload.get("document_name", "")),
                    page_number=int(payload.get("page_number", 0)),
                    chunk_id=str(payload.get("chunk_id", "")),
                    score=float(hit.score or 0.0),
                    content=str(payload.get("content", "")),
                )
            )
        logger.info("Retrieved %d chunks from vector store", len(items))
        return items

    def list_documents(self) -> list[dict[str, int | str]]:
        if not self._qdrant_available:
            by_doc: dict[str, int] = defaultdict(int)
            for item in self._memory_points:
                payload = item.get("payload")
                if isinstance(payload, dict):
                    by_doc[str(payload.get("document_name", "unknown"))] += 1
            sorted_docs = sorted(by_doc.items())
            if not sorted_docs:
                return []
            name, count = sorted_docs[-1]
            return [{"document_name": name, "chunk_count": count}]

        records, _ = self.client.scroll(
            collection_name=self.collection,
            with_payload=True,
            limit=5000,
        )
        by_doc: dict[str, int] = defaultdict(int)
        for record in records:
            payload = record.payload or {}
            doc_name = str(payload.get("document_name", "unknown"))
            by_doc[doc_name] += 1
        sorted_docs = sorted(by_doc.items())
        if not sorted_docs:
            return []
        name, count = sorted_docs[-1]
        return [{"document_name": name, "chunk_count": count}]

    @staticmethod
    def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
        if len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)
