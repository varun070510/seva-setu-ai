from __future__ import annotations

import json
from typing import List

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.supervisor import run_multi_agent_workflow
from app.api.routes.agents import _load_profile_dict
from app.core.deps import get_current_user
from app.db.models import ChatMessage, CitizenProfile, User
from app.db.session import get_db
from app.schemas import ChatMessageResponse, ChatRequest

router = APIRouter(prefix="/api/chat", tags=["Citizen Assistant Chat"])


def _sync_extracted_profile(db: Session, user: User, extracted: dict) -> None:
    profile = db.scalars(
        select(CitizenProfile).where(CitizenProfile.user_id == user.id)
    ).first()
    if profile is None:
        profile = CitizenProfile(user_id=user.id)
        db.add(profile)
    for col in [
        "age", "state", "district", "occupation", "education", "annual_income",
        "gender", "social_category", "area_type", "bpl_status", "owns_cultivable_land",
        "owns_pucca_house", "has_existing_lpg", "is_income_tax_payer", "class12_percentile",
    ]:
        val = extracted.get(col)
        if val is not None and getattr(profile, col, None) is None:
            setattr(profile, col, val)


@router.post("", response_model=dict)
def post_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile_ctx = _load_profile_dict(db, current_user, payload.profile_override)

    from sqlalchemy import select as sa_select

    prior_rows = list(
        db.scalars(
            sa_select(ChatMessage)
            .where(ChatMessage.user_id == current_user.id, ChatMessage.session_id == payload.session_id)
            .order_by(ChatMessage.created_at)
        ).all()
    )[-8:]
    history_ctx = [
        {
            "role": m.role,
            "content": m.content,
            "structured_payload": m.structured_payload or {},
        }
        for m in prior_rows
    ]

    user_msg = ChatMessage(
        user_id=current_user.id,
        session_id=payload.session_id,
        role="user",
        content=payload.message,
        language=payload.language,
    )
    db.add(user_msg)
    db.flush()

    workflow_res = run_multi_agent_workflow(
        db=db,
        message=payload.message,
        language=payload.language,
        user_id=current_user.id,
        existing_profile=profile_ctx,
        save_recommendations=True,
        conversation_history=history_ctx,
    )

    _sync_extracted_profile(db, current_user, workflow_res.get("extracted_profile", {}))

    assistant_payload = {
        "run_id": workflow_res["run_id"],
        "intent": workflow_res["intent"],
        "llm_provider_used": workflow_res["llm_provider_used"],
        "extracted_profile": workflow_res["extracted_profile"],
        "missing_information": workflow_res["missing_information"],
        "follow_up_questions": workflow_res["follow_up_questions"],
        "quick_replies": workflow_res.get("quick_replies", []),
        "needs_clarification": workflow_res["needs_clarification"],
        "recommendations": workflow_res["recommendations"],
        "connected_portals": workflow_res.get("connected_portals", []),
        "service_guides": workflow_res.get("service_guides", []),
        "uncertainties": workflow_res["uncertainties"],
        "citations": workflow_res["citations"],
        "verification_summary": workflow_res["verification_summary"],
        "traces": workflow_res["traces"],
        "total_execution_time_ms": workflow_res["total_execution_time_ms"],
    }

    assistant_msg = ChatMessage(
        user_id=current_user.id,
        session_id=payload.session_id,
        role="assistant",
        content=workflow_res["roadmap_summary"],
        language=payload.language,
        run_id=workflow_res["run_id"],
        structured_payload=assistant_payload,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "message": ChatMessageResponse.model_validate(assistant_msg),
        "agent_run": workflow_res,
    }


@router.post("/stream")
def stream_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-Sent Events endpoint streaming agent step milestones and final roadmap."""
    response_bundle = post_chat_message(payload, current_user, db)
    agent_run = response_bundle["agent_run"]

    def event_stream():
        for trace in agent_run.get("traces", []):
            yield f"event: agent_step\ndata: {json.dumps(trace)}\n\n"
        roadmap = agent_run.get("roadmap_summary", "")
        for chunk in [roadmap[i:i + 120] for i in range(0, len(roadmap), 120)]:
            yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
        yield f"event: complete\ndata: {json.dumps(agent_run)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/history", response_model=List[ChatMessageResponse])
def get_chat_history(
    session_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.user_id == current_user.id, ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at)
        ).all()
    )
    return [ChatMessageResponse.model_validate(r) for r in rows]
