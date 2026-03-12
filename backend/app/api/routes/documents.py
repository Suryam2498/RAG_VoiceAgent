from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import DocumentSummary
from app.services.document_service import DocumentService

router = APIRouter(prefix="/v1/documents", tags=["documents"])

service = DocumentService()


@router.post("/upload", response_model=DocumentSummary)
async def upload_document(file: UploadFile = File(...)) -> DocumentSummary:
    try:
        return await service.ingest_pdf(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[DocumentSummary])
async def list_documents() -> list[DocumentSummary]:
    return service.list_documents()


@router.post("/index-local", response_model=list[DocumentSummary])
async def index_local_documents(folder_path: str | None = None) -> list[DocumentSummary]:
    try:
        return service.index_local_pdfs(folder_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
