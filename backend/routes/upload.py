from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from models.schemas import UploadResponse
from rag_pipeline import get_pipeline
from utils.rate_limiter import rate_limit

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse, dependencies=[Depends(rate_limit)])
async def upload_documents(files: list[UploadFile] = File(...)) -> UploadResponse:
    pipeline = get_pipeline()
    indexed = []
    for file in files:
        try:
            indexed.append(await pipeline.ingest_upload(file))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return UploadResponse(message="Documents indexed successfully", files=indexed)
