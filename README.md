# LinkedIn Job Tracker

A Python POC application that fetches LinkedIn job postings via the **Fantastic Jobs "LinkedIn Job Search API"** on RapidAPI, stores them in SQLite, keeps the database synchronized on an hourly schedule, and exposes a REST API with full change history.

## Features

- **Job Fetching**: Pulls active and expired LinkedIn job postings from RapidAPI
- **SQLite Storage**: Persists all job data locally with full original API responses
- **Automatic Sync**: APScheduler runs incremental sync every hour (configurable)
- **Change Tracking**: Every creation, update, and expiration is logged in a history table
- **REST API**: Browse jobs, view details, inspect change history
- **Swagger Docs**: Auto-generated OpenAPI documentation at `/docs`

## Prerequisites

- Python 3.11+
- A RapidAPI account with a subscription to the [LinkedIn Job Search API](https://rapidapi.com/fantastic-jobs-fantastic-jobs-default/api/linkedin-job-search-api)

## Getting Your RapidAPI Key

1. Go to [RapidAPI Hub](https://rapidapi.com/)
2. Create an account or sign in
3. Search for **"LinkedIn Job Search API"** by Fantastic Jobs
4. Subscribe to the **Free plan**
5. Copy your API key from the "X-RapidAPI-Key" header shown in the code snippets

## Setup

```bash
# Clone or navigate to the project directory
cd linkedin-job-tracker

# Create a virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your RAPIDAPI_KEY
```

## Running

```bash
uvicorn app.main:app --reload
```

The app will be available at `http://127.0.0.1:8000`.

**Swagger UI docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## API Endpoints

### Health

```bash
curl http://127.0.0.1:8000/health
```

### Seed Sync (initial population)

```bash
curl -X POST http://127.0.0.1:8000/sync/seed \
  -H "Content-Type: application/json" \
  -d '{"title": "software engineer", "location": "United States"}'
```

> **Note on `time_frame`**: The underlying API **requires** a `time_frame` parameter on every
> request to `/active-jb`. The seed endpoint defaults to `7d` (configurable via the
> `SEED_TIME_FRAME` env var). You can override it per request:
>
> ```bash
> curl -X POST http://127.0.0.1:8000/sync/seed \
>   -H "Content-Type: application/json" \
>   -d '{"title": "software engineer", "location": "United States", "time_frame": "6m"}'
> ```
>
> **Valid `time_frame` values:**
> - Active jobs (`/active-jb`): `1h`, `24h`, `7d`, `6m`
> - Expired jobs (`/expired-jb`): `1h`, `1d`, `1m`, `6m`
>
> **Swagger UI tip**: If Swagger shows `"string"` as a placeholder value for optional fields,
> clear them or set to `null` before submitting — sending the literal text `"string"` will
> produce unexpected results.

### Manual Incremental Sync

```bash
curl -X POST http://127.0.0.1:8000/sync/run
```

### List Jobs

```bash
# All active jobs
curl "http://127.0.0.1:8000/jobs?status=active&limit=20"

# Filter by title
curl "http://127.0.0.1:8000/jobs?title=python&status=active"

# Filter by organization
curl "http://127.0.0.1:8000/jobs?organization=google"
```

### Get Job Detail

```bash
curl http://127.0.0.1:8000/jobs/{job_id}
```

### Get Job History

```bash
curl http://127.0.0.1:8000/jobs/{job_id}/history
```

## Sync Strategy

1. **Seed Once**: Call `POST /sync/seed` with your search criteria to do an initial full pull of all matching active jobs.
2. **Automatic Hourly Sync**: Once the app is running, APScheduler triggers an incremental sync every hour (configurable via `SYNC_INTERVAL_MINUTES`):
   - Fetches active jobs posted in the last hour → inserts new ones, detects and logs field changes on existing ones
   - Fetches expired jobs from the last hour → marks them as `inactive` in the DB
3. **Manual Trigger**: Call `POST /sync/run` at any time to trigger an incremental sync immediately.

All changes (created, updated, expired) are recorded in the `job_history` table with timestamps, enabling full audit trail of how job postings evolve over time.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `RAPIDAPI_KEY` | (required) | Your RapidAPI subscription key |
| `RAPIDAPI_HOST` | `linkedin-job-search-api.p.rapidapi.com` | API host |
| `DATABASE_URL` | `sqlite:///./data/jobs.db` | SQLite database path |
| `SYNC_INTERVAL_MINUTES` | `60` | How often the scheduler runs |
| `SEARCH_TITLE` | | Job title filter for automatic sync |
| `SEARCH_LOCATION` | | Location filter for automatic sync |
| `SEARCH_ORGANIZATION_SLUG` | | Organization filter for automatic sync |
| `SEED_TIME_FRAME` | `7d` | How far back to look when seeding (1h, 24h, 7d, 6m) |

## Project Structure

```
app/
├── __init__.py
├── main.py                    # FastAPI app + lifespan (scheduler start/stop)
├── config.py                  # Environment configuration
├── db.py                      # SQLAlchemy engine & session
├── models.py                  # Job and JobHistory ORM models
├── schemas.py                 # Pydantic response models
├── fantastic_jobs_client.py   # RapidAPI client with retry logic
├── sync_service.py            # Seed + incremental sync logic
├── scheduler.py               # APScheduler configuration
└── routes/
    ├── __init__.py
    ├── jobs.py                # /jobs endpoints
    ├── sync.py                # /sync endpoints
    └── health.py              # /health endpoint
```

## License

MIT
