import { API_BASE_URL, authHeaders } from './api';
import { getDeviceId } from './appSettings';
import { idbPut } from './db';
import {
  acknowledgeSyntheticObservation,
  listOutbox,
  listSyntheticObservationQueue,
  removeOp,
  updateOp,
  updateSyntheticObservationQueue,
  type OutboxOp,
  type SyntheticObservationQueueRecord,
} from './outbox';

export interface SyncSummary {
  at: string;
  applied: number;
  duplicate: number;
  conflict: number;
  rejected: number;
  failed: number;
  networkError?: boolean;
  storageError?: boolean;
  authRequired?: boolean;
}

type SyncResult = Record<string, unknown> & {
  client_op_id?: unknown;
  status?: unknown;
  detail?: unknown;
};

const BATCH_SIZE = 50;
const REQUEST_TIMEOUT_MS = 15_000;
const MAX_RETRY_MS = 5 * 60_000;
let running: Promise<SyncSummary> | null = null;

function emptySummary(): SyncSummary {
  return { at: new Date().toISOString(), applied: 0, duplicate: 0, conflict: 0, rejected: 0, failed: 0 };
}

/** Sends due operations in queue order; same-tab and Web Lock callers share one run. */
export function syncOutbox(force = false): Promise<SyncSummary> {
  if (running) return running;
  running = withSyncLock(() => doSync(force)).finally(() => {
    running = null;
  });
  return running;
}

function withSyncLock(work: () => Promise<SyncSummary>): Promise<SyncSummary> {
  if (typeof navigator !== 'undefined' && navigator.locks) {
    return navigator.locks.request('maternasense-outbox-sync', { ifAvailable: true }, (lock) =>
      lock ? work() : Promise.resolve(emptySummary()),
    );
  }
  return work();
}

function isDue(row: OutboxOp, now: number): boolean {
  return !row.next_attempt_at || !Number.isFinite(Date.parse(row.next_attempt_at)) || Date.parse(row.next_attempt_at) <= now;
}

function retryDelay(attempt: number, retryAfter: string | null, now: number): number {
  const parsedSeconds = retryAfter && /^\d+(?:\.\d+)?$/.test(retryAfter) ? Number(retryAfter) * 1000 : NaN;
  const parsedDate = retryAfter && !Number.isFinite(parsedSeconds) ? Date.parse(retryAfter) - now : NaN;
  const serverDelay = Number.isFinite(parsedSeconds) ? parsedSeconds : parsedDate;
  const exponential = Math.min(1000 * (2 ** Math.min(Math.max(0, attempt - 1), 8)), MAX_RETRY_MS);
  return Math.max(1000, Math.min(MAX_RETRY_MS, Number.isFinite(serverDelay) ? serverDelay : exponential));
}

function nextAttemptAt(attempt: number, retryAfter: string | null = null): string {
  const now = Date.now();
  return new Date(now + retryDelay(attempt, retryAfter, now)).toISOString();
}

function validReceipt(result: SyncResult, op: OutboxOp): boolean {
  if (result.client_op_id !== op.key || typeof result.received_at !== 'string' || !Number.isFinite(Date.parse(result.received_at))) {
    return false;
  }
  if ((op.op_type === 'observation.create' || op.op_type === 'observation.correct') &&
      (typeof result.observation_id !== 'string' || !result.observation_id)) {
    return false;
  }
  if (result.status === 'duplicate') {
    return result.original_status === 'applied' && result.payload_mismatch !== true;
  }
  return result.status === 'applied' && result.original_status === undefined;
}

async function doSync(force: boolean): Promise<SyncSummary> {
  const summary = emptySummary();
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    summary.networkError = true;
    return summary;
  }

  const now = Date.now();
  let pending: OutboxOp[];
  let localObservations = new Map<string, SyntheticObservationQueueRecord>();
  try {
    pending = (await listOutbox())
      .filter((op) => (op.state === 'pending' || op.state === 'error') && (force || isDue(op, now)));
    for (const row of await listSyntheticObservationQueue()) localObservations.set(row.key, row);
  } catch {
    summary.failed = 1;
    summary.storageError = true;
    return summary;
  }
  const safe = async (fn: () => Promise<void>) => {
    try {
      await fn();
    } catch {
      summary.storageError = true;
    }
  };

  if (pending.length === 0) {
    await safe(() => idbPut('meta', { key: 'last_sync', ...summary }));
    window.dispatchEvent(new CustomEvent('maternasense:sync-state', { detail: { syncing: false, summary } }));
    return summary;
  }

  const markRetryable = async (op: OutboxOp, detail: string, retryAfter: string | null = null) => {
    const attempts = op.attempts + 1;
    const dueAt = nextAttemptAt(attempts, retryAfter);
    summary.failed++;
    await safe(() => updateOp({ ...op, state: 'error', attempts, next_attempt_at: dueAt, last_error: detail }));
    const local = localObservations.get(op.key);
    if (local) {
      await safe(() => updateSyntheticObservationQueue({
        ...local, state: 'error', attempts, next_attempt_at: dueAt, last_error: detail,
      }));
    }
  };
  const markPermanent = async (op: OutboxOp, status: 'rejected' | 'conflict', result: SyncResult, detail: string) => {
    summary[status]++;
    await safe(() => updateOp({
      ...op, state: status, attempts: op.attempts + 1, next_attempt_at: undefined,
      last_error: detail, server_result: result,
    }));
    const local = localObservations.get(op.key);
    if (local) {
      await safe(() => updateSyntheticObservationQueue({
        ...local, state: status, attempts: op.attempts + 1, next_attempt_at: undefined,
        last_error: detail, server_result: result,
      }));
    }
  };
  const markAcknowledged = async (op: OutboxOp, result: SyncResult) => {
    if (result.status === 'applied') summary.applied++;
    else summary.duplicate++;
    const local = localObservations.get(op.key);
    if (local) {
      await acknowledgeSyntheticObservation(local, result, result.received_at as string);
    } else {
      await removeOp(op.key);
    }
  };

  window.dispatchEvent(new CustomEvent('maternasense:sync-state', { detail: { syncing: true } }));
  try {
    for (let i = 0; i < pending.length; i += BATCH_SIZE) {
      const chunk = pending.slice(i, i + BATCH_SIZE);
      let response: Response;
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
      try {
        response = await fetch(`${API_BASE_URL}/sync/batch`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', ...authHeaders() },
          signal: controller.signal,
          body: JSON.stringify({
            device_id: getDeviceId(),
            operations: chunk.map((op) => ({
              client_op_id: op.key,
              op_type: op.op_type,
              queued_at: op.queued_at,
              base_status: op.base_status ?? null,
              payload_version: op.payload_version ?? 1,
              payload: op.payload,
            })),
          }),
        });
      } catch {
        summary.networkError = true;
        for (const op of chunk) await markRetryable(op, 'Backend unavailable or request outcome unconfirmed.');
        break;
      } finally {
        clearTimeout(timeout);
      }

      if (response.status === 401) {
        summary.authRequired = true;
        break;
      }
      if (response.status === 429 || response.status === 408 || response.status === 425 || response.status >= 500) {
        for (const op of chunk) {
          await markRetryable(op, `Temporary server response (${response.status}); retry scheduled.`, response.headers.get('Retry-After'));
        }
        continue;
      }
      if (response.status === 409) {
        for (const op of chunk) {
          await markPermanent(op, 'conflict', { client_op_id: op.key, status: 'conflict' }, 'Server reported a batch conflict. Review before retrying.');
        }
        continue;
      }
      if (!response.ok) {
        for (const op of chunk) {
          await markPermanent(op, 'rejected', { client_op_id: op.key, status: 'rejected' }, `Server rejected the batch (${response.status}).`);
        }
        continue;
      }

      let body: { results?: unknown };
      try {
        const parsed: unknown = await response.json();
        if (!parsed || typeof parsed !== 'object' || !Array.isArray((parsed as { results?: unknown }).results)) {
          throw new TypeError('Malformed sync response');
        }
        body = parsed as { results: unknown[] };
      } catch {
        for (const op of chunk) await markRetryable(op, 'Malformed or unreadable server response; outcome remains unconfirmed.');
        continue;
      }

      const results = body.results as SyncResult[];
      const expectedIds = new Set(chunk.map((op) => op.key));
      const seen = new Set<string>();
      const invalidCorrelation = results.some((result) => {
        if (!result || typeof result !== 'object' || typeof result.client_op_id !== 'string' ||
            !expectedIds.has(result.client_op_id) || seen.has(result.client_op_id)) return true;
        seen.add(result.client_op_id);
        return false;
      });
      if (invalidCorrelation) {
        for (const op of chunk) await markRetryable(op, 'Malformed server result correlation; outcome remains unconfirmed.');
        continue;
      }

      const byId = new Map(results.map((result) => [result.client_op_id as string, result]));
      for (const op of chunk) {
        const result = byId.get(op.key);
        if (!result) {
          await markRetryable(op, 'Server omitted this operation result; outcome remains unconfirmed.');
          continue;
        }
        const status = result.status;
        const detail = typeof result.detail === 'string' ? result.detail : 'Server returned no detail.';
        if (status === 'applied' || status === 'duplicate') {
          if (!validReceipt(result, op)) {
            await markRetryable(op, 'Server receipt failed validation; operation remains unconfirmed.');
            continue;
          }
          try {
            await markAcknowledged(op, result);
          } catch {
            summary.storageError = true;
            summary.failed++;
          }
        } else if (status === 'conflict' || status === 'rejected') {
          await markPermanent(op, status, result, detail);
        } else if (status === 'retryable_error') {
          await markRetryable(op, detail);
        } else {
          await markRetryable(op, 'Unknown server outcome; operation remains unconfirmed.');
        }
      }
    }
  } finally {
    await safe(() => idbPut('meta', { key: 'last_sync', ...summary }));
    window.dispatchEvent(new CustomEvent('maternasense:sync-state', { detail: { syncing: false, summary } }));
  }
  return summary;
}
