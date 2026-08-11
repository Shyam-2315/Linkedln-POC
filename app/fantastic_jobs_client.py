"""
API client wrapper for the Fantastic Jobs "LinkedIn Job Search API" on RapidAPI.

Handles pagination, retry with exponential backoff, rate-limit header tracking,
and normalization of raw API responses into a consistent dict format.
"""

import json
import time
import logging
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class FantasticJobsAPIError(Exception):
    """Raised when the API returns a non-recoverable error."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"FantasticJobsAPI error {status_code}: {body}")


class FantasticJobsClient:
    """
    Synchronous client for the LinkedIn Job Search API via RapidAPI.

    Attributes:
        rate_limit_jobs_remaining: Latest x-ratelimit-jobs-remaining header value.
        rate_limit_requests_remaining: Latest x-ratelimit-requests-remaining header value.
    """

    BASE_URL = "https://linkedin-job-search-api.p.rapidapi.com"
    MAX_RETRIES = 3
    BACKOFF_SECONDS = [1, 2, 4]
    MAX_PAGES = 20  # Safety cap to avoid runaway pagination loops

    def __init__(self):
        self.headers = {
            "x-rapidapi-key": settings.RAPIDAPI_KEY,
            "x-rapidapi-host": settings.RAPIDAPI_HOST,
            "Content-Type": "application/json",
        }
        self.rate_limit_jobs_remaining: Optional[str] = None
        self.rate_limit_requests_remaining: Optional[str] = None

    def _request(self, method: str, path: str, params: Optional[dict] = None) -> list:
        """
        Make an HTTP request with retry logic and rate-limit tracking.

        Returns the parsed JSON response (expected to be a list of job dicts).
        """
        url = f"{self.BASE_URL}{path}"

        for attempt in range(self.MAX_RETRIES):
            try:
                with httpx.Client(timeout=30.0) as client:
                    response = client.request(method, url, headers=self.headers, params=params)

                # Track rate-limit headers
                self.rate_limit_jobs_remaining = response.headers.get(
                    "x-ratelimit-jobs-remaining", self.rate_limit_jobs_remaining
                )
                self.rate_limit_requests_remaining = response.headers.get(
                    "x-ratelimit-requests-remaining", self.rate_limit_requests_remaining
                )
                logger.debug(
                    "Rate limits - jobs remaining: %s, requests remaining: %s",
                    self.rate_limit_jobs_remaining,
                    self.rate_limit_requests_remaining,
                )

                # Retry on 429 or 5xx
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < self.MAX_RETRIES - 1:
                        sleep_time = self.BACKOFF_SECONDS[attempt]
                        logger.warning(
                            "Received %d from API, retrying in %ds (attempt %d/%d)",
                            response.status_code,
                            sleep_time,
                            attempt + 1,
                            self.MAX_RETRIES,
                        )
                        time.sleep(sleep_time)
                        continue
                    else:
                        raise FantasticJobsAPIError(response.status_code, response.text)

                # Raise on other non-2xx responses
                if response.status_code >= 400:
                    raise FantasticJobsAPIError(response.status_code, response.text)

                data = response.json()
                # The API may return a list directly or wrap it in a key
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict):
                    # Try common wrapper keys
                    for key in ("data", "jobs", "results"):
                        if key in data and isinstance(data[key], list):
                            return data[key]
                    # If it's a single job object, wrap in list
                    return [data] if data else []
                return []

            except httpx.HTTPError as exc:
                if attempt < self.MAX_RETRIES - 1:
                    sleep_time = self.BACKOFF_SECONDS[attempt]
                    logger.warning(
                        "HTTP error: %s, retrying in %ds (attempt %d/%d)",
                        str(exc),
                        sleep_time,
                        attempt + 1,
                        self.MAX_RETRIES,
                    )
                    time.sleep(sleep_time)
                else:
                    raise FantasticJobsAPIError(0, str(exc))

        return []

    def fetch_active_jobs(
        self,
        title: Optional[str] = None,
        location: Optional[str] = None,
        time_frame: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        organization_slug: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch one page of active jobs from the API.

        Returns a list of normalized job dicts.
        """
        params: dict = {"limit": limit, "offset": offset}
        if title:
            params["title"] = title
        if location:
            params["location"] = location
        if time_frame:
            params["time_frame"] = time_frame
        if organization_slug:
            params["organization_slug"] = organization_slug

        raw_jobs = self._request("GET", "/active-jb", params=params)
        logger.info("Fetched %d active jobs (offset=%d)", len(raw_jobs), offset)
        return [self._normalize_job(job) for job in raw_jobs]

    def fetch_all_active_jobs(
        self,
        title: Optional[str] = None,
        location: Optional[str] = None,
        time_frame: Optional[str] = None,
        limit: int = 100,
        organization_slug: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch ALL active jobs by paginating through results.

        Stops when an empty page is returned or max_pages is reached.
        Returns aggregated list of normalized job dicts.
        """
        all_jobs: list[dict] = []
        offset = 0

        for page in range(self.MAX_PAGES):
            page_jobs = self.fetch_active_jobs(
                title=title,
                location=location,
                time_frame=time_frame,
                limit=limit,
                offset=offset,
                organization_slug=organization_slug,
            )
            if not page_jobs:
                logger.info("Empty page received at offset %d, stopping pagination.", offset)
                break

            all_jobs.extend(page_jobs)
            offset += limit
            logger.info("Page %d fetched, total jobs so far: %d", page + 1, len(all_jobs))

        logger.info("Total active jobs fetched: %d", len(all_jobs))
        return all_jobs

    def fetch_expired_jobs(self, time_frame: str = "1h") -> list[dict]:
        """
        Fetch jobs that have expired/closed within the given time_frame.

        Valid time_frame values: '1h', '1d', '1m', '6m'
        Returns a list of normalized job dicts.
        """
        params = {"time_frame": time_frame}
        raw_jobs = self._request("GET", "/expired-jb", params=params)
        logger.info("Fetched %d expired jobs (time_frame=%s)", len(raw_jobs), time_frame)
        return [self._normalize_job(job) for job in raw_jobs]

    @staticmethod
    def _normalize_job(raw: dict) -> dict:
        """
        Normalize a raw API job dict into our standard internal format.

        Maps various possible API field names to our canonical field names.
        """
        # The API may use 'linkedin_id', 'id', or 'job_id' as the identifier
        job_id = str(
            raw.get("linkedin_id")
            or raw.get("id")
            or raw.get("job_id")
            or ""
        )

        return {
            "job_id": job_id,
            "title": raw.get("title") or raw.get("job_title"),
            "organization": raw.get("organization") or raw.get("company") or raw.get("company_name"),
            "location": raw.get("location") or raw.get("job_location"),
            "description": raw.get("description") or raw.get("job_description"),
            "seniority": raw.get("seniority") or raw.get("seniority_level"),
            "employment_type": raw.get("employment_type") or raw.get("type"),
            "work_arrangement": raw.get("work_arrangement") or raw.get("ai_work_arrangement"),
            "salary_raw": raw.get("salary_raw") or raw.get("salary"),
            "date_posted": raw.get("date_posted") or raw.get("posted_date"),
            "raw_json": json.dumps(raw),
        }


# Module-level singleton for use across the application
api_client = FantasticJobsClient()
