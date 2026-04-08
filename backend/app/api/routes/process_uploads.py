from fastapi import APIRouter, HTTPException
from app.rag_pipeline import get_pipeline
import asyncio

router = APIRouter(prefix="/v1/process", tags=["process"])

@router.post("/uploads")
async def process_uploads():
    pipeline = get_pipeline()
    try:
        await pipeline.bootstrap_documents()
        return {"status": "success", "message": "All documents in uploads folder processed."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
