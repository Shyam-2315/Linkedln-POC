"""
Unit tests for _parse_date() covering all supported input types.
"""

import json
from datetime import datetime, timezone

import pytest

from app.sync_service import _parse_date
from app.arbeitnow_jobs_client import ArbeitnowJobsClient


class TestParseDatetime:
    """Test: datetime objects pass through unchanged."""

    def test_datetime_input(self):
        dt = datetime(2024, 6, 15, 12, 30, 0, tzinfo=timezone.utc)
        result = _parse_date(dt)
        assert result == dt

    def test_naive_datetime(self):
        dt = datetime(2024, 6, 15, 12, 30, 0)
        result = _parse_date(dt)
        assert result == dt


class TestUnixIntTimestamp:
    """Test: Unix integer timestamps are converted to UTC datetime."""

    def test_integer_timestamp(self):
        # 1700000000 = 2023-11-14T22:13:20 UTC
        result = _parse_date(1700000000)
        assert result is not None
        assert isinstance(result, datetime)
        assert result.year == 2023
        assert result.month == 11
        assert result.day == 14
        assert result.tzinfo == timezone.utc

    def test_recent_timestamp(self):
        # 1723408200 = 2024-08-11 ~approx
        result = _parse_date(1723408200)
        assert result is not None
        assert result.year == 2024


class TestUnixFloatTimestamp:
    """Test: Unix float timestamps handled same as integer."""

    def test_float_timestamp(self):
        result = _parse_date(1700000000.0)
        assert result is not None
        assert result.year == 2023
        assert result.month == 11
        assert result.tzinfo == timezone.utc

    def test_float_with_microseconds(self):
        result = _parse_date(1700000000.123)
        assert result is not None
        assert result.year == 2023


class TestISODatetimeString:
    """Test: ISO format datetime strings."""

    def test_iso_basic(self):
        result = _parse_date("2026-08-11T20:30:00")
        assert result is not None
        assert result.year == 2026
        assert result.month == 8
        assert result.hour == 20

    def test_iso_with_z(self):
        result = _parse_date("2026-08-11T20:30:00Z")
        assert result is not None
        assert result.year == 2026

    def test_iso_with_offset(self):
        result = _parse_date("2026-08-11T20:30:00+00:00")
        assert result is not None
        assert result.year == 2026


class TestDateOnlyString:
    """Test: Date-only strings (YYYY-MM-DD)."""

    def test_date_string(self):
        result = _parse_date("2026-08-11")
        assert result is not None
        assert result.year == 2026
        assert result.month == 8
        assert result.day == 11

    def test_date_string_timezone(self):
        # Date-only strings parsed via fromisoformat are naive (no tz)
        # This is acceptable — the DB column is nullable DateTime
        result = _parse_date("2024-01-01")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 1


class TestNoneInput:
    """Test: None returns None."""

    def test_none(self):
        assert _parse_date(None) is None


class TestEmptyString:
    """Test: Empty string returns None."""

    def test_empty(self):
        assert _parse_date("") is None

    def test_whitespace(self):
        assert _parse_date("   ") is None


class TestInvalidString:
    """Test: Invalid strings return None without raising."""

    def test_invalid_text(self):
        assert _parse_date("invalid") is None

    def test_random_text(self):
        assert _parse_date("not a date") is None

    def test_partial_date(self):
        assert _parse_date("2026-13") is None


class TestArbeitnowRecord:
    """Test: An actual Arbeitnow-style record produces a non-null date_posted."""

    def test_arbeitnow_created_at(self):
        """Verify the full normalization pipeline handles created_at as timestamp."""
        raw_job = {
            "slug": "test-job-123",
            "title": "Software Engineer",
            "company_name": "TestCorp",
            "location": "Berlin",
            "description": "A great job",
            "remote": False,
            "tags": ["Backend"],
            "job_types": ["Full-Time"],
            "created_at": 1700000000,
        }

        normalized = ArbeitnowJobsClient._normalize_job(raw_job)

        # The normalized dict stores created_at in date_posted
        assert normalized["date_posted"] == 1700000000

        # Now parse it as the sync service would
        parsed_date = _parse_date(normalized["date_posted"])
        assert parsed_date is not None
        assert parsed_date.year == 2023
        assert parsed_date.month == 11
        assert parsed_date.tzinfo == timezone.utc

    def test_arbeitnow_no_created_at(self):
        """Jobs without created_at should get None for date_posted."""
        raw_job = {
            "slug": "no-date-job",
            "title": "No Date Job",
            "company_name": "Corp",
            "location": "Remote",
            "description": "desc",
            "remote": True,
            "tags": [],
            "job_types": [],
        }

        normalized = ArbeitnowJobsClient._normalize_job(raw_job)
        parsed_date = _parse_date(normalized["date_posted"])
        assert parsed_date is None


class TestStringNumericTimestamp:
    """Test: Numeric timestamp passed as string (edge case)."""

    def test_string_timestamp(self):
        result = _parse_date("1700000000")
        assert result is not None
        assert result.year == 2023
        assert result.tzinfo == timezone.utc

    def test_string_float_timestamp(self):
        result = _parse_date("1700000000.5")
        assert result is not None
        assert result.year == 2023
