from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "FG AI Voice Assistant API"
    environment: str = "dev"
    cors_allow_origins: list[str] = ["http://localhost:3000"]
    cors_allow_origin_regex: str = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"

    llm_provider: str = "openai"

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str | None = None

    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    openai_timeout_seconds: float = 8.0
    llm_temperature: float = 0.0
    llm_top_p: float = 0.9
    document_only_mode: bool = True
    max_analysis_sentences: int = 6
    strict_refusal_message: str = "The information is not available in the provided documents."

    retrieval_top_k: int = 3
    min_similarity_score: float = 0.5
    chunk_size: int = 500
    chunk_overlap: int = 100
    embedding_dimensions: int = 384

    qdrant_url: str = "http://localhost:6333"
    redis_url: str = "redis://localhost:6379/0"
    postgres_url: str = "postgresql://postgres:postgres@localhost:5432/chatboard"
    local_pdf_dir: str = ".."

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
