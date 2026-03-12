import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import fitz
from fastapi import UploadFile

from app.core.config import settings
from app.models.schemas import DocumentSummary
from app.services.embedding_service import EMBEDDING_MODEL_NAME, EmbeddingService


class DocumentService:
    def __init__(self) -> None:
        self.backend_dir = Path(__file__).resolve().parents[2]
        self.workspace_dir = self.backend_dir.parent
        self.base_dir = self.backend_dir / "data"
        self.upload_dir = self.base_dir / "uploads"
        self.index_dir = self.base_dir / "indexes"
        self.default_local_pdf_dir = self._resolve_local_pdf_dir(settings.local_pdf_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)

    async def ingest_pdf(self, file: UploadFile) -> DocumentSummary:
        filename = (file.filename or "document.pdf").strip()
        if not filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF files are supported.")

        content = await file.read()
        if not content:
            raise ValueError("Uploaded file is empty.")

        return self._ingest_pdf_content(filename, content)

    def ingest_pdf_from_path(self, file_path: str) -> DocumentSummary:
        source_path = Path(file_path).expanduser()
        if not source_path.exists() or not source_path.is_file():
            raise ValueError(f"PDF file not found: {source_path}")
        if source_path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported.")

        content = source_path.read_bytes()
        if not content:
            raise ValueError("PDF file is empty.")

        return self._ingest_pdf_content(source_path.name, content)

    def index_local_pdfs(self, folder_path: str | None = None) -> list[DocumentSummary]:
        target_dir = self.default_local_pdf_dir if not folder_path else Path(folder_path).expanduser().resolve()
        if not target_dir.exists() or not target_dir.is_dir():
            raise ValueError(f"Folder not found: {target_dir}")

        indexed: list[DocumentSummary] = []
        for pdf_file in sorted(target_dir.rglob("*.pdf")):
            try:
                indexed.append(self.ingest_pdf_from_path(str(pdf_file)))
            except ValueError:
                continue
        return indexed

    def _ingest_pdf_content(self, filename: str, content: bytes) -> DocumentSummary:
        checksum = hashlib.sha256(content).hexdigest()
        existing = self._find_by_checksum(checksum)
        if existing:
            return existing

        document_id = checksum[:16]
        pdf_path = self.upload_dir / f"{document_id}.pdf"
        pdf_path.write_bytes(content)

        pages = self._extract_pages(pdf_path)
        chunks = self._build_chunks(document_id, filename, pages)
        if not chunks:
            raise ValueError("PDF has no extractable text content.")

        payload = {
            "document_id": document_id,
            "filename": filename,
            "checksum": checksum,
            "pages": len(pages),
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "embedding_model": EMBEDDING_MODEL_NAME,
            "chunks": chunks,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }

        output_path = self.index_dir / f"{document_id}.json"
        output_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

        return self._summary_from_payload(payload)

    def list_documents(self) -> list[DocumentSummary]:
        summaries: list[DocumentSummary] = []
        for file_path in sorted(self.index_dir.glob("*.json")):
            data = json.loads(file_path.read_text(encoding="utf-8"))
            summaries.append(self._summary_from_payload(data))
        return summaries

    def _find_by_checksum(self, checksum: str) -> DocumentSummary | None:
        for file_path in sorted(self.index_dir.glob("*.json")):
            data = json.loads(file_path.read_text(encoding="utf-8"))
            if data.get("checksum") == checksum:
                same_chunking = (
                    int(data.get("chunk_size", -1)) == settings.chunk_size
                    and int(data.get("chunk_overlap", -1)) == settings.chunk_overlap
                )
                same_embedding = data.get("embedding_model") == EMBEDDING_MODEL_NAME
                if same_chunking and same_embedding:
                    return self._summary_from_payload(data)

                file_path.unlink(missing_ok=True)
                return None
        return None

    def _summary_from_payload(self, payload: dict) -> DocumentSummary:
        return DocumentSummary(
            document_id=str(payload.get("document_id", "")),
            filename=str(payload.get("filename", "")),
            pages=int(payload.get("pages", 0)),
            chunks=len(payload.get("chunks", [])),
            uploaded_at=str(payload.get("uploaded_at", "")),
        )

    def _resolve_local_pdf_dir(self, configured_dir: str) -> Path:
        candidate = Path(configured_dir).expanduser()
        if candidate.is_absolute():
            return candidate.resolve()
        return (self.workspace_dir / candidate).resolve()

    def _extract_pages(self, pdf_path: Path) -> list[str]:
        pages: list[str] = []
        with fitz.open(pdf_path) as document:
            for page in document:
                raw = page.get_text("text")
                normalized = self._normalize_text(raw)
                if normalized:
                    pages.append(normalized)
        return pages

    def _build_chunks(
        self,
        document_id: str,
        filename: str,
        pages: list[str],
        chunk_size: int | None = None,
        overlap: int | None = None,
    ) -> list[dict[str, str | int]]:
        embedding_service = EmbeddingService()
        effective_chunk_size = max(100, chunk_size or settings.chunk_size)
        effective_overlap = max(0, overlap or settings.chunk_overlap)
        if effective_overlap >= effective_chunk_size:
            effective_overlap = max(0, effective_chunk_size - 1)

        chunks: list[dict[str, str | int]] = []
        for page_index, page_text in enumerate(pages, start=1):
            start = 0
            chunk_index = 0
            while start < len(page_text):
                end = min(start + effective_chunk_size, len(page_text))
                chunk_text = page_text[start:end].strip()
                if len(chunk_text) >= 80:
                    chunks.append(
                        {
                            "id": f"{document_id}-p{page_index}-c{chunk_index}",
                            "title": f"{filename} (p.{page_index})",
                            "content": chunk_text,
                            "page": page_index,
                            "embedding": embedding_service.embed_text(chunk_text),
                        }
                    )
                    chunk_index += 1

                if end >= len(page_text):
                    break
                start = max(end - effective_overlap, start + 1)
        return chunks

    def _normalize_text(self, text: str) -> str:
        collapsed = re.sub(r"\s+", " ", text).strip()
        return collapsed
