from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.discovery_agent import run_discovery_agent
from app.agents.document_agent import run_document_agent
from app.agents.eligibility_agent import run_eligibility_agent
from app.agents.guidance_agent import run_guidance_agent
from app.agents.intent_agent import run_intent_agent
from app.agents.state import SevaSetuAgentState
from app.agents.verification_agent import run_verification_agent
from app.db.models import AgentExecution, Recommendation, UploadedDocument


def _route_after_intent(state: SevaSetuAgentState) -> str:
    if state.get("needs_clarification") or state.get("unsupported_request"):
        return "guidance"
    return "discovery"


def _route_after_discovery(state: SevaSetuAgentState) -> str:
    if (
        not state.get("discovered_schemes")
        and not state.get("discovered_portals")
        and not state.get("discovered_services")
    ):
        return "guidance"
    if not state.get("discovered_schemes"):
        return "verification"
    return "eligibility"


def build_supervisor_graph(db: Session):
    """Construct the LangGraph 6-agent supervisor StateGraph with conditional routing."""
    graph = StateGraph(SevaSetuAgentState)

    graph.add_node("intent", run_intent_agent)
    graph.add_node("discovery", lambda s: run_discovery_agent(s, db))
    graph.add_node("eligibility", lambda s: run_eligibility_agent(s, db))
    graph.add_node("document", lambda s: run_document_agent(s, db))
    graph.add_node("verification", run_verification_agent)
    graph.add_node("guidance", run_guidance_agent)

    graph.add_edge(START, "intent")
    graph.add_conditional_edges(
        "intent",
        _route_after_intent,
        {
            "guidance": "guidance",
            "discovery": "discovery",
        },
    )
    graph.add_conditional_edges(
        "discovery",
        _route_after_discovery,
        {
            "guidance": "guidance",
            "verification": "verification",
            "eligibility": "eligibility",
        },
    )
    graph.add_edge("eligibility", "document")
    graph.add_edge("document", "verification")
    graph.add_edge("verification", "guidance")
    graph.add_edge("guidance", END)

    return graph.compile()


def run_multi_agent_workflow(
    db: Session,
    message: str,
    language: str = "en",
    user_id: Optional[str] = None,
    existing_profile: Optional[Dict[str, Any]] = None,
    save_recommendations: bool = True,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Execute the full LangGraph supervisor workflow and persist execution traces."""
    run_id = str(uuid.uuid4())
    t0 = time.perf_counter()

    uploaded_doc_names: List[str] = []
    if user_id:
        docs = list(
            db.scalars(
                select(UploadedDocument).where(UploadedDocument.user_id == user_id)
            ).all()
        )
        uploaded_doc_names = [f"{d.filename} {d.document_type}" for d in docs]

    initial_state: SevaSetuAgentState = {
        "run_id": run_id,
        "user_id": user_id,
        "user_message": message,
        "language": language,
        "existing_profile": existing_profile or {},
        "uploaded_doc_names": uploaded_doc_names,
        "conversation_history": conversation_history or [],
        "traces": [],
        "errors": [],
    }

    compiled = build_supervisor_graph(db)
    final_state: SevaSetuAgentState = compiled.invoke(initial_state)

    total_ms = round((time.perf_counter() - t0) * 1000, 2)
    traces = final_state.get("traces") or []

    # Persist every agent execution step for Agent Inspector Mode
    for t in traces:
        db.add(
            AgentExecution(
                run_id=run_id,
                user_id=user_id,
                agent_name=t["agent_name"],
                step_order=t["step_order"],
                status=t["status"],
                input_summary=t["input_summary"],
                output_summary=t["output_summary"],
                citations=t["citations"],
                warnings=t["warnings"],
                execution_time=t["execution_time_ms"],
            )
        )

    # Optionally persist recommendations for authenticated citizen
    if user_id and save_recommendations:
        for rec in final_state.get("final_recommendations") or []:
            existing_rec = db.scalars(
                select(Recommendation).where(
                    Recommendation.user_id == user_id,
                    Recommendation.scheme_id == rec["scheme_id"],
                )
            ).first()
            matched_payload = {
                "passed": rec["passed_conditions"],
                "failed": rec["failed_conditions"],
                "unknown": rec["unknown_conditions"],
            }
            if existing_rec is None:
                db.add(
                    Recommendation(
                        user_id=user_id,
                        scheme_id=rec["scheme_id"],
                        eligibility_status=rec["eligibility_status"],
                        explanation=rec["explanation"],
                        matched_rules=matched_payload,
                        citations=[
                            {
                                "source_url": rec["source_url"],
                                "last_verified_at": rec["last_verified_at"],
                            }
                        ],
                        is_saved=True,
                    )
                )
            else:
                existing_rec.eligibility_status = rec["eligibility_status"]
                existing_rec.explanation = rec["explanation"]
                existing_rec.matched_rules = matched_payload

    db.commit()

    return {
        "run_id": run_id,
        "status": "needs_clarification" if final_state.get("needs_clarification") else "completed",
        "language": language,
        "llm_provider_used": final_state.get("llm_provider_used", "deterministic-nlp-fallback"),
        "intent": final_state.get("intent", "general_discovery"),
        "extracted_profile": final_state.get("extracted_profile", {}),
        "missing_information": final_state.get("missing_information", []),
        "follow_up_questions": final_state.get("follow_up_questions", []),
        "quick_replies": final_state.get("quick_replies", []),
        "needs_clarification": bool(final_state.get("needs_clarification")),
        "recommendations": final_state.get("final_recommendations", []),
        "connected_portals": final_state.get("connected_portals", []),
        "service_guides": final_state.get("service_guides", []),
        "roadmap_summary": final_state.get("roadmap_summary", ""),
        "uncertainties": final_state.get("uncertainties", []),
        "citations": final_state.get("citations", []),
        "verification_summary": final_state.get("verification_summary", {}),
        "traces": traces,
        "total_execution_time_ms": total_ms,
    }
