"""Import Telegram Desktop's JSON export ("Export chat history" -> JSON).

The export of *Saved Messages* is a ``result.json`` with a ``messages`` array.
Each message has ``type`` ("message" or "service"), ``date`` (local ISO
time), ``date_unixtime``, and ``text`` which is either a string or a list of
strings and entity objects (``{"type": "link", "text": "..."}``). Media
messages carry ``media_type`` ("voice_message", "video_file", ...),
``file``/``photo`` paths and ``mime_type``; the media bytes are not in the
JSON, so only their text, captions and file names are imported.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from ganjeh_core.processing.links import find_urls
from ganjeh_core.text import normalize


class ExportFormatError(ValueError):
    pass


@dataclass(frozen=True)
class ImportedMessage:
    date: datetime
    text: str
    urls: list[str] = field(default_factory=list)
    media: str | None = None  # media_type or "photo" / "file"
    file_name: str | None = None
    forwarded_from: str | None = None


def _flatten(text: Any) -> tuple[str, list[str]]:
    if isinstance(text, str):
        return text, []
    parts: list[str] = []
    urls: list[str] = []
    for piece in text or []:
        if isinstance(piece, str):
            parts.append(piece)
        elif isinstance(piece, dict):
            parts.append(str(piece.get("text", "")))
            if piece.get("type") == "text_link" and piece.get("href"):
                urls.append(str(piece["href"]))
            elif piece.get("type") == "link":
                urls.append(str(piece.get("text", "")))
    return "".join(parts), urls


def _date(message: dict[str, Any]) -> datetime:
    if unix := message.get("date_unixtime"):
        return datetime.fromtimestamp(int(unix), tz=UTC)
    return datetime.fromisoformat(str(message["date"])).replace(tzinfo=UTC)


def parse_export(data: bytes | str) -> Iterator[ImportedMessage]:
    try:
        root = json.loads(data)
    except json.JSONDecodeError as exc:
        raise ExportFormatError("not valid JSON") from exc
    if not isinstance(root, dict) or not isinstance(root.get("messages"), list):
        raise ExportFormatError("missing 'messages' array; export a single chat as JSON")
    for message in root["messages"]:
        if not isinstance(message, dict) or message.get("type") != "message":
            continue
        raw_text, entity_urls = _flatten(message.get("text", ""))
        text = normalize(raw_text)
        media = message.get("media_type") or (
            "photo" if "photo" in message else ("file" if "file" in message else None)
        )
        file_name = message.get("file_name")
        if not text and media is None:
            continue
        urls = list(dict.fromkeys([*entity_urls, *find_urls(text)]))
        yield ImportedMessage(
            date=_date(message),
            text=text,
            urls=urls,
            media=media,
            file_name=str(file_name) if file_name else None,
            forwarded_from=message.get("forwarded_from"),
        )
