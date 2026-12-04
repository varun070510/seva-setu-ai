from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import ApplicationProgress, Scheme, User
from app.db.session import get_db
from app.schemas import ProgressCreateRequest, ProgressResponse, ProgressUpdateRequest
from app.services.deadline_engine import SUBMITTED_OR_COMPLETED_STATUSES, cancel_reminders_for_progress

router = APIRouter(prefix="/api/progress", tags=["Citizen Progress Tracker"])


def _serialize_progress(item: ApplicationProgress, scheme: Scheme) -> ProgressResponse:
    return ProgressResponse(
        id=item.id,
        scheme_id=scheme.id,
        scheme_name=scheme.name,
        category=scheme.category,
        application_url=scheme.application_url,
        status=item.status,
        notes=item.notes,
        updated_at=item.updated_at,
    )


@router.get("", response_model=List[ProgressResponse])
def list_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(ApplicationProgress)
            .where(ApplicationProgress.user_id == current_user.id)
            .order_by(desc(ApplicationProgress.updated_at))
        ).all()
    )
    items: List[ProgressResponse] = []
    for r in rows:
        scheme = db.get(Scheme, r.scheme_id)
        if scheme:
            items.append(_serialize_progress(r, scheme))
    return items


@router.post("", response_model=ProgressResponse, status_code=status.HTTP_201_CREATED)
def create_or_upsert_progress(
    payload: ProgressCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scheme = db.get(Scheme, payload.scheme_id)
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{payload.scheme_id}' not found.",
        )

    existing = db.scalars(
        select(ApplicationProgress).where(
            ApplicationProgress.user_id == current_user.id,
            ApplicationProgress.scheme_id == payload.scheme_id,
        )
    ).first()

    if existing:
        existing.status = payload.status
        existing.notes = payload.notes
        item = existing
    else:
        item = ApplicationProgress(
            user_id=current_user.id,
            scheme_id=scheme.id,
            status=payload.status,
            notes=payload.notes,
        )
        db.add(item)

    db.commit()
    db.refresh(item)
    if item.status in SUBMITTED_OR_COMPLETED_STATUSES:
        cancel_reminders_for_progress(db, item.id)
    return _serialize_progress(item, scheme)


@router.put("/{progress_id}", response_model=ProgressResponse)
def update_progress(
    progress_id: str,
    payload: ProgressUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(ApplicationProgress, progress_id)
    if not item or item.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Progress record not found.",
        )

    item.status = payload.status
    if payload.notes is not None:
        item.notes = payload.notes
    db.commit()
    db.refresh(item)
    if item.status in SUBMITTED_OR_COMPLETED_STATUSES:
        cancel_reminders_for_progress(db, item.id)

    scheme = db.get(Scheme, item.scheme_id)
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated scheme not found.")
    return _serialize_progress(item, scheme)
