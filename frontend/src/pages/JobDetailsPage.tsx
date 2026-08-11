import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, MapPin, Globe, Briefcase, Calendar, Building2, ExternalLink, Bookmark } from 'lucide-react';
import { fetchJobDetail } from '../services/api';
import { useSavedJobs } from '../hooks/useSavedJobs';
import { formatDate } from '../utils/date';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';
import type { JobDetail } from '../types/job';

export default function JobDetailsPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const [job, setJob] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { isSaved, toggleSave } = useSavedJobs();

  useEffect(() => {
    if (!jobId) return;
    setLoading(true);
    setError(null);
    fetchJobDetail(jobId)
      .then(setJob)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load job'))
      .finally(() => setLoading(false));
  }, [jobId]);

  if (loading) return <div className="mx-auto max-w-4xl px-4 py-8"><LoadingState count={1} /></div>;
  if (error) return <div className="mx-auto max-w-4xl px-4 py-8"><ErrorState message={error} /></div>;
  if (!job) return null;

  const originalUrl = job.raw_json?.url as string | undefined;
  const tags = (job.raw_json?.tags as string[]) || [];

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      {/* Back */}
      <Link
        to="/jobs"
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 mb-6 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Jobs
      </Link>

      {/* Header */}
      <div className="rounded-lg border border-gray-200 bg-white p-6 mb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{job.title || 'Untitled Position'}</h1>
            <p className="mt-1 text-lg text-gray-600">{job.organization || 'Unknown Company'}</p>
          </div>
          <button
            onClick={() => toggleSave(job.job_id)}
            className={`shrink-0 rounded-md p-2 transition-colors ${
              isSaved(job.job_id)
                ? 'text-blue-600 bg-blue-50 hover:bg-blue-100'
                : 'text-gray-400 hover:text-blue-600 hover:bg-gray-100'
            }`}
            aria-label={isSaved(job.job_id) ? 'Unsave' : 'Save'}
          >
            <Bookmark className="h-5 w-5" fill={isSaved(job.job_id) ? 'currentColor' : 'none'} />
          </button>
        </div>

        {/* Meta */}
        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-gray-600">
          {job.location && (
            <span className="flex items-center gap-1.5">
              <MapPin className="h-4 w-4 text-gray-400" />{job.location}
            </span>
          )}
          {job.work_arrangement && (
            <span className="flex items-center gap-1.5">
              <Globe className="h-4 w-4 text-gray-400" />{job.work_arrangement}
            </span>
          )}
          {job.employment_type && (
            <span className="flex items-center gap-1.5">
              <Briefcase className="h-4 w-4 text-gray-400" />{job.employment_type}
            </span>
          )}
          {job.date_posted && (
            <span className="flex items-center gap-1.5">
              <Calendar className="h-4 w-4 text-gray-400" />{formatDate(job.date_posted)}
            </span>
          )}
        </div>

        {/* Actions */}
        {originalUrl && (
          <div className="mt-5">
            <a
              href={originalUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 transition-colors"
            >
              View Original Job
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
        )}
      </div>

      {/* Description */}
      {job.description && (
        <div className="rounded-lg border border-gray-200 bg-white p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Job Description</h2>
          <div
            className="prose prose-sm max-w-none text-gray-700"
            dangerouslySetInnerHTML={{ __html: job.description }}
          />
        </div>
      )}

      {/* Info table */}
      <div className="rounded-lg border border-gray-200 bg-white p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Job Information</h2>
        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div>
            <dt className="text-gray-500 flex items-center gap-1.5"><Building2 className="h-4 w-4" />Company</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.organization || '—'}</dd>
          </div>
          <div>
            <dt className="text-gray-500 flex items-center gap-1.5"><MapPin className="h-4 w-4" />Location</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.location || '—'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Employment Type</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.employment_type || '—'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Work Arrangement</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.work_arrangement || '—'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Seniority</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.seniority || '—'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Status</dt>
            <dd className="mt-0.5 font-medium text-gray-900">{job.status}</dd>
          </div>
        </dl>
      </div>

      {/* Tags */}
      {tags.length > 0 && (
        <div className="rounded-lg border border-gray-200 bg-white p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Tags</h2>
          <div className="flex flex-wrap gap-2">
            {tags.map((tag) => (
              <span
                key={tag}
                className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium text-gray-700"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
