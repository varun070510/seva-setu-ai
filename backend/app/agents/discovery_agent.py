from __future__ import annotations

import time
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.rag.retriever import chunks_to_citations, retrieve_scheme_evidence
from app.services.government_gateway import resolve_portals_for_query
from app.services.scheme_service import get_scheme_by_id
from app.services.service_knowledge import (
    get_citizen_service_by_id,
    localize_citizen_service,
    match_citizen_services,
)


def _build_scheme_discovery_entry(
    db: Session,
    sid: str,
    chunks: List[Dict[str, Any]],
) -> Dict[str, Any] | None:
    scheme_obj = get_scheme_by_id(db, sid)
    if scheme_obj is None:
        return None
    top_score = max(float(c.get("hybrid_score", c.get("score", 0.0))) for c in chunks) if chunks else 0.75
    return {
        "scheme_id": sid,
        "scheme_name": scheme_obj.name,
        "category": scheme_obj.category,
        "government_level": scheme_obj.government_level,
        "department": scheme_obj.department,
        "state_applicability": scheme_obj.state_applicability,
        "income_limit": scheme_obj.income_limit,
        "income_summary": scheme_obj.income_summary,
        "age_min": scheme_obj.age_min,
        "age_max": scheme_obj.age_max,
        "age_summary": scheme_obj.age_summary,
        "benefits": scheme_obj.benefits,
        "application_process": scheme_obj.application_process,
        "application_deadline": scheme_obj.application_deadline,
        "application_url": scheme_obj.application_url,
        "source_url": scheme_obj.source_url,
        "last_verified_at": scheme_obj.last_verified_at,
        "verification_status": scheme_obj.verification_status,
        "evidence_chunks": chunks,
        "top_score": round(top_score, 4),
    }


def run_discovery_agent(state: SevaSetuAgentState, db: Session) -> SevaSetuAgentState:
    """Agent 2: Retrieve relevant schemes, official citizen services, and portals via Qdrant RAG + Gateway."""
    started = time.perf_counter()
    profile = state.get("extracted_profile") or {}
    target_categories = state.get("target_categories") or []
    search_query = state.get("search_query") or state.get("user_message", "")
    citizen_state = profile.get("state")
    target_service_id = state.get("target_service_id")
    named_scheme_id = state.get("named_scheme_id")
    include_welfare = state.get("include_welfare_schemes", True)
    follow_up_focus = state.get("follow_up_focus")

    all_chunks: List[Dict[str, Any]] = []
    seen_chunk_ids = set()
    discovered_schemes: List[Dict[str, Any]] = []

    # 1. Welfare Scheme RAG Discovery (only when welfare schemes are relevant)
    if include_welfare:
        queries_to_run: List[tuple[str | None, str]] = []
        if named_scheme_id:
            queries_to_run.append((None, named_scheme_id.replace("-", " ")))
        if target_categories:
            for cat in target_categories[:3]:
                if cat != "Citizen Services":
                    queries_to_run.append((cat, f"{search_query} {cat}"))
        if not queries_to_run:
            queries_to_run.append((None, search_query))

        for cat, q_str in queries_to_run:
            hits = retrieve_scheme_evidence(
                query=q_str,
                state=citizen_state,
                category=cat,
                limit=8,
            )
            for h in hits:
                uid = f"{h.get('scheme_id')}:{h.get('chunk_type')}:{h.get('text', '')[:60]}"
                if uid not in seen_chunk_ids:
                    seen_chunk_ids.add(uid)
                    all_chunks.append(h)

        scheme_chunks: Dict[str, List[Dict[str, Any]]] = {}
        for ch in all_chunks:
            sid = ch.get("scheme_id")
            if sid:
                scheme_chunks.setdefault(sid, []).append(ch)

        if named_scheme_id:
            named_chunks = scheme_chunks.get(named_scheme_id, [])
            if not named_chunks:
                named_chunks = retrieve_scheme_evidence(query=named_scheme_id.replace("-", " "), limit=4)
                for h in named_chunks:
                    all_chunks.append(h)
            entry = _build_scheme_discovery_entry(db, named_scheme_id, named_chunks)
            if entry:
                discovered_schemes.append(entry)
        else:
            for sid, chunks in scheme_chunks.items():
                entry = _build_scheme_discovery_entry(db, sid, chunks)
                if entry is None:
                    continue
                if citizen_state:
                    applicable_lower = [s.lower() for s in (entry["state_applicability"] or [])]
                    if "all india" not in applicable_lower and citizen_state.lower() not in applicable_lower:
                        continue
                discovered_schemes.append(entry)

            discovered_schemes.sort(key=lambda d: d["top_score"], reverse=True)
            discovered_schemes = discovered_schemes[:8]

    # 2. Citizen Service Guides Discovery (Aadhaar, PAN, Voter ID, DL, Ration Card, Caste/Income Cert, Status)
    lang = state.get("language", "en")
    discovered_services: List[Dict[str, Any]] = []
    if target_service_id or (
        not include_welfare
        and state.get("intent") not in {"certificate_service", "unsupported_request"}
    ):
        raw_services = match_citizen_services(
            query=search_query,
            target_service_id=target_service_id,
            state=citizen_state,
            limit=2,
        )
        for svc in raw_services:
            jur_lower = str(svc.get("jurisdiction", "All India")).lower()
            if citizen_state and "karnataka" in jur_lower and citizen_state.lower() != "karnataka":
                continue
            svc_copy = localize_citizen_service(svc, lang)
            svc_hits = retrieve_scheme_evidence(
                query=f"{svc['title']} {svc['department']}",
                category="Citizen Services",
                limit=3,
            )
            svc_copy["evidence_chunks"] = svc_hits
            for h in svc_hits:
                uid = f"{h.get('scheme_id')}:{h.get('chunk_type')}:{h.get('text', '')[:60]}"
                if uid not in seen_chunk_ids:
                    seen_chunk_ids.add(uid)
                    all_chunks.append(h)
            discovered_services.append(svc_copy)

    if follow_up_focus == "status" and not discovered_services and not discovered_schemes:
        status_dir = get_citizen_service_by_id("application-status-directory")
        if status_dir:
            discovered_services.append(localize_citizen_service(status_dir, lang))

    # 3. Official Government Gateway / Portal Resolution (across Central + State directory)
    first_cat = target_categories[0] if target_categories else None
    discovered_portals = resolve_portals_for_query(
        db,
        query=search_query,
        state=citizen_state,
        category=first_cat,
        limit=5,
    )

    citations = [c.model_dump() for c in chunks_to_citations(all_chunks[:12])]

    # Add explicit service citations when vector index chunks for a new service aren't present yet
    seen_cit_urls = {c.get("source_url") for c in citations}
    for svc in discovered_services:
        src_url = svc.get("source_url", "")
        if src_url and src_url not in seen_cit_urls:
            seen_cit_urls.add(src_url)
            citations.append(
                {
                    "scheme_id": svc["id"],
                    "scheme_name": svc["title"],
                    "department": svc["department"],
                    "state_applicability": [svc.get("jurisdiction", "All India")],
                    "source_url": src_url,
                    "document_title": svc.get("document_title", svc["title"]),
                    "page_number": 1,
                    "last_verified_at": svc.get("last_verified_at", "2026-12-04"),
                    "excerpt": svc.get("direct_answer", "")[:240],
                    "score": 1.0,
                }
            )

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Scheme Discovery Agent",
        "step_order": 2,
        "status": "completed",
        "input_summary": {
            "search_query": search_query,
            "state_filter": citizen_state,
            "target_service_id": target_service_id,
            "named_scheme_id": named_scheme_id,
            "include_welfare_schemes": include_welfare,
        },
        "output_summary": {
            "schemes_discovered": [d["scheme_name"] for d in discovered_schemes],
            "services_discovered": [s["title"] for s in discovered_services],
            "portals_discovered": [p["name"] for p in discovered_portals],
            "chunks_retrieved": len(all_chunks),
        },
        "citations": citations[:5],
        "warnings": [],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "discovered_schemes": discovered_schemes,
        "discovered_portals": discovered_portals,
        "discovered_services": discovered_services,
        "retrieved_chunks": all_chunks,
        "citations": citations,
        "traces": traces,
    }
