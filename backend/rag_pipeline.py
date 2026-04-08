from __future__ import annotations

import asyncio
import hashlib
import importlib
import tempfile
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from redis import Redis

from chunker import Chunker
from config import settings
from document_loader import DocumentLoader
from embeddings import EmbeddingService
from groq_client import GroqService
from models.schemas import AskResponse, SourceItem, UploadItem, VoiceResponse
from utils.logging import get_logger
from vector_store import VectorStore


logger = get_logger(__name__)


class RAGPipeline:
    def __init__(self) -> None:
        self.loader = DocumentLoader()
        self.chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
        self.embedder = EmbeddingService()
        self.vector_store = VectorStore()
        self.groq = GroqService()
        self._redis: Redis | None = None
        self._whisper_model: Any | None = None

        try:
            self._redis = Redis.from_url(settings.redis_url, decode_responses=True)
            self._redis.ping()
        except Exception:
            self._redis = None

    def _normalize_language(self, response_language: str | None) -> str:
        value = (response_language or settings.default_response_language or "en").strip().lower()
        if not value:
            return "en"
        alias_map = {
            "telugu": "te",
            "en-us": "en",
            "english": "en",
        }
        return alias_map.get(value, value)

    def _localize_fallback_message(self, response_language: str) -> str:
        if response_language == "en":
            return "Information not available in uploaded documents."
        return self.groq.fallback_message_for_language(response_language)

    def _cache_key(self, question: str, response_language: str) -> str:
        digest = hashlib.sha256(
            f"{question.strip().lower()}::{response_language}".encode("utf-8")
        ).hexdigest()
        return f"ask:{digest}"

    def _cache_get(self, question: str, response_language: str) -> AskResponse | None:
        if not self._redis:
            return None
        raw = self._redis.get(self._cache_key(question, response_language))
        if not raw:
            return None
        return AskResponse.model_validate_json(raw)

    def _cache_set(self, question: str, response_language: str, response: AskResponse) -> None:
        if not self._redis:
            return
        self._redis.setex(
            self._cache_key(question, response_language),
            settings.cache_ttl_seconds,
            response.model_dump_json(),
        )

    async def ingest_upload(self, file: UploadFile) -> UploadItem:
        if not file.filename:
            raise ValueError("Missing file name")

        content = await file.read()
        if not content:
            raise ValueError("Uploaded file is empty")

        size_limit = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > size_limit:
            raise ValueError(f"File too large. Max allowed is {settings.max_upload_size_mb}MB")

        return await self.ingest_bytes(file.filename, content)

    async def ingest_bytes(self, filename: str, content: bytes) -> UploadItem:
        logger.info("Ingestion started for %s", filename)
        pages = self.loader.load(filename, content)
        chunks = self.chunker.chunk_pages(filename, pages)
        if not chunks:
            raise ValueError("No chunks produced from document")

        vectors = self.embedder.embed_texts([chunk.content for chunk in chunks])
        logger.info("Generated embeddings for %d chunks", len(vectors))

        self.vector_store.upsert_chunks(chunks, vectors)
        logger.info("Ingestion completed for %s", filename)
        return UploadItem(document_name=filename, chunks_indexed=len(chunks))

    async def bootstrap_documents(self) -> None:
        if not settings.bootstrap_documents_on_startup:
            return

        base_dir = Path(settings.documents_dir)
        if not base_dir.is_absolute():
            base_dir = (Path(__file__).resolve().parent / base_dir).resolve()

        if not base_dir.exists():
            logger.warning("Bootstrap document directory not found: %s", base_dir)
            return

        files = [
            path
            for ext in settings.allowed_extensions
            for path in base_dir.rglob(f"*{ext}")
        ]

        # Avoid accidental re-processing of virtual environments and dependencies.
        filtered_files = [path for path in files if "node_modules" not in str(path) and ".venv" not in str(path)]

        for path in sorted(filtered_files):
            try:
                await self.ingest_bytes(path.name, path.read_bytes())
            except Exception as exc:
                logger.exception("Failed to bootstrap %s: %s", path, exc)

    async def ask(self, question: str, response_language: str | None = None) -> AskResponse:
        normalized_language = self._normalize_language(response_language)
        cached = self._cache_get(question, normalized_language)
        if cached:
            return cached

        query_vector = self.embedder.embed_query(question)
        sources = self.vector_store.search(query_vector=query_vector, top_k=settings.top_k)

        if not sources:
            response = AskResponse(
                answer=self._localize_fallback_message(normalized_language),
                sources=[],
            )
            self._cache_set(question, normalized_language, response)
            return response

        top_score = max(source.score for source in sources)
        if top_score < settings.min_retrieval_score:
            logger.info("Top retrieval score %.4f below threshold %.4f", top_score, settings.min_retrieval_score)
            response = AskResponse(
                answer=self._localize_fallback_message(normalized_language),
                sources=[],
            )
            self._cache_set(question, normalized_language, response)
            return response

        if settings.restrict_answer_to_top_document:
            top_document = sources[0].document_name
            sources = [source for source in sources if source.document_name == top_document]
            if not sources:
                response = AskResponse(
                    answer=self._localize_fallback_message(normalized_language),
                    sources=[],
                )
                self._cache_set(question, normalized_language, response)
                return response

        context_chunks = [
            f"Source: {source.document_name} page {source.page_number}\n{source.content}"
            for source in sources
        ]

        logger.info("Calling Groq LLM with %d context chunks", len(context_chunks))
        answer = await asyncio.to_thread(self.groq.summarize_with_context, question, context_chunks)
        if normalized_language != "en":
            answer = await asyncio.to_thread(self.groq.translate_text, answer, normalized_language)

        response = AskResponse(answer=answer, sources=sources)
        self._cache_set(question, normalized_language, response)
        return response

    def _get_whisper(self) -> Any:
        if self._whisper_model is None:
            whisper_module = importlib.import_module("faster_whisper")
            whisper_model_class = getattr(whisper_module, "WhisperModel")
            self._whisper_model = whisper_model_class(
                settings.whisper_model_size,
                compute_type=settings.whisper_compute_type,
            )
        return self._whisper_model

    async def transcribe_audio(self, audio_file: UploadFile) -> str:
        if not audio_file.filename:
            raise ValueError("Missing audio filename")

        raw = await audio_file.read()
        if not raw:
            raise ValueError("Audio file is empty")

        suffix = Path(audio_file.filename).suffix or ".wav"
        with tempfile.NamedTemporaryFile(delete=True, suffix=suffix) as tmp:
            tmp.write(raw)
            tmp.flush()
            model = self._get_whisper()
            logger.info("Running voice transcription for %s", audio_file.filename)
            segments, _ = model.transcribe(tmp.name)
            transcription = " ".join(segment.text.strip() for segment in segments).strip()

        if not transcription:
            raise ValueError("Speech transcription failed")

        return transcription

    async def voice_question(self, audio_file: UploadFile) -> VoiceResponse:
        transcription = await self.transcribe_audio(audio_file)
        response = await self.ask(transcription, response_language=settings.default_response_language)
        return VoiceResponse(
            transcription=transcription,
            answer=response.answer,
            sources=response.sources,
        )

    async def list_documents(self) -> list[dict[str, int | str]]:
        return self.vector_store.list_documents()


_pipeline: RAGPipeline | None = None


def get_pipeline() -> RAGPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline
