"""
Tests for the 20-job seed limit, pagination prevention, and 429 quota handling.
"""

import json
import time
from unittest.mock import patch, MagicMock

import pytest

from app.fantastic_jobs_client import (
    FantasticJobsClient,
    FantasticJobsAPIError,
    FantasticJobsQuotaError,
    _is_quota_exhausted,
)
from app.config import settings


def _make_fake_jobs(count: int) -> list[dict]:
    """Generate a list of fake raw API job dicts."""
    return [
        {
            "id": str(i),
            "title": f"Job {i}",
            "company": f"Company {i}",
            "location": "Remote",
            "description": f"Description for job {i}",
        }
        for i in range(1, count + 1)
    ]


class TestAPIRequestLimit:
    """Test 1: Verify the API client sends limit=20, offset=0."""

    def test_seed_sends_correct_limit(self):
        """The seed sync should request exactly SEED_JOB_LIMIT (20) jobs."""
        client = FantasticJobsClient()
        fake_jobs = _make_fake_jobs(20)

        with patch.object(client, "_request", return_value=fake_jobs) as mock_req:
            result = client.fetch_all_active_jobs(
                title="software engineer",
                time_frame="1h",
                limit=20,
                max_results=20,
            )

            # Verify _request was called with limit=20, offset=0
            mock_req.assert_called_once()
            call_args = mock_req.call_args
            params = call_args[1]["params"] if "params" in call_args[1] else call_args[0][2]
            assert params["limit"] == 20
            assert params["offset"] == 0


class TestMaxResultCount:
    """Test 2: If the API returns 50 jobs, only 20 are processed."""

    def test_caps_at_max_results(self):
        """fetch_all_active_jobs must return at most max_results jobs."""
        client = FantasticJobsClient()
        fake_jobs = _make_fake_jobs(50)

        with patch.object(client, "_request", return_value=fake_jobs):
            result = client.fetch_all_active_jobs(
                time_frame="7d",
                limit=50,
                max_results=20,
            )
            assert len(result) == 20


class TestNoSecondPage:
    """Test 3: Verify no second page request (offset=20) is made."""

    def test_single_page_only(self):
        """With max_results=20 and 20 results on page 1, no page 2 is requested."""
        client = FantasticJobsClient()
        fake_jobs = _make_fake_jobs(20)

        call_count = 0

        def mock_request(method, path, params=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return fake_jobs
            # Should never reach here
            return fake_jobs

        with patch.object(client, "_request", side_effect=mock_request):
            result = client.fetch_all_active_jobs(
                time_frame="1h",
                limit=20,
                max_results=20,
            )
            assert call_count == 1, f"Expected 1 API call, got {call_count}"
            assert len(result) == 20


class TestMonthlyQuota:
    """Test 4: Monthly quota 429 does not retry."""

    def test_quota_exhausted_no_retry(self):
        """A monthly quota 429 should raise immediately without retrying."""
        client = FantasticJobsClient()

        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = '{"message": "You have exceeded the MONTHLY quota for Jobs on your current plan, BASIC."}'
        mock_response.headers = {}

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.request.return_value = mock_response
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            with pytest.raises(FantasticJobsQuotaError):
                client._request("GET", "/active-jb", params={"limit": 20, "offset": 0, "time_frame": "1h"})

            # Should only be called once (no retries)
            assert mock_http.request.call_count == 1


class TestTemporary429:
    """Test 5: Temporary 429 follows retry behavior."""

    def test_temporary_429_retries(self):
        """A temporary 429 (no quota keywords) should be retried."""
        client = FantasticJobsClient()

        mock_429_response = MagicMock()
        mock_429_response.status_code = 429
        mock_429_response.text = '{"message": "Rate limit exceeded, try again later"}'
        mock_429_response.headers = {}

        mock_200_response = MagicMock()
        mock_200_response.status_code = 200
        mock_200_response.text = "[]"
        mock_200_response.headers = {}
        mock_200_response.json.return_value = []

        with patch("httpx.Client") as MockClient:
            mock_http = MagicMock()
            mock_http.request.side_effect = [mock_429_response, mock_200_response]
            mock_http.__enter__ = MagicMock(return_value=mock_http)
            mock_http.__exit__ = MagicMock(return_value=False)
            MockClient.return_value = mock_http

            with patch("time.sleep"):  # Don't actually sleep in tests
                result = client._request("GET", "/active-jb", params={"limit": 20, "offset": 0, "time_frame": "1h"})

            # Should have retried (2 calls total)
            assert mock_http.request.call_count == 2
            assert result == []


class TestQuotaDetection:
    """Test the _is_quota_exhausted helper."""

    def test_detects_monthly_quota(self):
        assert _is_quota_exhausted(
            '{"message": "You have exceeded the MONTHLY quota for Jobs"}'
        )

    def test_does_not_flag_temporary(self):
        assert not _is_quota_exhausted(
            '{"message": "Rate limit exceeded, please retry later"}'
        )

    def test_detects_exceeded_quota_keywords(self):
        assert _is_quota_exhausted(
            '{"message": "quota exceeded for this month"}'
        )
