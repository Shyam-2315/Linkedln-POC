"""
Arbeitnow Job Board API client for pipeline testing.

Uses the free Arbeitnow API (https://www.arbeitnow.com/api/job-board-api)
to verify the full sync pipeline without requiring a RapidAPI key.

This client returns normalized job dicts in the same format as
FantasticJobsClient, allowing it to plug directly into the existing
sync_service pipeline.
"""

import json
import logging
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

BASE_URL = "https://www.arbeitnow.com/api/job-board-api"


class ArbeitnowAPIError(Exception):
    """Raised when the Arbeitnow API returns a non-recoverable error."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Arbeitnow API error {status_code}: {body}")


class ArbeitnowJobsClient:
    """
    Synchronous client for the Arbeitnow free job board API.

    No API key required. Returns normalized job dicts compatible with
    the existing sync pipeline.
    """

    def __init__(self):
        self.rate_limit_jobs_remaining: Optional[str] = None
        self.rate_limit_requests_remaining: Optional[str] = None

    def fetch_jobs(
        self,
        search: Optional[str] = None,
        max_results: int = 20,
    ) -> list[dict]:
        """
        Fetch jobs from Arbeitnow, capped at max_results.

        Makes a single API request and truncates the result to max_results.
        No unnecessary pagination is performed.

        Args:
            search: Job title or keyword to search for.
            max_results: Maximum number of jobs to return (default from SEED_JOB_LIMIT).

        Returns:
            List of normalized job dicts in the same format as FantasticJobsClient.

        Raises:
            ArbeitnowAPIError: On non-200 responses, timeouts, or invalid JSON.
        """
        params: dict = {}
        if search:
            params["search"] = search

        logger.info("Fetching jobs from Arbeitnow (search=%s, max_results=%d)", search, max_results)

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(BASE_URL, params=params)
        except httpx.TimeoutException as exc:
            logger.error("Arbeitnow API timeout: %s", str(exc))
            raise ArbeitnowAPIError(0, f"Request timed out: {exc}")
        except httpx.HTTPError as exc:
            logger.error("Arbeitnow HTTP error: %s", str(exc))
            raise ArbeitnowAPIError(0, f"HTTP error: {exc}")

        if response.status_code != 200:
            logger.error("Arbeitnow API returned %d: %s", response.status_code, response.text[:200])
            raise ArbeitnowAPIError(response.status_code, response.text[:500])

        try:
            data = response.json()
        except (ValueError, TypeError) as exc:
            logger.error("Arbeitnow returned invalid JSON: %s", str(exc))
            raise ArbeitnowAPIError(response.status_code, f"Invalid JSON response: {exc}")

        # Arbeitnow returns {"data": [...], "links": {...}, "meta": {...}}
        raw_jobs = data.get("data", []) if isinstance(data, dict) else data

        logger.info("Received %d jobs from Arbeitnow", len(raw_jobs))

        # Truncate to max_results — no further pagination
        raw_jobs = raw_jobs[:max_results]
        logger.info("Processing maximum %d jobs", len(raw_jobs))

        return [self._normalize_job(job) for job in raw_jobs]

    @staticmethod
    def _normalize_job(raw: dict) -> dict:
        """
        Map Arbeitnow job fields to the existing internal job model format.

        Arbeitnow fields -> Internal model fields:
            slug          -> job_id
            title         -> title
            company_name  -> organization
            location      -> location
            description   -> description
            remote        -> work_arrangement ("remote" if True, else None)
            job_types     -> employment_type (joined list)
            tags          -> seniority (first tag if available, else None)
            created_at    -> date_posted
            url           -> (stored in raw_json)
            (no salary)   -> salary_raw = None
        """
        # Use slug as job_id since it's the unique identifier in Arbeitnow
        job_id = str(raw.get("slug") or raw.get("id") or "")

        # Map remote boolean to work_arrangement string
        remote = raw.get("remote")
        work_arrangement = "remote" if remote else None

        # Map job_types list to a single employment_type string
        job_types = raw.get("job_types", [])
        employment_type = ", ".join(job_types) if job_types else None

        # Use first tag as seniority hint (best-effort mapping)
        tags = raw.get("tags", [])
        seniority = tags[0] if tags else None

        return {
            "job_id": job_id,
            "title": raw.get("title"),
            "organization": raw.get("company_name"),
            "location": raw.get("location"),
            "description": raw.get("description"),
            "seniority": seniority,
            "employment_type": employment_type,
            "work_arrangement": work_arrangement,
            "salary_raw": None,  # Arbeitnow free API does not provide salary
            "date_posted": raw.get("created_at"),
            "raw_json": json.dumps(raw),
        }


# Module-level singleton
arbeitnow_client = ArbeitnowJobsClient()
