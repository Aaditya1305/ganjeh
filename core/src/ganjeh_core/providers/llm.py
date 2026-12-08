"""Optional LLM: any OpenAI-compatible chat endpoint, or none at all.

Error messages carry status codes and sizes only — never prompts, answers or keys.
"""

from __future__ import annotations

import logging
from typing import Protocol

import httpx

from ganjeh_core.config import Settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


class LLM(Protocol):
    name: str

    async def complete(self, system: str, user: str, *, max_tokens: int = 600) -> str: ...


class OpenAICompatibleLLM:
    def __init__(
        self, base_url: str, model: str, api_key: str | None = None, timeout: float = 60.0
    ) -> None:
        self.name = model
        self._base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._timeout = timeout

    async def complete(self, system: str, user: str, *, max_tokens: int = 600) -> str:
        payload = {
            "model": self.name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions", json=payload, headers=self._headers
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"llm transport error: {type(exc).__name__}") from exc
        if response.status_code >= 400:
            raise LLMError(f"llm http {response.status_code}")
        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError("llm returned an unexpected payload") from exc
        return str(content or "").strip()


def build_llm(settings: Settings) -> LLM | None:
    if settings.llm_provider == "none":
        return None
    key = settings.llm_api_key
    return OpenAICompatibleLLM(
        settings.llm_base_url,
        settings.llm_model,
        key.get_secret_value() if key else None,
        settings.llm_timeout_seconds,
    )
