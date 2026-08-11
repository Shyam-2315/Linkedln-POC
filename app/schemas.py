"""
Pydantic response schemas for the REST API.
"""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class JobListItem(BaseModel):
    """Job summary returned in list views (excludes raw_json for brevity)."""

    job_id: str
    title: Optional[str] = None
    organization: Optional[str] = None
    location: Optional[str] = None
    seniority: Optional[str] = None
    employment_type: Optional[str] = None
    work_arrangement: Optional[str] = None
    salary_raw: Optional[str] = None
    status: str
    date_posted: Optional[datetime] = None
    first_seen_at: datetime
    last_seen_at: datetime

    class Config:
        from_attributes = True


class PaginatedJobsResponse(BaseModel):
    """Paginated list of jobs with total count."""

    items: list[JobListItem]
    total: int
    limit: int
    offset: int


class JobDetail(BaseModel):
    """Full job detail including description and raw_json."""

    job_id: str
    title: Optional[str] = None
    organization: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    seniority: Optional[str] = None
    employment_type: Optional[str] = None
    work_arrangement: Optional[str] = None
    salary_raw: Optional[str] = None
    status: str
    date_posted: Optional[datetime] = None
    first_seen_at: datetime
    last_seen_at: datetime
    raw_json: Optional[Any] = None

    class Config:
        from_attributes = True


class JobHistoryItem(BaseModel):
    """A single change event for a job."""

    id: int
    job_id: str
    event_type: str
    changed_field: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    event_at: datetime

    class Config:
        from_attributes = True


class SeedSyncResponse(BaseModel):
    """Response from the seed sync endpoint."""

    jobs_fetched: int
    jobs_created: int


class IncrementalSyncResponse(BaseModel):
    """Response from the incremental sync endpoint."""

    jobs_created: int
    jobs_updated: int
    jobs_expired: int


class HealthResponse(BaseModel):
    """Response from the health endpoint."""

    status: str
    scheduler_running: bool
    rate_limits: dict
