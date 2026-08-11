import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import SearchBar from '../components/SearchBar';
import FilterSidebar from '../components/FilterSidebar';
import JobCard from '../components/JobCard';
import Pagination from '../components/Pagination';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';
import { useJobs } from '../hooks/useJobs';
import { useSavedJobs } from '../hooks/useSavedJobs';
import type { JobFilters } from '../types/job';

const DEFAULT_FILTERS: JobFilters = {
  title: '',
  location: '',
  status: 'active',
  organization: '',
  work_arrangement: '',
  employment_type: '',
  seniority: '',
  sort_by: 'date_posted',
  sort_order: 'desc',
};

export default function Jobs() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTitle = searchParams.get('title') || '';

  const [filters, setFilters] = useState<JobFilters>({
    ...DEFAULT_FILTERS,
    title: initialTitle,
  });

  // All filtering is now server-side
  const { jobs, total, loading, error, page, totalPages, setPage, refresh } = useJobs(filters);
  const { isSaved, toggleSave } = useSavedJobs();

  // Sync search to URL
  useEffect(() => {
    const params: Record<string, string> = {};
    if (filters.title) params.title = filters.title;
    setSearchParams(params, { replace: true });
  }, [filters.title, setSearchParams]);

  const handleSearch = (query: string) => {
    setFilters((f) => ({ ...f, title: query }));
  };

  const handleClearFilters = () => {
    setFilters(DEFAULT_FILTERS);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-6">
      {/* Search */}
      <div className="mb-6">
        <SearchBar
          initialValue={filters.title}
          placeholder="Search by job title..."
          onSearch={handleSearch}
        />
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        {/* Filters */}
        <FilterSidebar filters={filters} onChange={setFilters} />

        {/* Job list */}
        <main className="flex-1 min-w-0">
          {!loading && !error && (
            <p className="mb-4 text-sm text-gray-500">
              {total} job{total !== 1 ? 's' : ''} found
            </p>
          )}

          {loading && <LoadingState />}
          {error && <ErrorState message={error} onRetry={refresh} />}
          {!loading && !error && jobs.length === 0 && (
            <EmptyState onClear={handleClearFilters} />
          )}

          {!loading && !error && jobs.length > 0 && (
            <div className="grid gap-4">
              {jobs.map((job) => (
                <JobCard
                  key={job.job_id}
                  job={job}
                  isSaved={isSaved(job.job_id)}
                  onToggleSave={() => toggleSave(job.job_id)}
                />
              ))}
            </div>
          )}

          {!loading && !error && total > 0 && (
            <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
          )}
        </main>
      </div>
    </div>
  );
}
