from __future__ import annotations

import io
from pathlib import Path

import fitz
from docx import Document

from config import settings


class DocumentLoader:
    def validate_extension(self, filename: str) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix not in set(settings.allowed_extensions):
            raise ValueError(f"Unsupported file type: {suffix}")
        return suffix

    def load(self, filename: str, content: bytes) -> list[tuple[int, str]]:
        suffix = self.validate_extension(filename)
        if suffix == ".pdf":
            return self._load_pdf(content)
        if suffix == ".docx":
            return self._load_docx(content)
        if suffix == ".txt":
            return self._load_txt(content)
        raise ValueError(f"Unsupported file type: {suffix}")

    def _load_pdf(self, content: bytes) -> list[tuple[int, str]]:
        pages: list[tuple[int, str]] = []
        with fitz.open(stream=content, filetype="pdf") as doc:
            for index, page in enumerate(doc, start=1):
                text = " ".join(page.get_text("text").split())
                if text:
                    pages.append((index, text))
        if not pages:
            raise ValueError("PDF has no extractable text")
        return pages

    def _load_docx(self, content: bytes) -> list[tuple[int, str]]:
        stream = io.BytesIO(content)
        doc = Document(stream)
        text = "\n".join(paragraph.text.strip() for paragraph in doc.paragraphs if paragraph.text.strip())
        normalized = " ".join(text.split())
        if not normalized:
            raise ValueError("DOCX has no extractable text")
        return [(1, normalized)]

    def _load_txt(self, content: bytes) -> list[tuple[int, str]]:
        text = content.decode("utf-8", errors="ignore")
        normalized = " ".join(text.split())
        if not normalized:
            raise ValueError("TXT has no extractable text")
        return [(1, normalized)]
