from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class TextChunk:
    document_name: str
    page_number: int
    chunk_id: str
    content: str


class Chunker:
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = max(100, chunk_size)
        self.chunk_overlap = max(0, min(chunk_overlap, self.chunk_size - 1))

    def chunk_pages(self, document_name: str, pages: list[tuple[int, str]]) -> list[TextChunk]:
        chunks: list[TextChunk] = []

        for page_number, page_text in pages:
            start = 0
            chunk_index = 0
            while start < len(page_text):
                end = min(start + self.chunk_size, len(page_text))
                content = page_text[start:end].strip()
                if len(content) >= 40:
                    chunk_id = f"{document_name}-p{page_number}-c{chunk_index}"
                    chunks.append(
                        TextChunk(
                            document_name=document_name,
                            page_number=page_number,
                            chunk_id=chunk_id,
                            content=content,
                        )
                    )
                    chunk_index += 1
                if end >= len(page_text):
                    break
                start = max(end - self.chunk_overlap, start + 1)

        return chunks
