"""Speech-to-text through an OpenAI-compatible ``/audio/transcriptions`` endpoint.

The intended backend is Sokhan (github.com/Abolfazlrwm/sokhan), a Persian
Whisper server that exposes exactly this endpoint. It runs as a separate
service: Sokhan is source-available under PolyForm Noncommercial, so Ganjeh
(MIT) talks to it over HTTP instead of vendoring its code. Any other
compatible server (faster-whisper-server, a hosted Whisper API) also works.
"""

from __future__ import annotations

from typing import Protocol

import httpx

from ganjeh_core.config import Settings


class TranscriptionError(Exception):
    pass


class SpeechToText(Protocol):
    async def transcribe(self, audio: bytes, filename: str, mime: str) -> str: ...


class OpenAICompatibleSTT:
    def __init__(self, base_url: str, model: str, api_key: str | None = None) -> None:
        self._url = base_url.rstrip("/") + "/audio/transcriptions"
        self._model = model
        self._headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    async def transcribe(self, audio: bytes, filename: str, mime: str) -> str:
        files = {"file": (filename, audio, mime)}
        data = {"model": self._model, "language": "fa", "response_format": "json"}
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                response = await client.post(
                    self._url, files=files, data=data, headers=self._headers
                )
        except httpx.HTTPError as exc:
            raise TranscriptionError(f"stt transport error: {type(exc).__name__}") from exc
        if response.status_code >= 400:
            raise TranscriptionError(f"stt http {response.status_code}")
        try:
            return str(response.json()["text"]).strip()
        except (KeyError, ValueError) as exc:
            raise TranscriptionError("stt returned an unexpected payload") from exc


def build_stt(settings: Settings) -> SpeechToText | None:
    if not settings.stt_base_url:
        return None
    key = settings.stt_api_key
    return OpenAICompatibleSTT(
        settings.stt_base_url, settings.stt_model, key.get_secret_value() if key else None
    )
