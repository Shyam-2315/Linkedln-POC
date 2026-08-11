"""
Job-related API endpoints: list, detail, and history.
"""

import json
from typing import Optional, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Job, JobHistory
from app.schemas import JobListItem, JobDetail, JobHistoryItem, PaginatedJobsResponse

router = APIRouter(prefix="/jobs", tags=["Jobs"])

# Whitelisted sort fields to prevent arbitrary SQL injection
ALLOWED_SORT_FIELDS = {
    "date_posted": Job.date_posted,
    "title": Job.title,
    "organization": Job.organization,
    "first_seen_at": Job.first_seen_at,
    "last_seen_at": Job.last_seen_at,
}


@router.get("/count")
def count_jobs(
    status: Optional[str] = Query(None),
    title: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    organization: Optional[str] = Query(None),
    work_arrangement: Optional[str] = Query(None),
    employment_type: Optional[str] = Query(None),
    seniority: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return total count of jobs matching filters."""
    query = _apply_filters(
        db.query(func.count(Job.job_id)),
        status=status,
        title=title,
        location=location,
        organization=organization,
        work_arrangement=work_arrangement,
        employment_type=employment_type,
        seniority=seniority,
    )
    return {"count": query.scalar()}


@router.get("", response_model=PaginatedJobsResponse)
def list_jobs(
    status: Optional[str] = Query(None, description="Filter by status: 'active' or 'inactive'"),
    title: Optional[str] = Query(None, description="Filter by title (partial match)"),
    location: Optional[str] = Query(None, description="Filter by location (partial match)"),
    organization: Optional[str] = Query(None, description="Filter by organization (partial match)"),
    work_arrangement: Optional[str] = Query(None, description="Filter by work arrangement (partial match)"),
    employment_type: Optional[str] = Query(None, description="Filter by employment type (partial match)"),
    seniority: Optional[str] = Query(None, description="Filter by seniority (partial match)"),
    sort_by: str = Query("date_posted", description="Sort field: date_posted, title, organization, first_seen_at, last_seen_at"),
    sort_order: Literal["asc", "desc"] = Query("desc", description="Sort direction"),
    limit: int = Query(20, ge=1, le=500, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db),
):
    """
    List jobs with full server-side filtering, sorting, and pagination.
    Returns paginated response with total count.
    """
    # Build filtered query
    base_query = _apply_filters(
        db.query(Job),
        status=status,
        title=title,
        location=location,
        organization=organization,
        work_arrangement=work_arrangement,
        employment_type=employment_type,
        seniority=seniority,
    )

    # Total count (before pagination)
    total = base_query.count()

    # Sorting — only allow whitelisted fields
    sort_column = ALLOWED_SORT_FIELDS.get(sort_by)
    if sort_column is None:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_by field '{sort_by}'. Allowed: {', '.join(ALLOWED_SORT_FIELDS.keys())}",
        )

    if sort_order == "desc":
        base_query = base_query.order_by(sort_column.desc().nulls_last())
    else:
        base_query = base_query.order_by(sort_column.asc().nulls_last())

    # Pagination
    jobs = base_query.offset(offset).limit(limit).all()

    return PaginatedJobsResponse(
        items=[JobListItem.model_validate(j) for j in jobs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: str, db: Session = Depends(get_db)):
    """Get full details for a specific job, including parsed raw_json."""
    job = db.query(Job).filter(Job.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    response = JobDetail.model_validate(job)
    if job.raw_json:
        try:
            response.raw_json = json.loads(job.raw_json)
        except (json.JSONDecodeError, TypeError):
            response.raw_json = job.raw_json

    return response


@router.get("/{job_id}/history", response_model=list[JobHistoryItem])
def get_job_history(job_id: str, db: Session = Depends(get_db)):
    """Get the change history for a specific job, most recent events first."""
    job = db.query(Job).filter(Job.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    history = (
        db.query(JobHistory)
        .filter(JobHistory.job_id == job_id)
        .order_by(JobHistory.event_at.desc())
        .all()
    )
    return history


def _apply_filters(query, *, status, title, location, organization, work_arrangement, employment_type, seniority):
    """Apply optional filters to a Job query. All filters use case-insensitive partial match."""
    if status:
        query = query.filter(Job.status == status)
    if title:
        query = query.filter(Job.title.ilike(f"%{title}%"))
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if organization:
        query = query.filter(Job.organization.ilike(f"%{organization}%"))
    if work_arrangement:
        query = query.filter(Job.work_arrangement.ilike(f"%{work_arrangement}%"))
    if employment_type:
        query = query.filter(Job.employment_type.ilike(f"%{employment_type}%"))
    if seniority:
        query = query.filter(Job.seniority.ilike(f"%{seniority}%"))
    return query
