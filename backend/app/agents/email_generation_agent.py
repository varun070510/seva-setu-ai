from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import ApplicationProgress, CitizenProfile, Scheme, SchemeUpdate, UploadedDocument, User
from app.services.email_templates import RenderedEmailContent, render_notification_email


def _split_steps(raw_process: Optional[str]) -> List[str]:
    if not raw_process:
        return []
    return [part.strip() for part in re.split(r"\n+|;\s*", raw_process) if part.strip()][:8]


def _format_verified_date(
    dt: Optional[datetime],
    tz_name: str,
    fallback_text: Optional[str] = None,
    *,
    verified: bool = True,
) -> str:
    if dt is not None:
        utc_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        try:
            local_dt = utc_dt.astimezone(ZoneInfo(tz_name or "Asia/Kolkata"))
        except Exception:
            local_dt = utc_dt
        return local_dt.strftime("%d %b %Y, %I:%M %p %Z")
    if fallback_text and not verified:
        return f"Unconfirmed exact date ({fallback_text})"
    if fallback_text:
        return fallback_text
    return "Not officially published / unconfirmed"


def _compute_progress_steps(
    db: Session,
    user: User,
    scheme: Scheme,
    progress: Optional[ApplicationProgress],
    steps: List[str],
) -> Tuple[Optional[List[str]], Optional[List[str]], Optional[str]]:
    if progress is None:
        return None, None, None

    uploaded_docs = list(
        db.scalars(select(UploadedDocument).where(UploadedDocument.user_id == user.id)).all()
    )
    uploaded_tokens = " ".join(
        f"{d.document_type} {d.filename}".lower() for d in uploaded_docs
    )

    matched_docs: List[str] = []
    missing_docs: List[str] = []
    for req in scheme.required_documents:
        keywords = [w for w in re.split(r"[\s/,()-]+", req.document_name.lower()) if len(w) >= 3]
        if any(kw in uploaded_tokens for kw in keywords):
            matched_docs.append(f"Uploaded draft document matching '{req.document_name}'")
        elif req.mandatory:
            missing_docs.append(f"Pending mandatory document: {req.document_name}")

    completed: List[str] = ["Scheme tracked in SevaSetu AI Application Progress"]
    completed.extend(matched_docs)
    pending: List[str] = list(missing_docs)

    if progress.status == "Ready to Apply":
        completed.append("Document checklist readiness marked as Ready to Apply")
        pending.append(f"Submit final application on official portal: {scheme.application_url}")
    else:
        for step in steps[:4]:
            pending.append(f"Step: {step}")

    if not pending:
        pending.append("Review details and complete final submission on the official portal.")

    return completed, pending, progress.status


def generate_scheme_email(
    db: Session,
    *,
    user: User,
    scheme: Scheme,
    notification_type: str,
    scheme_update: Optional[SchemeUpdate] = None,
    progress: Optional[ApplicationProgress] = None,
    profile: Optional[CitizenProfile] = None,
    is_test_email: bool = False,
) -> RenderedEmailContent:
    """
    Agent 7 (Email Generation Agent): Create structured, grounded citizen notification emails
    strictly from verified Scheme, SchemeUpdate, and ApplicationProgress records without sensitive PII.
    """
    settings = get_settings()
    frontend = settings.FRONTEND_URL.rstrip("/")
    tz_name = scheme.deadline_timezone or "Asia/Kolkata"

    open_date_str = _format_verified_date(scheme.application_open_date, tz_name, verified=True)
    if scheme.deadline_verified and scheme.application_close_date:
        close_date_str = _format_verified_date(scheme.application_close_date, tz_name, verified=True)
    else:
        close_date_str = _format_verified_date(None, tz_name, scheme.application_deadline, verified=False)

    states_str = ", ".join(scheme.state_applicability or ["All India"])
    who_parts = [f"Applicable Jurisdiction: {states_str}"]
    if scheme.age_summary:
        who_parts.append(scheme.age_summary)
    if scheme.income_summary:
        who_parts.append(scheme.income_summary)
    if profile and profile.state and (states_str == "All India" or profile.state.lower() in states_str.lower()):
        who_parts.append(f"Matches your saved state jurisdiction ({profile.state})")
    who_can_apply = " | ".join(who_parts)

    elig_list = [r.description for r in scheme.rules]
    if not elig_list:
        if scheme.income_summary:
            elig_list.append(scheme.income_summary)
        if scheme.age_summary:
            elig_list.append(scheme.age_summary)

    docs_list = [
        f"{d.document_name} ({'Mandatory' if d.mandatory else 'Optional'})"
        + (f" — Obtain from: {d.obtain_from}" if d.obtain_from else "")
        for d in scheme.required_documents
    ]
    steps = _split_steps(scheme.application_process)
    completed_steps, pending_steps, progress_status = _compute_progress_steps(
        db, user, scheme, progress, steps
    )

    update_summary = None
    if scheme_update is not None:
        changes = scheme_update.updated_data or {}
        if isinstance(changes, dict) and changes.get("summary"):
            update_summary = str(changes["summary"])
        else:
            update_summary = (
                f"Verified update ({scheme_update.update_type.replace('_', ' ')}) recorded from "
                f"{scheme_update.source_url}."
            )

    subject_prefix = "[TEST EMAIL] " if is_test_email else ""
    if notification_type == "new_scheme":
        subject = f"{subject_prefix}New Verified Scheme: {scheme.name} | SevaSetu AI"
    elif notification_type == "deadline_extension":
        subject = f"{subject_prefix}Deadline Extended: {scheme.name} ({close_date_str}) | SevaSetu AI"
    elif notification_type == "upcoming_deadline":
        subject = f"{subject_prefix}Deadline Approaching: {scheme.name} closes {close_date_str} | SevaSetu AI"
    elif notification_type == "incomplete_application":
        subject = f"{subject_prefix}Complete Your Application: {scheme.name} | SevaSetu AI"
    elif notification_type == "scheme_update":
        subject = f"{subject_prefix}Verified Scheme Update: {scheme.name} | SevaSetu AI"
    else:
        subject = f"{subject_prefix}SevaSetu AI Notification Test: {scheme.name}"

    return render_notification_email(
        notification_type=notification_type,
        subject=subject,
        recipient_name=user.name,
        scheme_name=scheme.name,
        short_description=scheme.description,
        department=scheme.department,
        who_can_apply=who_can_apply,
        eligibility_requirements=elig_list,
        benefits=scheme.benefits,
        required_documents=docs_list,
        application_start_date=open_date_str,
        application_close_date=close_date_str,
        deadline_verified=bool(scheme.deadline_verified and scheme.application_close_date),
        application_steps=steps,
        official_application_url=scheme.application_url,
        official_source_url=scheme.source_url,
        last_verified_at=scheme.last_verified_at,
        seva_setu_scheme_url=f"{frontend}/schemes/{scheme.id}",
        continue_application_url=(
            f"{frontend}/tracker?scheme={scheme.id}" if progress is not None else f"{frontend}/schemes/{scheme.id}"
        ),
        preferences_url=f"{frontend}/notifications/settings",
        update_summary=update_summary,
        completed_steps=completed_steps,
        pending_steps=pending_steps,
        current_progress_status=progress_status,
        is_test_email=is_test_email,
    )
