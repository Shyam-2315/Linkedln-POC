"""
APScheduler configuration for periodic job synchronization.

Registers the incremental sync to run on a configurable interval
(default: every 60 minutes).
"""

import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import settings
from app.db import SessionLocal
from app.sync_service import run_incremental_sync

logger = logging.getLogger(__name__)

# Module-level scheduler instance
scheduler = BackgroundScheduler()


def _scheduled_sync_job():
    """
    Wrapper that creates a DB session and runs incremental sync.
    Called by APScheduler on the configured interval.
    """
    logger.info("Scheduled incremental sync starting...")
    db = SessionLocal()
    try:
        result = run_incremental_sync(
            db_session=db,
            title=settings.SEARCH_TITLE or None,
            location=settings.SEARCH_LOCATION or None,
            organization_slug=settings.SEARCH_ORGANIZATION_SLUG or None,
        )
        logger.info("Scheduled sync result: %s", result)
    except Exception as e:
        logger.error("Scheduled sync failed: %s", str(e))
    finally:
        db.close()


def start_scheduler():
    """Configure and start the background scheduler (if enabled)."""
    if not settings.ENABLE_SCHEDULER:
        logger.info("Scheduler disabled (ENABLE_SCHEDULER=false). Skipping.")
        return

    interval_minutes = settings.SYNC_INTERVAL_MINUTES

    scheduler.add_job(
        _scheduled_sync_job,
        trigger="interval",
        minutes=interval_minutes,
        id="incremental_sync",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started: incremental sync every %d minutes", interval_minutes)


def stop_scheduler():
    """Shut down the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")
