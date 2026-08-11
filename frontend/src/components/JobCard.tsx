import { Link } from 'react-router-dom';
import { MapPin, Globe, Briefcase, Clock, Bookmark } from 'lucide-react';
import type { JobListItem } from '../types/job';
import { formatRelativeDate } from '../utils/date';

interface Props {
  job: JobListItem;
  isSaved: boolean;
  onToggleSave: () => void;
}

export default function JobCard({ job, isSaved, onToggleSave }: Props) {
  return (
    <div className="group rounded-lg border border-gray-200 bg-white p-5 hover:border-blue-200 hover:shadow-sm transition-all">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <Link
            to={`/jobs/${encodeURIComponent(job.job_id)}`}
            className="text-base font-semibold text-gray-900 hover:text-blue-600 transition-colors line-clamp-1"
          >
            {job.title || 'Untitled Position'}
          </Link>
          <p className="mt-0.5 text-sm text-gray-600 line-clamp-1">
            {job.organization || 'Unknown Company'}
          </p>
        </div>
        <button
          onClick={(e) => { e.preventDefault(); onToggleSave(); }}
          className={`shrink-0 rounded-md p-1.5 transition-colors ${
            isSaved
              ? 'text-blue-600 bg-blue-50 hover:bg-blue-100'
              : 'text-gray-400 hover:text-blue-600 hover:bg-gray-100'
          }`}
          aria-label={isSaved ? 'Unsave job' : 'Save job'}
        >
          <Bookmark className="h-4 w-4" fill={isSaved ? 'currentColor' : 'none'} />
        </button>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-gray-500">
        {job.location && (
          <span className="flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {job.location}
          </span>
        )}
        {job.work_arrangement && (
          <span className="flex items-center gap-1">
            <Globe className="h-3.5 w-3.5" />
            {job.work_arrangement}
          </span>
        )}
        {job.employment_type && (
          <span className="flex items-center gap-1">
            <Briefcase className="h-3.5 w-3.5" />
            {job.employment_type}
          </span>
        )}
      </div>

      {/* Badges */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {job.seniority && (
          <span className="inline-flex items-center rounded-full bg-purple-50 px-2.5 py-0.5 text-xs font-medium text-purple-700">
            {job.seniority}
          </span>
        )}
        {job.work_arrangement && (
          <span className="inline-flex items-center rounded-full bg-green-50 px-2.5 py-0.5 text-xs font-medium text-green-700">
            {job.work_arrangement}
          </span>
        )}
        {job.employment_type && (
          <span className="inline-flex items-center rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700">
            {job.employment_type}
          </span>
        )}
      </div>

      <div className="mt-3 flex items-center justify-between">
        <span className="flex items-center gap-1 text-xs text-gray-400">
          <Clock className="h-3.5 w-3.5" />
          {job.date_posted ? formatRelativeDate(job.date_posted) : 'Recently'}
        </span>
        <Link
          to={`/jobs/${encodeURIComponent(job.job_id)}`}
          className="text-xs font-medium text-blue-600 hover:text-blue-800 transition-colors opacity-0 group-hover:opacity-100"
        >
          View Details →
        </Link>
      </div>
    </div>
  );
}
