// Stage 4: durability, fail-closed behaviour and sync-client recovery, using a real IndexedDB implementation
// (fake-indexeddb) and a stateful fake server that implements the documented idempotency contract.
import 'fake-indexeddb/auto';
import { IDBFactory } from 'fake-indexeddb';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const store = new Map<string, string>();
vi.stubGlobal('window', { dispatchEvent: () => true, addEventListener: () => undefined, removeEventListener: () => undefined });
vi.stubGlobal('localStorage', {
  getItem: (k: string) => store.get(k) ?? null,
  setItem: (k: string, v: string) => void store.set(k, v),
  removeItem: (k: string) => void store.delete(k),
});

type Mods = {
  db: typeof import('../src/services/db');
  outbox: typeof import('../src/services/outbox');
  sync: typeof import('../src/services/sync');
};
async function load(): Promise<Mods> {
  vi.resetModules();
  return {
    db: await import('../src/services/db'),
    outbox: await import('../src/services/outbox'),
    sync: await import('../src/services/sync'),
  };
}

const obsOp = (n: number) => ({
  op_type: 'observation.create' as const,
  payload: { patient_id: 'p1', fetal_heart_rate: 130 + n },
  label: `obs ${n}`,
  patient_id: 'p1',
  patient_identifier: 'MS-1',
});

/** Stateful fake of POST /sync/batch: receipts make operations idempotent; `records` = committed clinical rows. */
function fakeServer(opts: { failIds?: Set<string>; dropResponseOnce?: boolean; badJsonOnce?: boolean; status?: number; statusHeaders?: Record<string, string>; conflictIds?: Set<string>; rejectIds?: Set<string>; malformedResponse?: (results: Array<Record<string, unknown>>) => unknown } = {}) {
  const receipts = new Map<string, { fingerprint: string; observationId: string }>();
  const records: string[] = [];
  const state = { calls: 0, drop: !!opts.dropResponseOnce, badJson: !!opts.badJsonOnce };
  const fn = vi.fn(async (_url: string, init: { body: string; signal?: AbortSignal }) => {
    state.calls++;
    if (opts.status) return new Response('{}', { status: opts.status, headers: opts.statusHeaders });
    const { operations } = JSON.parse(init.body) as { operations: Array<{ client_op_id: string; op_type: string; payload_version: number; payload: Record<string, unknown> }> };
    const results: Array<Record<string, unknown>> = operations.map((operation) => {
      const { client_op_id: id } = operation;
      const fingerprint = JSON.stringify(operation);
      const existing = receipts.get(id);
      if (existing) {
        if (existing.fingerprint !== fingerprint) return { client_op_id: id, status: 'conflict', payload_mismatch: true, detail: 'changed payload' };
        return { client_op_id: id, status: 'duplicate', original_status: 'applied', observation_id: existing.observationId, received_at: '2026-12-15T00:00:00.000Z' };
      }
      if (opts.failIds?.has(id)) return { client_op_id: id, status: 'retryable_error', detail: 'transient' };
      if (opts.rejectIds?.has(id)) return { client_op_id: id, status: 'rejected', detail: 'invalid' };
      if (opts.conflictIds?.has(id)) return { client_op_id: id, status: 'conflict', detail: 'already resolved' };
      records.push(id);
      const observationId = `observation-${records.length}`;
      receipts.set(id, { fingerprint, observationId });
      return { client_op_id: id, status: 'applied', observation_id: observationId, received_at: '2026-12-15T00:00:00.000Z' };
    });
    if (state.drop) { state.drop = false; throw new TypeError('Failed to fetch'); } // applied, answer lost
    if (state.badJson) { state.badJson = false; return new Response('<html>gateway</html>', { status: 200 }); }
    const response = opts.malformedResponse ? opts.malformedResponse(results) : { server_time: '2026-12-15T00:00:01.000Z', summary: {}, results };
    return new Response(JSON.stringify(response), { status: 200, headers: { 'content-type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fn);
  return { receipts, records, state, fn };
}

let current: IDBFactory;
beforeEach(() => {
  store.clear();
  current = new IDBFactory(); // fresh, isolated in-memory IndexedDB per test
  vi.stubGlobal('indexedDB', current);
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe('durability', () => {
  it('a queued operation survives a simulated browser restart (fresh module state, same database)', async () => {
    const a = await load();
    const op = await a.outbox.enqueue(obsOp(1));
    a.db.__resetConnectionForTests();
    const b = await load(); // new modules == new page load
    const rows = await b.outbox.listOutbox();
    expect(rows.map((r) => r.key)).toEqual([op.key]);
    expect(rows[0].payload).toEqual(obsOp(1).payload);
    expect(rows[0].state).toBe('pending');
  });

  it('enqueue resolves only after the write is committed (visible to an independent connection)', async () => {
    const { outbox } = await load();
    await outbox.enqueue(obsOp(1));
    const raw = await new Promise<number>((res, rej) => {
      const o = indexedDB.open('maternasense');
      o.onsuccess = () => { const q = o.result.transaction('outbox').objectStore('outbox').count(); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); };
    });
    expect(raw).toBe(1);
  });
});

describe('fail-closed storage policy (no volatile fallback)', () => {
  it('IndexedDB unavailable: enqueue rejects explicitly and nothing is held in memory', async () => {
    const real = current;
    vi.stubGlobal('indexedDB', undefined);
    const { outbox, db } = await load();
    await expect(outbox.enqueue(obsOp(1))).rejects.toMatchObject({ name: 'StorageUnavailableError', kind: 'unsupported' });
    await expect(outbox.listOutbox()).rejects.toBeInstanceOf(db.StorageUnavailableError); // does not pretend the queue is empty
    vi.stubGlobal('indexedDB', real);
    db.__resetConnectionForTests();
    expect(await outbox.listOutbox()).toEqual([]); // the rejected op was NOT silently kept in a memory store
  });

  it('quota exhaustion on write: classified as quota, user message says NOT saved, queue unchanged', async () => {
    const { outbox, db } = await load();
    await outbox.enqueue(obsOp(1));
    const spy = vi.spyOn(IDBObjectStore.prototype, 'put').mockImplementation(() => { throw new DOMException('full', 'QuotaExceededError'); });
    const err = await outbox.enqueue(obsOp(2)).catch((e) => e);
    spy.mockRestore();
    expect(err).toBeInstanceOf(db.StorageUnavailableError);
    expect(err.kind).toBe('quota');
    expect(err.userMessage).toMatch(/NOT saved/);
    expect((await outbox.listOutbox()).length).toBe(1);
  });

  it('transaction abort (e.g. quota hit at commit time) rejects instead of resolving', async () => {
    const { db } = await load();
    const orig = IDBObjectStore.prototype.put;
    vi.spyOn(IDBObjectStore.prototype, 'put').mockImplementation(function (this: IDBObjectStore, v: unknown, k?: IDBValidKey) {
      const req = orig.call(this, v, k);
      this.transaction.abort();
      return req;
    });
    await expect(db.idbPut('outbox', { key: 'x' })).rejects.toBeInstanceOf(db.StorageUnavailableError);
    vi.restoreAllMocks();
    expect(await db.idbAll('outbox')).toEqual([]);
  });

  it('probeStorage reports failure instead of throwing', async () => {
    const real = current;
    vi.stubGlobal('indexedDB', undefined);
    const { db } = await load();
    const r = await db.probeStorage();
    expect(r.ok).toBe(false);
    vi.stubGlobal('indexedDB', real);
  });

  it('advisory cache never throws when storage is unavailable', async () => {
    const real = current;
    vi.stubGlobal('indexedDB', undefined);
    vi.resetModules();
    const cache = await import('../src/services/offlineCache');
    await expect(cache.setCachedData('k', { a: 1 })).resolves.toBeUndefined();
    await expect(cache.getCachedData('k')).resolves.toBeNull();
    vi.stubGlobal('indexedDB', real);
  });
});

describe('isolated synthetic observation queue', () => {
  const syntheticPayload = (n = 1) => ({
    patient_id: 'p1',
    is_synthetic: true,
    recorded_at: '2026-12-15T00:00:00Z',
    fetal_heart_rate: 130 + n,
    recorded_by: 'stage37_test',
  });

  it('persists local creation, payload version, synthetic marker and a stable operation ID', async () => {
    const { outbox } = await load();
    const op = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    expect(op.key).toMatch(/^op-/);
    expect(op.payload_version).toBe(1);
    expect(op.synthetic).toBe(true);
    expect(op.locally_created_at).toBeTruthy();
    expect(op.payload.recorded_at).toBe('2026-12-15T00:00:00Z');
    expect((await outbox.listSyntheticObservationQueue())[0].key).toBe(op.key);
  });

  it('queues a correction against the original observation and deduplicates identical submissions', async () => {
    const { outbox } = await load();
    const correction = {
      patient_id: 'p1',
      observation_id: 'observation-original',
      recorded_at: '2026-12-15T00:00:00Z',
      fetal_heart_rate: 131,
      recorded_by: 'stage55_demo',
      correction_reason: 'Transposed digits',
      is_synthetic: true,
    };
    const first = await outbox.enqueueSyntheticCorrection('p1', 'MS-SYN-001', 'observation-original', correction);
    const second = await outbox.enqueueSyntheticCorrection('p1', 'MS-SYN-001', 'observation-original', correction);
    expect(first.op_type).toBe('observation.correct');
    expect(first.payload).toMatchObject({ observation_id: 'observation-original', correction_reason: 'Transposed digits' });
    expect(second.key).toBe(first.key);
    expect(second.duplicatedSubmission).toBe(true);
    expect(await outbox.listOutbox()).toHaveLength(1);
  });

  it('rejects malformed or untraceable offline corrections without writing them', async () => {
    const { outbox } = await load();
    await expect(outbox.enqueueSyntheticCorrection('p1', 'MS-SYN-001', 'observation-original', {
      is_synthetic: true,
      recorded_at: '2026-12-15T00:00:00Z',
      recorded_by: 'stage55_demo',
      fetal_heart_rate: Number.POSITIVE_INFINITY,
      correction_reason: '',
    })).rejects.toBeInstanceOf(outbox.InvalidSyntheticObservationError);
    expect(await outbox.listOutbox()).toHaveLength(0);
  });

  it('survives a simulated reload and remains separate from the advisory cache', async () => {
    let m = await load();
    const op = await m.outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    m.db.__resetConnectionForTests();
    m = await load();
    const queue = await m.outbox.listSyntheticObservationQueue();
    expect(queue.map((row) => row.key)).toEqual([op.key]);
    expect(queue[0].payload).toEqual(op.payload);
  });

  it('deduplicates a repeated identical submission within the local duplicate window', async () => {
    const { outbox } = await load();
    const first = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    const second = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    expect(second.key).toBe(first.key);
    expect(second.duplicatedSubmission).toBe(true);
    expect(await outbox.listSyntheticObservationQueue()).toHaveLength(1);
  });

  it('rejects unsupported payload versions and invalid non-synthetic payloads', async () => {
    const { outbox } = await load();
    await expect(outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 2)).rejects.toBeInstanceOf(outbox.UnsupportedObservationPayloadVersionError);
    await expect(outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', { ...syntheticPayload(), is_synthetic: false }, 1)).rejects.toBeInstanceOf(outbox.InvalidSyntheticObservationError);
    expect(await outbox.listSyntheticObservationQueue()).toHaveLength(0);
  });

  it('stores multiple distinct synthetic observations and preserves failed records', async () => {
    const { outbox } = await load();
    const a = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(1), 1);
    const b = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(2), 1);
    await outbox.updateSyntheticObservationQueue({
      ...(await outbox.listSyntheticObservationQueue()).find((row) => row.key === b.key)!,
      state: 'error', attempts: 1, last_error: 'network simulation',
    });
    expect((await outbox.listSyntheticObservationQueue()).map((row) => row.key).sort()).toEqual([a.key, b.key].sort());
    expect((await outbox.listSyntheticObservationQueue()).find((row) => row.key === b.key)?.state).toBe('error');
  });

  it('corrupt queue records are surfaced without automatic deletion', async () => {
    const { outbox, db } = await load();
    await db.idbPut('observationQueue', { key: 'corrupt-row', payload_version: 99, synthetic: true, payload: null } as unknown as { key: string });
    const rows = await outbox.listSyntheticObservationQueue();
    expect(rows).toHaveLength(1);
    expect(rows[0].state).toBe('corrupt');
    expect(rows[0].last_error).toMatch(/Unreadable|unsupported/);
  });

  it('network failure preserves operation ID and both queue records', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch'); }));
    const summary = await sync.syncOutbox();
    expect(summary.networkError).toBe(true);
    expect((await outbox.listOutbox()).find((row) => row.key === op.key)?.attempts).toBe(1);
    expect((await outbox.listSyntheticObservationQueue()).find((row) => row.key === op.key)?.state).toBe('error');
  });

  it('acknowledgement archives the local observation while a lost answer stays retryable', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1);
    const s = fakeServer({ dropResponseOnce: true });
    await sync.syncOutbox();
    expect((await outbox.listSyntheticObservationQueue()).find((row) => row.key === op.key)?.state).toBe('error');
    const second = await sync.syncOutbox(true);
    expect(second.duplicate).toBe(1);
    expect(s.records).toHaveLength(1);
    expect(await outbox.listSyntheticObservationQueue()).toMatchObject([
      { key: op.key, state: 'acknowledged', server_result: { status: 'duplicate' } },
    ]);
  });

  it('interrupted local write rejects and leaves no queue record', async () => {
    const { outbox, db } = await load();
    const orig = IDBObjectStore.prototype.put;
    vi.spyOn(IDBObjectStore.prototype, 'put').mockImplementation(function (this: IDBObjectStore, v: unknown, k?: IDBValidKey) {
      const req = orig.call(this, v, k);
      this.transaction.abort();
      return req;
    });
    await expect(outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', syntheticPayload(), 1)).rejects.toBeInstanceOf(db.StorageUnavailableError);
    vi.restoreAllMocks();
    expect(await outbox.listSyntheticObservationQueue()).toHaveLength(0);
    expect(await outbox.listOutbox()).toHaveLength(0);
  });
});

describe('sync client recovery', () => {
  it('records a queue-clear synchronization attempt instead of leaving last_sync absent', async () => {
    const { db, sync } = await load();
    const summary = await sync.syncOutbox();
    expect(summary.applied).toBe(0);
    expect(await db.idbGet('meta', 'last_sync')).toMatchObject({
      at: expect.any(String),
      applied: 0,
      duplicate: 0,
      conflict: 0,
      rejected: 0,
      failed: 0,
    });
  });

  it('synchronizes a queued correction using its stable operation ID and stored receipt', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueueSyntheticCorrection('p1', 'MS-SYN-001', 'observation-original', {
      recorded_at: '2026-12-15T00:00:00Z',
      fetal_heart_rate: 131,
      recorded_by: 'stage55_demo',
      correction_reason: 'Transposed digits',
      is_synthetic: true,
    });
    const server = fakeServer();
    const summary = await sync.syncOutbox();
    expect(summary.applied).toBe(1);
    expect(server.records).toEqual([op.key]);
    expect(await outbox.listOutbox()).toEqual([]);
    expect(await outbox.listSyntheticObservationQueue()).toMatchObject([
      { key: op.key, state: 'acknowledged', server_result: { status: 'applied', observation_id: 'observation-1' } },
    ]);
  });

  it('applies queued operations in order and removes them from the outbox', async () => {
    const { outbox, sync } = await load();
    for (const n of [1, 2, 3]) await outbox.enqueue(obsOp(n));
    const s = fakeServer();
    const sum = await sync.syncOutbox();
    expect(sum.applied).toBe(3);
    expect(s.records.length).toBe(3);
    expect(await outbox.listOutbox()).toEqual([]);
  });

  it('network failure keeps every operation, counts the attempt, and loses nothing', async () => {
    const { outbox, sync } = await load();
    await outbox.enqueue(obsOp(1));
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch'); }));
    const sum = await sync.syncOutbox();
    expect(sum.networkError).toBe(true);
    const rows = await outbox.listOutbox();
    expect(rows.length).toBe(1);
    expect(rows[0].attempts).toBe(1);
    expect(rows[0].state).toBe('error');
  });

  it('server applied but the answer was lost: the retry yields duplicate, never a second clinical record', async () => {
    const { outbox, sync } = await load();
    await outbox.enqueue(obsOp(1));
    const s = fakeServer({ dropResponseOnce: true });
    const first = await sync.syncOutbox();
    expect(first.networkError).toBe(true);
    expect(s.records.length).toBe(1);                 // server already committed it
    expect((await outbox.listOutbox()).length).toBe(1); // client cannot know, keeps it
    const second = await sync.syncOutbox(true);
    expect(second.duplicate).toBe(1);
    expect(s.records.length).toBe(1);                 // exactly one clinical record
    expect(await outbox.listOutbox()).toEqual([]);
  });

  it('retries a lost response with the identical operation ID and payload', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    const server = fakeServer({ dropResponseOnce: true });
    await sync.syncOutbox();
    const firstRequest = JSON.parse((server.fn.mock.calls[0][1] as { body: string }).body) as { operations: Array<{ client_op_id: string; payload: unknown }> };

    const result = await sync.syncOutbox(true);

    const secondRequest = JSON.parse((server.fn.mock.calls[1][1] as { body: string }).body) as { operations: Array<{ client_op_id: string; payload: unknown }> };
    expect(secondRequest.operations[0]).toEqual(firstRequest.operations[0]);
    expect(secondRequest.operations[0].client_op_id).toBe(op.key);
    expect(result.duplicate).toBe(1);
    expect(server.records).toHaveLength(1);
  });

  it('marks a changed-payload replay as conflict without overwriting the first server record', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    const server = fakeServer({ dropResponseOnce: true });
    await sync.syncOutbox();
    await outbox.updateOp({ ...op, payload: { ...op.payload, fetal_heart_rate: 999 } });

    const result = await sync.syncOutbox(true);

    expect(result.conflict).toBe(1);
    expect(server.records).toHaveLength(1);
    expect((await outbox.listOutbox())[0]).toMatchObject({ key: op.key, state: 'conflict' });
  });

  it('browser restart between the lost answer and the retry still ends with exactly one record', async () => {
    let m = await load();
    await m.outbox.enqueue(obsOp(1));
    const s = fakeServer({ dropResponseOnce: true });
    await m.sync.syncOutbox();
    m.db.__resetConnectionForTests();
    m = await load();
    const r = await m.sync.syncOutbox(true);
    expect(r.duplicate).toBe(1);
    expect(s.records.length).toBe(1);
    expect(await m.outbox.listOutbox()).toEqual([]);
  });

  it('partial failure: successes are removed, only the failed operation is retried, then converges', async () => {
    const { outbox, sync } = await load();
    const a = await outbox.enqueue(obsOp(1));
    const b = await outbox.enqueue(obsOp(2));
    const c = await outbox.enqueue(obsOp(3));
    const failIds = new Set([b.key]);
    const s = fakeServer({ failIds });
    const first = await sync.syncOutbox();
    expect(first.applied).toBe(2);
    expect(first.failed).toBe(1);
    const left = await outbox.listOutbox();
    expect(left.map((r) => r.key)).toEqual([b.key]);
    expect(left[0].state).toBe('error');
    failIds.clear();
    const second = await sync.syncOutbox(true);
    expect(second.applied).toBe(1);
    expect(s.records.sort()).toEqual([a.key, b.key, c.key].sort());
    expect(await outbox.listOutbox()).toEqual([]);
  });

  it('rejected operations are kept for review and are not resent automatically', async () => {
    const { outbox, sync } = await load();
    const a = await outbox.enqueue(obsOp(1));
    const s = fakeServer({ rejectIds: new Set([a.key]) });
    await sync.syncOutbox();
    const rows = await outbox.listOutbox();
    expect(rows[0].state).toBe('rejected');
    await sync.syncOutbox();
    expect(s.fn).toHaveBeenCalledTimes(1);
  });

  it('conflict outcomes are kept visible (server wins) and not resent', async () => {
    const { outbox, sync } = await load();
    const a = await outbox.enqueue({ ...obsOp(1), op_type: 'alert.acknowledge', payload: { alert_id: 'x' } });
    const s = fakeServer({ conflictIds: new Set([a.key]) });
    const sum = await sync.syncOutbox();
    expect(sum.conflict).toBe(1);
    expect((await outbox.listOutbox())[0].state).toBe('conflict');
    await sync.syncOutbox();
    expect(s.fn).toHaveBeenCalledTimes(1);
  });

  it('unreadable (non-JSON) server answer leaves operations queued and the retry is idempotent', async () => {
    const { outbox, sync } = await load();
    await outbox.enqueue(obsOp(1));
    const s = fakeServer({ badJsonOnce: true });
    const first = await sync.syncOutbox();
    expect(first.failed).toBe(1);
    expect((await outbox.listOutbox())[0].state).toBe('error');
    const second = await sync.syncOutbox(true);
    expect(second.duplicate).toBe(1);
    expect(s.records.length).toBe(1);
    expect(await outbox.listOutbox()).toEqual([]);
  });

  it('HTTP 500 keeps operations (state error) and 401 flags auth without losing anything', async () => {
    const { outbox, sync } = await load();
    await outbox.enqueue(obsOp(1));
    fakeServer({ status: 500 });
    const a = await sync.syncOutbox();
    expect(a.failed).toBe(1);
    fakeServer({ status: 401 });
    const b = await sync.syncOutbox(true);
    expect(b.authRequired).toBe(true);
    expect((await outbox.listOutbox()).length).toBe(1);
  });

  it('failure to remove an applied op from the outbox is reported, other ops continue, replay is a duplicate', async () => {
    const { outbox, sync } = await load();
    const a = await outbox.enqueue(obsOp(1));
    await outbox.enqueue(obsOp(2));
    const s = fakeServer();
    const del = vi.spyOn(IDBObjectStore.prototype, 'delete').mockImplementation(() => { throw new DOMException('io', 'UnknownError'); });
    const sum = await sync.syncOutbox();
    del.mockRestore();
    expect(sum.storageError).toBe(true);
    expect(sum.applied).toBe(2);
    expect((await outbox.listOutbox()).length).toBe(2); // could not be removed...
    const again = await sync.syncOutbox(true);
    expect(again.duplicate).toBe(2);                    // ...and replay creates no new clinical rows
    expect(s.records.length).toBe(2);
    expect(a.key).toBeTruthy();
  });

  it('concurrent sync triggers share one run (no double submission)', async () => {
    const { outbox, sync } = await load();
    await outbox.enqueue(obsOp(1));
    const s = fakeServer();
    const [x, y] = await Promise.all([sync.syncOutbox(), sync.syncOutbox()]);
    expect(x).toBe(y);
    expect(s.fn).toHaveBeenCalledTimes(1);
  });

  it('does not send operations when another browser context holds the sync lock', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    const server = fakeServer();
    const realNavigator = navigator;
    vi.stubGlobal('navigator', {
      onLine: true,
      locks: {
        request: async (_name: string, _options: unknown, callback: (lock: null) => Promise<unknown>) => callback(null),
      },
    });

    await sync.syncOutbox();

    vi.stubGlobal('navigator', realNavigator);
    expect(server.fn).not.toHaveBeenCalled();
    expect((await outbox.listOutbox())[0].key).toBe(op.key);
  });

  it('unreadable outbox (storage down) is reported, not treated as an empty queue', async () => {
    const real = current;
    vi.stubGlobal('indexedDB', undefined);
    const { sync } = await load();
    const sum = await sync.syncOutbox();
    expect(sum.storageError).toBe(true);
    expect(sum.failed).toBe(1);
    vi.stubGlobal('indexedDB', real);
  });

  it('sends the stored payload unchanged and commits an acknowledged observation locally', async () => {
    const { outbox, sync } = await load();
    const payload = {
      patient_id: 'p1', is_synthetic: true, recorded_at: '2026-12-15T00:00:00Z',
      fetal_heart_rate: 133, recorded_by: 'synthetic-operator',
    };
    const op = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', payload, 1);
    const server = fakeServer();

    const summary = await sync.syncOutbox();

    const request = JSON.parse((server.fn.mock.calls[0][1] as { body: string }).body) as {
      operations: Array<{ client_op_id: string; payload: Record<string, unknown> }>;
    };
    expect(request.operations[0]).toMatchObject({ client_op_id: op.key, payload });
    expect(request.operations[0].payload).not.toHaveProperty('actor');
    expect(summary.applied).toBe(1);
    expect(await outbox.listOutbox()).toHaveLength(0);
    const local = (await outbox.listSyntheticObservationQueue()).find((row) => row.key === op.key);
    expect(local).toMatchObject({ state: 'acknowledged', acknowledged_at: expect.any(String) });
    expect(local?.server_result).toMatchObject({ status: 'applied', observation_id: 'observation-1' });
  });

  it('does not acknowledge an HTTP 200 response with a missing or invalid receipt', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    fakeServer({
      malformedResponse: (results) => ({
        server_time: '2026-12-15T00:00:01.000Z',
        results: results.map((result) => ({ ...result, received_at: undefined })),
      }),
    });

    const summary = await sync.syncOutbox();

    expect(summary.failed).toBe(1);
    expect((await outbox.listOutbox()).find((row) => row.key === op.key)).toMatchObject({ state: 'error' });
  });

  it('retains missing results as unconfirmed while acknowledging only correlated valid receipts', async () => {
    const { outbox, sync } = await load();
    const first = await outbox.enqueue(obsOp(1));
    const second = await outbox.enqueue(obsOp(2));
    fakeServer({ malformedResponse: (results) => ({ results: [results[0]] }) });

    const summary = await sync.syncOutbox();

    expect(summary.applied).toBe(1);
    expect(summary.failed).toBe(1);
    const remaining = await outbox.listOutbox();
    expect(remaining).toHaveLength(1);
    expect(remaining[0]).toMatchObject({ state: 'error' });
    expect(remaining[0].key).toBeTruthy();
  });

  it('keeps stable operation identity and schedules bounded retry after transient failure', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    fakeServer({ status: 503 });

    await sync.syncOutbox();

    const queued = (await outbox.listOutbox())[0];
    expect(queued.key).toBe(op.key);
    expect(queued.state).toBe('error');
    expect(queued.next_attempt_at).toBeTruthy();
    expect(Date.parse(queued.next_attempt_at!) - Date.now()).toBeGreaterThan(0);
  });

  it('honors Retry-After for rate-limited operations without dropping them', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    fakeServer({ status: 429, statusHeaders: { 'Retry-After': '4' } });
    const before = Date.now();

    const summary = await sync.syncOutbox();

    const row = (await outbox.listOutbox())[0];
    expect(summary.failed).toBe(1);
    expect(row.key).toBe(op.key);
    expect(Date.parse(row.next_attempt_at!) - before).toBeGreaterThanOrEqual(3900);
    expect(Date.parse(row.next_attempt_at!) - before).toBeLessThanOrEqual(5000);
  });

  it('aborts a timed-out request and retains its operation for the same-ID retry', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    const fetchMock = vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_resolve, reject) => {
      init.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
    }));
    vi.stubGlobal('fetch', fetchMock);

    const summary = await sync.syncOutbox();

    expect(summary.networkError).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect((await outbox.listOutbox())[0]).toMatchObject({ key: op.key, state: 'error', attempts: 1 });
  }, 20_000);

  it('does not send a retry before its scheduled time', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    await outbox.updateOp({ ...op, state: 'error', next_attempt_at: '2999-01-01T00:00:00.000Z' });
    const server = fakeServer();

    const summary = await sync.syncOutbox();

    expect(server.fn).not.toHaveBeenCalled();
    expect(summary.failed).toBe(0);
    expect((await outbox.listOutbox())[0].key).toBe(op.key);
  });

  it('leaves queued work untouched when the browser is offline', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueue(obsOp(1));
    const server = fakeServer();
    const realNavigator = navigator;
    vi.stubGlobal('navigator', { onLine: false });

    const summary = await sync.syncOutbox();

    vi.stubGlobal('navigator', realNavigator);
    expect(summary.networkError).toBe(true);
    expect(server.fn).not.toHaveBeenCalled();
    expect((await outbox.listOutbox())[0].key).toBe(op.key);
  });

  it('keeps an observation queued if the local atomic acknowledgement transaction fails', async () => {
    const { outbox, sync } = await load();
    const op = await outbox.enqueueSyntheticObservation('p1', 'MS-SYN-001', {
      patient_id: 'p1', is_synthetic: true, fetal_heart_rate: 130,
      recorded_at: '2026-12-15T00:00:00Z', recorded_by: 'stage55_demo',
    }, 1);
    fakeServer();
    const original = IDBObjectStore.prototype.put;
    vi.spyOn(IDBObjectStore.prototype, 'put').mockImplementation(function (this: IDBObjectStore, value: unknown, key?: IDBValidKey) {
      const request = original.call(this, value, key);
      if (this.name === 'observationQueue') this.transaction.abort();
      return request;
    });

    const summary = await sync.syncOutbox();

    vi.restoreAllMocks();
    expect(summary.storageError).toBe(true);
    expect((await outbox.listOutbox()).some((row) => row.key === op.key)).toBe(true);
    expect((await outbox.listSyntheticObservationQueue()).find((row) => row.key === op.key)?.state).toBe('pending');
  });
});
