"""PDF text extraction (no OCR; scanned PDFs yield little or no text)."""

from __future__ import annotations

import io
import unicodedata

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from ganjeh_core.processing.links import Extracted
from ganjeh_core.text import normalize

MAX_PAGES = 300


class PdfError(Exception):
    pass


def extract_pdf(data: bytes, max_pages: int = MAX_PAGES) -> Extracted:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise PdfError("encrypted")
        pages = [page.extract_text() or "" for page in reader.pages[:max_pages]]
        meta_title = reader.metadata.title if reader.metadata else None
    except PdfReadError as exc:
        raise PdfError("unreadable") from exc
    # NFKC folds Arabic presentation forms (U+FB50-U+FEFF), common in Persian PDFs.
    text = normalize(unicodedata.normalize("NFKC", "\n".join(pages)))
    title = normalize(str(meta_title)) if meta_title else None
    return Extracted(title=title or None, text=text)
