import type { JobFilters } from '../types/job';

interface Props {
  filters: JobFilters;
  onChange: (filters: JobFilters) => void;
}

const WORK_ARRANGEMENTS = ['remote', 'hybrid', 'on-site'];
const EMPLOYMENT_TYPES = ['Full-Time', 'Part-Time', 'Contract', 'Internship'];
const SENIORITY_LEVELS = ['Junior', 'Mid', 'Senior', 'Lead', 'Manager'];

export default function FilterSidebar({ filters, onChange }: Props) {
  const handleCheck = (key: keyof JobFilters, value: string) => {
    const current = filters[key];
    onChange({ ...filters, [key]: current === value ? '' : value });
  };

  return (
    <aside className="w-full lg:w-56 shrink-0 space-y-5">
      {/* Location text filter */}
      <div>
        <label
          htmlFor="filter-location"
          className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2 block"
        >
          Location
        </label>
        <input
          id="filter-location"
          type="text"
          value={filters.location}
          onChange={(e) => onChange({ ...filters, location: e.target.value })}
          placeholder="e.g. Berlin, Remote"
          className="w-full rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">
          Work Arrangement
        </h3>
        <div className="space-y-1.5">
          {WORK_ARRANGEMENTS.map((item) => (
            <label key={item} className="flex items-center gap-2 cursor-pointer text-sm text-gray-700">
              <input
                type="checkbox"
                checked={filters.work_arrangement === item}
                onChange={() => handleCheck('work_arrangement', item)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              {item.charAt(0).toUpperCase() + item.slice(1)}
            </label>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">
          Employment Type
        </h3>
        <div className="space-y-1.5">
          {EMPLOYMENT_TYPES.map((item) => (
            <label key={item} className="flex items-center gap-2 cursor-pointer text-sm text-gray-700">
              <input
                type="checkbox"
                checked={filters.employment_type === item}
                onChange={() => handleCheck('employment_type', item)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              {item}
            </label>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">
          Seniority
        </h3>
        <div className="space-y-1.5">
          {SENIORITY_LEVELS.map((item) => (
            <label key={item} className="flex items-center gap-2 cursor-pointer text-sm text-gray-700">
              <input
                type="checkbox"
                checked={filters.seniority === item}
                onChange={() => handleCheck('seniority', item)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              {item}
            </label>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">
          Status
        </h3>
        <div className="space-y-1.5">
          {['active', 'inactive'].map((item) => (
            <label key={item} className="flex items-center gap-2 cursor-pointer text-sm text-gray-700">
              <input
                type="checkbox"
                checked={filters.status === item}
                onChange={() => handleCheck('status', item)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              {item.charAt(0).toUpperCase() + item.slice(1)}
            </label>
          ))}
        </div>
      </div>
    </aside>
  );
}
