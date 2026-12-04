from __future__ import annotations

import time
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.services.scheme_service import get_scheme_by_id


def run_document_agent(state: SevaSetuAgentState, db: Session) -> SevaSetuAgentState:
    """Agent 4: Build personalized document checklists and cross-check uploaded user documents."""
    started = time.perf_counter()
    eligibility_results = state.get("eligibility_results") or []
    uploaded_names = [u.lower() for u in (state.get("uploaded_doc_names") or [])]

    checklists: Dict[str, Dict[str, Any]] = {}
    total_missing = 0

    for er in eligibility_results:
        sid = er["scheme_id"]
        if er["overall_status"] == "FAIL":
            continue
        scheme_obj = get_scheme_by_id(db, sid)
        if scheme_obj is None:
            continue

        required_docs = []
        missing_docs: List[str] = []
        for doc in scheme_obj.required_documents:
            doc_dict = {
                "id": doc.id,
                "document_name": doc.document_name,
                "description": doc.description,
                "mandatory": doc.mandatory,
                "obtain_from": doc.obtain_from,
            }
            required_docs.append(doc_dict)

            # Check if citizen has already uploaded a matching document in workspace
            doc_lower = doc.document_name.lower()
            is_uploaded = any(
                any(tok in up for tok in doc_lower.split() if len(tok) > 3)
                for up in uploaded_names
            )
            if not is_uploaded:
                missing_docs.append(
                    f"{doc.document_name}"
                    + (f" (Obtain from: {doc.obtain_from})" if doc.obtain_from else "")
                )

        total_missing += len(missing_docs)
        checklists[sid] = {
            "required_documents": required_docs,
            "missing_documents": missing_docs,
        }

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Document Agent",
        "step_order": 4,
        "status": "completed",
        "input_summary": {
            "eligible_or_pending_schemes": len(checklists),
            "citizen_uploaded_documents_count": len(uploaded_names),
        },
        "output_summary": {
            "checklists_generated": len(checklists),
            "total_documents_to_prepare": total_missing,
        },
        "citations": [],
        "warnings": [],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "document_checklists": checklists,
        "traces": traces,
    }
