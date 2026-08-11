import { useEffect, useState } from 'react';
import { useSavedJobs } from '../hooks/useSavedJobs';
import { fetchJobDetail } from '../services/api';
import JobCard from '../components/JobCard';
import LoadingState from '../components/LoadingState';
import type { JobListItem } from '../types/job';
import { Bookmark } from 'lucide-react';

export default function SavedJobs() {
  const { savedIds, isSaved, toggleSave } = useSavedJobs();
  const [jobs, setJobs] = useState<JobListItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (savedIds.length === 0) {
      setJobs([]);
      setLoading(false);
      return;
    }

    setLoading(true);

    // Fetch each saved job individually, handling missing jobs gracefully
    Promise.allSettled(savedIds.map((id) => fetchJobDetail(id)))
      .then((results) => {
        const found: JobListItem[] = [];
        results.forEach((r) => {
          if (r.status === 'fulfilled') {
            found.push(r.value);
          }
          // If rejected (404/etc), job no longer exists — skip it
        });
        setJobs(found);
      })
      .finally(() => setLoading(false));
  }, [savedIds]);

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="flex items-center gap-2 mb-6">
        <Bookmark className="h-5 w-5 text-blue-600" />
        <h1 className="text-xl font-bold text-gray-900">Saved Jobs</h1>
        <span className="text-sm text-gray-500">({savedIds.length})</span>
      </div>

      {loading && <LoadingState count={3} />}

      {!loading && jobs.length === 0 && (
        <div className="text-center py-16">
          <Bookmark className="h-12 w-12 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-1">No saved jobs yet</h3>
          <p className="text-sm text-gray-500">
            Click the bookmark icon on any job to save it for later.
          </p>
        </div>
      )}

      {!loading && jobs.length > 0 && (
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
    </div>
  );
}
