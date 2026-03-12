import json
import re
from pathlib import Path

from app.core.config import settings
from app.models.schemas import SourceChunk
from app.services.embedding_service import EmbeddingService


class RAGService:
    def __init__(self) -> None:
        self.index_dir = Path(__file__).resolve().parents[2] / "data" / "indexes"
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_service = EmbeddingService()

    async def retrieve(self, query: str, top_k: int | None = None) -> list[SourceChunk]:
        corpus = self._load_chunks()
        effective_top_k = max(1, top_k or settings.retrieval_top_k)
        if not corpus:
            return [
                SourceChunk(
                    id="no-documents",
                    title="No indexed PDF",
                    content=(
                        "No PDF documents are indexed yet. Upload a PDF from the UI to "
                        "enable grounded retrieval."
                    ),
                    score=0.0,
                )
            ]

        query_terms = self._tokenize(query)
        if not query_terms:
            return [
                SourceChunk(
                    id="no-relevant-match",
                    title="No clear query terms",
                    content=(
                        "The question does not include enough specific terms from the document."
                    ),
                    score=0.0,
                )
            ]

        scored: list[tuple[float, dict[str, str]]] = []
        query_embedding = self.embedding_service.embed_text(query)

        for item in corpus:
            text = item["content"].lower()
            hits = sum(1 for term in query_terms if term in text)
            lexical_coverage = hits / max(len(query_terms), 1)
            chunk_embedding = item.get("embedding")
            if not isinstance(chunk_embedding, list):
                chunk_embedding = self.embedding_service.embed_text(item["content"])

            semantic_score = max(
                0.0,
                self.embedding_service.cosine_similarity(query_embedding, chunk_embedding),
            )
            score = 0.6 * lexical_coverage + 0.4 * semantic_score
            if score >= settings.min_similarity_score:
                scored.append((score, item))

        if not scored:
            return [
                SourceChunk(
                    id="insufficient-context",
                    title="Insufficient evidence",
                    content=(
                        "No reliable information found in the documents for this question."
                    ),
                    score=0.0,
                )
            ]

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            SourceChunk(
                id=item["id"],
                title=item["title"],
                content=item["content"],
                score=round(score, 4),
            )
            for score, item in scored[:effective_top_k]
        ]

    def _load_chunks(self) -> list[dict[str, str | list[float]]]:
        chunks: list[dict[str, str | list[float]]] = []
        for file_path in sorted(self.index_dir.glob("*.json")):
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            for chunk in payload.get("chunks", []):
                if chunk.get("content"):
                    chunks.append(
                        {
                            "id": str(chunk.get("id", "")),
                            "title": str(chunk.get("title", payload.get("filename", "PDF"))),
                            "content": str(chunk.get("content", "")),
                            "embedding": chunk.get("embedding"),
                        }
                    )
        return chunks

    def _tokenize(self, text: str) -> list[str]:
        terms = re.findall(r"[a-zA-Z0-9]+", text.lower())
        return list(dict.fromkeys(term for term in terms if len(term) > 2))
