from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.email_generation_agent import generate_scheme_email
from app.agents.scheme_monitoring_agent import monitor_official_sources, verify_scheme_update
from app.core.config import get_settings
from app.core.deps import get_current_user, is_admin_user, require_admin_user
from app.db.models import (
    ApplicationProgress,
    CitizenProfile,
    NotificationLog,
    NotificationPreference,
    ScheduledReminder,
    Scheme,
    SchemeUpdate,
    User,
)
from app.db.session import get_db
from app.schemas import (
    NotificationCenterResponse,
    NotificationLogItem,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    ScheduledReminderItem,
    SchemeMonitorRunRequest,
    SchemeUpdateItem,
    SchemeUpdateVerifyRequest,
    TestEmailResponse,
)
from app.services.deadline_engine import INCOMPLETE_APPLICATION_STATUSES, run_deadline_and_reminder_engine
from app.services.email_service import dispatch_user_notification, get_or_create_preferences

router = APIRouter(tags=["Notifications, Monitoring & Reminders"])


def _serialize_prefs(prefs: NotificationPreference) -> NotificationPreferenceResponse:
    settings = get_settings()
    return NotificationPreferenceResponse(
        id=prefs.id,
        user_id=prefs.user_id,
        email_enabled=prefs.email_enabled,
        new_scheme_alerts=prefs.new_scheme_alerts,
        scheme_update_alerts=prefs.scheme_update_alerts,
        deadline_reminders=prefs.deadline_reminders,
        incomplete_application_reminders=prefs.incomplete_application_reminders,
        preferred_frequency=prefs.preferred_frequency,  # type: ignore[arg-type]
        email_provider_configured=settings.email_delivery_configured,
        email_provider=settings.EMAIL_PROVIDER.strip().lower() or "unconfigured",
        updated_at=prefs.updated_at,
    )


def _serialize_log(db: Session, log: NotificationLog) -> NotificationLogItem:
    scheme_name = None
    if log.scheme_id:
        sch = db.get(Scheme, log.scheme_id)
        if sch:
            scheme_name = sch.name
    return NotificationLogItem(
        id=log.id,
        user_id=log.user_id,
        scheme_id=log.scheme_id,
        scheme_name=scheme_name,
        application_progress_id=log.application_progress_id,
        notification_type=log.notification_type,
        subject=log.subject,
        summary_text=log.summary_text,
        delivery_status=log.delivery_status,
        provider_name=log.provider_name,
        provider_message_id=log.provider_message_id,
        error_message=log.error_message,
        retry_count=log.retry_count,
        max_retries=log.max_retries,
        is_read=log.is_read,
        sent_at=log.sent_at,
        created_at=log.created_at,
    )


def _serialize_reminder(db: Session, rem: ScheduledReminder) -> ScheduledReminderItem:
    sch = db.get(Scheme, rem.scheme_id)
    prog = db.get(ApplicationProgress, rem.application_progress_id) if rem.application_progress_id else None
    return ScheduledReminderItem(
        id=rem.id,
        user_id=rem.user_id,
        scheme_id=rem.scheme_id,
        scheme_name=sch.name if sch else rem.scheme_id,
        application_url=sch.application_url if sch else None,
        application_progress_id=rem.application_progress_id,
        application_status=prog.status if prog else None,
        reminder_type=rem.reminder_type,
        scheduled_at=rem.scheduled_at,
        status=rem.status,
        dismissed_at=rem.dismissed_at,
        sent_at=rem.sent_at,
        created_at=rem.created_at,
    )


@router.get("/api/notifications/preferences", response_model=NotificationPreferenceResponse)
def get_notification_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = get_or_create_preferences(db, current_user.id)
    return _serialize_prefs(prefs)


@router.put("/api/notifications/preferences", response_model=NotificationPreferenceResponse)
def update_notification_preferences(
    payload: NotificationPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = get_or_create_preferences(db, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if hasattr(prefs, field):
            setattr(prefs, field, value)
    db.commit()
    db.refresh(prefs)
    return _serialize_prefs(prefs)


@router.get("/api/notifications", response_model=NotificationCenterResponse)
def get_notification_center(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = get_or_create_preferences(db, current_user.id)
    logs = list(
        db.scalars(
            select(NotificationLog)
            .where(NotificationLog.user_id == current_user.id)
            .order_by(desc(NotificationLog.created_at))
            .limit(20)
        ).all()
    )
    unread_count = sum(1 for log in logs if not log.is_read)

    verified_updates = list(
        db.scalars(
            select(SchemeUpdate)
            .where(SchemeUpdate.verification_status == "VERIFIED")
            .order_by(desc(SchemeUpdate.verified_at), desc(SchemeUpdate.detected_at))
            .limit(10)
        ).all()
    )

    # Upcoming verified deadlines prioritized for user's saved/tracked schemes + other verified schemes
    deadline_schemes = list(
        db.scalars(
            select(Scheme)
            .where(Scheme.deadline_verified.is_(True), Scheme.application_close_date.is_not(None))
            .order_by(Scheme.application_close_date)
            .limit(8)
        ).all()
    )
    upcoming_deadlines: List[Dict[str, Any]] = [
        {
            "scheme_id": sch.id,
            "scheme_name": sch.name,
            "application_close_date": sch.application_close_date.isoformat() if sch.application_close_date else None,
            "application_deadline": sch.application_deadline,
            "deadline_timezone": sch.deadline_timezone,
            "deadline_extended": sch.deadline_extended,
            "application_url": sch.application_url,
            "last_verified_at": sch.last_verified_at,
        }
        for sch in deadline_schemes
    ]

    reminders = list(
        db.scalars(
            select(ScheduledReminder)
            .where(
                ScheduledReminder.user_id == current_user.id,
                ScheduledReminder.status.in_(["pending", "sent", "failed", "skipped"]),
            )
            .order_by(desc(ScheduledReminder.created_at))
            .limit(12)
        ).all()
    )

    return NotificationCenterResponse(
        unread_count=unread_count,
        recent_notifications=[_serialize_log(db, log) for log in logs],
        new_scheme_alerts=[SchemeUpdateItem.model_validate(u) for u in verified_updates],
        upcoming_deadlines=upcoming_deadlines,
        incomplete_reminders=[_serialize_reminder(db, rem) for rem in reminders],
        preferences=_serialize_prefs(prefs),
    )


@router.get("/api/notifications/history", response_model=List[NotificationLogItem])
def get_notification_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = list(
        db.scalars(
            select(NotificationLog)
            .where(NotificationLog.user_id == current_user.id)
            .order_by(desc(NotificationLog.created_at))
            .limit(100)
        ).all()
    )
    return [_serialize_log(db, log) for log in logs]


@router.get("/api/notifications/{notification_id}", response_model=NotificationLogItem)
def get_notification_detail(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log = db.get(NotificationLog, notification_id)
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if log.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return _serialize_log(db, log)


@router.post("/api/notifications/{notification_id}/read", response_model=NotificationLogItem)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log = db.get(NotificationLog, notification_id)
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if log.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    log.is_read = True
    db.commit()
    db.refresh(log)
    return _serialize_log(db, log)


@router.post("/api/notifications/read-all", response_model=Dict[str, int])
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unread = list(
        db.scalars(
            select(NotificationLog).where(
                NotificationLog.user_id == current_user.id,
                NotificationLog.is_read.is_(False),
            )
        ).all()
    )
    for row in unread:
        row.is_read = True
    if unread:
        db.commit()
    return {"marked_read": len(unread)}


@router.post("/api/notifications/test-email", response_model=TestEmailResponse)
def send_test_notification_email(
    scheme_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate a real grounded test email and attempt delivery through the configured provider.
    Clearly labels test emails and never fakes successful external delivery when unconfigured.
    """
    settings = get_settings()
    scheme = db.get(Scheme, scheme_id) if scheme_id else db.scalars(select(Scheme).limit(1)).first()
    if scheme is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No verified scheme found to render test email.")

    profile = db.scalars(select(CitizenProfile).where(CitizenProfile.user_id == current_user.id)).first()
    progress = db.scalars(
        select(ApplicationProgress).where(
            ApplicationProgress.user_id == current_user.id,
            ApplicationProgress.status.in_(INCOMPLETE_APPLICATION_STATUSES),
        )
    ).first()

    rendered = generate_scheme_email(
        db,
        user=current_user,
        scheme=scheme,
        notification_type="test_email",
        progress=progress,
        profile=profile,
        is_test_email=True,
    )
    dispatch_res = dispatch_user_notification(
        db,
        user=current_user,
        notification_type="test_email",
        subject=rendered.subject,
        summary_text=rendered.summary_text,
        html_body=rendered.html_body,
        text_body=rendered.text_body,
        scheme_id=scheme.id,
        application_progress_id=progress.id if progress else None,
        deduplication_key=f"test-email:{uuid.uuid4()}",
        is_test_email=True,
    )
    assert dispatch_res.log_entry is not None
    if dispatch_res.delivered:
        msg = f"Test email genuinely dispatched to {current_user.email} via {dispatch_res.provider_name}."
    elif dispatch_res.delivery_status == "skipped_unconfigured":
        msg = (
            "Test notification saved in-app, but NO external email was sent because EMAIL_PROVIDER / credentials "
            "are not configured in .env."
        )
    else:
        msg = f"Test email attempt failed ({dispatch_res.delivery_status}): {dispatch_res.error_message or 'Unknown error'}"

    return TestEmailResponse(
        is_test_email=True,
        delivered=dispatch_res.delivered,
        delivery_status=dispatch_res.delivery_status,
        provider_name=dispatch_res.provider_name,
        provider_configured=settings.email_delivery_configured,
        provider_message_id=dispatch_res.provider_message_id,
        message=msg,
        preview_html=rendered.html_body,
        preview_text=rendered.text_body,
        notification=_serialize_log(db, dispatch_res.log_entry),
    )


@router.get("/api/scheme-updates", response_model=List[SchemeUpdateItem])
def list_scheme_updates(
    verification_status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(SchemeUpdate).order_by(desc(SchemeUpdate.detected_at))
    if not is_admin_user(current_user):
        stmt = stmt.where(SchemeUpdate.verification_status == "VERIFIED")
    elif verification_status:
        stmt = stmt.where(SchemeUpdate.verification_status == verification_status)
    rows = list(db.scalars(stmt.limit(50)).all())
    return [SchemeUpdateItem.model_validate(r) for r in rows]


@router.get("/api/scheme-updates/{update_id}", response_model=SchemeUpdateItem)
def get_scheme_update_detail(
    update_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.get(SchemeUpdate, update_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme update not found.")
    if record.verification_status != "VERIFIED" and not is_admin_user(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unverified scheme updates are restricted to administrators.",
        )
    return SchemeUpdateItem.model_validate(record)


@router.get("/api/reminders", response_model=List[ScheduledReminderItem])
def list_my_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(ScheduledReminder)
            .where(ScheduledReminder.user_id == current_user.id)
            .order_by(desc(ScheduledReminder.scheduled_at))
        ).all()
    )
    return [_serialize_reminder(db, r) for r in rows]


@router.get("/api/reminders/{reminder_id}", response_model=ScheduledReminderItem)
def get_my_reminder(
    reminder_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = db.get(ScheduledReminder, reminder_id)
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    if rem.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return _serialize_reminder(db, rem)


@router.post("/api/reminders/{reminder_id}/dismiss", response_model=ScheduledReminderItem)
def dismiss_reminder(
    reminder_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = db.get(ScheduledReminder, reminder_id)
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    if rem.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    rem.status = "dismissed"
    rem.dismissed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rem)
    return _serialize_reminder(db, rem)


# ---------------------------------------------------------------------------
# Administrative Monitoring, Verification & Deadline Execution Endpoints (RBAC)
# ---------------------------------------------------------------------------
@router.post("/api/admin/scheme-monitoring/run", response_model=Dict[str, Any])
def admin_run_scheme_monitoring(
    payload: Optional[SchemeMonitorRunRequest] = None,
    _admin_user: User = Depends(require_admin_user),
    db: Session = Depends(get_db),
):
    return monitor_official_sources(
        db,
        urls=payload.urls if payload else None,
        candidates=payload.candidates if payload else None,
    )


@router.post("/api/admin/scheme-updates/{update_id}/verify", response_model=Dict[str, Any])
def admin_verify_scheme_update(
    update_id: str,
    payload: SchemeUpdateVerifyRequest,
    _admin_user: User = Depends(require_admin_user),
    db: Session = Depends(get_db),
):
    try:
        return verify_scheme_update(
            db,
            update_id=update_id,
            verification_status=payload.verification_status,
            reviewer_notes=payload.reviewer_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/api/admin/deadlines/run", response_model=Dict[str, int])
def admin_run_deadline_engine(
    _admin_user: User = Depends(require_admin_user),
    db: Session = Depends(get_db),
):
    return run_deadline_and_reminder_engine(db)
