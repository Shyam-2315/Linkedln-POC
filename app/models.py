"""
SQLAlchemy ORM models for Job and JobHistory tables.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, Integer, ForeignKey, Index
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Job(Base):
    """Represents a LinkedIn job posting tracked in our database."""

    __tablename__ = "jobs"

    job_id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=True)
    organization = Column(String, nullable=True)
    location = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    seniority = Column(String, nullable=True)
    employment_type = Column(String, nullable=True)
    work_arrangement = Column(String, nullable=True)
    salary_raw = Column(String, nullable=True)
    status = Column(String, default="active", nullable=False)  # 'active' | 'inactive'
    date_posted = Column(DateTime, nullable=True)
    first_seen_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_seen_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    raw_json = Column(Text, nullable=True)  # Full original API response as JSON string

    history = relationship("JobHistory", back_populates="job", order_by="desc(JobHistory.event_at)")

    __table_args__ = (
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_organization", "organization"),
    )


class JobHistory(Base):
    """Tracks change events for a job: created, updated, expired."""

    __tablename__ = "job_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String, ForeignKey("jobs.job_id"), nullable=False, index=True)
    event_type = Column(String, nullable=False)  # 'created' | 'updated' | 'expired'
    changed_field = Column(String, nullable=True)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    event_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    job = relationship("Job", back_populates="history")
