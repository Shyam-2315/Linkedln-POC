"""
Application configuration loaded from environment variables via python-dotenv.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings read from .env file."""

    RAPIDAPI_KEY: str = os.getenv("RAPIDAPI_KEY", "")
    RAPIDAPI_HOST: str = os.getenv("RAPIDAPI_HOST", "linkedin-job-search-api.p.rapidapi.com")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/jobs.db")
    SYNC_INTERVAL_MINUTES: int = int(os.getenv("SYNC_INTERVAL_MINUTES", "60"))
    SEARCH_TITLE: str = os.getenv("SEARCH_TITLE", "")
    SEARCH_LOCATION: str = os.getenv("SEARCH_LOCATION", "")
    SEARCH_ORGANIZATION_SLUG: str = os.getenv("SEARCH_ORGANIZATION_SLUG", "")


settings = Settings()
