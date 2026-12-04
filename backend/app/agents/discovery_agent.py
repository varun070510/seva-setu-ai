from __future__ import annotations

import time
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.rag.retriever import chunks_to_citations, retrieve_scheme_evidence
from app.services.government_gateway import resolve_portals_for_query
from app.services.scheme_service import get_scheme_by_id, list_schemes


def run_discovery_agent(state: SevaSetuAgentState, db: Session) -> SevaSetuAgentState:
    """Agent 2: Retrieve relevant schemes from Qdrant knowledge base with metadata filters."""
    started = time.perf_counter()
    profile = state.get("extracted_profile") or {}
    target_categories = state.get("target_categories") or []
    search_query = state.get("search_query") or state.get("user_message", "")
    citizen_state = profile.get("state")

    all_chunks: List[Dict[str, Any]] = []
    seen_chunk_ids = set()

    # Query Qdrant per target category (plus general semantic query) so multi-need queries get balanced recall
    queries_to_run: List[tuple[str | None, str]] = []
    if target_categories:
        for cat in target_categories[:3]:
            queries_to_run.append((cat, f"{search_query} {cat}"))
    else:
        queries_to_run.append((None, search_query))

    for cat, q_text in queries_to_run:
        hits = retrieve_scheme_evidence(
            query=q_text,
            state=citizen_state,
            category=cat,
            limit=8,
        )
        for h in hits:
            cid = h.get("chunk_id")
            if cid not in seen_chunk_ids:
                seen_chunk_ids.add(cid)
                all_chunks.append(h)

    # Aggregate best score per scheme_id
    scheme_scores: Dict[str, float] = {}
    scheme_chunks: Dict[str, List[Dict[str, Any]]] = {}
    for ch in all_chunks:
        sid = ch.get("scheme_id")
        if not sid:
            continue
        score = float(ch.get("hybrid_score", ch.get("score", 0.0)))
        scheme_scores[sid] = max(scheme_scores.get(sid, 0.0), score)
        scheme_chunks.setdefault(sid, []).append(ch)

    # Also inspect DB records matching state/category to guarantee zero false-negatives on curated schemes
    if target_categories:
        for cat in target_categories[:3]:
            for db_scheme in list_schemes(db, category=cat, state=citizen_state):
                if db_scheme.id not in scheme_scores:
                    # Only boost if RAG chunks exist for this scheme via direct scheme retrieval
                    direct_hits = retrieve_scheme_evidence(query=db_scheme.name, state=citizen_state, category=cat, limit=3)
                    for dh in direct_hits:
                        if dh.get("scheme_id") == db_scheme.id:
                            scheme_scores[db_scheme.id] = float(dh.get("hybrid_score", 0.35))
                            scheme_chunks.setdefault(db_scheme.id, []).append(dh)
                            if dh.get("chunk_id") not in seen_chunk_ids:
                                seen_chunk_ids.add(dh.get("chunk_id"))
                                all_chunks.append(dh)

    ranked_ids = sorted(scheme_scores.keys(), key=lambda sid: scheme_scores[sid], reverse=True)[:10]

    discovered: List[Dict[str, Any]] = []
    for sid in ranked_ids:
        scheme_obj = get_scheme_by_id(db, sid)
        if scheme_obj is None:
            continue
        discovered.append(
            {
                "scheme_id": scheme_obj.id,
                "scheme_name": scheme_obj.name,
                "category": scheme_obj.category,
                "government_level": scheme_obj.government_level,
                "department": scheme_obj.department,
                "state_applicability": scheme_obj.state_applicability,
                "benefits": scheme_obj.benefits,
                "application_process": scheme_obj.application_process,
                "application_url": scheme_obj.application_url,
                "source_url": scheme_obj.source_url,
                "last_verified_at": scheme_obj.last_verified_at,
                "verification_status": scheme_obj.verification_status,
                "rag_score": scheme_scores[sid],
                "evidence_chunks": scheme_chunks.get(sid, [])[:3],
            }
        )

    # Also query Government API Gateway / Verified Official Portal Directory
    first_cat = target_categories[0] if target_categories else None
    discovered_portals = resolve_portals_for_query(
        db,
        query=search_query,
        state=citizen_state,
        category=first_cat,
        limit=5,
    )

    citations = [c.model_dump() for c in chunks_to_citations(all_chunks[:12])]
    for portal in discovered_portals:
        citations.append(
            {
                "scheme_id": portal["id"],
                "scheme_name": portal["name"],
                "department": portal["department"],
                "state_applicability": [citizen_state] if citizen_state else ["All India"],
                "source_url": portal["official_url"],
                "document_title": portal["name"],
                "page_number": 1,
                "last_verified_at": portal["last_verified_at"],
                "excerpt": portal["description"][:220],
                "score": portal.get("relevance_score"),
            }
        )

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)

    warnings = []
    if not discovered and not discovered_portals:
        warnings.append("No relevant scheme or government portal records passed threshold in knowledge base.")

    trace: AgentTraceRecord = {
        "agent_name": "Scheme Discovery Agent",
        "step_order": 2,
        "status": "warning" if (not discovered and not discovered_portals) else "completed",
        "input_summary": {
            "search_query": search_query[:180],
            "state_filter": citizen_state,
            "category_filters": target_categories,
        },
        "output_summary": {
            "chunks_retrieved": len(all_chunks),
            "schemes_discovered": [d["scheme_id"] for d in discovered],
            "portals_discovered": [p["id"] for p in discovered_portals],
            "top_scores": {d["scheme_id"]: d["rag_score"] for d in discovered},
        },
        "citations": citations[:6],
        "warnings": warnings,
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "discovered_schemes": discovered,
        "discovered_portals": discovered_portals,
        "retrieved_chunks": all_chunks,
        "citations": citations,
        "traces": traces,
    }
