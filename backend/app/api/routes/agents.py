from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.supervisor import run_multi_agent_workflow
from app.core.deps import get_optional_user
from app.db.models import AgentExecution, CitizenProfile, User
from app.db.session import get_db
from app.schemas import AgentRunRequest, AgentRunResponse, AgentStepTrace

router = APIRouter(prefix="/api/agents", tags=["Multi-Agent System"])


def _load_profile_dict(db: Session, user: Optional[User], override: Any) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}
    if user:
        profile = db.scalars(
            select(CitizenProfile).where(CitizenProfile.user_id == user.id)
        ).first()
        if profile:
            for col in [
                "age", "state", "district", "occupation", "education", "annual_income",
                "gender", "social_category", "area_type", "bpl_status", "owns_cultivable_land",
                "owns_pucca_house", "has_existing_lpg", "is_income_tax_payer", "class12_percentile",
            ]:
                val = getattr(profile, col, None)
                if val is not None:
                    merged[col] = val

    if override:
        ov_dict = override.model_dump(exclude_unset=True) if hasattr(override, "model_dump") else dict(override)
        for k, v in ov_dict.items():
            if v is not None and k != "preferred_language":
                merged[k] = v
    return merged


@router.post("/run", response_model=AgentRunResponse)
def execute_agent_workflow(
    payload: AgentRunRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    profile_ctx = _load_profile_dict(db, current_user, payload.profile_override)
    result = run_multi_agent_workflow(
        db=db,
        message=payload.message,
        language=payload.language,
        user_id=current_user.id if current_user else None,
        existing_profile=profile_ctx,
        save_recommendations=bool(current_user and payload.save_recommendations),
        conversation_history=payload.conversation_history,
    )
    return AgentRunResponse.model_validate(result)


@router.get("/runs", response_model=List[dict])
def list_recent_runs(
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """List recent agent workflow runs visible to the current user or public demo runs."""
    stmt = select(AgentExecution).order_by(desc(AgentExecution.created_at)).limit(100)
    rows = list(db.scalars(stmt).all())

    runs_map: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        if r.user_id and (not current_user or r.user_id != current_user.id):
            continue
        entry = runs_map.setdefault(
            r.run_id,
            {
                "run_id": r.run_id,
                "created_at": r.created_at,
                "steps_count": 0,
                "total_time_ms": 0.0,
                "status": "completed",
                "agents": [],
            },
        )
        entry["steps_count"] += 1
        entry["total_time_ms"] = round(entry["total_time_ms"] + r.execution_time, 2)
        entry["agents"].append(r.agent_name)
        if r.status == "failed":
            entry["status"] = "failed"
        elif r.status == "warning" and entry["status"] != "failed":
            entry["status"] = "warning"

    return list(runs_map.values())[:20]


@router.get("/{run_id}", response_model=dict)
def get_agent_run_summary(
    run_id: str,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(AgentExecution)
            .where(AgentExecution.run_id == run_id)
            .order_by(AgentExecution.step_order)
        ).all()
    )
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent run ID not found.")

    owner_id = rows[0].user_id
    if owner_id and (not current_user or owner_id != current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this run.")

    total_ms = round(sum(r.execution_time for r in rows), 2)
    return {
        "run_id": run_id,
        "steps_count": len(rows),
        "total_execution_time_ms": total_ms,
        "created_at": rows[0].created_at,
        "traces": [
            AgentStepTrace(
                agent_name=r.agent_name,
                step_order=r.step_order,
                status=r.status,
                input_summary=r.input_summary or {},
                output_summary=r.output_summary or {},
                citations=r.citations or [],
                warnings=r.warnings or [],
                execution_time_ms=r.execution_time,
                created_at=r.created_at,
            )
            for r in rows
        ],
    }


@router.get("/{run_id}/trace", response_model=List[AgentStepTrace])
def get_agent_run_trace(
    run_id: str,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(AgentExecution)
            .where(AgentExecution.run_id == run_id)
            .order_by(AgentExecution.step_order)
        ).all()
    )
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent trace not found.")

    owner_id = rows[0].user_id
    if owner_id and (not current_user or owner_id != current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this trace.")

    return [
        AgentStepTrace(
            agent_name=r.agent_name,
            step_order=r.step_order,
            status=r.status,
            input_summary=r.input_summary or {},
            output_summary=r.output_summary or {},
            citations=r.citations or [],
            warnings=r.warnings or [],
            execution_time_ms=r.execution_time,
            created_at=r.created_at,
        )
        for r in rows
    ]
