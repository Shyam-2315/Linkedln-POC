"""
Sync service: handles seed and incremental synchronization of jobs from
the configured job API provider into the local SQLite database.

Supports multiple providers via the JOB_API_PROVIDER setting:
- "rapidapi": Uses the Fantastic Jobs LinkedIn Job Search API (default)
- "arbeitnow": Uses the free Arbeitnow Job Board API (for testing)
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Job, JobHistory
from app.fantastic_jobs_client import api_client, FantasticJobsAPIError
from app.arbeitnow_jobs_client import arbeitnow_client, ArbeitnowAPIError

logger = logging.getLogger(__name__)

# Fields to compare during incremental sync for detecting updates
TRACKED_FIELDS = ["title", "description", "location", "salary_raw"]


def _fetch_jobs_from_provider(
    title: Optional[str] = None,
    location: Optional[str] = None,
    time_frame: Optional[str] = None,
    organization_slug: Optional[str] = None,
    max_results: int = 20,
) -> list[dict]:
    """
    Fetch jobs from the configured provider.

    Routes to either the RapidAPI client or Arbeitnow client based on
    the JOB_API_PROVIDER setting. Returns normalized job dicts in the
    same format regardless of provider.
    """
    provider = settings.JOB_API_PROVIDER.lower()
    logger.info("Provider: %s", provider)

    if provider == "arbeitnow":
        # Arbeitnow uses a simple search parameter; time_frame is not applicable
        search = title  # Use title as the search keyword
        return arbeitnow_client.fetch_jobs(search=search, max_results=max_results)
    else:
        # Default: RapidAPI / Fantastic Jobs
        return api_client.fetch_all_active_jobs(
            title=title or None,
            location=location or None,
            time_frame=time_frame or settings.SEED_TIME_FRAME,
            limit=max_results,
            max_results=max_results,
            organization_slug=organization_slug or None,
        )


def run_seed_sync(
    db_session: Session,
    title: Optional[str] = None,
    location: Optional[str] = None,
    organization_slug: Optional[str] = None,
    time_frame: Optional[str] = None,
) -> dict:
    """
    Initial seed sync: fetch ALL active jobs and insert new ones into the database.

    Args:
        time_frame: Defaults to SEED_TIME_FRAME from config (typically "7d").
                    Must be one of: 1h, 24h, 7d, 6m.

    Returns a summary dict with jobs_fetched and jobs_created counts.

    Raises:
        ValueError: If time_frame is invalid (caught by routes for HTTP 400).
    """
    # Use configured default if not explicitly provided
    if time_frame is None:
        time_frame = settings.SEED_TIME_FRAME

    try:
        logger.info(
            "Starting seed sync (title=%s, location=%s, org=%s, time_frame=%s)",
            title, location, organization_slug, time_frame,
        )

        seed_limit = settings.SEED_JOB_LIMIT
        logger.info("Seed job limit: %d (set via SEED_JOB_LIMIT)", seed_limit)

        jobs = _fetch_jobs_from_provider(
            title=title,
            location=location,
            time_frame=time_frame,
            organization_slug=organization_slug,
            max_results=seed_limit,
        )

        logger.info("Processing %d jobs", len(jobs))

        jobs_created = 0
        now = datetime.now(timezone.utc)

        for job_data in jobs:
            job_id = job_data["job_id"]
            if not job_id:
                logger.warning("Skipping job with empty job_id")
                continue

            # Check if job already exists
            existing = db_session.query(Job).filter(Job.job_id == job_id).first()
            if existing:
                # Update last_seen_at even during seed
                existing.last_seen_at = now
                continue

            # Create new job record
            new_job = Job(
                job_id=job_id,
                title=job_data.get("title"),
                organization=job_data.get("organization"),
                location=job_data.get("location"),
                description=job_data.get("description"),
                seniority=job_data.get("seniority"),
                employment_type=job_data.get("employment_type"),
                work_arrangement=job_data.get("work_arrangement"),
                salary_raw=job_data.get("salary_raw"),
                status="active",
                date_posted=_parse_date(job_data.get("date_posted")),
                first_seen_at=now,
                last_seen_at=now,
                raw_json=job_data.get("raw_json"),
            )
            db_session.add(new_job)

            # Record creation event in history
            history_entry = JobHistory(
                job_id=job_id,
                event_type="created",
                event_at=now,
            )
            db_session.add(history_entry)
            jobs_created += 1

        db_session.commit()
        logger.info("Seed sync complete: fetched=%d, created=%d", len(jobs), jobs_created)

        return {"jobs_fetched": len(jobs), "jobs_created": jobs_created}

    except (FantasticJobsAPIError, ArbeitnowAPIError) as e:
        logger.error("API error during seed sync: %s", str(e))
        db_session.rollback()
        raise
    except Exception as e:
        logger.error("Unexpected error during seed sync: %s", str(e))
        db_session.rollback()
        raise


def run_incremental_sync(
    db_session: Session,
    title: Optional[str] = None,
    location: Optional[str] = None,
    organization_slug: Optional[str] = None,
) -> dict:
    """
    Incremental sync: fetch recently active jobs (last hour) and expired jobs.

    - New jobs are inserted with 'created' history events
    - Changed jobs get 'updated' history events per changed field
    - Expired jobs are marked inactive with 'expired' history events

    Returns a summary dict with jobs_created, jobs_updated, jobs_expired counts.
    """
    jobs_created = 0
    jobs_updated = 0
    jobs_expired = 0

    try:
        now = datetime.now(timezone.utc)

        # --- Part A: Fetch active jobs from the last hour ---
        logger.info("Incremental sync: fetching active jobs (time_frame=1h)")
        active_jobs = api_client.fetch_all_active_jobs(
            title=title or None,
            location=location or None,
            time_frame="1h",
            organization_slug=organization_slug or None,
        )

        for job_data in active_jobs:
            job_id = job_data["job_id"]
            if not job_id:
                continue

            existing = db_session.query(Job).filter(Job.job_id == job_id).first()

            if existing is None:
                # New job — insert it
                new_job = Job(
                    job_id=job_id,
                    title=job_data.get("title"),
                    organization=job_data.get("organization"),
                    location=job_data.get("location"),
                    description=job_data.get("description"),
                    seniority=job_data.get("seniority"),
                    employment_type=job_data.get("employment_type"),
                    work_arrangement=job_data.get("work_arrangement"),
                    salary_raw=job_data.get("salary_raw"),
                    status="active",
                    date_posted=_parse_date(job_data.get("date_posted")),
                    first_seen_at=now,
                    last_seen_at=now,
                    raw_json=job_data.get("raw_json"),
                )
                db_session.add(new_job)
                db_session.add(JobHistory(job_id=job_id, event_type="created", event_at=now))
                jobs_created += 1
            else:
                # Existing job — check for changes in tracked fields
                job_was_updated = False
                for field in TRACKED_FIELDS:
                    old_value = getattr(existing, field) or ""
                    new_value = job_data.get(field) or ""
                    if str(old_value) != str(new_value):
                        db_session.add(
                            JobHistory(
                                job_id=job_id,
                                event_type="updated",
                                changed_field=field,
                                old_value=str(old_value) if old_value else None,
                                new_value=str(new_value) if new_value else None,
                                event_at=now,
                            )
                        )
                        setattr(existing, field, new_value if new_value else None)
                        job_was_updated = True

                # Always update last_seen_at and raw_json
                existing.last_seen_at = now
                existing.raw_json = job_data.get("raw_json")

                if job_was_updated:
                    jobs_updated += 1

        # --- Part B: Fetch expired jobs from the last hour ---
        logger.info("Incremental sync: fetching expired jobs (time_frame=1h)")
        expired_jobs = api_client.fetch_expired_jobs(time_frame="1h")

        for job_data in expired_jobs:
            job_id = job_data["job_id"]
            if not job_id:
                continue

            existing = db_session.query(Job).filter(Job.job_id == job_id).first()
            if existing and existing.status == "active":
                existing.status = "inactive"
                existing.last_seen_at = now
                db_session.add(
                    JobHistory(job_id=job_id, event_type="expired", event_at=now)
                )
                jobs_expired += 1

        db_session.commit()
        logger.info(
            "Incremental sync complete: created=%d, updated=%d, expired=%d",
            jobs_created,
            jobs_updated,
            jobs_expired,
        )

        return {
            "jobs_created": jobs_created,
            "jobs_updated": jobs_updated,
            "jobs_expired": jobs_expired,
        }

    except FantasticJobsAPIError as e:
        logger.error("API error during incremental sync: %s", str(e))
        db_session.rollback()
        return {"jobs_created": jobs_created, "jobs_updated": jobs_updated, "jobs_expired": jobs_expired}
    except Exception as e:
        logger.error("Unexpected error during incremental sync: %s", str(e))
        db_session.rollback()
        return {"jobs_created": jobs_created, "jobs_updated": jobs_updated, "jobs_expired": jobs_expired}


def _parse_date(value) -> Optional[datetime]:
    """
    Parse a date value into a timezone-aware datetime object.

    Supports:
        - datetime objects (returned as-is)
        - Unix timestamps as int or float (e.g., 1700000000)
        - ISO format strings (e.g., "2026-08-11T20:30:00", "2026-08-11T20:30:00Z")
        - Date-only strings (e.g., "2026-08-11")
        - None, empty strings, or invalid values (returns None safely)
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value

    # Handle Unix timestamps (int or float)
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            logger.debug("Could not parse Unix timestamp: %s", value)
            return None

    # Convert to string for string-based parsing
    str_value = str(value).strip()
    if not str_value:
        return None

    # Check if the string is a numeric Unix timestamp (e.g., "1700000000")
    try:
        numeric = float(str_value)
        # Sanity check: Unix timestamps are typically > 1_000_000_000 (year ~2001)
        # and < 10_000_000_000 (year ~2286 for seconds)
        if 1_000_000_000 <= numeric < 10_000_000_000:
            return datetime.fromtimestamp(numeric, tz=timezone.utc)
    except (ValueError, TypeError):
        pass

    # Try ISO format
    try:
        return datetime.fromisoformat(str_value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        pass

    # Try date-only format
    try:
        return datetime.strptime(str_value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        logger.debug("Could not parse date: %s", value)
        return None
