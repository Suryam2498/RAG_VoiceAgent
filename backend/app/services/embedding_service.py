import hashlib
import math
import re

from app.core.config import settings

EMBEDDING_MODEL_NAME = "hash-embedding-v1"


class EmbeddingService:
    def __init__(self) -> None:
        self._dimensions = max(64, settings.embedding_dimensions)

    def _tokenize(self, text: str) -> list[str]:
        terms = re.findall(r"[a-zA-Z0-9]+", text.lower())
        return [term for term in terms if len(term) > 2]

    def embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self._dimensions
        terms = self._tokenize(text)
        if not terms:
            return vector

        for term in terms:
            digest = hashlib.sha256(term.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], byteorder="big") % self._dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            weight = 1.0 + (digest[5] / 255.0) * 0.1
            vector[idx] += sign * weight

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0.0:
            return vector
        return [value / norm for value in vector]

    @staticmethod
    def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        return sum(a * b for a, b in zip(vec_a, vec_b))
