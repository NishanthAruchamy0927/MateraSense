import { idbAll, idbClear, idbGet, idbPut } from './db';
import { oldestAndNewestTimestamp } from '../utils/formatters';

/** Last-known server responses, persisted in IndexedDB for offline reads. */
export interface CacheEntry<T> {
  key: string;
  savedAt: string;
  data: T;
}

/** The cache is advisory: a failed write is reported to the console and never blocks the user's action. */
export async function setCachedData<T>(key: string, data: T): Promise<void> {
  try {
    const entry: CacheEntry<T> = { key, savedAt: new Date().toISOString(), data };
    await idbPut('cache', entry);
  } catch (err) {
    console.warn('Offline cache write failed (data not cached):', err);
  }
}

export async function getCachedData<T>(key: string): Promise<{ savedAt: string; data: T } | null> {
  try {
    const row = await idbGet<CacheEntry<T>>('cache', key);
    return row ? { savedAt: row.savedAt, data: row.data } : null;
  } catch {
    return null; // storage unavailable: behaves as a cache miss; the UI already handles that explicitly
  }
}

export async function cacheSummary(): Promise<{ entries: number; oldest: string | null; newest: string | null }> {
  let rows: CacheEntry<unknown>[] = [];
  try {
    rows = await idbAll<CacheEntry<unknown>>('cache');
  } catch {
    rows = [];
  }
  const { oldest, newest } = oldestAndNewestTimestamp(rows.map((r) => r.savedAt));
  return { entries: rows.length, oldest, newest };
}

/** Clears cached server responses only. The outbox (unsynced work) is never cleared here. */
export async function clearAllCachedData(): Promise<void> {
  try {
    await idbClear('cache');
  } catch (err) {
    console.warn('Could not clear offline cache:', err);
  }
}
