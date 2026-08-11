"""
LinkedIn Job Tracker — FastAPI application entry point.

Registers routers, configures logging, creates DB tables on startup,
and manages the APScheduler lifecycle.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import engine
from app.models import Base
from app.scheduler import start_scheduler, stop_scheduler
from app.routes.jobs import router as jobs_router
from app.routes.sync import router as sync_router
from app.routes.health import router as health_router

# ─── Logging Configuration ───────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ─── Application Lifespan ────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create tables & start scheduler. Shutdown: stop scheduler."""
    # Startup
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Starting background scheduler...")
    start_scheduler()

    yield

    # Shutdown
    logger.info("Shutting down scheduler...")
    stop_scheduler()


# ─── FastAPI App ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="LinkedIn Job Tracker",
    description=(
        "POC application that fetches LinkedIn job postings via the Fantastic Jobs API, "
        "stores them in SQLite, and keeps the database synchronized on an hourly schedule."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Register route modules
app.include_router(jobs_router)
app.include_router(sync_router)
app.include_router(health_router)

# ─── CORS (for frontend dev server) ─────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
