from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional

import httpx
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import NotificationLog, NotificationPreference, User

logger = logging.getLogger("sevasetu.email")


@dataclass
class EmailDispatchResult:
    delivered: bool
    delivery_status: str
    provider_name: str
    provider_message_id: Optional[str] = None
    error_message: Optional[str] = None
    log_entry: Optional[NotificationLog] = None
    deduplicated: bool = False


def get_or_create_preferences(db: Session, user_id: str) -> NotificationPreference:
    prefs = db.scalars(
        select(NotificationPreference).where(NotificationPreference.user_id == user_id)
    ).first()
    if prefs is None:
        prefs = NotificationPreference(user_id=user_id)
        db.add(prefs)
        db.commit()
        db.refresh(prefs)
    return prefs


def is_notification_allowed(prefs: NotificationPreference, notification_type: str, is_test_email: bool = False) -> bool:
    if is_test_email or notification_type == "test_email":
        return True
    if not prefs.email_enabled:
        return False
    mapping = {
        "new_scheme": prefs.new_scheme_alerts,
        "scheme_update": prefs.scheme_update_alerts,
        "upcoming_deadline": prefs.deadline_reminders,
        "deadline_extension": prefs.deadline_reminders,
        "incomplete_application": prefs.incomplete_application_reminders,
    }
    return bool(mapping.get(notification_type, True))


def _send_via_resend(
    *,
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> str:
    settings = get_settings()
    from_addr = settings.email_from_resolved
    sender = (
        f"{settings.EMAIL_FROM_NAME} <{from_addr}>"
        if settings.EMAIL_FROM_NAME
        else from_addr
    )
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.EMAIL_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": sender,
                "to": [to_email],
                "subject": subject,
                "html": html_body,
                "text": text_body,
            },
        )
        resp.raise_for_status()
        data = resp.json()
    return str(data.get("id") or "")


def _send_via_brevo(
    *,
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> str:
    settings = get_settings()
    api_key = settings.EMAIL_API_KEY.strip()
    if api_key.startswith("xsmtpsib-"):
        if settings.SMTP_USERNAME.strip():
            # Auto-route Brevo SMTP key via smtp-relay.brevo.com when Brevo SMTP Login is provided
            return _send_via_smtp(
                to_email=to_email,
                to_name=to_name,
                subject=subject,
                html_body=html_body,
                text_body=text_body,
                host_override="smtp-relay.brevo.com",
            )
        raise ValueError(
            "Brevo key starts with 'xsmtpsib-' (an SMTP key). For EMAIL_PROVIDER=brevo, generate an API v3 key "
            "starting with 'xkeysib-' under Brevo -> SMTP & API -> API Keys tab (or set EMAIL_PROVIDER=smtp with "
            "SMTP_HOST=smtp-relay.brevo.com and your Brevo SMTP_USERNAME '@smtp-brevo.com' login)."
        )
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": api_key,
                "Content-Type": "application/json",
                "accept": "application/json",
            },
            json={
                "sender": {
                    "name": settings.EMAIL_FROM_NAME or "SevaSetu AI",
                    "email": settings.email_from_resolved,
                },
                "to": [{"email": to_email, "name": to_name}],
                "subject": subject,
                "htmlContent": html_body,
                "textContent": text_body,
            },
        )
        resp.raise_for_status()
        data = resp.json()
    return str(data.get("messageId") or "")


def _send_via_smtp(
    *,
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
    text_body: str,
    host_override: Optional[str] = None,
) -> str:
    settings = get_settings()
    provider = settings.EMAIL_PROVIDER.strip().lower()
    host = (host_override or settings.SMTP_HOST).strip() or ("smtp.gmail.com" if provider == "gmail" else "")
    port = settings.SMTP_PORT or 587
    from_addr = settings.email_from_resolved
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.EMAIL_FROM_NAME} <{from_addr}>" if settings.EMAIL_FROM_NAME else from_addr
    msg["To"] = f"{to_name} <{to_email}>" if to_name else to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    password = (settings.SMTP_PASSWORD or settings.EMAIL_API_KEY or "").strip()
    if provider == "gmail":
        password = password.replace(" ", "")
    username = (settings.SMTP_USERNAME or from_addr).strip()
    if port == 465 and not settings.SMTP_USE_TLS:
        with smtplib.SMTP_SSL(host, port, timeout=15) as server:
            if username and password:
                server.login(username, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            if settings.SMTP_USE_TLS:
                server.starttls()
                server.ehlo()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
    return str(msg.get("Message-ID") or "smtp-dispatched")


def _dispatch_external_email(
    *,
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> str:
    settings = get_settings()
    provider = settings.EMAIL_PROVIDER.strip().lower()
    if provider == "resend":
        return _send_via_resend(
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
    if provider == "brevo":
        return _send_via_brevo(
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
    if provider in {"smtp", "gmail"}:
        return _send_via_smtp(
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
    raise ValueError(f"Unsupported EMAIL_PROVIDER '{settings.EMAIL_PROVIDER}'. Supported: resend, brevo, smtp, gmail.")


def _hourly_send_count(db: Session, user_id: str) -> int:
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    count = db.scalar(
        select(func.count())
        .select_from(NotificationLog)
        .where(
            NotificationLog.user_id == user_id,
            NotificationLog.created_at >= one_hour_ago,
            NotificationLog.delivery_status.in_(["sent", "retrying", "failed"]),
        )
    )
    return int(count or 0)


def dispatch_user_notification(
    db: Session,
    *,
    user: User,
    notification_type: str,
    subject: str,
    summary_text: str,
    html_body: str,
    text_body: str,
    scheme_id: Optional[str] = None,
    application_progress_id: Optional[str] = None,
    deduplication_key: Optional[str] = None,
    is_test_email: bool = False,
) -> EmailDispatchResult:
    """
    Create an audit-logged NotificationLog entry and deliver email through the configured
    provider, strictly enforcing user preferences, deduplication, rate limits, and retry limits.
    """
    settings = get_settings()
    provider_name = settings.EMAIL_PROVIDER.strip().lower() or "unconfigured"

    # 1. Deduplication check
    if deduplication_key:
        existing = db.scalars(
            select(NotificationLog).where(
                NotificationLog.user_id == user.id,
                NotificationLog.deduplication_key == deduplication_key,
            )
        ).first()
        if existing is not None:
            return EmailDispatchResult(
                delivered=existing.delivery_status == "sent",
                delivery_status=existing.delivery_status,
                provider_name=existing.provider_name or provider_name,
                provider_message_id=existing.provider_message_id,
                error_message=existing.error_message,
                log_entry=existing,
                deduplicated=True,
            )

    # 2. Preference enforcement for optional alerts & reminders
    prefs = get_or_create_preferences(db, user.id)
    if not is_notification_allowed(prefs, notification_type, is_test_email=is_test_email):
        return EmailDispatchResult(
            delivered=False,
            delivery_status="skipped_preferences",
            provider_name=provider_name,
            error_message="Skipped due to citizen notification preference settings.",
        )

    # 3. Hourly rate limiting per user
    if not is_test_email and _hourly_send_count(db, user.id) >= settings.NOTIFICATION_RATE_LIMIT_PER_HOUR:
        log = NotificationLog(
            user_id=user.id,
            scheme_id=scheme_id,
            application_progress_id=application_progress_id,
            notification_type=notification_type,
            subject=subject[:300],
            summary_text=summary_text,
            delivery_status="rate_limited",
            provider_name=provider_name,
            error_message="Hourly citizen notification rate limit reached.",
            max_retries=settings.EMAIL_MAX_RETRIES,
            deduplication_key=deduplication_key,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status="rate_limited",
            provider_name=provider_name,
            error_message=log.error_message,
            log_entry=log,
        )

    # 4. Create pending/queued NotificationLog safely with dedup constraint
    log = NotificationLog(
        user_id=user.id,
        scheme_id=scheme_id,
        application_progress_id=application_progress_id,
        notification_type=notification_type,
        subject=subject[:300],
        summary_text=summary_text,
        delivery_status="queued",
        provider_name=provider_name,
        max_retries=settings.EMAIL_MAX_RETRIES,
        deduplication_key=deduplication_key,
        is_read=False,
    )
    db.add(log)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.scalars(
            select(NotificationLog).where(
                NotificationLog.user_id == user.id,
                NotificationLog.deduplication_key == deduplication_key,
            )
        ).first()
        return EmailDispatchResult(
            delivered=bool(existing and existing.delivery_status == "sent"),
            delivery_status=existing.delivery_status if existing else "deduplicated",
            provider_name=existing.provider_name if existing and existing.provider_name else provider_name,
            log_entry=existing,
            deduplicated=True,
        )

    # 5. Check real provider configuration (NEVER simulate or fake delivery)
    if not settings.email_delivery_configured:
        log.delivery_status = "skipped_unconfigured"
        log.error_message = (
            "External email delivery provider is not configured (set EMAIL_PROVIDER, EMAIL_FROM_ADDRESS, and credentials in .env). "
            "Notification saved to your in-app Notification Center."
        )
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status="skipped_unconfigured",
            provider_name=provider_name,
            error_message=log.error_message,
            log_entry=log,
        )

    # 6. Execute real provider delivery with failure logging & bounded retry scheduling
    try:
        message_id = _dispatch_external_email(
            to_email=user.email,
            to_name=user.name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )
        log.delivery_status = "sent"
        log.provider_message_id = message_id or None
        log.error_message = None
        log.sent_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=True,
            delivery_status="sent",
            provider_name=provider_name,
            provider_message_id=log.provider_message_id,
            log_entry=log,
        )
    except Exception as exc:
        logger.warning("Email delivery failed via %s for user %s: %s", provider_name, user.id, exc)
        log.retry_count += 1
        log.error_message = str(exc)[:500]
        if log.retry_count < log.max_retries:
            log.delivery_status = "retrying"
            log.next_retry_at = datetime.now(timezone.utc) + timedelta(minutes=5 * log.retry_count)
        else:
            log.delivery_status = "failed"
            log.next_retry_at = None
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status=log.delivery_status,
            provider_name=provider_name,
            error_message=log.error_message,
            log_entry=log,
        )


def retry_failed_notification(
    db: Session,
    log: NotificationLog,
    user: User,
    *,
    html_body: str,
    text_body: str,
) -> EmailDispatchResult:
    """Retry a failed/retrying NotificationLog while respecting max_retries."""
    settings = get_settings()
    provider_name = settings.EMAIL_PROVIDER.strip().lower() or "unconfigured"
    if log.retry_count >= log.max_retries:
        log.delivery_status = "failed"
        log.next_retry_at = None
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status="failed",
            provider_name=provider_name,
            error_message="Maximum email retry attempts exhausted.",
            log_entry=log,
        )

    if not settings.email_delivery_configured:
        log.delivery_status = "skipped_unconfigured"
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status="skipped_unconfigured",
            provider_name=provider_name,
            error_message="Email provider not configured.",
            log_entry=log,
        )

    try:
        message_id = _dispatch_external_email(
            to_email=user.email,
            to_name=user.name,
            subject=log.subject,
            html_body=html_body,
            text_body=text_body,
        )
        log.delivery_status = "sent"
        log.provider_message_id = message_id or None
        log.error_message = None
        log.next_retry_at = None
        log.sent_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=True,
            delivery_status="sent",
            provider_name=provider_name,
            provider_message_id=log.provider_message_id,
            log_entry=log,
        )
    except Exception as exc:
        log.retry_count += 1
        log.error_message = str(exc)[:500]
        if log.retry_count < log.max_retries:
            log.delivery_status = "retrying"
            log.next_retry_at = datetime.now(timezone.utc) + timedelta(minutes=5 * log.retry_count)
        else:
            log.delivery_status = "failed"
            log.next_retry_at = None
        db.commit()
        db.refresh(log)
        return EmailDispatchResult(
            delivered=False,
            delivery_status=log.delivery_status,
            provider_name=provider_name,
            error_message=log.error_message,
            log_entry=log,
        )
