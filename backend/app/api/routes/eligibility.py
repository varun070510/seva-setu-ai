from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import EligibilityCheckRequest, SchemeEligibilityResult
from app.services.eligibility_engine import evaluate_scheme_eligibility
from app.services.scheme_service import get_scheme_by_id, list_schemes

router = APIRouter(prefix="/api/eligibility", tags=["Eligibility"])


@router.post("/check", response_model=List[SchemeEligibilityResult])
def check_eligibility(payload: EligibilityCheckRequest, db: Session = Depends(get_db)):
    """
    Deterministic Python rule-based eligibility evaluation for one scheme or all schemes.
    Returns PASS, FAIL, or UNKNOWN with exact rule breakdown. Never infers missing fields.
    """
    if payload.scheme_id:
        scheme = get_scheme_by_id(db, payload.scheme_id)
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scheme '{payload.scheme_id}' not found.",
            )
        return [evaluate_scheme_eligibility(scheme, payload.profile)]

    schemes = list_schemes(db)
    results = [evaluate_scheme_eligibility(s, payload.profile) for s in schemes]
    order_weight = {"PASS": 0, "UNKNOWN": 1, "FAIL": 2}
    results.sort(key=lambda r: (order_weight.get(r.overall_status, 3), -len(r.passed_conditions)))
    return results
