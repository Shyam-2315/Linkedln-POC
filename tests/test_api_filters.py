"""
Tests for the enhanced /jobs endpoint: server-side filtering, sorting, and pagination.
Uses FastAPI TestClient against the real app with the real database.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestJobListEndpoint:
    """Test GET /jobs with various filters."""

    def test_basic_list(self):
        """GET /jobs returns paginated response."""
        r = client.get("/jobs?limit=5")
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert data["limit"] == 5
        assert data["offset"] == 0
        assert len(data["items"]) <= 5

    def test_title_filter(self):
        """Filter by title (partial match)."""
        r = client.get("/jobs?title=engineer&limit=50")
        assert r.status_code == 200
        data = r.json()
        # All returned items should contain 'engineer' in title (case-insensitive)
        for item in data["items"]:
            if item["title"]:
                assert "engineer" in item["title"].lower() or data["total"] == 0

    def test_location_filter(self):
        """Filter by location (partial match)."""
        r = client.get("/jobs?location=Berlin&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            if item["location"]:
                assert "berlin" in item["location"].lower()

    def test_organization_filter(self):
        """Filter by organization (partial match)."""
        r = client.get("/jobs?organization=GmbH&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            if item["organization"]:
                assert "gmbh" in item["organization"].lower()

    def test_work_arrangement_filter(self):
        """Filter by work_arrangement."""
        r = client.get("/jobs?work_arrangement=remote&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            if item["work_arrangement"]:
                assert "remote" in item["work_arrangement"].lower()

    def test_employment_type_filter(self):
        """Filter by employment_type."""
        r = client.get("/jobs?employment_type=Full-Time&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            if item["employment_type"]:
                assert "full-time" in item["employment_type"].lower()

    def test_seniority_filter(self):
        """Filter by seniority."""
        r = client.get("/jobs?seniority=Marketing&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            if item["seniority"]:
                assert "marketing" in item["seniority"].lower()

    def test_multiple_filters(self):
        """Multiple filters combine with AND logic."""
        r = client.get("/jobs?status=active&location=Berlin&limit=50")
        assert r.status_code == 200
        data = r.json()
        for item in data["items"]:
            assert item["status"] == "active"
            if item["location"]:
                assert "berlin" in item["location"].lower()

    def test_pagination(self):
        """Offset and limit work correctly."""
        r1 = client.get("/jobs?limit=5&offset=0")
        r2 = client.get("/jobs?limit=5&offset=5")
        assert r1.status_code == 200
        assert r2.status_code == 200

        data1 = r1.json()
        data2 = r2.json()

        # Same total
        assert data1["total"] == data2["total"]
        # Different items (if enough data exists)
        if data1["total"] > 5:
            ids1 = {i["job_id"] for i in data1["items"]}
            ids2 = {i["job_id"] for i in data2["items"]}
            assert ids1 != ids2

    def test_sort_by_title_asc(self):
        """Sort by title ascending."""
        r = client.get("/jobs?sort_by=title&sort_order=asc&limit=10")
        assert r.status_code == 200
        data = r.json()
        titles = [i["title"] for i in data["items"] if i["title"]]
        assert titles == sorted(titles, key=str.lower)

    def test_sort_by_date_desc(self):
        """Sort by date_posted descending (default)."""
        r = client.get("/jobs?sort_by=date_posted&sort_order=desc&limit=10")
        assert r.status_code == 200
        assert r.json()["items"]  # Should return results

    def test_invalid_sort_field(self):
        """Invalid sort_by returns 400."""
        r = client.get("/jobs?sort_by=DROP_TABLE&limit=5")
        assert r.status_code == 400
        assert "Invalid sort_by" in r.json()["detail"]

    def test_total_count_matches(self):
        """The total in paginated response matches /jobs/count."""
        r_list = client.get("/jobs?status=active")
        r_count = client.get("/jobs/count?status=active")
        assert r_list.status_code == 200
        assert r_count.status_code == 200
        assert r_list.json()["total"] == r_count.json()["count"]

    def test_empty_results(self):
        """Nonexistent filter value returns 0 results."""
        r = client.get("/jobs?title=zzz_nonexistent_job_xyz&limit=5")
        assert r.status_code == 200
        data = r.json()
        assert data["total"] == 0
        assert data["items"] == []


class TestJobCountEndpoint:
    """Test GET /jobs/count with filters."""

    def test_basic_count(self):
        """GET /jobs/count returns count."""
        r = client.get("/jobs/count")
        assert r.status_code == 200
        assert "count" in r.json()
        assert r.json()["count"] >= 0

    def test_count_with_filters(self):
        """Count respects filters."""
        r_all = client.get("/jobs/count")
        r_remote = client.get("/jobs/count?work_arrangement=remote")
        assert r_all.status_code == 200
        assert r_remote.status_code == 200
        assert r_remote.json()["count"] <= r_all.json()["count"]


class TestJobDetailEndpoint:
    """Test GET /jobs/{job_id}."""

    def test_valid_job(self):
        """Fetch existing job returns full detail."""
        # Get any job id first
        r = client.get("/jobs?limit=1")
        items = r.json()["items"]
        if not items:
            pytest.skip("No jobs in database")
        job_id = items[0]["job_id"]

        r = client.get(f"/jobs/{job_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["job_id"] == job_id
        assert "description" in data
        assert "raw_json" in data

    def test_nonexistent_job(self):
        """Fetch nonexistent job returns 404."""
        r = client.get("/jobs/nonexistent-id-12345")
        assert r.status_code == 404
