from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.rag.retriever import retrieve_scheme_evidence
from app.schemas import SchemeDetailResponse, SchemeSummaryResponse
from app.services.scheme_service import get_scheme_by_id, list_schemes

router = APIRouter(prefix="/api/schemes", tags=["Government Schemes"])


@router.get("", response_model=List[SchemeSummaryResponse])
def get_schemes(
    category: Optional[str] = Query(None),
    government_level: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    schemes = list_schemes(
        db,
        category=category,
        government_level=government_level,
        state=state,
        query=q,
    )
    return [SchemeSummaryResponse.model_validate(s) for s in schemes]


@router.get("/search", response_model=dict)
def search_schemes_hybrid(
    q: str = Query(..., min_length=2, description="Natural language or keyword search query"),
    category: Optional[str] = Query(None),
    government_level: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Search schemes using SQL keyword match + Qdrant semantic RAG chunks."""
    sql_matches = list_schemes(
        db,
        category=category,
        government_level=government_level,
        state=state,
        query=q,
    )
    rag_chunks = retrieve_scheme_evidence(
        query=q,
        state=state,
        category=category,
        government_level=government_level,
        limit=10,
    )

    seen_ids = {s.id for s in sql_matches}
    ordered_schemes = list(sql_matches)
    for ch in rag_chunks:
        sid = ch.get("scheme_id")
        if sid and sid not in seen_ids:
            obj = get_scheme_by_id(db, sid)
            if obj is not None:
                seen_ids.add(sid)
                ordered_schemes.append(obj)

    return {
        "query": q,
        "count": len(ordered_schemes),
        "schemes": [SchemeSummaryResponse.model_validate(s) for s in ordered_schemes],
        "rag_evidence": [
            {
                "scheme_id": ch.get("scheme_id"),
                "scheme_name": ch.get("scheme_name"),
                "document_title": ch.get("document_title"),
                "source_url": ch.get("source_url"),
                "last_verified_at": ch.get("last_verified_at"),
                "score": ch.get("hybrid_score", ch.get("score")),
                "excerpt": ch.get("text", "")[:240],
            }
            for ch in rag_chunks[:6]
        ],
    }


@router.get("/{scheme_id}", response_model=SchemeDetailResponse)
def get_scheme_detail(scheme_id: str, db: Session = Depends(get_db)):
    scheme = get_scheme_by_id(db, scheme_id)
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Government scheme '{scheme_id}' not found.",
        )
    return SchemeDetailResponse.model_validate(scheme)
