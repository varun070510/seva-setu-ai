from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agents.email_generation_agent import generate_scheme_email
from app.core.config import get_settings
from app.db.models import (
    ApplicationProgress,
    CitizenProfile,
    NotificationLog,
    Recommendation,
    ScheduledReminder,
    Scheme,
    User,
)
from app.services.eligibility_engine import evaluate_scheme_eligibility
from app.services.email_service import (
    dispatch_user_notification,
    get_or_create_preferences,
    is_notification_allowed,
    retry_failed_notification,
)

logger = logging.getLogger("sevasetu.deadlines")

INCOMPLETE_APPLICATION_STATUSES = {
    "Not Started",
    "Documents Pending",
    "Ready to Apply",
}

SUBMITTED_OR_COMPLETED_STATUSES = {
    "Application Submitted",
    "Under Review",
    "Approved",
    "Rejected",
    "Application Submitted (citizen-confirmed)",
    "Under Review (citizen-confirmed)",
    "Approved (citizen-confirmed)",
    "Rejected (citizen-confirmed)",
}


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _profile_to_dict(profile: Optional[CitizenProfile]) -> Dict[str, Any]:
    if profile is None:
        return {}
    return {
        "age": profile.age,
        "state": profile.state,
        "district": profile.district,
        "occupation": profile.occupation,
        "education": profile.education,
        "annual_income": profile.annual_income,
        "gender": profile.gender,
        "social_category": profile.social_category,
        "area_type": profile.area_type,
        "bpl_status": profile.bpl_status,
        "owns_cultivable_land": profile.owns_cultivable_land,
        "owns_pucca_house": profile.owns_pucca_house,
        "has_existing_lpg": profile.has_existing_lpg,
        "is_income_tax_payer": profile.is_income_tax_payer,
        "class12_percentile": profile.class12_percentile,
    }


def is_user_eligible_for_scheme(db: Session, user: User, scheme: Scheme) -> bool:
    profile = db.scalars(select(CitizenProfile).where(CitizenProfile.user_id == user.id)).first()
    res = evaluate_scheme_eligibility(scheme, _profile_to_dict(profile))
    return res.overall_status == "PASS"


def cancel_reminders_for_progress(db: Session, application_progress_id: str) -> int:
    """Stop all future pending reminders when an application becomes submitted/completed."""
    pending_rows = list(
        db.scalars(
            select(ScheduledReminder).where(
                ScheduledReminder.application_progress_id == application_progress_id,
                ScheduledReminder.status == "pending",
            )
        ).all()
    )
    for row in pending_rows:
        row.status = "cancelled"
    if pending_rows:
        db.commit()
    return len(pending_rows)


def _upsert_scheduled_reminder(
    db: Session,
    *,
    user_id: str,
    scheme_id: str,
    application_progress_id: Optional[str],
    reminder_type: str,
    scheduled_at: datetime,
    deduplication_key: str,
) -> Optional[ScheduledReminder]:
    existing = db.scalars(
        select(ScheduledReminder).where(
            ScheduledReminder.user_id == user_id,
            ScheduledReminder.deduplication_key == deduplication_key,
        )
    ).first()
    if existing is not None:
        return existing

    reminder = ScheduledReminder(
        user_id=user_id,
        scheme_id=scheme_id,
        application_progress_id=application_progress_id,
        reminder_type=reminder_type,
        scheduled_at=ensure_utc(scheduled_at),
        status="pending",
        deduplication_key=deduplication_key,
    )
    db.add(reminder)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return db.scalars(
            select(ScheduledReminder).where(
                ScheduledReminder.user_id == user_id,
                ScheduledReminder.deduplication_key == deduplication_key,
            )
        ).first()
    return reminder


def recalculate_reminders_for_scheme(db: Session, scheme: Scheme, now: Optional[datetime] = None) -> Dict[str, int]:
    """
    When a scheme's verified deadline changes or extends, cancel stale pending deadline
    reminders and schedule updated approaching/final checkpoints for active citizens.
    """
    ref_now = ensure_utc(now or datetime.now(timezone.utc))
    cancelled_count = 0
    created_count = 0

    stale = list(
        db.scalars(
            select(ScheduledReminder).where(
                ScheduledReminder.scheme_id == scheme.id,
                ScheduledReminder.status == "pending",
                ScheduledReminder.reminder_type.in_(["deadline_approaching", "deadline_final"]),
            )
        ).all()
    )
    for row in stale:
        row.status = "cancelled"
        cancelled_count += 1

    if not scheme.deadline_verified or scheme.application_close_date is None:
        db.commit()
        return {"cancelled": cancelled_count, "scheduled": 0}

    close_dt = ensure_utc(scheme.application_close_date)
    if close_dt <= ref_now:
        db.commit()
        return {"cancelled": cancelled_count, "scheduled": 0}

    close_tag = close_dt.strftime("%Y-%m-%dT%H:%M")

    # Schedule for unfinished progress items
    progress_rows = list(
        db.scalars(
            select(ApplicationProgress).where(
                ApplicationProgress.scheme_id == scheme.id,
                ApplicationProgress.status.in_(INCOMPLETE_APPLICATION_STATUSES),
            )
        ).all()
    )
    covered_users = set()
    for prog in progress_rows:
        covered_users.add(prog.user_id)
        for r_type, offset in (("deadline_approaching", timedelta(days=7)), ("deadline_final", timedelta(hours=24))):
            target_at = max(ref_now, close_dt - offset)
            dedup = f"{r_type}:{scheme.id}:{close_tag}:prog:{prog.id}"
            existed = db.scalars(
                select(ScheduledReminder).where(
                    ScheduledReminder.user_id == prog.user_id,
                    ScheduledReminder.deduplication_key == dedup,
                )
            ).first()
            if existed is None:
                _upsert_scheduled_reminder(
                    db,
                    user_id=prog.user_id,
                    scheme_id=scheme.id,
                    application_progress_id=prog.id,
                    reminder_type=r_type,
                    scheduled_at=target_at,
                    deduplication_key=dedup,
                )
                created_count += 1

    # Also schedule for saved scheme recommendations without progress records yet
    saved_rows = list(
        db.scalars(
            select(Recommendation).where(
                Recommendation.scheme_id == scheme.id,
                Recommendation.is_saved.is_(True),
            )
        ).all()
    )
    for rec in saved_rows:
        if rec.user_id in covered_users:
            continue
        for r_type, offset in (("deadline_approaching", timedelta(days=7)), ("deadline_final", timedelta(hours=24))):
            target_at = max(ref_now, close_dt - offset)
            dedup = f"{r_type}:{scheme.id}:{close_tag}:saved"
            existed = db.scalars(
                select(ScheduledReminder).where(
                    ScheduledReminder.user_id == rec.user_id,
                    ScheduledReminder.deduplication_key == dedup,
                )
            ).first()
            if existed is None:
                _upsert_scheduled_reminder(
                    db,
                    user_id=rec.user_id,
                    scheme_id=scheme.id,
                    application_progress_id=None,
                    reminder_type=r_type,
                    scheduled_at=target_at,
                    deduplication_key=dedup,
                )
                created_count += 1

    db.commit()
    return {"cancelled": cancelled_count, "scheduled": created_count}


def _send_reminder_if_due(
    db: Session,
    *,
    user: User,
    scheme: Scheme,
    progress: Optional[ApplicationProgress],
    reminder: ScheduledReminder,
    notification_type: str,
) -> bool:
    if reminder.status in {"sent", "dismissed", "cancelled", "skipped"}:
        return False

    if progress is not None and progress.status in SUBMITTED_OR_COMPLETED_STATUSES:
        reminder.status = "cancelled"
        db.commit()
        return False

    prefs = get_or_create_preferences(db, user.id)
    if not is_notification_allowed(prefs, notification_type):
        reminder.status = "skipped"
        db.commit()
        return False

    profile = db.scalars(select(CitizenProfile).where(CitizenProfile.user_id == user.id)).first()
    email_content = generate_scheme_email(
        db,
        user=user,
        scheme=scheme,
        notification_type=notification_type,
        progress=progress,
        profile=profile,
    )
    res = dispatch_user_notification(
        db,
        user=user,
        notification_type=notification_type,
        subject=email_content.subject,
        summary_text=email_content.summary_text,
        html_body=email_content.html_body,
        text_body=email_content.text_body,
        scheme_id=scheme.id,
        application_progress_id=progress.id if progress else None,
        deduplication_key=reminder.deduplication_key,
    )
    if res.delivered or res.delivery_status == "skipped_unconfigured":
        # Note: if unconfigured externally, in-app notification was created and marked honestly as skipped_unconfigured;
        # avoid resending duplicate reminder loop while external SMTP/API credentials aren't set.
        reminder.status = "sent" if res.delivered else "skipped"
        reminder.sent_at = datetime.now(timezone.utc) if res.delivered else None
    elif res.delivery_status in {"failed", "rate_limited"}:
        reminder.status = "failed"
    db.commit()
    return res.delivered


def run_deadline_and_reminder_engine(db: Session, now: Optional[datetime] = None) -> Dict[str, int]:
    """
    Execute a full pass of the Application Progress Reminder Agent + Deadline Intelligence Engine:
    1. Evaluate unfinished ApplicationProgress rows -> incomplete & verified deadline reminders.
    2. Evaluate saved recommendations with verified approaching deadlines.
    3. Dispatch any due pending reminders & retry due failed emails.
    Never modifies ApplicationProgress.status and never sends deadline reminders when deadline_verified=False.
    """
    settings = get_settings()
    ref_now = ensure_utc(now or datetime.now(timezone.utc))
    stats = {
        "incomplete_checked": 0,
        "deadlines_evaluated": 0,
        "reminders_scheduled": 0,
        "emails_dispatched": 0,
        "notifications_logged": 0,
        "retries_attempted": 0,
    }

    # 1. Incomplete application preparation & deadline reminders
    progress_rows = list(
        db.scalars(
            select(ApplicationProgress).where(
                ApplicationProgress.status.in_(INCOMPLETE_APPLICATION_STATUSES)
            )
        ).all()
    )
    covered_user_schemes = set()

    for prog in progress_rows:
        stats["incomplete_checked"] += 1
        user = db.get(User, prog.user_id)
        scheme = db.get(Scheme, prog.scheme_id)
        if not user or not scheme or scheme.verification_status != "verified":
            continue

        covered_user_schemes.add((user.id, scheme.id))

        # Check stale unfinished period for first reminder
        stale_threshold = timedelta(hours=settings.INCOMPLETE_REMINDER_AFTER_HOURS)
        if ref_now - ensure_utc(prog.updated_at) >= stale_threshold:
            dedup = f"incomplete_first:{prog.id}"
            rem = _upsert_scheduled_reminder(
                db,
                user_id=user.id,
                scheme_id=scheme.id,
                application_progress_id=prog.id,
                reminder_type="incomplete_first",
                scheduled_at=ref_now,
                deduplication_key=dedup,
            )
            if rem and rem.status == "pending":
                stats["reminders_scheduled"] += 1
                sent = _send_reminder_if_due(
                    db,
                    user=user,
                    scheme=scheme,
                    progress=prog,
                    reminder=rem,
                    notification_type="incomplete_application",
                )
                stats["notifications_logged"] += 1
                if sent:
                    stats["emails_dispatched"] += 1

        # Verified deadline reminders ONLY if deadline_verified == True
        if scheme.deadline_verified and scheme.application_close_date is not None:
            stats["deadlines_evaluated"] += 1
            try:
                scheme_tz = ZoneInfo(scheme.deadline_timezone or "Asia/Kolkata")
                now_local = ref_now.astimezone(scheme_tz)
                close_local = ensure_utc(scheme.application_close_date).astimezone(scheme_tz)
                remaining = close_local - now_local
            except Exception:
                remaining = ensure_utc(scheme.application_close_date) - ref_now

            close_tag = ensure_utc(scheme.application_close_date).strftime("%Y-%m-%dT%H:%M")
            if remaining.total_seconds() <= 0:
                # Expired scheme -> cancel pending deadline reminders cleanly unless re-extended into future
                continue

            if remaining <= timedelta(hours=24):
                rem_type = "deadline_final"
                dedup = f"deadline_final:{scheme.id}:{close_tag}:prog:{prog.id}"
            elif remaining <= timedelta(days=7):
                rem_type = "deadline_approaching"
                dedup = f"deadline_approaching:{scheme.id}:{close_tag}:prog:{prog.id}"
            else:
                rem_type = None
                dedup = None

            if rem_type and dedup:
                rem = _upsert_scheduled_reminder(
                    db,
                    user_id=user.id,
                    scheme_id=scheme.id,
                    application_progress_id=prog.id,
                    reminder_type=rem_type,
                    scheduled_at=ref_now,
                    deduplication_key=dedup,
                )
                if rem and rem.status == "pending":
                    stats["reminders_scheduled"] += 1
                    sent = _send_reminder_if_due(
                        db,
                        user=user,
                        scheme=scheme,
                        progress=prog,
                        reminder=rem,
                        notification_type="upcoming_deadline",
                    )
                    stats["notifications_logged"] += 1
                    if sent:
                        stats["emails_dispatched"] += 1

    # 2. Saved recommendations with verified upcoming deadlines (for citizens not yet tracking progress)
    verified_deadline_schemes = list(
        db.scalars(
            select(Scheme).where(
                Scheme.deadline_verified.is_(True),
                Scheme.application_close_date.is_not(None),
                Scheme.verification_status == "verified",
            )
        ).all()
    )
    for scheme in verified_deadline_schemes:
        if scheme.application_close_date is None:
            continue
        close_dt = ensure_utc(scheme.application_close_date)
        remaining = close_dt - ref_now
        if remaining.total_seconds() <= 0 or remaining > timedelta(days=7):
            continue
        stats["deadlines_evaluated"] += 1
        rem_type = "deadline_final" if remaining <= timedelta(hours=24) else "deadline_approaching"
        close_tag = close_dt.strftime("%Y-%m-%dT%H:%M")

        saved_recs = list(
            db.scalars(
                select(Recommendation).where(
                    Recommendation.scheme_id == scheme.id,
                    Recommendation.is_saved.is_(True),
                )
            ).all()
        )
        for rec in saved_recs:
            if (rec.user_id, scheme.id) in covered_user_schemes:
                continue
            user = db.get(User, rec.user_id)
            if not user:
                continue
            dedup = f"{rem_type}:{scheme.id}:{close_tag}:saved"
            rem = _upsert_scheduled_reminder(
                db,
                user_id=user.id,
                scheme_id=scheme.id,
                application_progress_id=None,
                reminder_type=rem_type,
                scheduled_at=ref_now,
                deduplication_key=dedup,
            )
            if rem and rem.status == "pending":
                stats["reminders_scheduled"] += 1
                sent = _send_reminder_if_due(
                    db,
                    user=user,
                    scheme=scheme,
                    progress=None,
                    reminder=rem,
                    notification_type="upcoming_deadline",
                )
                stats["notifications_logged"] += 1
                if sent:
                    stats["emails_dispatched"] += 1

    # 3. Retry due failed/retrying email deliveries within max_retries
    due_retries = list(
        db.scalars(
            select(NotificationLog).where(
                NotificationLog.delivery_status == "retrying",
                NotificationLog.retry_count < NotificationLog.max_retries,
                NotificationLog.next_retry_at <= ref_now,
            )
        ).all()
    )
    for log in due_retries:
        user = db.get(User, log.user_id)
        scheme = db.get(Scheme, log.scheme_id) if log.scheme_id else None
        if not user or not scheme:
            continue
        progress = db.get(ApplicationProgress, log.application_progress_id) if log.application_progress_id else None
        profile = db.scalars(select(CitizenProfile).where(CitizenProfile.user_id == user.id)).first()
        rendered = generate_scheme_email(
            db,
            user=user,
            scheme=scheme,
            notification_type=log.notification_type,
            progress=progress,
            profile=profile,
        )
        stats["retries_attempted"] += 1
        res = retry_failed_notification(
            db,
            log,
            user,
            html_body=rendered.html_body,
            text_body=rendered.text_body,
        )
        if res.delivered:
            stats["emails_dispatched"] += 1

    db.commit()
    return stats
