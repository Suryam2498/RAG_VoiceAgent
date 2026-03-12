from pydantic import BaseModel, Field


class SourceChunk(BaseModel):
    id: str
    title: str
    content: str
    score: float = 0.0


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[SourceChunk]


class DocumentSummary(BaseModel):
    document_id: str
    filename: str
    pages: int
    chunks: int
    uploaded_at: str


class StreamToken(BaseModel):
    type: str
    content: str | None = None
    sources: list[SourceChunk] | None = None
    error: str | None = None
