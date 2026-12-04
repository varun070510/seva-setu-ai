from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import Recommendation, Scheme, User
from app.db.session import get_db
from app.schemas import RecommendationResponse, RecommendationSaveRequest

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


def _serialize_recommendation(rec: Recommendation, scheme: Scheme) -> RecommendationResponse:
    return RecommendationResponse(
        id=rec.id,
        scheme_id=scheme.id,
        scheme_name=scheme.name,
        category=scheme.category,
        government_level=scheme.government_level,
        department=scheme.department,
        eligibility_status=rec.eligibility_status,
        explanation=rec.explanation,
        matched_rules=rec.matched_rules or {},
        citations=rec.citations or [],
        is_saved=rec.is_saved,
        application_url=scheme.application_url,
        source_url=scheme.source_url,
        last_verified_at=scheme.last_verified_at,
        created_at=rec.created_at,
    )


@router.get("", response_model=List[RecommendationResponse])
def list_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.user_id == current_user.id)
            .order_by(desc(Recommendation.created_at))
        ).all()
    )
    output: List[RecommendationResponse] = []
    for rec in rows:
        scheme = db.get(Scheme, rec.scheme_id)
        if scheme:
            output.append(_serialize_recommendation(rec, scheme))
    return output


@router.post("/save", response_model=RecommendationResponse, status_code=status.HTTP_201_CREATED)
def save_recommendation(
    payload: RecommendationSaveRequest,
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
        select(Recommendation).where(
            Recommendation.user_id == current_user.id,
            Recommendation.scheme_id == payload.scheme_id,
        )
    ).first()

    if existing:
        existing.is_saved = payload.is_saved
        if payload.explanation:
            existing.explanation = payload.explanation
        existing.eligibility_status = payload.eligibility_status
        rec = existing
    else:
        rec = Recommendation(
            user_id=current_user.id,
            scheme_id=scheme.id,
            eligibility_status=payload.eligibility_status,
            explanation=payload.explanation or f"Saved scheme for review ({scheme.name}).",
            matched_rules={},
            citations=[{"source_url": scheme.source_url, "last_verified_at": scheme.last_verified_at}],
            is_saved=payload.is_saved,
        )
        db.add(rec)

    db.commit()
    db.refresh(rec)
    return _serialize_recommendation(rec, scheme)
