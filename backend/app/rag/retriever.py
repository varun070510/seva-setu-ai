from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.rag.embeddings import get_embedder
from app.rag.qdrant_store import search_chunks
from app.schemas import SourceCitation


_GOV_DOMAINS = (".gov.in", ".nic.in")


def _lexical_overlap_boost(query: str, text: str) -> float:
    q_tokens = set(re.findall(r"[a-z0-9]{3,}", query.lower()))
    if not q_tokens:
        return 0.0
    t_lower = text.lower()
    hits = sum(1 for tok in q_tokens if tok in t_lower)
    return hits / max(len(q_tokens), 1)


def retrieve_scheme_evidence(
    query: str,
    state: Optional[str] = None,
    category: Optional[str] = None,
    government_level: Optional[str] = None,
    limit: int = 12,
) -> List[Dict[str, Any]]:
    """
    Hybrid Qdrant semantic retrieval + metadata filtering + official source prioritization.
    """
    embedder = get_embedder()
    q_vec = embedder.embed_query(query)
    raw_hits = search_chunks(
        query_vector=q_vec,
        limit=limit,
        state=state,
        category=category,
        government_level=government_level,
    )

    # Only fall back to unfiltered search when strict filters returned zero hits
    if len(raw_hits) == 0 and (state or category):
        broad_hits = search_chunks(query_vector=q_vec, limit=limit)
        raw_hits.extend(broad_hits)

    scored: List[Dict[str, Any]] = []
    for hit in raw_hits:
        vec_score = float(hit.get("score", 0.0))
        lex_boost = _lexical_overlap_boost(query, hit.get("text", ""))
        src = str(hit.get("source_url", "")).lower()
        official_boost = 0.08 if any(d in src for d in _GOV_DOMAINS) else 0.0
        state_boost = 0.0
        if state:
            states_lower = [s.lower() for s in hit.get("state_applicability", [])]
            if state.lower() in states_lower:
                state_boost = 0.12
        final_score = round(vec_score + 0.35 * lex_boost + official_boost + state_boost, 4)
        hit["hybrid_score"] = final_score
        scored.append(hit)

    scored.sort(key=lambda x: x["hybrid_score"], reverse=True)
    return scored[:limit]


def chunks_to_citations(chunks: List[Dict[str, Any]]) -> List[SourceCitation]:
    seen = set()
    citations: List[SourceCitation] = []
    for ch in chunks:
        key = (ch.get("scheme_id"), ch.get("document_title"), ch.get("page_number"))
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            SourceCitation(
                scheme_id=ch.get("scheme_id", ""),
                scheme_name=ch.get("scheme_name", ""),
                department=ch.get("department", ""),
                state_applicability=ch.get("state_applicability", ["All India"]),
                source_url=ch.get("source_url", ""),
                document_title=ch.get("document_title", ""),
                page_number=ch.get("page_number"),
                last_verified_at=ch.get("last_verified_at", ""),
                excerpt=ch.get("text", "")[:240],
                score=ch.get("hybrid_score", ch.get("score")),
            )
        )
    return citations
