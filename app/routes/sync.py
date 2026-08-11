"""
Sync control endpoints: trigger seed or incremental sync manually.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.sync_service import run_seed_sync, run_incremental_sync
from app.schemas import SeedSyncResponse, IncrementalSyncResponse
from app.config import settings
from app.fantastic_jobs_client import FantasticJobsQuotaError
from app.arbeitnow_jobs_client import ArbeitnowAPIError

router = APIRouter(prefix="/sync", tags=["Sync"])


class SeedRequest(BaseModel):
    """Request body for seed sync endpoint.

    All fields are optional. Swagger UI will show them as nullable rather
    than pre-filling with placeholder 'string' values.
    """

    title: Optional[str] = None
    location: Optional[str] = None
    organization_slug: Optional[str] = None
    time_frame: Optional[str] = None  # Defaults to SEED_TIME_FRAME from config; valid: 1h, 24h, 7d, 6m


@router.post("/seed", response_model=SeedSyncResponse)
def seed_sync(body: SeedRequest, db: Session = Depends(get_db)):
    """
    Run a full seed sync: fetches all active jobs matching the filters
    and inserts new ones into the database.

    Use this once to populate the initial dataset.

    The `time_frame` field controls how far back to look for active jobs.
    Valid values: 1h, 24h, 7d, 6m. Defaults to the SEED_TIME_FRAME env var (7d).
    """
    try:
        result = run_seed_sync(
            db_session=db,
            title=body.title,
            location=body.location,
            organization_slug=body.organization_slug,
            time_frame=body.time_frame,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FantasticJobsQuotaError:
        return JSONResponse(
            status_code=429,
            content={
                "status": "failed",
                "error": "RAPIDAPI_QUOTA_EXCEEDED",
                "message": "RapidAPI monthly job quota has been exceeded.",
            },
        )
    except ArbeitnowAPIError as e:
        return JSONResponse(
            status_code=502,
            content={
                "status": "failed",
                "error": "ARBEITNOW_API_ERROR",
                "message": f"Arbeitnow API error: {e.body[:200]}",
            },
        )

    return SeedSyncResponse(**result)


@router.post("/run", response_model=IncrementalSyncResponse)
def incremental_sync(db: Session = Depends(get_db)):
    """
    Manually trigger an incremental sync: fetches jobs from the last hour,
    updates existing records, and marks expired jobs as inactive.
    """
    try:
        result = run_incremental_sync(
            db_session=db,
            title=settings.SEARCH_TITLE or None,
            location=settings.SEARCH_LOCATION or None,
            organization_slug=settings.SEARCH_ORGANIZATION_SLUG or None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FantasticJobsQuotaError:
        return JSONResponse(
            status_code=429,
            content={
                "status": "failed",
                "error": "RAPIDAPI_QUOTA_EXCEEDED",
                "message": "RapidAPI monthly job quota has been exceeded.",
            },
        )

    return IncrementalSyncResponse(**result)
