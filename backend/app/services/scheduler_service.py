from __future__ import annotations

import logging
from typing import Optional

from app.core.config import get_settings
from app.db.session import SessionLocal

logger = logging.getLogger("sevasetu.scheduler")

_scheduler: Optional[object] = None


def _deadline_job() -> None:
    from app.services.deadline_engine import run_deadline_and_reminder_engine

    db = SessionLocal()
    try:
        stats = run_deadline_and_reminder_engine(db)
        logger.info("Scheduled deadline & reminder engine pass complete: %s", stats)
    except Exception as exc:
        logger.warning("Scheduled deadline job error: %s", exc)
    finally:
        db.close()


def _monitoring_job() -> None:
    from app.agents.scheme_monitoring_agent import monitor_official_sources

    db = SessionLocal()
    try:
        stats = monitor_official_sources(db)
        logger.info("Scheduled scheme monitoring pass complete: checked=%d", stats.get("checked_urls", 0))
    except Exception as exc:
        logger.warning("Scheduled scheme monitoring job error: %s", exc)
    finally:
        db.close()


def start_background_scheduler() -> bool:
    """Start APScheduler background jobs for deadlines and scheme monitoring."""
    global _scheduler
    settings = get_settings()
    if not settings.ENABLE_BACKGROUND_SCHEDULER:
        logger.info("Background scheduler disabled via ENABLE_BACKGROUND_SCHEDULER=false.")
        return False

    if _scheduler is not None:
        return True

    try:
        from apscheduler.schedulers.background import BackgroundScheduler

        scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
        scheduler.add_job(
            _deadline_job,
            trigger="interval",
            minutes=max(1, settings.DEADLINE_CHECK_INTERVAL_MINUTES),
            id="deadline_intelligence_job",
            replace_existing=True,
        )
        scheduler.add_job(
            _monitoring_job,
            trigger="interval",
            minutes=max(5, settings.SCHEME_MONITOR_INTERVAL_MINUTES),
            id="scheme_monitoring_job",
            replace_existing=True,
        )
        scheduler.start()
        _scheduler = scheduler
        logger.info(
            "APScheduler started (deadlines every %dm, monitoring every %dm).",
            settings.DEADLINE_CHECK_INTERVAL_MINUTES,
            settings.SCHEME_MONITOR_INTERVAL_MINUTES,
        )
        return True
    except Exception as exc:
        logger.warning("Failed to start APScheduler background worker: %s", exc)
        return False


def stop_background_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        try:
            _scheduler.shutdown(wait=False)
        except Exception:
            pass
        _scheduler = None


def get_scheduler_status() -> dict:
    settings = get_settings()
    running = bool(_scheduler is not None and getattr(_scheduler, "running", False))
    return {
        "enabled": settings.ENABLE_BACKGROUND_SCHEDULER,
        "running": running,
        "deadline_check_interval_minutes": settings.DEADLINE_CHECK_INTERVAL_MINUTES,
        "scheme_monitor_interval_minutes": settings.SCHEME_MONITOR_INTERVAL_MINUTES,
    }
