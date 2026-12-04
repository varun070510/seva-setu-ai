from __future__ import annotations

import time
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.services.eligibility_engine import evaluate_scheme_eligibility
from app.services.scheme_service import get_scheme_by_id


def run_eligibility_agent(state: SevaSetuAgentState, db: Session) -> SevaSetuAgentState:
    """Agent 3: Deterministic Python rule-based eligibility evaluation (PASS / FAIL / UNKNOWN)."""
    started = time.perf_counter()
    discovered = state.get("discovered_schemes") or []
    profile = state.get("extracted_profile") or {}

    results: List[Dict[str, Any]] = []
    status_counts = {"PASS": 0, "FAIL": 0, "UNKNOWN": 0}

    for item in discovered:
        scheme_obj = get_scheme_by_id(db, item["scheme_id"])
        if scheme_obj is None:
            continue
        eval_res = evaluate_scheme_eligibility(scheme_obj, profile)
        status_counts[eval_res.overall_status] += 1
        results.append(
            {
                "scheme_id": eval_res.scheme_id,
                "scheme_name": eval_res.scheme_name,
                "overall_status": eval_res.overall_status,
                "explanation": eval_res.explanation,
                "passed_conditions": [c.model_dump() for c in eval_res.passed_conditions],
                "failed_conditions": [c.model_dump() for c in eval_res.failed_conditions],
                "unknown_conditions": [c.model_dump() for c in eval_res.unknown_conditions],
                "rag_score": item.get("rag_score", 0.0),
            }
        )

    # Rank PASS first, then UNKNOWN, then FAIL (keeping RAG score as tiebreaker)
    order_weight = {"PASS": 0, "UNKNOWN": 1, "FAIL": 2}
    results.sort(key=lambda r: (order_weight.get(r["overall_status"], 3), -float(r.get("rag_score", 0.0))))

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Eligibility Agent",
        "step_order": 3,
        "status": "completed",
        "input_summary": {
            "schemes_evaluated": len(results),
            "profile_fields_present": [k for k, v in profile.items() if v is not None],
        },
        "output_summary": {
            "verdict_counts": status_counts,
            "scheme_verdicts": {r["scheme_id"]: r["overall_status"] for r in results},
        },
        "citations": [],
        "warnings": [
            "Deterministic evaluation never infers unstated profile values and never claims official government approval."
        ],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "eligibility_results": results,
        "traces": traces,
    }
