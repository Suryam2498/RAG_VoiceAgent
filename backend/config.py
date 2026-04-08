from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Enterprise RAG API"
    environment: str = "dev"

    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:3003"])
    cors_allow_origin_regex: str = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    answer_min_words: int = 200
    answer_max_words: int = 250
    min_retrieval_score: float = 0.45
    restrict_answer_to_top_document: bool = True

    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    embedding_dimensions: int = 384

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "enterprise_rag_docs"

    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300

    chunk_size: int = 800
    chunk_overlap: int = 150
    top_k: int = 5

    documents_dir: str = ".."
    bootstrap_documents_on_startup: bool = False

    max_upload_size_mb: int = 20
    allowed_extensions: list[str] = Field(default_factory=lambda: [".pdf", ".docx", ".txt"])

    whisper_model_size: str = "base"
    whisper_compute_type: str = "int8"
    default_response_language: str = "en"

    rate_limit_per_minute: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
