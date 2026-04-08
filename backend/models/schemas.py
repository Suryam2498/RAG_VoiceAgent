from __future__ import annotations

from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    document_name: str
    page_number: int
    chunk_id: str
    score: float
    content: str


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    response_language: str = Field(default="te", min_length=2, max_length=16)


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


class UploadItem(BaseModel):
    document_name: str
    chunks_indexed: int


class UploadResponse(BaseModel):
    message: str
    files: list[UploadItem]


class VoiceResponse(BaseModel):
    transcription: str
    answer: str
    sources: list[SourceItem]


class VoiceTranscriptionResponse(BaseModel):
    transcription: str


class DocumentInfo(BaseModel):
    document_name: str
    chunk_count: int
