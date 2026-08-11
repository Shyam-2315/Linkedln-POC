"""
Sync control endpoints: trigger seed or incremental sync manually.
"""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.sync_service import run_seed_sync, run_incremental_sync
from app.schemas import SeedSyncResponse, IncrementalSyncResponse
from app.config import settings

router = APIRouter(prefix="/sync", tags=["Sync"])


class SeedRequest(BaseModel):
    """Request body for seed sync endpoint."""

    title: Optional[str] = None
    location: Optional[str] = None
    organization_slug: Optional[str] = None


@router.post("/seed", response_model=SeedSyncResponse)
def seed_sync(body: SeedRequest, db: Session = Depends(get_db)):
    """
    Run a full seed sync: fetches all active jobs matching the filters
    and inserts new ones into the database.

    Use this once to populate the initial dataset.
    """
    result = run_seed_sync(
        db_session=db,
        title=body.title,
        location=body.location,
        organization_slug=body.organization_slug,
    )
    return SeedSyncResponse(**result)


@router.post("/run", response_model=IncrementalSyncResponse)
def incremental_sync(db: Session = Depends(get_db)):
    """
    Manually trigger an incremental sync: fetches jobs from the last hour,
    updates existing records, and marks expired jobs as inactive.
    """
    result = run_incremental_sync(
        db_session=db,
        title=settings.SEARCH_TITLE or None,
        location=settings.SEARCH_LOCATION or None,
        organization_slug=settings.SEARCH_ORGANIZATION_SLUG or None,
    )
    return IncrementalSyncResponse(**result)
