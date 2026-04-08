from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from models.schemas import AskRequest, AskResponse, DocumentInfo
from rag_pipeline import get_pipeline
from utils.rate_limiter import rate_limit

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse, dependencies=[Depends(rate_limit)])
async def ask_question(payload: AskRequest) -> AskResponse:
    pipeline = get_pipeline()
    try:
        return await pipeline.ask(payload.question, response_language=payload.response_language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"RAG query failed: {exc}") from exc


@router.get("/documents", response_model=list[DocumentInfo], dependencies=[Depends(rate_limit)])
async def list_documents() -> list[DocumentInfo]:
    pipeline = get_pipeline()
    try:
        items = await pipeline.list_documents()
        return [DocumentInfo(**item) for item in items]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Listing documents failed: {exc}") from exc
