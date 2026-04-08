from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.chat import router as chat_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.api.routes.voice import router as voice_router
from app.api.routes.process_uploads import router as process_uploads_router
from app.core.config import settings
from app.services.document_service import DocumentService

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(voice_router)
app.include_router(documents_router)
app.include_router(process_uploads_router)


@app.on_event("startup")
async def startup_index_local_pdfs() -> None:
    service = DocumentService()
    service.index_local_pdfs()
