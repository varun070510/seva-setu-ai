from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.email_generation_agent import generate_scheme_email
from app.db.models import (
    ApplicationProgress,
    CitizenProfile,
    EligibilityRule,
    GovernmentSource,
    Recommendation,
    RequiredDocument,
    Scheme,
    SchemeUpdate,
    User,
)
from app.rag.chunker import clean_text
from app.services.deadline_engine import (
    INCOMPLETE_APPLICATION_STATUSES,
    ensure_utc,
    is_user_eligible_for_scheme,
    recalculate_reminders_for_scheme,
)
from app.services.email_service import dispatch_user_notification

logger = logging.getLogger("sevasetu.monitoring")

DEFAULT_OFFICIAL_MONITOR_URLS = [
    "https://www.myscheme.gov.in/",
    "https://www.india.gov.in/",
    "https://scholarships.gov.in/",
]

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_ISO_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")


def is_trusted_gov_url(raw_url: Optional[str]) -> bool:
    candidate = (raw_url or "").strip()
    if not candidate.startswith("https://"):
        return False
    host = (urlparse(candidate).hostname or "").lower()
    return host.endswith(".gov.in") or host.endswith(".nic.in") or host == "gov.in" or host == "nic.in"


def sanitize_untrusted_content(raw: Optional[str]) -> str:
    if not raw:
        return ""
    no_scripts = _SCRIPT_STYLE_RE.sub(" ", str(raw))
    plain = _HTML_TAG_RE.sub(" ", no_scripts)
    return clean_text(plain)


def parse_iso_datetime(value: Optional[Any]) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return ensure_utc(value)
    raw = str(value).strip()
    if not raw:
        return None
    try:
        normalized = raw.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _dispatch_verified_update_notifications(
    db: Session,
    scheme: Scheme,
    scheme_update: SchemeUpdate,
) -> Dict[str, int]:
    """Notify eligible/subscribed users after a scheme or update passes VERIFIED checks."""
    users = list(db.scalars(select(User)).all())
    notified = 0
    delivered = 0

    notif_type = (
        "new_scheme"
        if scheme_update.update_type == "new_scheme"
        else ("deadline_extension" if scheme_update.update_type == "deadline_extension" else "scheme_update")
    )

    for user in users:
        should_notify = False
        if notif_type == "new_scheme":
            should_notify = is_user_eligible_for_scheme(db, user, scheme)
        else:
            has_progress = db.scalars(
                select(ApplicationProgress).where(
                    ApplicationProgress.user_id == user.id,
                    ApplicationProgress.scheme_id == scheme.id,
                    ApplicationProgress.status.in_(INCOMPLETE_APPLICATION_STATUSES),
                )
            ).first()
            has_saved = db.scalars(
                select(Recommendation).where(
                    Recommendation.user_id == user.id,
                    Recommendation.scheme_id == scheme.id,
                    Recommendation.is_saved.is_(True),
                )
            ).first()
            should_notify = bool(has_progress or has_saved or is_user_eligible_for_scheme(db, user, scheme))

        if not should_notify:
            continue

        profile = db.scalars(select(CitizenProfile).where(CitizenProfile.user_id == user.id)).first()
        progress = db.scalars(
            select(ApplicationProgress).where(
                ApplicationProgress.user_id == user.id,
                ApplicationProgress.scheme_id == scheme.id,
            )
        ).first()
        email_content = generate_scheme_email(
            db,
            user=user,
            scheme=scheme,
            notification_type=notif_type,
            scheme_update=scheme_update,
            progress=progress,
            profile=profile,
        )
        dedup_key = f"{notif_type}:{scheme.id}:{scheme_update.id}"
        res = dispatch_user_notification(
            db,
            user=user,
            notification_type=notif_type,
            subject=email_content.subject,
            summary_text=email_content.summary_text,
            html_body=email_content.html_body,
            text_body=email_content.text_body,
            scheme_id=scheme.id,
            application_progress_id=progress.id if progress else None,
            deduplication_key=dedup_key,
        )
        if res.log_entry is not None and not res.deduplicated:
            notified += 1
        if res.delivered and not res.deduplicated:
            delivered += 1

    return {"users_notified": notified, "emails_delivered": delivered}


def apply_verified_scheme_update(
    db: Session,
    update_record: SchemeUpdate,
) -> Dict[str, Any]:
    """
    Promote a VERIFIED SchemeUpdate into canonical Scheme records, recalculate deadline
    schedules when dates change, and dispatch subscribed citizen notifications.
    """
    data = dict(update_record.updated_data or {})
    scheme: Optional[Scheme] = db.get(Scheme, update_record.scheme_id) if update_record.scheme_id else None

    if update_record.update_type == "new_scheme" and scheme is None:
        scheme_id = str(data.get("id") or update_record.scheme_id or "").strip()
        if not scheme_id:
            scheme_id = re.sub(r"[^a-z0-9]+", "-", update_record.scheme_name.lower()).strip("-")[:70]
        existing = db.get(Scheme, scheme_id)
        if existing is None:
            open_dt = parse_iso_datetime(data.get("application_open_date"))
            close_dt = parse_iso_datetime(data.get("application_close_date"))
            deadline_verified = bool(data.get("deadline_verified") and close_dt is not None)
            scheme = Scheme(
                id=scheme_id,
                name=sanitize_untrusted_content(data.get("name") or update_record.scheme_name),
                description=sanitize_untrusted_content(data.get("description") or "Verified government scheme."),
                category=sanitize_untrusted_content(data.get("category") or "Social Welfare"),
                government_level=sanitize_untrusted_content(data.get("government_level") or "Central"),
                department=sanitize_untrusted_content(data.get("department") or "Government of India"),
                state_applicability=data.get("state_applicability") or ["All India"],
                income_limit=data.get("income_limit"),
                income_summary=sanitize_untrusted_content(data.get("income_summary")) or None,
                age_min=data.get("age_min"),
                age_max=data.get("age_max"),
                age_summary=sanitize_untrusted_content(data.get("age_summary")) or None,
                benefits=sanitize_untrusted_content(data.get("benefits") or "Refer to official portal guidelines."),
                application_process=sanitize_untrusted_content(data.get("application_process")) or None,
                application_deadline=sanitize_untrusted_content(data.get("application_deadline")) or None,
                application_open_date=open_dt,
                application_close_date=close_dt,
                deadline_verified=deadline_verified,
                deadline_timezone=str(data.get("deadline_timezone") or "Asia/Kolkata"),
                deadline_extended=bool(data.get("deadline_extended", False)),
                application_url=str(data.get("application_url") or update_record.source_url),
                source_url=update_record.source_url,
                last_verified_at=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                verification_status="verified",
            )
            db.add(scheme)
            db.flush()
            for rule in data.get("rules") or []:
                scheme.rules.append(
                    EligibilityRule(
                        field_name=str(rule["field_name"]),
                        operator=str(rule["operator"]),
                        expected_value=rule["expected_value"],
                        description=sanitize_untrusted_content(rule["description"]),
                        is_mandatory=bool(rule.get("is_mandatory", True)),
                    )
                )
            for doc in data.get("required_documents") or []:
                scheme.required_documents.append(
                    RequiredDocument(
                        document_name=sanitize_untrusted_content(doc["document_name"]),
                        description=sanitize_untrusted_content(doc.get("description") or doc["document_name"]),
                        mandatory=bool(doc.get("mandatory", True)),
                        obtain_from=sanitize_untrusted_content(doc.get("obtain_from")) or None,
                    )
                )
            update_record.scheme_id = scheme.id
            db.flush()
        else:
            scheme = existing
            update_record.scheme_id = existing.id

    if scheme is None:
        raise ValueError(f"Scheme '{update_record.scheme_id}' not found for verified update.")

    recalc_stats = {"cancelled": 0, "scheduled": 0}
    deadline_changed = False

    if "application_open_date" in data:
        scheme.application_open_date = parse_iso_datetime(data.get("application_open_date"))
    if "application_close_date" in data:
        scheme.application_close_date = parse_iso_datetime(data.get("application_close_date"))
        scheme.deadline_verified = bool(
            data.get("deadline_verified", True) and scheme.application_close_date is not None
        )
        deadline_changed = True
    if "application_deadline" in data:
        scheme.application_deadline = sanitize_untrusted_content(data.get("application_deadline"))
    if update_record.update_type == "deadline_extension":
        scheme.deadline_extended = True
        deadline_changed = True
    if data.get("application_url") and is_trusted_gov_url(data.get("application_url")):
        scheme.application_url = str(data["application_url"])
    if data.get("benefits"):
        scheme.benefits = sanitize_untrusted_content(data["benefits"])
    if data.get("required_documents") and update_record.update_type == "documents_change":
        scheme.required_documents.clear()
        db.flush()
        for doc in data["required_documents"]:
            scheme.required_documents.append(
                RequiredDocument(
                    document_name=sanitize_untrusted_content(doc["document_name"]),
                    description=sanitize_untrusted_content(doc.get("description") or doc["document_name"]),
                    mandatory=bool(doc.get("mandatory", True)),
                    obtain_from=sanitize_untrusted_content(doc.get("obtain_from")) or None,
                )
            )
    if data.get("rules") and update_record.update_type == "eligibility_change":
        scheme.rules.clear()
        db.flush()
        for rule in data["rules"]:
            scheme.rules.append(
                EligibilityRule(
                    field_name=str(rule["field_name"]),
                    operator=str(rule["operator"]),
                    expected_value=rule["expected_value"],
                    description=sanitize_untrusted_content(rule["description"]),
                    is_mandatory=bool(rule.get("is_mandatory", True)),
                )
            )

    scheme.last_verified_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    scheme.verification_status = "verified"
    update_record.verification_status = "VERIFIED"
    update_record.verified_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(scheme)
    db.refresh(update_record)

    if deadline_changed:
        recalc_stats = recalculate_reminders_for_scheme(db, scheme)

    notify_stats = _dispatch_verified_update_notifications(db, scheme, update_record)
    return {
        "scheme_id": scheme.id,
        "update_id": update_record.id,
        "verification_status": update_record.verification_status,
        "recalculated_reminders": recalc_stats,
        **notify_stats,
    }


def ingest_scheme_update_candidate(
    db: Session,
    candidate: Dict[str, Any],
    *,
    trusted_verified_feed: bool = False,
) -> Dict[str, Any]:
    """
    Agent 8 (Government Scheme Monitoring Agent): Validate candidate discoveries/updates
    from official government portals. Uncertain or unverified items MUST be stored as
    NEEDS_REVIEW without triggering emails.
    """
    source_url = str(candidate.get("source_url") or "").strip()
    scheme_id = candidate.get("scheme_id")
    scheme_name = sanitize_untrusted_content(candidate.get("scheme_name") or candidate.get("name") or "")
    update_type = str(candidate.get("update_type") or "general_update")

    if not scheme_name and scheme_id:
        existing_scheme = db.get(Scheme, scheme_id)
        if existing_scheme:
            scheme_name = existing_scheme.name

    open_dt = parse_iso_datetime(candidate.get("application_open_date"))
    close_dt = parse_iso_datetime(candidate.get("application_close_date"))
    uncertain = bool(candidate.get("uncertain", False))
    dates_conflict = bool(open_dt and close_dt and close_dt < open_dt)
    trusted_url = is_trusted_gov_url(source_url)

    previous_data: Dict[str, Any] = {}
    if scheme_id:
        existing = db.get(Scheme, scheme_id)
        if existing:
            previous_data = {
                "application_deadline": existing.application_deadline,
                "application_close_date": (
                    existing.application_close_date.isoformat() if existing.application_close_date else None
                ),
                "deadline_verified": existing.deadline_verified,
                "benefits": existing.benefits,
                "application_url": existing.application_url,
            }

    sanitized_updated = dict(candidate)
    for text_field in ("name", "scheme_name", "description", "benefits", "application_deadline", "summary"):
        if text_field in sanitized_updated and sanitized_updated[text_field] is not None:
            sanitized_updated[text_field] = sanitize_untrusted_content(str(sanitized_updated[text_field]))

    is_verified = bool(
        trusted_verified_feed
        and trusted_url
        and scheme_name
        and not uncertain
        and not dates_conflict
    )

    record = SchemeUpdate(
        scheme_id=scheme_id if (scheme_id and db.get(Scheme, scheme_id)) else None,
        scheme_name=scheme_name or "Unconfirmed Scheme Notice",
        update_type=update_type,
        previous_data=previous_data,
        updated_data=sanitized_updated,
        source_url=source_url or "https://www.india.gov.in/",
        published_at=str(candidate.get("published_at") or "") or None,
        verification_status="VERIFIED" if is_verified else "NEEDS_REVIEW",
        verified_at=datetime.now(timezone.utc) if is_verified else None,
        reviewer_notes=(
            "Auto-verified from trusted official schema feed."
            if is_verified
            else "Requires human/admin verification before publishing or emailing citizens."
        ),
    )
    if not is_verified and update_type == "new_scheme":
        sanitized_updated.setdefault("id", candidate.get("id"))

    db.add(record)
    db.commit()
    db.refresh(record)

    if is_verified:
        return apply_verified_scheme_update(db, record)

    return {
        "scheme_id": record.scheme_id,
        "update_id": record.id,
        "verification_status": record.verification_status,
        "users_notified": 0,
        "emails_delivered": 0,
    }


def verify_scheme_update(
    db: Session,
    update_id: str,
    verification_status: str,
    reviewer_notes: Optional[str] = None,
) -> Dict[str, Any]:
    record = db.get(SchemeUpdate, update_id)
    if record is None:
        raise ValueError("SchemeUpdate record not found.")

    if verification_status == "REJECTED":
        record.verification_status = "REJECTED"
        record.verified_at = datetime.now(timezone.utc)
        if reviewer_notes:
            record.reviewer_notes = reviewer_notes
        db.commit()
        return {
            "update_id": record.id,
            "verification_status": "REJECTED",
            "users_notified": 0,
            "emails_delivered": 0,
        }

    if not is_trusted_gov_url(record.source_url):
        raise ValueError("Cannot verify update from an untrusted non-.gov.in/.nic.in source URL.")

    if reviewer_notes:
        record.reviewer_notes = reviewer_notes
    return apply_verified_scheme_update(db, record)


def monitor_official_sources(
    db: Session,
    *,
    urls: Optional[List[str]] = None,
    candidates: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Scan official government websites (or supplied verified feed candidates) politely via HTTPS
    without bypassing access restrictions. Live HTML scrapes always enter NEEDS_REVIEW for auditability.
    """
    results: List[Dict[str, Any]] = []
    errors: List[str] = []

    if candidates:
        for cand in candidates:
            trusted_feed = bool(cand.get("trusted_verified_feed", False))
            results.append(ingest_scheme_update_candidate(db, cand, trusted_verified_feed=trusted_feed))

    target_urls = list(urls or [])
    if not target_urls and not candidates:
        target_urls = list(DEFAULT_OFFICIAL_MONITOR_URLS)
        db_sources = list(
            db.scalars(
                select(GovernmentSource).where(GovernmentSource.source_status == "verified").limit(5)
            ).all()
        )
        for src in db_sources:
            if src.official_url not in target_urls and is_trusted_gov_url(src.official_url):
                target_urls.append(src.official_url)

    for url in target_urls:
        if not is_trusted_gov_url(url):
            errors.append(f"Skipped untrusted source URL: {url}")
            continue
        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                resp = client.get(
                    url,
                    headers={"User-Agent": "SevaSetuAI-OfficialSchemeMonitor/1.0 (+public-info-check)"},
                )
            if resp.status_code in (401, 403, 429):
                errors.append(f"Respected access/rate limit HTTP {resp.status_code} on {url}")
                continue
            if resp.status_code >= 400:
                errors.append(f"HTTP {resp.status_code} on {url}")
                continue

            title_match = re.search(r"<title[^>]*>(.*?)</title>", resp.text, re.IGNORECASE | re.DOTALL)
            page_title = sanitize_untrusted_content(title_match.group(1)) if title_match else url
            dates_found = sorted(set(_ISO_DATE_RE.findall(resp.text)))[:5]
            plain_excerpt = sanitize_untrusted_content(resp.text)[:300]

            res = ingest_scheme_update_candidate(
                db,
                {
                    "scheme_name": page_title[:200] or f"Official Portal Snapshot ({urlparse(url).hostname})",
                    "update_type": "portal_update",
                    "source_url": url,
                    "summary": f"Official portal checked. Dates detected: {', '.join(dates_found) if dates_found else 'none'}. Excerpt: {plain_excerpt}",
                    "detected_dates": dates_found,
                    "uncertain": True,  # Raw HTML snapshots always wait for explicit verification
                },
                trusted_verified_feed=False,
            )
            results.append(res)
        except Exception as exc:
            logger.info("Official source monitor check skipped/failed for %s: %s", url, exc)
            errors.append(f"{url}: {type(exc).__name__}")

    return {
        "checked_urls": len(target_urls),
        "processed_candidates": len(results),
        "results": results,
        "errors": errors,
    }
