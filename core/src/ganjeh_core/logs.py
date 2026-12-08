"""Logging that never records secrets or message content.

* Bot tokens appear inside Bot API URLs (``/bot<TOKEN>/method``); a filter
  redacts them from every record, and httpx's per-request INFO logs are
  silenced.
* Application code logs ids, kinds and error codes only — never text.
"""

from __future__ import annotations

import logging
import re

_TOKEN = re.compile(r"bot\d{3,}:[A-Za-z0-9_-]{10,}")
_BEARER = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{8,}")


def redact(text: str) -> str:
    return _BEARER.sub(r"\1<redacted>", _TOKEN.sub("bot<redacted>", text))


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        cleaned = redact(message)
        if cleaned != message:
            record.msg, record.args = cleaned, None
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        return True


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    for noisy in ("httpx", "httpcore", "trafilatura", "htmldate"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
