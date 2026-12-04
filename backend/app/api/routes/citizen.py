from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import CitizenProfile, User
from app.db.session import get_db
from app.schemas import CitizenProfileResponse, CitizenProfileUpdate
from app.services.eligibility_engine import normalize_profile_dict

router = APIRouter(prefix="/api/citizen", tags=["Citizen Profile"])


@router.get("/profile", response_model=CitizenProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalars(
        select(CitizenProfile).where(CitizenProfile.user_id == current_user.id)
    ).first()
    if profile is None:
        profile = CitizenProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return CitizenProfileResponse.model_validate(profile)


@router.put("/profile", response_model=CitizenProfileResponse)
def update_profile(
    payload: CitizenProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalars(
        select(CitizenProfile).where(CitizenProfile.user_id == current_user.id)
    ).first()
    if profile is None:
        profile = CitizenProfile(user_id=current_user.id)
        db.add(profile)

    data = payload.model_dump(exclude_unset=True)
    preferred_lang = data.pop("preferred_language", None)
    if preferred_lang:
        current_user.preferred_language = preferred_lang

    normalized = normalize_profile_dict(data)
    for field, value in normalized.items():
        if hasattr(profile, field):
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return CitizenProfileResponse.model_validate(profile)


@router.delete("/account", status_code=status.HTTP_200_OK)
def delete_my_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Privacy & consent revocation: permanently delete citizen account and associated records."""
    user = db.get(User, current_user.id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    db.delete(user)
    db.commit()
    return {"deleted": True, "message": "Citizen profile, documents, and tracking data permanently deleted."}
