import asyncio
import re

from openai import AsyncOpenAI

from app.core.config import settings
from app.models.schemas import SourceChunk


class LLMService:
    _SYSTEM_SOURCE_IDS = {"no-documents", "no-relevant-match", "insufficient-context"}
    _GROQ_MODEL_REMAP = {
        "llama3-70b-8192": "llama-3.3-70b-versatile",
    }

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None
        self._refusal_text = settings.strict_refusal_message
        self._model = settings.openai_model

        provider = settings.llm_provider.strip().lower()
        timeout = settings.openai_timeout_seconds

        if provider == "groq":
            groq_key = settings.groq_api_key or settings.openai_api_key
            if groq_key:
                requested_model = settings.groq_model or settings.openai_model
                self._model = self._GROQ_MODEL_REMAP.get(requested_model, requested_model)
                self._client = AsyncOpenAI(
                    api_key=groq_key,
                    base_url=settings.groq_base_url,
                    timeout=timeout,
                    max_retries=0,
                )
        else:
            if settings.openai_api_key:
                kwargs: dict[str, object] = {
                    "api_key": settings.openai_api_key,
                    "timeout": timeout,
                    "max_retries": 0,
                }
                if settings.openai_base_url:
                    kwargs["base_url"] = settings.openai_base_url
                self._client = AsyncOpenAI(**kwargs)

    def _tokenize(self, text: str) -> list[str]:
        terms = re.findall(r"[a-zA-Z0-9]+", text.lower())
        return [term for term in terms if len(term) > 2]

    def _is_system_source(self, source: SourceChunk) -> bool:
        return source.id in self._SYSTEM_SOURCE_IDS

    def _build_refusal(self, reason: str) -> str:
        return (
            "Answer:\n"
            f"{self._refusal_text}\n\n"
            "Evidence:\n"
            f"\"{reason}\"\n\n"
            "Source:\n"
            "N/A\n\n"
            "Confidence:\n"
            "0.00"
        )

    def _extract_evidence(
        self,
        user_message: str,
        sources: list[SourceChunk],
    ) -> list[tuple[str, int, SourceChunk, int]]:
        query_terms = self._tokenize(user_message)
        evidence_candidates: list[tuple[int, int, str, SourceChunk]] = []

        for source_idx, source in enumerate(sources, start=1):
            sentences = re.split(r"(?<=[.!?])\s+", source.content.strip())
            if not sentences:
                sentences = [source.content.strip()]

            for sentence in sentences:
                normalized = " ".join(sentence.split())
                if len(normalized) < 20:
                    continue

                lowered = normalized.lower()
                hits = sum(1 for term in query_terms if term in lowered) if query_terms else 1
                if query_terms and hits == 0:
                    continue

                # Prefer excerpts with both lexical overlap and stronger retrieval scores.
                rank_score = hits * 100 + int(source.score * 100)
                evidence_candidates.append((rank_score, source_idx, normalized, source))

        evidence_candidates.sort(key=lambda item: (-item[0], item[1]))

        selected: list[tuple[str, int, SourceChunk, int]] = []
        seen: set[str] = set()
        max_sentences = max(1, min(settings.max_analysis_sentences, 3))
        for rank_score, source_idx, sentence, source in evidence_candidates:
            key = sentence.casefold()
            if key in seen:
                continue
            seen.add(key)
            selected.append((sentence, source_idx, source, rank_score))
            if len(selected) >= max_sentences:
                break

        return selected

    def _format_structured_answer(
        self,
        evidence: list[tuple[str, int, SourceChunk, int]],
    ) -> str:
        if not evidence:
            return self._build_refusal("No directly supporting excerpt was found.")

        answer_lines = [f"- {sentence} [{source_idx}]" for sentence, source_idx, _, _ in evidence]
        evidence_lines = [
            f"- \"{sentence}\" [{source_idx}]"
            for sentence, source_idx, _, _ in evidence
        ]

        source_map: dict[int, SourceChunk] = {}
        for _, source_idx, source, _ in evidence:
            source_map[source_idx] = source

        source_lines = [
            f"- [{source_idx}] {source.title} (score: {source.score:.2f})"
            for source_idx, source in sorted(source_map.items(), key=lambda item: item[0])
        ]

        confidence = sum(source.score for source in source_map.values()) / max(len(source_map), 1)
        confidence_value = min(max(confidence, 0.0), 1.0)

        return (
            "Answer:\n"
            + "\n".join(answer_lines)
            + "\n\nEvidence:\n"
            + "\n".join(evidence_lines)
            + "\n\nSource:\n"
            + "\n".join(source_lines)
            + "\n\nConfidence:\n"
            + f"{confidence_value:.2f}"
        )

    def _extractive_document_only_answer(
        self,
        user_message: str,
        sources: list[SourceChunk],
    ) -> str:
        for source in sources:
            if self._is_system_source(source):
                return self._build_refusal(source.content)

        reliable_sources = [
            source
            for source in sources
            if (not self._is_system_source(source)) and source.score >= settings.min_similarity_score
        ]
        if not reliable_sources:
            return self._build_refusal("No reliable information found in the documents.")

        evidence = self._extract_evidence(user_message, reliable_sources)
        return self._format_structured_answer(evidence)

    async def generate_answer(self, user_message: str, sources: list[SourceChunk]) -> str:
        if not sources:
            return self._build_refusal("No documents were retrieved.")

        if any(self._is_system_source(source) for source in sources):
            return self._extractive_document_only_answer(user_message, sources)

        if settings.document_only_mode:
            return self._extractive_document_only_answer(user_message, sources)

        context = "\n\n".join(
            [f"[{idx + 1}] {source.title}: {source.content}" for idx, source in enumerate(sources)]
        )

        if not self._client:
            return self._extractive_document_only_answer(user_message, sources)

        try:
            completion = await asyncio.wait_for(
                self._client.chat.completions.create(
                    model=self._model,
                    temperature=settings.llm_temperature,
                    top_p=settings.llm_top_p,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a document question-answering system. "
                                "Rules: "
                                "1) Answer ONLY using the provided context. "
                                "2) Do NOT use prior knowledge. "
                                f"3) If the answer is not directly supported, reply with: {self._refusal_text} "
                                "4) Do not assume or guess missing details. "
                                "5) Return this exact structure: Answer, Evidence, Source, Confidence. "
                                "6) Every claim must include citations as [n]."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"Question: {user_message}\n\n"
                                f"Context:\n{context}\n\n"
                                "Respond in the required structured format."
                            ),
                        },
                    ],
                ),
                timeout=settings.openai_timeout_seconds,
            )
            answer = completion.choices[0].message.content or ""
            if not answer.strip():
                return self._extractive_document_only_answer(user_message, sources)

            normalized = answer.casefold()
            if self._refusal_text.casefold() in normalized:
                return self._build_refusal("No directly supporting evidence was provided by the model output.")

            required_sections = ["answer:", "evidence:", "source:", "confidence:"]
            if not all(section in normalized for section in required_sections):
                return self._extractive_document_only_answer(user_message, sources)

            if re.search(r"\[\d+\]", answer) is None:
                return self._extractive_document_only_answer(user_message, sources)

            return answer
        except Exception:
            return self._extractive_document_only_answer(user_message, sources)

    async def stream_answer(self, answer: str):
        for token in answer.split(" "):
            yield token + " "
            await asyncio.sleep(0.02)
