import hashlib
import logging
import re
from typing import Any

import httpx
import numpy as np

from app.core.config import Settings
from app.schemas import SearchResult

logger = logging.getLogger(__name__)

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]+")


class EmbeddingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.used_mock = False

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if self.settings.should_try_remote_ai:
            try:
                vectors = await self._embed_remote(texts)
                self.used_mock = False
                return vectors
            except Exception as exc:  # noqa: BLE001
                if not self.settings.ai_allow_mock:
                    raise
                logger.warning("Remote embedding request failed; using mock embeddings: %s", exc)

        self.used_mock = True
        return [self._mock_embedding(text) for text in texts]

    async def _embed_remote(self, texts: list[str]) -> list[list[float]]:
        headers = {"Content-Type": "application/json"}
        if self.settings.ai_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ai_api_key}"

        payload = {
            "model": self.settings.embedding_model,
            "input": texts,
        }

        async with httpx.AsyncClient(timeout=self.settings.ai_request_timeout) as client:
            response = await client.post(
                f"{self.settings.normalized_ai_base_url}/embeddings",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()["data"]

        ordered = sorted(data, key=lambda item: item.get("index", 0))
        return [item["embedding"] for item in ordered]

    def _mock_embedding(self, text: str) -> list[float]:
        vector = np.zeros(self.settings.vector_size, dtype=np.float32)
        tokens = TOKEN_PATTERN.findall(text.lower())

        if not tokens:
            tokens = [text.lower()]

        for token in tokens:
            self._accumulate_token(vector, token, 1.0)

        for first, second in zip(tokens, tokens[1:]):
            self._accumulate_token(vector, f"{first}_{second}", 0.65)

        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector.astype(float).tolist()

    def _accumulate_token(self, vector: np.ndarray, token: str, weight: float) -> None:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % self.settings.vector_size
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign * weight


class ChatService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.used_mock = False

    async def answer(self, question: str, sources: list[SearchResult]) -> str:
        if self.settings.should_try_remote_ai:
            try:
                answer = await self._answer_remote(question, sources)
                self.used_mock = False
                return answer
            except Exception as exc:  # noqa: BLE001
                if not self.settings.ai_allow_mock:
                    raise
                logger.warning("Remote chat request failed; using mock answer: %s", exc)

        self.used_mock = True
        return self._mock_answer(question, sources)

    async def _answer_remote(self, question: str, sources: list[SearchResult]) -> str:
        headers = {"Content-Type": "application/json"}
        if self.settings.ai_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ai_api_key}"

        context = "\n\n".join(
            f"[{index}] {source.filename} / chunk {source.chunk_index}\n{source.text}"
            for index, source in enumerate(sources, start=1)
        )
        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are VectorMind AI, a retrieval-augmented assistant. "
                    "Answer only from the provided context. If the context is insufficient, say so. "
                    "Cite sources inline using bracket numbers like [1]."
                ),
            },
            {
                "role": "user",
                "content": f"Question: {question}\n\nContext:\n{context or 'No context retrieved.'}",
            },
        ]
        payload: dict[str, Any] = {
            "model": self.settings.chat_model,
            "messages": messages,
            "temperature": 0.2,
        }

        async with httpx.AsyncClient(timeout=self.settings.ai_request_timeout) as client:
            response = await client.post(
                f"{self.settings.normalized_ai_base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return data["choices"][0]["message"]["content"].strip()

    def _mock_answer(self, question: str, sources: list[SearchResult]) -> str:
        if not sources:
            return (
                "I do not have enough retrieved document context to answer that. "
                "Upload relevant documents or try a more specific question."
            )

        leading = sources[:3]
        source_lines = " ".join(
            f"[{index}] {source.text[:280].strip()}" for index, source in enumerate(leading, start=1)
        )
        filenames = ", ".join(dict.fromkeys(source.filename for source in leading))
        return (
            f"Mock answer for: {question}\n\n"
            f"The strongest retrieved context comes from {filenames}. "
            f"Relevant excerpts: {source_lines}"
        )
