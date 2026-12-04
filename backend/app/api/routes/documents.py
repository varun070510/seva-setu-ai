from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import UploadedDocument, User
from app.db.session import get_db
from app.schemas import (
    DocumentAnalyzeRequest,
    DocumentAnalyzeResponse,
    DocumentUploadResponse,
)
from app.services.ocr_service import (
    analyze_documents_for_scheme,
    delete_temp_file_safely,
    enrich_validity_and_renewal,
    validate_and_process_upload,
)
from app.services.scheme_service import get_scheme_by_id

router = APIRouter(prefix="/api/documents", tags=["Document Intelligence (OCR)"])


@router.get("", response_model=List[DocumentUploadResponse])
def list_user_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = list(
        db.scalars(
            select(UploadedDocument)
            .where(UploadedDocument.user_id == current_user.id)
            .order_by(desc(UploadedDocument.created_at))
        ).all()
    )
    return [
        DocumentUploadResponse(
            id=d.id,
            filename=d.filename,
            content_type=d.content_type,
            file_size_bytes=d.file_size_bytes,
            document_type=d.document_type,
            extracted_text=d.extracted_text,
            extracted_fields=d.extracted_fields or {},
            ocr_engine=d.ocr_engine,
            created_at=d.created_at,
        )
        for d in docs
    ]


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    processed = await validate_and_process_upload(file)
    doc = UploadedDocument(
        user_id=current_user.id,
        filename=processed["filename"],
        content_type=processed["content_type"],
        file_size_bytes=processed["file_size_bytes"],
        temp_path=processed["temp_path"],
        document_type=processed["document_type"],
        extracted_text=processed["extracted_text"],
        extracted_fields=processed["extracted_fields"],
        ocr_engine=processed["ocr_engine"],
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return DocumentUploadResponse(
        id=doc.id,
        filename=doc.filename,
        content_type=doc.content_type,
        file_size_bytes=doc.file_size_bytes,
        document_type=doc.document_type,
        extracted_text=doc.extracted_text,
        extracted_fields=doc.extracted_fields or {},
        ocr_engine=doc.ocr_engine,
        created_at=doc.created_at,
    )


@router.post("/analyze", response_model=DocumentAnalyzeResponse)
def analyze_document(
    payload: DocumentAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scheme = get_scheme_by_id(db, payload.scheme_id)
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme '{payload.scheme_id}' not found.",
        )

    merged_fields = dict(payload.corrected_fields or {})
    available_names = list(payload.available_document_names or [])

    doc_obj = None
    if payload.document_id:
        doc_obj = db.get(UploadedDocument, payload.document_id)
        if not doc_obj or doc_obj.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Uploaded document not found.",
            )
        # Apply citizen corrections cleanly to stored document fields
        stored_fields = dict(doc_obj.extracted_fields or {})
        stored_fields.update(merged_fields)
        target_doc_type = str(stored_fields.get("document_type") or doc_obj.document_type)
        doc_obj.document_type = target_doc_type
        if merged_fields.get("expiry_date"):
            stored_fields["expiry_source"] = "citizen_confirmed"
        else:
            stored_fields.pop("expiry_source", None)
        stored_fields = enrich_validity_and_renewal(target_doc_type, stored_fields)
        doc_obj.extracted_fields = stored_fields
        merged_fields = stored_fields
        available_names.append(f"{doc_obj.filename} {doc_obj.document_type}")

    # Include all current user uploaded documents in checklist matching
    all_user_docs = list(
        db.scalars(
            select(UploadedDocument).where(UploadedDocument.user_id == current_user.id)
        ).all()
    )
    for d in all_user_docs:
        available_names.append(f"{d.filename} {d.document_type}")

    report = analyze_documents_for_scheme(
        scheme=scheme,
        available_docs=available_names,
        extracted_fields=merged_fields,
    )
    if doc_obj:
        doc_obj.completeness_report = report
    db.commit()

    return DocumentAnalyzeResponse(
        document_id=payload.document_id,
        **report,
    )


@router.delete("/{doc_id}", status_code=status.HTTP_200_OK)
def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(UploadedDocument, doc_id)
    if not doc or doc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    file_removed = delete_temp_file_safely(doc.temp_path)
    db.delete(doc)
    db.commit()
    return {
        "deleted": True,
        "document_id": doc_id,
        "temp_file_purged": file_removed,
    }
