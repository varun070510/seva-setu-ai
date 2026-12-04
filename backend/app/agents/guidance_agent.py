from __future__ import annotations

import time
from typing import Any, Dict, List

from app.agents.llm_provider import LLMOrchestratorClient
from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.services.translation_service import get_language_strings


def run_guidance_agent(state: SevaSetuAgentState) -> SevaSetuAgentState:
    """Agent 6: Synthesize verified agent outputs into a clear citizen action roadmap."""
    started = time.perf_counter()
    lang = state.get("language", "en")
    lang_strings = get_language_strings(lang)
    needs_clarification = bool(state.get("needs_clarification"))
    follow_ups = list(state.get("follow_up_questions") or [])
    profile = state.get("extracted_profile") or {}
    provider = state.get("llm_provider_used", "deterministic-nlp-fallback")

    if needs_clarification:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        summary = lang_strings["clarification_prefix"] + "\n" + "\n".join(f"- {q}" for q in follow_ups)
        trace: AgentTraceRecord = {
            "agent_name": "Guidance Agent",
            "step_order": 6,
            "status": "completed",
            "input_summary": {"mode": "clarification", "missing_fields": state.get("missing_information", [])},
            "output_summary": {"follow_up_questions_count": len(follow_ups)},
            "citations": [],
            "warnings": [],
            "execution_time_ms": elapsed_ms,
        }
        traces = list(state.get("traces") or [])
        traces.append(trace)
        return {
            "final_recommendations": [],
            "connected_portals": [],
            "roadmap_summary": summary,
            "uncertainties": ["Awaiting citizen profile clarification before matching schemes."],
            "verification_summary": {
                "verified_count": 0,
                "verified_portals_count": 0,
                "rejected_count": 0,
                "warnings_count": 0,
                "all_claims_grounded": True,
            },
            "traces": traces,
        }

    discovered_by_id = {d["scheme_id"]: d for d in (state.get("discovered_schemes") or [])}
    eligibility_by_id = {e["scheme_id"]: e for e in (state.get("eligibility_results") or [])}
    checklists = state.get("document_checklists") or {}
    verified_ids = list(state.get("verified_scheme_ids") or [])
    verified_portals = list(state.get("verified_portals") or [])

    recommendations: List[Dict[str, Any]] = []
    uncertainties: List[str] = []

    for sid in verified_ids:
        disc = discovered_by_id.get(sid)
        elig = eligibility_by_id.get(sid)
        if not disc or not elig:
            continue
        doc_info = checklists.get(sid, {"required_documents": [], "missing_documents": []})

        passed_desc = [c["description"] for c in elig.get("passed_conditions", [])]
        failed_desc = [c["description"] for c in elig.get("failed_conditions", [])]
        unknown_desc = [c["description"] for c in elig.get("unknown_conditions", [])]

        if unknown_desc:
            uncertainties.append(
                f"For {disc['scheme_name']}, please verify unconfirmed condition(s): {'; '.join(unknown_desc)}"
            )

        raw_steps = str(disc.get("application_process") or "").strip()
        steps = [s.strip() for s in raw_steps.split(". ") if s.strip()] if raw_steps else [
            f"Visit the official portal ({disc['application_url']}) and review latest instructions."
        ]

        recommendations.append(
            {
                "scheme_id": sid,
                "scheme_name": disc["scheme_name"],
                "category": disc["category"],
                "government_level": disc["government_level"],
                "department": disc["department"],
                "eligibility_status": elig["overall_status"],
                "benefits": disc["benefits"],
                "explanation": elig["explanation"],
                "passed_conditions": passed_desc,
                "failed_conditions": failed_desc,
                "unknown_conditions": unknown_desc,
                "required_documents": doc_info.get("required_documents", []),
                "missing_documents": doc_info.get("missing_documents", []),
                "application_steps": steps,
                "application_url": disc["application_url"],
                "source_url": disc["source_url"],
                "last_verified_at": disc["last_verified_at"],
                "verification_flag": "verified",
            }
        )

    if not recommendations and not verified_portals:
        uncertainties.append(lang_strings["no_evidence"])

    uncertainties.append(lang_strings["disclaimer"])

    llm = LLMOrchestratorClient()
    roadmap_summary, final_provider = llm.synthesize_guidance_summary(
        language=lang,
        user_message=state.get("user_message", ""),
        profile=profile,
        recommendations=recommendations,
        uncertainties=uncertainties,
        provider_hint=provider,
        connected_portals=verified_portals,
    )

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Guidance Agent",
        "step_order": 6,
        "status": "completed",
        "input_summary": {
            "verified_schemes_count": len(recommendations),
            "verified_portals_count": len(verified_portals),
            "language": lang,
        },
        "output_summary": {
            "recommendations_returned": len(recommendations),
            "connected_portals_returned": len(verified_portals),
            "uncertainties_count": len(uncertainties),
            "llm_provider": final_provider,
        },
        "citations": state.get("citations", [])[:5],
        "warnings": [],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "llm_provider_used": final_provider,
        "final_recommendations": recommendations,
        "connected_portals": verified_portals,
        "roadmap_summary": roadmap_summary,
        "uncertainties": uncertainties,
        "traces": traces,
    }
