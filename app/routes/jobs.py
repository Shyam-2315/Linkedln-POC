"""
Job-related API endpoints: list, detail, and history.
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Job, JobHistory
from app.schemas import JobListItem, JobDetail, JobHistoryItem

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=list[JobListItem])
def list_jobs(
    status: Optional[str] = Query(None, description="Filter by status: 'active' or 'inactive'"),
    organization: Optional[str] = Query(None, description="Filter by organization name (partial match)"),
    title: Optional[str] = Query(None, description="Filter by title (partial match)"),
    limit: int = Query(50, ge=1, le=500, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db),
):
    """
    List jobs from the database with optional filters and pagination.
    Returns job summaries without the raw_json field.
    """
    query = db.query(Job)

    if status:
        query = query.filter(Job.status == status)
    if organization:
        query = query.filter(Job.organization.ilike(f"%{organization}%"))
    if title:
        query = query.filter(Job.title.ilike(f"%{title}%"))

    query = query.order_by(Job.last_seen_at.desc())
    jobs = query.offset(offset).limit(limit).all()

    return jobs


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: str, db: Session = Depends(get_db)):
    """
    Get full details for a specific job, including parsed raw_json.
    """
    job = db.query(Job).filter(Job.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Parse raw_json string back into a dict for the response
    response = JobDetail.model_validate(job)
    if job.raw_json:
        try:
            response.raw_json = json.loads(job.raw_json)
        except (json.JSONDecodeError, TypeError):
            response.raw_json = job.raw_json

    return response


@router.get("/{job_id}/history", response_model=list[JobHistoryItem])
def get_job_history(job_id: str, db: Session = Depends(get_db)):
    """
    Get the change history for a specific job, most recent events first.
    """
    # Verify the job exists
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
