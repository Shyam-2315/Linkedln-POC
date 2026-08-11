import { useState, useCallback, useEffect } from 'react';

const STORAGE_KEY = 'jobfinder_saved_jobs';

function loadSaved(): string[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export function useSavedJobs() {
  const [savedIds, setSavedIds] = useState<string[]>(loadSaved);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(savedIds));
  }, [savedIds]);

  const isSaved = useCallback((jobId: string) => savedIds.includes(jobId), [savedIds]);

  const toggleSave = useCallback((jobId: string) => {
    setSavedIds((prev) =>
      prev.includes(jobId) ? prev.filter((id) => id !== jobId) : [...prev, jobId]
    );
  }, []);

  const clearAll = useCallback(() => setSavedIds([]), []);

  return { savedIds, isSaved, toggleSave, clearAll };
}
