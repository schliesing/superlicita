from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.extraction import ExtractedDocument


@dataclass(frozen=True)
class TextChunk:
    ordinal: int
    content: str
    page_start: int
    page_end: int
    heading: str | None


HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*[.)]?\s+|CAP[IÍ]TULO\s+|SE[CÇ][AÃ]O\s+|ANEXO\s+|CL[ÁA]USULA\s+).{3,180}$",
    re.IGNORECASE,
)


def _heading_for(text: str) -> str | None:
    for line in text.splitlines():
        candidate = line.strip()
        if HEADING_RE.match(candidate):
            return candidate[:500]
    return None


def chunk_document(document: ExtractedDocument, target_chars: int = 3500, overlap_chars: int = 450) -> list[TextChunk]:
    chunks: list[TextChunk] = []
    buffer = ""
    start_page = 1
    ordinal = 0

    for page in document.pages:
        marked = f"\n[PÁGINA {page.number}]\n{page.text}\n"
        if not buffer:
            start_page = page.number
        buffer += marked
        while len(buffer) >= target_chars:
            split_at = buffer.rfind("\n\n", 0, target_chars)
            if split_at < target_chars // 2:
                split_at = buffer.rfind(". ", 0, target_chars)
            if split_at < target_chars // 2:
                split_at = target_chars
            content = buffer[:split_at].strip()
            if content:
                chunks.append(TextChunk(ordinal, content, start_page, page.number, _heading_for(content)))
                ordinal += 1
            buffer = buffer[max(0, split_at - overlap_chars) :].lstrip()
            start_page = page.number

    if buffer.strip():
        chunks.append(
            TextChunk(ordinal, buffer.strip(), start_page, document.pages[-1].number, _heading_for(buffer))
        )
    return chunks

