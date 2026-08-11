"""
Tests for the Arbeitnow provider integration.

Covers:
- API request parameters
- 20-job limit enforcement
- Fewer-than-20 handling
- Field mapping to existing internal model
- Provider selection logic
- Scheduler disable logic
- Full sync pipeline with mocked data
"""

import json
from unittest.mock import patch, MagicMock

import pytest

from app.arbeitnow_jobs_client import ArbeitnowJobsClient, ArbeitnowAPIError
from app.config import settings


def _make_arbeitnow_jobs(count: int) -> list[dict]:
    """Generate fake Arbeitnow API response data."""
    return [
        {
            "slug": f"job-slug-{i}",
            "title": f"Software Engineer {i}",
            "company_name": f"Company {i}",
            "location": f"Berlin, Germany",
            "description": f"<p>Job description {i}</p>",
            "remote": i % 2 == 0,
            "url": f"https://www.arbeitnow.com/view/job-slug-{i}",
            "tags": ["Senior", "Python"] if i % 2 == 0 else [],
            "job_types": ["Full-Time"] if i % 3 == 0 else ["Part-Time", "Contract"],
            "created_at": 1700000000 + i,
        }
        for i in range(1, count + 1)
    ]


class TestArbeitnowRequest:
    """Test 1: Verify the client calls the correct URL with search param."""

    def test_calls_correct_url(self):
        """The client should GET https://www.arbeitnow.com/api/job-board-api with search param."""
        client = ArbeitnowJobsClient()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": _make_arbeitnow_jobs(5)}

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.get.return_value = mock_response
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            client.fetch_jobs(search="software engineer", max_results=20)

            mock_http.get.assert_called_once()
            call_args = mock_http.get.call_args
            assert call_args[0][0] == "https://www.arbeitnow.com/api/job-board-api"
            assert call_args[1]["params"]["search"] == "software engineer"


class TestTwentyJobLimit:
    """Test 2: Mock 50 jobs, verify only 20 returned."""

    def test_caps_at_max_results(self):
        """Even if API returns 50 jobs, client returns only 20."""
        client = ArbeitnowJobsClient()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": _make_arbeitnow_jobs(50)}

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.get.return_value = mock_response
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            result = client.fetch_jobs(search="engineer", max_results=20)
            assert len(result) == 20


class TestFewerThanTwenty:
    """Test 3: Mock 7 jobs, verify 7 returned with no unnecessary pagination."""

    def test_returns_fewer_when_available(self):
        """If API returns only 7 jobs, return 7 (no extra requests)."""
        client = ArbeitnowJobsClient()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": _make_arbeitnow_jobs(7)}

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.get.return_value = mock_response
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            result = client.fetch_jobs(search="engineer", max_results=20)
            assert len(result) == 7
            # Only one HTTP call made (no pagination)
            assert mock_http.get.call_count == 1


class TestFieldMapping:
    """Test 4: Verify Arbeitnow fields map correctly to internal model."""

    def test_normalize_job(self):
        """Arbeitnow fields should map to the existing internal format."""
        raw = {
            "slug": "senior-python-dev-berlin",
            "title": "Senior Python Developer",
            "company_name": "TechCorp GmbH",
            "location": "Berlin, Germany",
            "description": "<p>Great job opportunity</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/view/senior-python-dev-berlin",
            "tags": ["Senior", "Python", "Backend"],
            "job_types": ["Full-Time"],
            "created_at": 1700000000,
        }

        normalized = ArbeitnowJobsClient._normalize_job(raw)

        assert normalized["job_id"] == "senior-python-dev-berlin"
        assert normalized["title"] == "Senior Python Developer"
        assert normalized["organization"] == "TechCorp GmbH"
        assert normalized["location"] == "Berlin, Germany"
        assert normalized["description"] == "<p>Great job opportunity</p>"
        assert normalized["work_arrangement"] == "remote"
        assert normalized["employment_type"] == "Full-Time"
        assert normalized["seniority"] == "Senior"
        assert normalized["salary_raw"] is None
        assert normalized["date_posted"] == 1700000000
        assert normalized["raw_json"] is not None
        # Verify raw_json contains original data
        parsed_raw = json.loads(normalized["raw_json"])
        assert parsed_raw["slug"] == "senior-python-dev-berlin"

    def test_non_remote_job(self):
        """Non-remote job should have work_arrangement=None."""
        raw = {
            "slug": "office-job",
            "title": "Office Worker",
            "company_name": "Corp",
            "location": "Munich",
            "description": "desc",
            "remote": False,
            "tags": [],
            "job_types": [],
        }

        normalized = ArbeitnowJobsClient._normalize_job(raw)
        assert normalized["work_arrangement"] is None
        assert normalized["seniority"] is None
        assert normalized["employment_type"] is None


class TestSyncPipeline:
    """Test 5: Verify normalized jobs pass through the existing pipeline."""

    def test_normalized_jobs_have_required_fields(self):
        """All fields expected by the Job ORM model must be present."""
        client = ArbeitnowJobsClient()
        raw_jobs = _make_arbeitnow_jobs(5)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": raw_jobs}

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.get.return_value = mock_response
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            jobs = client.fetch_jobs(search="test", max_results=20)

        # Required keys that sync_service expects
        required_keys = [
            "job_id", "title", "organization", "location", "description",
            "seniority", "employment_type", "work_arrangement", "salary_raw",
            "date_posted", "raw_json",
        ]
        for job in jobs:
            for key in required_keys:
                assert key in job, f"Missing key '{key}' in normalized job"
            assert job["job_id"], "job_id must not be empty"


class TestProviderSelection:
    """Test 6: Verify provider switching works correctly."""

    def test_arbeitnow_provider(self):
        """When JOB_API_PROVIDER=arbeitnow, _fetch_jobs_from_provider uses Arbeitnow."""
        from app.sync_service import _fetch_jobs_from_provider

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": _make_arbeitnow_jobs(5)}

        with patch.object(settings, "JOB_API_PROVIDER", "arbeitnow"):
            with patch("httpx.Client") as MockClient:
                mock_http = MagicMock()
                mock_http.get.return_value = mock_response
                mock_http.__enter__ = MagicMock(return_value=mock_http)
                mock_http.__exit__ = MagicMock(return_value=False)
                MockClient.return_value = mock_http

                jobs = _fetch_jobs_from_provider(title="engineer", max_results=20)
                assert len(jobs) == 5
                mock_http.get.assert_called_once()

    def test_rapidapi_provider(self):
        """When JOB_API_PROVIDER=rapidapi, _fetch_jobs_from_provider uses RapidAPI client."""
        from app.sync_service import _fetch_jobs_from_provider
        from app.fantastic_jobs_client import api_client

        with patch.object(settings, "JOB_API_PROVIDER", "rapidapi"):
            with patch.object(api_client, "fetch_all_active_jobs", return_value=[]) as mock_fetch:
                jobs = _fetch_jobs_from_provider(
                    title="engineer", time_frame="7d", max_results=20
                )
                mock_fetch.assert_called_once()
                assert jobs == []


class TestSchedulerDisable:
    """Test 7: Verify ENABLE_SCHEDULER=false prevents scheduler from starting."""

    def test_scheduler_disabled(self):
        """When ENABLE_SCHEDULER=false, start_scheduler should not start."""
        from app.scheduler import scheduler, start_scheduler

        with patch.object(settings, "ENABLE_SCHEDULER", False):
            with patch.object(scheduler, "start") as mock_start:
                with patch.object(scheduler, "add_job") as mock_add:
                    start_scheduler()
                    mock_start.assert_not_called()
                    mock_add.assert_not_called()

    def test_scheduler_enabled(self):
        """When ENABLE_SCHEDULER=true, start_scheduler should start normally."""
        from app.scheduler import scheduler, start_scheduler

        with patch.object(settings, "ENABLE_SCHEDULER", True):
            with patch.object(scheduler, "start") as mock_start:
                with patch.object(scheduler, "add_job") as mock_add:
                    start_scheduler()
                    mock_start.assert_called_once()
                    mock_add.assert_called_once()
