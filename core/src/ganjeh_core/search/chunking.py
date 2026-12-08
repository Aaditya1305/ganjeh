"""Split item text into overlapping, sentence-aligned chunks."""

from __future__ import annotations

from ganjeh_core.text import sentences


def chunk_text(text: str, max_chars: int = 800, overlap: int = 1) -> list[str]:
    """Greedy sentence packing; the last ``overlap`` sentences repeat in the next chunk.

    A single sentence longer than ``max_chars`` is hard-split on whitespace.
    """
    parts: list[str] = []
    for sentence in sentences(text) or ([text.strip()] if text.strip() else []):
        rest = sentence
        while len(rest) > max_chars:
            cut = rest.rfind(" ", 0, max_chars)
            cut = cut if cut > max_chars // 2 else max_chars
            parts.append(rest[:cut].strip())
            rest = rest[cut:].strip()
        if rest:
            parts.append(rest)

    chunks: list[str] = []
    current: list[str] = []
    for part in parts:
        if current and len(" ".join([*current, part])) > max_chars:
            chunks.append(" ".join(current))
            current = current[-overlap:] if overlap else []
            if len(" ".join([*current, part])) > max_chars:
                current = []
        current.append(part)
    if current:
        chunks.append(" ".join(current))
    return chunks
