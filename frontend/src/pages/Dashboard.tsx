import { useEffect, useState } from 'react';
import { fetchJobCount, fetchHealth, runSeedSync } from '../services/api';
import { useSavedJobs } from '../hooks/useSavedJobs';
import { Briefcase, Globe, Building2, Bookmark, RefreshCw, Activity } from 'lucide-react';
import type { HealthResponse, SeedSyncResponse } from '../types/job';

interface Stats {
  total: number;
  remote: number;
  active: number;
}

export default function Dashboard() {
  const { savedIds } = useSavedJobs();
  const [stats, setStats] = useState<Stats>({ total: 0, remote: 0, active: 0 });
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState<SeedSyncResponse | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetchJobCount(),
      fetchJobCount({ work_arrangement: 'remote' }),
      fetchJobCount({ status: 'active' }),
      fetchHealth(),
    ])
      .then(([total, remote, active, h]) => {
        setStats({ total, remote, active });
        setHealth(h);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [syncResult]);

  const handleSync = async () => {
    setSyncing(true);
    setSyncError(null);
    setSyncResult(null);
    try {
      const result = await runSeedSync({ title: 'Software Engineer' });
      setSyncResult(result);
    } catch (err) {
      setSyncError(err instanceof Error ? err.message : 'Sync failed');
    } finally {
      setSyncing(false);
    }
  };

  const statCards = [
    { label: 'Total Jobs', value: stats.total, icon: Briefcase, color: 'text-blue-600 bg-blue-50' },
    { label: 'Remote', value: stats.remote, icon: Globe, color: 'text-green-600 bg-green-50' },
    { label: 'Active', value: stats.active, icon: Building2, color: 'text-purple-600 bg-purple-50' },
    { label: 'Saved', value: savedIds.length, icon: Bookmark, color: 'text-orange-600 bg-orange-50' },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8">
      <h1 className="text-xl font-bold text-gray-900 mb-6">Dashboard</h1>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {statCards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="rounded-lg border border-gray-200 bg-white p-5">
            <div className="flex items-center gap-3">
              <div className={`rounded-lg p-2.5 ${color}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">
                  {loading ? '—' : value}
                </p>
                <p className="text-xs text-gray-500">{label}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Sync control */}
      <div className="rounded-lg border border-gray-200 bg-white p-6 mb-6">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="h-5 w-5 text-gray-400" />
          <h2 className="text-lg font-semibold text-gray-900">Data Sync</h2>
          <span className="ml-2 rounded-full bg-yellow-100 px-2 py-0.5 text-xs font-medium text-yellow-800">
            Development
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm mb-4">
          <div>
            <p className="text-gray-500">Provider</p>
            <p className="font-medium text-gray-900">Arbeitnow</p>
          </div>
          <div>
            <p className="text-gray-500">Scheduler</p>
            <p className="font-medium text-gray-900">
              {health?.scheduler_running ? 'Running' : 'Disabled'}
            </p>
          </div>
          <div>
            <p className="text-gray-500">Backend</p>
            <p className="font-medium text-gray-900">
              {health?.status === 'ok' ? '✓ Connected' : '✗ Unavailable'}
            </p>
          </div>
        </div>

        <button
          onClick={handleSync}
          disabled={syncing}
          className="inline-flex items-center gap-2 rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <RefreshCw className={`h-4 w-4 ${syncing ? 'animate-spin' : ''}`} />
          {syncing ? 'Syncing...' : 'Run Sync'}
        </button>

        {syncResult && (
          <div className="mt-4 rounded-md bg-green-50 border border-green-200 p-3 text-sm text-green-800">
            Sync complete — Fetched: {syncResult.jobs_fetched}, Created: {syncResult.jobs_created}
          </div>
        )}
        {syncError && (
          <div className="mt-4 rounded-md bg-red-50 border border-red-200 p-3 text-sm text-red-800">
            {syncError}
          </div>
        )}
      </div>
    </div>
  );
}
