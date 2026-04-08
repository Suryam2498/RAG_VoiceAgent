from __future__ import annotations

import importlib
import re

from config import settings


class GroqService:
    _fallback_message = "Information not available in uploaded documents."
    _fallback_translations = {
        "te": "అప్లోడ్ చేసిన పత్రాలలో సమాచారం అందుబాటులో లేదు.",
    }
    _model_aliases = {
        "llama3-70b-8192": "llama-3.3-70b-versatile",
    }

    def __init__(self) -> None:
        self.client = None
        if settings.groq_api_key:
            groq_module = importlib.import_module("groq")
            groq_client_class = getattr(groq_module, "Groq")
            self.client = groq_client_class(api_key=settings.groq_api_key)

    def _normalize_spaces(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    def _clean_context_chunk(self, chunk: str) -> str:
        return self._normalize_spaces(re.sub(r"Source:\s.*?\n", "", chunk, count=1, flags=re.IGNORECASE))

    def _remove_repeated_content(self, text: str) -> str:
        normalized = self._normalize_spaces(text)
        if not normalized:
            return ""

        # Handle accidental doubled output like "A ... A ...".
        midpoint = len(normalized) // 2
        if len(normalized) % 2 == 0:
            first_half = normalized[:midpoint].strip(" .")
            second_half = normalized[midpoint:].strip(" .")
            if first_half and first_half.lower() == second_half.lower():
                normalized = first_half

        sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", normalized) if sentence.strip()]
        if not sentences:
            return normalized

        deduped: list[str] = []
        seen: set[str] = set()
        for sentence in sentences:
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(sentence)

        return self._normalize_spaces(" ".join(deduped))

    def _word_count(self, text: str) -> int:
        return len([word for word in text.split(" ") if word])

    def _trim_to_max_words(self, text: str, max_words: int) -> str:
        words = [word for word in text.split(" ") if word]
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip(" ,;:-") + "..."

    def _expand_to_min_words(self, seed_text: str, retrieved_chunks: list[str], min_words: int, max_words: int) -> str:
        expanded = self._normalize_spaces(seed_text)
        if self._word_count(expanded) >= min_words:
            return expanded

        source_text = self._normalize_spaces(" ".join(self._clean_context_chunk(chunk) for chunk in retrieved_chunks))
        if not source_text:
            return expanded

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", source_text) if s.strip()]
        seen = set(sentence.lower() for sentence in re.split(r"(?<=[.!?])\s+", expanded) if sentence.strip())

        buffer = expanded
        for sentence in sentences:
            key = sentence.lower()
            if key in seen:
                continue
            candidate = self._normalize_spaces(f"{buffer} {sentence}") if buffer else sentence
            if self._word_count(candidate) > max_words:
                break
            buffer = candidate
            seen.add(key)
            if self._word_count(buffer) >= min_words:
                break
        return buffer

    def _finalize_answer(self, text: str, retrieved_chunks: list[str]) -> str:
        cleaned = self._remove_repeated_content(text)
        if not cleaned:
            return self._fallback_message

        min_words = max(80, min(settings.answer_min_words, settings.answer_max_words))
        max_words = max(min_words, settings.answer_max_words)
        expanded = self._expand_to_min_words(cleaned, retrieved_chunks, min_words=min_words, max_words=max_words)
        return self._trim_to_max_words(expanded, max_words=max_words)

    def _extractive_fallback(self, retrieved_chunks: list[str]) -> str:
        if not retrieved_chunks:
            return self._fallback_message

        joined = " ".join(self._clean_context_chunk(chunk) for chunk in retrieved_chunks)
        sentences = re.split(r"(?<=[.!?])\s+", joined)
        selected: list[str] = []
        min_words = max(80, min(settings.answer_min_words, settings.answer_max_words))
        max_words = max(min_words, settings.answer_max_words)
        for sentence in sentences:
            cleaned = sentence.strip()
            if not cleaned:
                continue
            candidate = " ".join([*selected, cleaned]).strip()
            if self._word_count(candidate) > max_words and selected:
                break
            selected.append(cleaned)
            if self._word_count(candidate) >= min_words:
                break

        if not selected:
            return self._fallback_message
        return self._finalize_answer(" ".join(selected), retrieved_chunks)

    def summarize_with_context(self, question: str, retrieved_chunks: list[str]) -> str:
        if self.client is None:
            return self._extractive_fallback(retrieved_chunks)

        model_name = self._model_aliases.get(settings.groq_model, settings.groq_model)

        context = "\n\n".join(retrieved_chunks)
        prompt = (
            "You are an enterprise knowledge assistant.\n\n"
            "Use ONLY the provided context from the uploaded document to answer the question.\n"
            "Do not use external knowledge, assumptions, or invented facts.\n\n"
            "If the answer is not found in the context say:\n"
            '"Information not available in uploaded documents."\n\n'
            "Provide one summary paragraph in 200 to 250 words.\n"
            "Do not repeat sentences or ideas.\n\n"
            f"Context:\n{context}\n\n"
            f"Question:\n{question}\n\n"
            "Summarized Answer:"
        )

        completion = self.client.chat.completions.create(
            model=model_name,
            temperature=0,
            max_tokens=420,
            messages=[
                {"role": "system", "content": "You answer only from supplied context."},
                {"role": "user", "content": prompt},
            ],
        )

        answer = completion.choices[0].message.content or ""
        return self._finalize_answer(answer.strip(), retrieved_chunks)

    def fallback_message_for_language(self, target_language: str) -> str:
        normalized = target_language.strip().lower()
        return self._fallback_translations.get(normalized, self._fallback_message)

    def translate_text(self, text: str, target_language: str) -> str:
        normalized_target = target_language.strip().lower()
        if not text.strip() or normalized_target in {"", "en", "english"}:
            return text

        if self.client is None:
            if text.strip() == self._fallback_message:
                return self.fallback_message_for_language(normalized_target)
            return text

        model_name = self._model_aliases.get(settings.groq_model, settings.groq_model)
        prompt = (
            "Translate the following answer to the target language.\n"
            "Rules:\n"
            "1) Preserve meaning and factual details exactly.\n"
            "2) Keep numbers, product names, document names, and citations unchanged.\n"
            "3) Return only translated text with no extra commentary.\n\n"
            f"Target language: {normalized_target}\n\n"
            f"Text:\n{text}"
        )

        completion = self.client.chat.completions.create(
            model=model_name,
            temperature=0,
            max_tokens=700,
            messages=[
                {"role": "system", "content": "You are a precise translator."},
                {"role": "user", "content": prompt},
            ],
        )

        translated = (completion.choices[0].message.content or "").strip()
        if not translated:
            return text
        return translated
