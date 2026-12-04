from __future__ import annotations

import json
import shutil
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.db.models import (
    AgentExecution,
    ApplicationProgress,
    ChatMessage,
    CitizenProfile,
    Recommendation,
    Scheme,
    UploadedDocument,
    User,
)
from app.db.session import get_db
from app.rag.embeddings import get_embedder
from app.rag.qdrant_store import get_qdrant_client
from app.services.scheduler_service import get_scheduler_status
from app.services.translation_service import get_bhashini_status, transcribe_with_bhashini

router = APIRouter(prefix="/api", tags=["System & Dashboard"])


@router.get("/health", response_model=Dict[str, Any])
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    scheme_count = db.scalar(select(func.count()).select_from(Scheme)) or 0

    qdrant_points = 0
    qdrant_mode = "qdrant-cloud" if settings.QDRANT_URL else "qdrant-local-embedded"
    try:
        qclient = get_qdrant_client()
        if qclient.collection_exists(settings.QDRANT_COLLECTION_NAME):
            info = qclient.get_collection(settings.QDRANT_COLLECTION_NAME)
            qdrant_points = int(info.points_count or 0)
    except Exception:
        qdrant_mode = "unavailable"

    tess_path = settings.TESSERACT_CMD or shutil.which("tesseract")
    ocr_status = "tesseract-ocr" if tess_path else ("apple-vision-ocr" if shutil.which("swift") else "unavailable")

    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        db_connected = False

    db_backend = (
        "supabase-postgresql"
        if "supabase" in settings.DATABASE_URL.lower()
        else ("postgresql" if "postgres" in settings.DATABASE_URL.lower() else "sqlite")
    )

    embedder = get_embedder()
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "database_backend": db_backend,
        "database_connected": db_connected,
        "schemes_indexed": scheme_count,
        "qdrant_mode": qdrant_mode,
        "qdrant_points": qdrant_points,
        "embedding_provider": embedder.provider_name,
        "llm_provider": f"groq:{settings.GROQ_MODEL}"
        if settings.GROQ_API_KEY
        else (f"gemini:{settings.GEMINI_MODEL}" if settings.GEMINI_API_KEY else "deterministic-nlp-fallback"),
        "groq_configured": bool(settings.GROQ_API_KEY),
        "groq_model": settings.GROQ_MODEL,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "email_configured": settings.email_delivery_configured,
        "email_provider": settings.EMAIL_PROVIDER.strip().lower() or "unconfigured",
        "scheduler": get_scheduler_status(),
        "ocr_backend": ocr_status,
        "bhashini": get_bhashini_status(),
    }


@router.get("/demo-scenarios", response_model=List[Dict[str, Any]])
def get_demo_scenarios():
    settings = get_settings()
    if not settings.demo_scenarios_path.exists():
        return []
    with settings.demo_scenarios_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@router.get("/translation/status", response_model=Dict[str, Any])
def translation_status():
    return get_bhashini_status()


@router.post("/voice/transcribe", response_model=Dict[str, Any])
async def voice_transcribe(
    audio: UploadFile = File(...),
    language: str = Form("en"),
):
    """Server-side speech-to-text via BHASHINI when configured; returns 503 if unconfigured (never simulated)."""
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio clip is empty.",
        )
    try:
        transcript = await transcribe_with_bhashini(audio_bytes, language=language)
        return {
            "provider": "BHASHINI (ULCA)",
            "language": language,
            "transcript": transcript,
        }
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"BHASHINI transcription request failed: {exc}",
        )


@router.get("/dashboard", response_model=Dict[str, Any])
def get_citizen_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalars(
        select(CitizenProfile).where(CitizenProfile.user_id == current_user.id)
    ).first()
    recs = list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.user_id == current_user.id)
            .order_by(desc(Recommendation.created_at))
        ).all()
    )
    progress = list(
        db.scalars(
            select(ApplicationProgress)
            .where(ApplicationProgress.user_id == current_user.id)
            .order_by(desc(ApplicationProgress.updated_at))
        ).all()
    )
    docs = list(
        db.scalars(
            select(UploadedDocument)
            .where(UploadedDocument.user_id == current_user.id)
            .order_by(desc(UploadedDocument.created_at))
        ).all()
    )
    recent_runs = list(
        db.scalars(
            select(AgentExecution)
            .where(AgentExecution.user_id == current_user.id)
            .order_by(desc(AgentExecution.created_at))
            .limit(12)
        ).all()
    )
    recent_chats = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.user_id == current_user.id)
            .order_by(desc(ChatMessage.created_at))
            .limit(6)
        ).all()
    )

    rec_schemes: List[Dict[str, Any]] = []
    checklist_items: List[Dict[str, Any]] = []
    deadlines: List[Dict[str, Any]] = []

    for r in recs:
        s = db.get(Scheme, r.scheme_id)
        if not s:
            continue
        rec_schemes.append(
            {
                "id": r.id,
                "scheme_id": s.id,
                "scheme_name": s.name,
                "category": s.category,
                "government_level": s.government_level,
                "eligibility_status": r.eligibility_status,
                "is_saved": r.is_saved,
                "benefits": s.benefits,
                "application_url": s.application_url,
                "source_url": s.source_url,
                "last_verified_at": s.last_verified_at,
            }
        )
        if s.application_deadline:
            deadlines.append(
                {
                    "scheme_id": s.id,
                    "scheme_name": s.name,
                    "deadline": s.application_deadline,
                    "verified_at": s.last_verified_at,
                }
            )
        for doc_req in s.required_documents:
            checklist_items.append(
                {
                    "scheme_id": s.id,
                    "scheme_name": s.name,
                    "document_name": doc_req.document_name,
                    "mandatory": doc_req.mandatory,
                    "obtain_from": doc_req.obtain_from,
                }
            )

    progress_list = []
    for p in progress:
        s = db.get(Scheme, p.scheme_id)
        if not s:
            continue
        progress_list.append(
            {
                "id": p.id,
                "scheme_id": s.id,
                "scheme_name": s.name,
                "status": p.status,
                "notes": p.notes,
                "updated_at": p.updated_at,
            }
        )

    recent_activity = []
    for ch in recent_chats:
        recent_activity.append(
            {
                "type": "chat",
                "title": "AI Citizen Assistant",
                "detail": ch.content[:110],
                "timestamp": ch.created_at,
            }
        )
    for d in docs[:4]:
        recent_activity.append(
            {
                "type": "document",
                "title": f"Uploaded {d.filename}",
                "detail": f"Detected type: {d.document_type} ({d.ocr_engine})",
                "timestamp": d.created_at,
            }
        )
    recent_activity.sort(key=lambda x: x["timestamp"], reverse=True)

    return {
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "preferred_language": current_user.preferred_language,
        },
        "profile": {
            "age": profile.age if profile else None,
            "state": profile.state if profile else None,
            "district": profile.district if profile else None,
            "occupation": profile.occupation if profile else None,
            "education": profile.education if profile else None,
            "annual_income": profile.annual_income if profile else None,
            "gender": profile.gender if profile else None,
            "social_category": profile.social_category if profile else None,
            "area_type": profile.area_type if profile else None,
            "bpl_status": profile.bpl_status if profile else None,
        },
        "recommended_schemes": rec_schemes,
        "saved_schemes": [r for r in rec_schemes if r["is_saved"]],
        "document_checklist": checklist_items[:15],
        "uploaded_documents_count": len(docs),
        "progress_items": progress_list,
        "upcoming_deadlines": deadlines[:8],
        "recent_activity": recent_activity[:8],
        "recent_agent_run_ids": list({r.run_id for r in recent_runs})[:5],
    }
