from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from rag_pipeline import get_pipeline
from routes.ask import router as ask_router
from routes.upload import router as upload_router
from routes.voice import router as voice_router
from utils.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pipeline = get_pipeline()

    if settings.bootstrap_documents_on_startup:
        task = asyncio.create_task(pipeline.bootstrap_documents())
        app.state.bootstrap_task = task

        def _handle_bootstrap_done(done_task: asyncio.Task[None]) -> None:
            try:
                done_task.result()
            except Exception as exc:
                logger.exception("Startup document bootstrap failed: %s", exc)

        task.add_done_callback(_handle_bootstrap_done)

    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(ask_router)
app.include_router(voice_router)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
