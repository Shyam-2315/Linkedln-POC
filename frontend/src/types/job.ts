/** Matches the FastAPI JobListItem schema */
export interface JobListItem {
  job_id: string;
  title: string | null;
  organization: string | null;
  location: string | null;
  seniority: string | null;
  employment_type: string | null;
  work_arrangement: string | null;
  salary_raw: string | null;
  status: string;
  date_posted: string | null;
  first_seen_at: string;
  last_seen_at: string;
}

/** Paginated response from GET /jobs */
export interface PaginatedJobsResponse {
  items: JobListItem[];
  total: number;
  limit: number;
  offset: number;
}

/** Matches the FastAPI JobDetail schema */
export interface JobDetail extends JobListItem {
  description: string | null;
  raw_json: Record<string, unknown> | null;
}

/** Matches the FastAPI JobHistoryItem schema */
export interface JobHistoryItem {
  id: number;
  job_id: string;
  event_type: string;
  changed_field: string | null;
  old_value: string | null;
  new_value: string | null;
  event_at: string;
}

/** Matches the FastAPI SeedSyncResponse schema */
export interface SeedSyncResponse {
  jobs_fetched: number;
  jobs_created: number;
}

/** Matches the FastAPI HealthResponse schema */
export interface HealthResponse {
  status: string;
  scheduler_running: boolean;
  rate_limits: Record<string, string | null>;
}

export interface JobFilters {
  title: string;
  location: string;
  status: string;
  organization: string;
  work_arrangement: string;
  employment_type: string;
  seniority: string;
  sort_by: string;
  sort_order: 'asc' | 'desc';
}
