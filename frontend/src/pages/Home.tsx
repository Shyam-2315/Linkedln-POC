import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, TrendingUp } from 'lucide-react';

const popularSearches = [
  'Software Engineer',
  'Python Developer',
  'Frontend Developer',
  'Backend Developer',
  'Data Scientist',
  'Machine Learning Engineer',
  'DevOps',
  'Product Manager',
];

export default function Home() {
  const [title, setTitle] = useState('');
  const navigate = useNavigate();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (title.trim()) {
      navigate(`/jobs?title=${encodeURIComponent(title.trim())}`);
    } else {
      navigate('/jobs');
    }
  };

  const handleQuickSearch = (term: string) => {
    navigate(`/jobs?title=${encodeURIComponent(term)}`);
  };

  return (
    <div className="mx-auto max-w-7xl px-4">
      {/* Hero */}
      <section className="py-20 text-center">
        <h1 className="text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">
          Find Your Next Opportunity
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-lg text-gray-600">
          Search jobs aggregated from multiple sources. Updated automatically.
        </p>

        <form onSubmit={handleSearch} className="mx-auto mt-8 flex max-w-xl gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Job title, keyword, or company"
              className="w-full rounded-lg border border-gray-300 bg-white py-3 pl-11 pr-4 text-sm text-gray-900 placeholder-gray-400 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <button
            type="submit"
            className="rounded-lg bg-blue-600 px-6 py-3 text-sm font-medium text-white shadow-sm hover:bg-blue-700 transition-colors"
          >
            Search Jobs
          </button>
        </form>
      </section>

      {/* Popular Searches */}
      <section className="pb-16">
        <div className="flex items-center gap-2 mb-4">
          <TrendingUp className="h-4 w-4 text-gray-500" />
          <h2 className="text-sm font-medium text-gray-500 uppercase tracking-wide">Popular Searches</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {popularSearches.map((term) => (
            <button
              key={term}
              onClick={() => handleQuickSearch(term)}
              className="rounded-full border border-gray-200 bg-white px-4 py-2 text-sm text-gray-700 hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 transition-colors"
            >
              {term}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
