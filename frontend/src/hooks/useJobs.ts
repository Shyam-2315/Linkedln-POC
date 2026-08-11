import { useState, useEffect, useCallback } from 'react';
import { fetchJobs } from '../services/api';
import type { JobListItem, JobFilters } from '../types/job';

const PAGE_SIZE = 20;

interface UseJobsResult {
  jobs: JobListItem[];
  total: number;
  loading: boolean;
  error: string | null;
  page: number;
  totalPages: number;
  setPage: (page: number) => void;
  refresh: () => void;
}

export function useJobs(filters: JobFilters): UseJobsResult {
  const [jobs, setJobs] = useState<JobListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * PAGE_SIZE;
      const data = await fetchJobs({
        title: filters.title || undefined,
        location: filters.location || undefined,
        status: filters.status || undefined,
        organization: filters.organization || undefined,
        work_arrangement: filters.work_arrangement || undefined,
        employment_type: filters.employment_type || undefined,
        seniority: filters.seniority || undefined,
        sort_by: filters.sort_by || 'date_posted',
        sort_order: filters.sort_order || 'desc',
        limit: PAGE_SIZE,
        offset,
      });
      setJobs(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch jobs');
      setJobs([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, [
    filters.title, filters.location, filters.status, filters.organization,
    filters.work_arrangement, filters.employment_type, filters.seniority,
    filters.sort_by, filters.sort_order, page,
  ]);

  useEffect(() => {
    load();
  }, [load]);

  // Reset to page 1 when filters change (not page itself)
  useEffect(() => {
    setPage(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    filters.title, filters.location, filters.status, filters.organization,
    filters.work_arrangement, filters.employment_type, filters.seniority,
    filters.sort_by, filters.sort_order,
  ]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return { jobs, total, loading, error, page, totalPages, setPage, refresh: load };
}
