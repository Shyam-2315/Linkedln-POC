"""
Health check endpoint exposing app status, scheduler state, and rate limits.
"""

from fastapi import APIRouter

from app.schemas import HealthResponse
from app.scheduler import scheduler
from app.fantastic_jobs_client import api_client

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check():
    """
    Returns application health including scheduler status and
    latest rate-limit values from the RapidAPI headers.
    """
    return HealthResponse(
        status="ok",
        scheduler_running=scheduler.running,
        rate_limits={
            "jobs_remaining": api_client.rate_limit_jobs_remaining,
            "requests_remaining": api_client.rate_limit_requests_remaining,
        },
    )
