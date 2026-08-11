import { Search } from 'lucide-react';

interface Props {
  onClear?: () => void;
}

export default function EmptyState({ onClear }: Props) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <Search className="h-12 w-12 text-gray-300 mb-4" />
      <h3 className="text-lg font-medium text-gray-900 mb-1">No jobs found</h3>
      <p className="text-sm text-gray-500 mb-4 max-w-md">
        Try a different job title, a broader location, or remove some filters.
      </p>
      {onClear && (
        <button
          onClick={onClear}
          className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
        >
          Clear Filters
        </button>
      )}
    </div>
  );
}
