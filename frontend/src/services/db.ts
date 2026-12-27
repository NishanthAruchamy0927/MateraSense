/**
 * Minimal IndexedDB wrapper (no dependency). Stores:
 *  - cache : last known server responses, for offline reads (advisory; may be lost without harm)
 *  - outbox: queued offline operations awaiting sync (must survive refresh/restart)
 *  - meta  : small bookkeeping values (device id, last sync summary, ...)
 *
 * FAIL-CLOSED POLICY: if durable storage is unavailable, full, blocked or erroring, every operation rejects
 * with a StorageUnavailableError. There is deliberately NO in-memory fallback: a volatile queue would let a
 * clinician believe an observation is saved when it would vanish on reload. Callers must surface the error.
 */
const DB_NAME = 'maternasense';
const DB_VERSION = 2;
export type StoreName = 'cache' | 'outbox' | 'meta' | 'observationQueue';
export type StorageFailureKind = 'unsupported' | 'blocked' | 'quota' | 'io';

export class StorageUnavailableError extends Error {
  readonly kind: StorageFailureKind;
  readonly userMessage: string;
  constructor(kind: StorageFailureKind, cause?: unknown) {
    const userMessage = {
      unsupported: 'This browser cannot store data offline (IndexedDB unavailable, e.g. private mode). The change was NOT saved.',
      blocked: 'Offline storage is blocked by the browser. The change was NOT saved.',
      quota: 'Offline storage is full. The change was NOT saved. Free browser storage or sync pending items, then retry.',
      io: 'Offline storage failed. The change was NOT saved.',
    }[kind];
    super(userMessage);
    this.name = 'StorageUnavailableError';
    this.kind = kind;
    this.userMessage = userMessage;
    (this as { cause?: unknown }).cause = cause;
  }
}

function classify(err: unknown): StorageUnavailableError {
  if (err instanceof StorageUnavailableError) return err;
  const name = (err as { name?: string } | null)?.name ?? '';
  if (name === 'QuotaExceededError') return new StorageUnavailableError('quota', err);
  if (name === 'SecurityError' || name === 'InvalidStateError') return new StorageUnavailableError('blocked', err);
  return new StorageUnavailableError('io', err);
}

let dbPromise: Promise<IDBDatabase> | null = null;
let dbHandle: IDBDatabase | null = null;

function open(): Promise<IDBDatabase> {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise<IDBDatabase>((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new StorageUnavailableError('unsupported'));
      return;
    }
    let req: IDBOpenDBRequest;
    try {
      req = indexedDB.open(DB_NAME, DB_VERSION);
    } catch (e) {
      reject(classify(e));
      return;
    }
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains('cache')) db.createObjectStore('cache', { keyPath: 'key' });
      if (!db.objectStoreNames.contains('outbox')) db.createObjectStore('outbox', { keyPath: 'key' });
      if (!db.objectStoreNames.contains('meta')) db.createObjectStore('meta', { keyPath: 'key' });
      if (!db.objectStoreNames.contains('observationQueue')) db.createObjectStore('observationQueue', { keyPath: 'key' });
    };
    req.onsuccess = () => {
      const db = req.result;
      dbHandle = db;
      db.onversionchange = () => {
        db.close();
        dbPromise = null;
      };
      resolve(db);
    };
    req.onerror = () => reject(classify(req.error));
    req.onblocked = () => reject(new StorageUnavailableError('blocked'));
  }).catch((e) => {
    dbPromise = null; // allow a later retry (e.g. after the user frees space or leaves private mode)
    throw classify(e);
  });
  return dbPromise;
}

/** Resolves with the request result only after the enclosing transaction has COMMITTED durably. */
async function run<T>(store: StoreName, mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest | null): Promise<T> {
  const db = await open();
  return new Promise<T>((resolve, reject) => {
    let tx: IDBTransaction;
    let result: unknown;
    try {
      tx = db.transaction(store, mode);
      const req = fn(tx.objectStore(store));
      if (req) req.onsuccess = () => (result = req.result);
    } catch (e) {
      reject(classify(e));
      return;
    }
    tx.oncomplete = () => resolve(result as T);
    tx.onerror = () => reject(classify(tx.error));
    tx.onabort = () => reject(classify(tx.error));
  });
}

export const idbGet = <T>(store: StoreName, key: string): Promise<T | undefined> =>
  run<T | undefined>(store, 'readonly', (s) => s.get(key));
export const idbAll = <T>(store: StoreName): Promise<T[]> => run<T[]>(store, 'readonly', (s) => s.getAll());
export const idbPut = async (store: StoreName, value: { key: string }): Promise<void> => {
  await run<unknown>(store, 'readwrite', (s) => s.put(value));
};
export const idbPutMany = async (entries: Array<{ store: StoreName; value: { key: string } }>): Promise<void> => {
  const db = await open();
  await new Promise<void>((resolve, reject) => {
    const stores = [...new Set(entries.map((entry) => entry.store))];
    let tx: IDBTransaction;
    try {
      tx = db.transaction(stores, 'readwrite');
      for (const entry of entries) tx.objectStore(entry.store).put(entry.value);
    } catch (e) {
      reject(classify(e));
      return;
    }
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(classify(tx.error));
    tx.onabort = () => reject(classify(tx.error));
  });
};
export const idbDelete = async (store: StoreName, key: string): Promise<void> => {
  await run<unknown>(store, 'readwrite', (s) => s.delete(key));
};

export const idbDeleteMany = async (entries: Array<{ store: StoreName; key: string }>): Promise<void> => {
  const db = await open();
  await new Promise<void>((resolve, reject) => {
    const stores = [...new Set(entries.map((entry) => entry.store))];
    let tx: IDBTransaction;
    try {
      tx = db.transaction(stores, 'readwrite');
      for (const entry of entries) tx.objectStore(entry.store).delete(entry.key);
    } catch (e) {
      reject(classify(e));
      return;
    }
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(classify(tx.error));
    tx.onabort = () => reject(classify(tx.error));
  });
};
export const idbPutAndDelete = async (
  putEntry: { store: StoreName; value: { key: string } },
  deleteEntry: { store: StoreName; key: string },
): Promise<void> => {
  const db = await open();
  await new Promise<void>((resolve, reject) => {
    let tx: IDBTransaction;
    try {
      tx = db.transaction([...new Set([putEntry.store, deleteEntry.store])], 'readwrite');
      tx.objectStore(putEntry.store).put(putEntry.value);
      tx.objectStore(deleteEntry.store).delete(deleteEntry.key);
    } catch (e) {
      reject(classify(e));
      return;
    }
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(classify(tx.error));
    tx.onabort = () => reject(classify(tx.error));
  });
};
export const idbClear = async (store: StoreName): Promise<void> => {
  await run<unknown>(store, 'readwrite', (s) => s.clear());
};

/** Health probe used by the UI banner: can we durably read and write right now? */
export async function probeStorage(): Promise<{ ok: true } | { ok: false; error: StorageUnavailableError }> {
  try {
    const probeRow: { key: string; at: number } = { key: 'storage_probe', at: Date.now() };
    await idbPut('meta', probeRow);
    await idbGet('meta', 'storage_probe');
    return { ok: true };
  } catch (e) {
    return { ok: false, error: classify(e) };
  }
}

export async function storageEstimate(): Promise<{ usage?: number; quota?: number; persisted?: boolean; mode: string }> {
  const probe = await probeStorage();
  const out: { usage?: number; quota?: number; persisted?: boolean; mode: string } = { mode: probe.ok ? 'indexeddb' : `unavailable (${probe.error.kind})` };
  try {
    if (navigator.storage?.estimate) {
      const e = await navigator.storage.estimate();
      out.usage = e.usage;
      out.quota = e.quota;
    }
    if (navigator.storage?.persisted) out.persisted = await navigator.storage.persisted();
  } catch {
    /* ignore */
  }
  return out;
}
export async function requestPersistentStorage(): Promise<boolean> {
  try {
    return (await navigator.storage?.persist?.()) ?? false;
  } catch {
    return false;
  }
}

/** Test hook: forget the cached connection (lets tests simulate a browser restart). */
export function __resetConnectionForTests(): void {
  try {
    dbHandle?.close();
  } catch {
    /* already closed */
  }
  dbHandle = null;
  dbPromise = null;
}
