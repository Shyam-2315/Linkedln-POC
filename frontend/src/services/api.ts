/**
 * Centralized API client for the FastAPI backend.
 * All API calls go through this module.
 */

import type { PaginatedJobsResponse, JobDetail, JobHistoryItem, SeedSyncResponse, HealthResponse } from '../types/job';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    let message: string;
    if (typeof body === 'object' && body !== null) {
      if ('detail' in body) message = String((body as { detail: string }).detail);
      else if ('message' in body) message = String((body as { message: string }).message);
      else if ('error' in body) message = String((body as { error: string }).error);
      else message = `Request failed (${status})`;
    } else if (typeof body === 'string' && body.length < 200) {
      message = body;
    } else {
      message = `Request failed (${status})`;
    }
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${BASE_URL}${path}`;

  let res: Response;
  try {
    res = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
  } catch {
    throw new ApiError(0, 'Unable to connect to the server. Check that the backend is running.');
  }

  if (!res.ok) {
    let body: unknown;
    try {
      body = await res.json();
    } catch {
      body = await res.text();
    }
    throw new ApiError(res.status, body);
  }

  return res.json() as Promise<T>;
}

/** Fetch paginated job list with all server-side filters */
export async function fetchJobs(params: {
  title?: string;
  location?: string;
  status?: string;
  organization?: string;
  work_arrangement?: string;
  employment_type?: string;
  seniority?: string;
  sort_by?: string;
  sort_order?: string;
  limit?: number;
  offset?: number;
}): Promise<PaginatedJobsResponse> {
  const sp = new URLSearchParams();
  if (params.title) sp.set('title', params.title);
  if (params.location) sp.set('location', params.location);
  if (params.status) sp.set('status', params.status);
  if (params.organization) sp.set('organization', params.organization);
  if (params.work_arrangement) sp.set('work_arrangement', params.work_arrangement);
  if (params.employment_type) sp.set('employment_type', params.employment_type);
  if (params.seniority) sp.set('seniority', params.seniority);
  if (params.sort_by) sp.set('sort_by', params.sort_by);
  if (params.sort_order) sp.set('sort_order', params.sort_order);
  if (params.limit) sp.set('limit', String(params.limit));
  if (params.offset !== undefined) sp.set('offset', String(params.offset));

  const qs = sp.toString();
  return request<PaginatedJobsResponse>(`/jobs${qs ? `?${qs}` : ''}`);
}

/** Fetch a single job's full details */
export async function fetchJobDetail(jobId: string): Promise<JobDetail> {
  return request<JobDetail>(`/jobs/${encodeURIComponent(jobId)}`);
}

/** Fetch a job's change history */
export async function fetchJobHistory(jobId: string): Promise<JobHistoryItem[]> {
  return request<JobHistoryItem[]>(`/jobs/${encodeURIComponent(jobId)}/history`);
}

/** Get total job count with optional filters */
export async function fetchJobCount(params?: {
  status?: string;
  work_arrangement?: string;
}): Promise<number> {
  const sp = new URLSearchParams();
  if (params?.status) sp.set('status', params.status);
  if (params?.work_arrangement) sp.set('work_arrangement', params.work_arrangement);
  const qs = sp.toString();
  const data = await request<{ count: number }>(`/jobs/count${qs ? `?${qs}` : ''}`);
  return data.count;
}

/** Run seed sync */
export async function runSeedSync(body?: {
  title?: string;
  location?: string;
}): Promise<SeedSyncResponse> {
  return request<SeedSyncResponse>('/sync/seed', {
    method: 'POST',
    body: JSON.stringify(body || {}),
  });
}

/** Health check */
export async function fetchHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/health');
}
