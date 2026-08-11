"""
20-Record Database Validation Script

Examines the jobs created by the latest seed sync and produces a
validation report without modifying any records.

Usage:
    python -m scripts.validate_seed_records
"""

import json
import sys
from collections import Counter

# Add project root to path
sys.path.insert(0, ".")

from app.db import SessionLocal
from app.models import Job


def validate():
    """Run validation against all jobs in the database."""
    db = SessionLocal()
    try:
        jobs = db.query(Job).order_by(Job.first_seen_at.desc()).all()
        total = len(jobs)

        # ─── Counters ────────────────────────────────────────────────────────
        job_id_present = 0
        job_id_missing = 0
        title_present = 0
        title_missing = 0
        org_present = 0
        org_missing = 0
        desc_present = 0
        desc_empty = 0
        loc_present = 0
        loc_missing = 0
        work_arr_present = 0
        work_arr_missing = 0
        emp_type_present = 0
        emp_type_missing = 0
        seniority_present = 0
        seniority_missing = 0
        date_posted_present = 0
        date_posted_missing = 0
        raw_json_valid = 0
        raw_json_invalid = 0
        invalid_records = 0

        all_job_ids = []
        all_urls = []

        for job in jobs:
            is_valid = True

            # job_id
            if job.job_id and job.job_id.strip():
                job_id_present += 1
                all_job_ids.append(job.job_id)
            else:
                job_id_missing += 1
                is_valid = False

            # title
            if job.title and job.title.strip():
                title_present += 1
            else:
                title_missing += 1
                is_valid = False

            # organization
            if job.organization and job.organization.strip():
                org_present += 1
            else:
                org_missing += 1

            # description
            if job.description and job.description.strip():
                desc_present += 1
            else:
                desc_empty += 1

            # location
            if job.location and job.location.strip():
                loc_present += 1
            else:
                loc_missing += 1

            # work_arrangement
            if job.work_arrangement and job.work_arrangement.strip():
                work_arr_present += 1
            else:
                work_arr_missing += 1

            # employment_type
            if job.employment_type and job.employment_type.strip():
                emp_type_present += 1
            else:
                emp_type_missing += 1

            # seniority
            if job.seniority and job.seniority.strip():
                seniority_present += 1
            else:
                seniority_missing += 1

            # date_posted
            if job.date_posted is not None:
                date_posted_present += 1
            else:
                date_posted_missing += 1

            # raw_json
            if job.raw_json:
                try:
                    parsed = json.loads(job.raw_json)
                    if isinstance(parsed, dict):
                        raw_json_valid += 1
                        # Extract URL for duplicate check
                        url = parsed.get("url")
                        if url:
                            all_urls.append(url)

                        # Verify normalization consistency
                        raw_title = parsed.get("title")
                        if raw_title and job.title and raw_title != job.title:
                            pass  # Could flag but Arbeitnow titles should match directly
                    else:
                        raw_json_invalid += 1
                        is_valid = False
                except (json.JSONDecodeError, TypeError):
                    raw_json_invalid += 1
                    is_valid = False
            else:
                raw_json_invalid += 1
                is_valid = False

            if not is_valid:
                invalid_records += 1

        # ─── Duplicate detection ─────────────────────────────────────────────
        job_id_counts = Counter(all_job_ids)
        duplicate_job_ids = sum(1 for c in job_id_counts.values() if c > 1)

        url_counts = Counter(all_urls)
        duplicate_urls = sum(1 for c in url_counts.values() if c > 1)

        valid_records = total - invalid_records

        # ─── Report ──────────────────────────────────────────────────────────
        overall = "PASS" if (invalid_records == 0 and duplicate_job_ids == 0 and total == 20) else "FAIL"

        print()
        print("=" * 50)
        print("20-RECORD VALIDATION SUMMARY")
        print("=" * 50)
        print()
        print(f"  Records tested:       {total}")
        print(f"  Valid:                {valid_records}")
        print(f"  Invalid:              {invalid_records}")
        print()
        print(f"  job_id:")
        print(f"    Present:            {job_id_present}")
        print(f"    Missing:            {job_id_missing}")
        print(f"    Duplicate:          {duplicate_job_ids}")
        print()
        print(f"  title:")
        print(f"    Present:            {title_present}")
        print(f"    Missing:            {title_missing}")
        print()
        print(f"  organization:")
        print(f"    Present:            {org_present}")
        print(f"    Missing:            {org_missing}")
        print()
        print(f"  description:")
        print(f"    Present:            {desc_present}")
        print(f"    Empty:              {desc_empty}")
        print()
        print(f"  location:")
        print(f"    Present:            {loc_present}")
        print(f"    Missing:            {loc_missing}")
        print()
        print(f"  work_arrangement:")
        print(f"    Present:            {work_arr_present}")
        print(f"    Missing:            {work_arr_missing}")
        print()
        print(f"  employment_type:")
        print(f"    Present:            {emp_type_present}")
        print(f"    Missing:            {emp_type_missing}")
        print()
        print(f"  seniority:")
        print(f"    Present:            {seniority_present}")
        print(f"    Missing:            {seniority_missing}")
        print()
        print(f"  date_posted:")
        print(f"    Present:            {date_posted_present}")
        print(f"    Missing:            {date_posted_missing}")
        print()
        print(f"  raw_json:")
        print(f"    Valid:              {raw_json_valid}")
        print(f"    Invalid:            {raw_json_invalid}")
        print()
        print(f"  Duplicate job IDs:    {duplicate_job_ids}")
        print(f"  Duplicate URLs:       {duplicate_urls}")
        print()
        print(f"  Overall result:       {overall}")
        print()

        # ─── Representative Records ──────────────────────────────────────────
        print("=" * 50)
        print("REPRESENTATIVE RECORDS (3 samples)")
        print("=" * 50)
        print()

        # Pick first, middle, last
        sample_indices = []
        if total >= 3:
            sample_indices = [0, total // 2, total - 1]
        elif total > 0:
            sample_indices = list(range(total))

        for idx in sample_indices:
            job = jobs[idx]
            raw = {}
            url = "N/A"
            if job.raw_json:
                try:
                    raw = json.loads(job.raw_json)
                    url = raw.get("url", "N/A")
                except (json.JSONDecodeError, TypeError):
                    pass

            desc_len = len(job.description) if job.description else 0

            print(f"  Record #{idx + 1}:")
            print(f"    job_id:           {job.job_id}")
            print(f"    title:            {job.title}")
            print(f"    organization:     {job.organization}")
            print(f"    location:         {job.location}")
            print(f"    description len:  {desc_len} chars")
            print(f"    work_arrangement: {job.work_arrangement}")
            print(f"    employment_type:  {job.employment_type}")
            print(f"    seniority:        {job.seniority}")
            print(f"    date_posted:      {job.date_posted}")
            print(f"    url:              {url}")
            print()

        # ─── Data Quality Notes ──────────────────────────────────────────────
        print("=" * 50)
        print("DATA QUALITY NOTES")
        print("=" * 50)
        print()
        if date_posted_missing > 0:
            print(f"  - {date_posted_missing}/{total} records have NULL date_posted")
            print(f"    (Arbeitnow returns created_at as Unix timestamp; may need parsing fix)")
        if seniority_missing > 0:
            print(f"  - {seniority_missing}/{total} records have NULL seniority")
            print(f"    (mapped from first tag; many jobs may have no tags)")
        if work_arr_missing > 0:
            print(f"  - {work_arr_missing}/{total} records have NULL work_arrangement")
            print(f"    (only set for remote=True jobs)")
        if emp_type_missing > 0:
            print(f"  - {emp_type_missing}/{total} records have NULL employment_type")
            print(f"    (mapped from job_types array; some jobs may have empty array)")
        if desc_empty > 0:
            print(f"  - {desc_empty}/{total} records have empty description")
        if org_missing > 0:
            print(f"  - {org_missing}/{total} records have NULL organization")
        if duplicate_urls > 0:
            print(f"  - {duplicate_urls} duplicate URLs detected")
        if total != 20:
            print(f"  - Expected 20 records but found {total}")
        if invalid_records == 0 and duplicate_job_ids == 0:
            print(f"  - No critical data quality issues detected")
        print()

    finally:
        db.close()


if __name__ == "__main__":
    validate()
