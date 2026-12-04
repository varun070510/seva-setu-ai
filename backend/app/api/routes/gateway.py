from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import ConsentRecord, GovernmentSource, Jurisdiction, User
from app.db.session import get_db
from app.rag.retriever import chunks_to_citations, retrieve_scheme_evidence
from app.services.government_gateway import GovernmentGateway, resolve_portals_for_query

router = APIRouter(prefix="/api", tags=["Government Integration Gateway"])


class GatewaySearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    state: Optional[str] = None
    category: Optional[str] = None


class ConsentCreateRequest(BaseModel):
    provider_name: str = Field(..., min_length=2, max_length=120)
    scope: str = Field(..., min_length=2, max_length=255)


@router.get("/jurisdictions", response_model=List[Dict[str, Any]])
def list_jurisdictions(
    jurisdiction_type: Optional[str] = Query(None, description="Central, State, or Union Territory"),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(Jurisdiction).order_by(Jurisdiction.jurisdiction_type, Jurisdiction.name)).all())
    out = []
    for r in rows:
        if jurisdiction_type and jurisdiction_type.lower() != "all" and r.jurisdiction_type.lower() != jurisdiction_type.lower():
            continue
        if q and q.lower() not in f"{r.name} {r.code}".lower():
            continue
        out.append(
            {
                "code": r.code,
                "name": r.name,
                "jurisdiction_type": r.jurisdiction_type,
                "main_portal_url": r.main_portal_url,
                "citizen_service_portal_url": r.citizen_service_portal_url,
                "discovery_status": r.discovery_status,
                "portal_directory": r.portal_directory or [],
            }
        )
    return out


@router.get("/sources", response_model=List[Dict[str, Any]])
@router.get("/departments", response_model=List[Dict[str, Any]])
def list_government_sources(
    category: Optional[str] = Query(None),
    domain_agent: Optional[str] = Query(None),
    jurisdiction_code: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(GovernmentSource).order_by(GovernmentSource.category, GovernmentSource.name)).all())
    out = []
    for r in rows:
        if category and category.lower() != "all" and r.category.lower() != category.lower():
            continue
        if domain_agent and domain_agent.lower() != "all" and r.domain_agent.lower() != domain_agent.lower():
            continue
        if jurisdiction_code and jurisdiction_code.lower() != "all" and r.jurisdiction_code.lower() != jurisdiction_code.lower():
            continue
        if q:
            hay = f"{r.name} {r.department} {r.category} {r.description} {r.procedure_steps or ''}".lower()
            if q.lower() not in hay:
                continue
        out.append(
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "domain_agent": r.domain_agent,
                "government_level": r.government_level,
                "jurisdiction_code": r.jurisdiction_code,
                "department": r.department,
                "official_url": r.official_url,
                "integration_mode": r.integration_mode,
                "source_status": r.source_status,
                "description": r.description,
                "procedure_steps": r.procedure_steps,
                "last_verified_at": r.last_verified_at,
            }
        )
    return out


@router.get("/sources/{source_id}/status", response_model=Dict[str, Any])
def get_source_status(source_id: str, db: Session = Depends(get_db)):
    src = db.get(GovernmentSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Government source not found.")
    return {
        "id": src.id,
        "name": src.name,
        "source_status": src.source_status,
        "integration_mode": src.integration_mode,
        "official_url": src.official_url,
        "last_verified_at": src.last_verified_at,
    }


@router.get("/portals", response_model=List[Dict[str, Any]])
def list_portals(
    q: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    if q:
        return resolve_portals_for_query(db, query=q, state=state, category=category, limit=12)
    return list_government_sources(category=category, q=None, db=db)


@router.get("/portals/{portal_id}", response_model=Dict[str, Any])
def get_portal_detail(portal_id: str, db: Session = Depends(get_db)):
    gateway = GovernmentGateway(db)
    res = gateway.link_resolver.get_details(portal_id)
    if not res.get("found"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portal record not found.")
    return res


@router.get("/gateway/adapters", response_model=List[Dict[str, Any]])
def list_gateway_adapters(db: Session = Depends(get_db)):
    gateway = GovernmentGateway(db)
    return gateway.list_adapter_statuses()


@router.post("/gateway/search", response_model=Dict[str, Any])
def search_gateway(payload: GatewaySearchRequest, db: Session = Depends(get_db)):
    gateway = GovernmentGateway(db)
    gateway_res = gateway.search_all(payload.query, state=payload.state, category=payload.category)
    rag_chunks = retrieve_scheme_evidence(
        query=payload.query,
        state=payload.state,
        category=payload.category,
        limit=6,
    )
    gateway_res["rag_citations"] = [c.model_dump() for c in chunks_to_citations(rag_chunks)]
    return gateway_res


@router.post("/knowledge/search", response_model=Dict[str, Any])
def search_knowledge_base(payload: GatewaySearchRequest):
    chunks = retrieve_scheme_evidence(
        query=payload.query,
        state=payload.state,
        category=payload.category,
        limit=10,
    )
    return {
        "query": payload.query,
        "count": len(chunks),
        "results": chunks,
        "citations": [c.model_dump() for c in chunks_to_citations(chunks)],
    }


@router.get("/consent", response_model=List[Dict[str, Any]])
def list_user_consents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(ConsentRecord)
            .where(ConsentRecord.user_id == current_user.id)
            .order_by(desc(ConsentRecord.created_at))
        ).all()
    )
    return [
        {
            "id": r.id,
            "provider_name": r.provider_name,
            "scope": r.scope,
            "status": r.status,
            "created_at": r.created_at,
            "revoked_at": r.revoked_at,
        }
        for r in rows
    ]


@router.post("/consent", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def record_consent(
    payload: ConsentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = ConsentRecord(
        user_id=current_user.id,
        provider_name=payload.provider_name.strip(),
        scope=payload.scope.strip(),
        status="granted",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "provider_name": rec.provider_name,
        "scope": rec.scope,
        "status": rec.status,
        "created_at": rec.created_at,
    }


@router.delete("/consent/{consent_id}", response_model=Dict[str, Any])
def revoke_consent(
    consent_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(ConsentRecord, consent_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent record not found.")
    rec.status = "revoked"
    rec.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "id": rec.id,
        "status": rec.status,
        "revoked_at": rec.revoked_at,
    }
