from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional


_WHITESPACE_RE = re.compile(r"\s+")
# Strip common prompt-injection phrases when ingesting external/untrusted document text
_INJECTION_RE = re.compile(
    r"(ignore\s+previous\s+instructions|system\s+prompt|you\s+are\s+now|disregard\s+all\s+rules)",
    re.IGNORECASE,
)


@dataclass
class DocumentChunk:
    chunk_id: str
    text: str
    scheme_id: str
    scheme_name: str
    department: str
    category: str
    government_level: str
    state_applicability: List[str]
    source_url: str
    document_title: str
    page_number: Optional[int]
    last_verified_at: str


def clean_text(raw: str) -> str:
    """Clean extracted text and neutralize untrusted prompt-injection markers."""
    cleaned = _INJECTION_RE.sub("[FILTERED_UNTRUSTED_DIRECTIVE]", raw)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def split_text_into_chunks(text: str, max_chars: int = 750, overlap_chars: int = 120) -> List[str]:
    """Split text cleanly along sentence boundaries with bounded overlap."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + max_chars, length)
        if end < length:
            # Prefer snapping to nearest sentence or space boundary
            split_at = max(
                cleaned.rfind(". ", start + int(max_chars * 0.5), end),
                cleaned.rfind("; ", start + int(max_chars * 0.5), end),
                cleaned.rfind(" ", start + int(max_chars * 0.6), end),
            )
            if split_at > start:
                end = split_at + 1
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap_chars, start + 1)
    return chunks
