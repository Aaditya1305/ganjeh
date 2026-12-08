"""FastAPI router receiving Telegram and Bale webhooks.

Telegram proves origin with the ``X-Telegram-Bot-Api-Secret-Token`` header;
Bale cannot (its ``setWebhook`` has no ``secret_token``), so its secret is a
path segment. Both are compared in constant time. Valid calls are answered
200 immediately; the worker does the rest.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from ganjeh_bot.adapters import MessengerAdapter
from ganjeh_bot.ingest import ingest
from ganjeh_core.queue import JobQueue


def build_router(adapters: dict[str, MessengerAdapter], queue: JobQueue) -> APIRouter:
    router = APIRouter(tags=["webhooks"])

    async def handle(platform: str, request: Request, path_secret: str | None) -> dict[str, Any]:
        adapter = adapters.get(platform)
        if adapter is None:
            raise HTTPException(status_code=404)
        if not adapter.verify_webhook(request.headers, path_secret):
            raise HTTPException(status_code=401)
        try:
            update = await request.json()
        except ValueError:
            raise HTTPException(status_code=400) from None
        if not isinstance(update, dict) or "update_id" not in update:
            raise HTTPException(status_code=400)
        queued = await ingest(adapter, queue, update)
        return {"ok": True, "queued": queued}

    @router.post("/webhook/telegram", include_in_schema=False)
    async def telegram(request: Request) -> dict[str, Any]:
        return await handle("telegram", request, None)

    @router.post("/webhook/bale/{secret}", include_in_schema=False)
    async def bale(secret: str, request: Request) -> dict[str, Any]:
        return await handle("bale", request, secret)

    return router
