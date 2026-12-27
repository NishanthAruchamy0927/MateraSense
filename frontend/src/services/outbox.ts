import { idbAll, idbDelete, idbPut, idbPutMany, idbDeleteMany, idbPutAndDelete } from './db';
import { getDeviceId, newId } from './appSettings';
import { compareTimestampInstants } from '../utils/formatters';
import { observationPayloadIssues } from '../utils/observationValidation';

export type OpType = 'observation.create' | 'observation.correct' | 'alert.acknowledge' | 'alert.resolve' | 'handover.create';
export type OpState = 'pending' | 'rejected' | 'conflict' | 'error' | 'acknowledged' | 'corrupt';

export interface OutboxOp {
  key: string;
  op_type: OpType;
  queued_at: string;
  payload_version?: 1;
  locally_created_at?: string;
  synthetic?: boolean;
  acknowledged_at?: string;
  base_status?: string;
  payload: Record<string, unknown>;
  label: string;
  patient_id?: string | null;
  patient_identifier?: string | null;
  state: OpState;
  attempts: number;
  next_attempt_at?: string;
  last_error?: string;
  server_result?: Record<string, unknown>;
}

export interface SyntheticObservationQueueRecord {
  key: string;
  payload_version: 1;
  locally_created_at: string;
  observed_at: string;
  synthetic: true;
  patient_id: string;
  patient_identifier: string;
  payload: Record<string, unknown>;
  state: 'pending' | 'error' | 'rejected' | 'conflict' | 'acknowledged' | 'corrupt';
  attempts: number;
  next_attempt_at?: string;
  last_error?: string;
  server_result?: Record<string, unknown>;
  acknowledged_at?: string;
}

export class UnsupportedObservationPayloadVersionError extends Error {
  constructor(version: unknown) {
    super(`Unsupported local observation payload version: ${String(version ?? 'missing')}`);
    this.name = 'UnsupportedObservationPayloadVersionError';
  }
}

export class InvalidSyntheticObservationError extends Error {
  constructor(detail: string) {
    super(detail);
    this.name = 'InvalidSyntheticObservationError';
  }
}

const notify = () => window.dispatchEvent(new CustomEvent('maternasense:outbox-changed'));

function canonicalFingerprint(value: Record<string, unknown>): string {
  const sorted = (v: unknown): unknown => {
    if (Array.isArray(v)) return v.map(sorted);
    if (v && typeof v === 'object') {
      return Object.keys(v as Record<string, unknown>).sort().reduce<Record<string, unknown>>((out, key) => {
        out[key] = sorted((v as Record<string, unknown>)[key]);
        return out;
      }, {});
    }
    return v;
  };
  return JSON.stringify(sorted(value));
}

function validateSyntheticObservation(patientId: string, payload: Record<string, unknown>): void {
  if (!patientId.trim()) throw new InvalidSyntheticObservationError('Synthetic patient reference is missing.');
  const issues = observationPayloadIssues(payload);
  if (issues.length) throw new InvalidSyntheticObservationError(issues.join(' '));
}

export async function enqueue(
  op: Omit<OutboxOp, 'key' | 'queued_at' | 'state' | 'attempts'>
): Promise<OutboxOp> {
  const row: OutboxOp = { ...op, key: newId('op'), queued_at: new Date().toISOString(), state: 'pending', attempts: 0 };
  await idbPut('outbox', row);
  notify();
  return row;
}

export async function enqueueSyntheticObservation(
  patientId: string,
  patientIdentifier: string,
  payload: Record<string, unknown>,
  payloadVersion: unknown = 1,
): Promise<OutboxOp & { duplicatedSubmission: boolean }> {
  if (payloadVersion !== 1) throw new UnsupportedObservationPayloadVersionError(payloadVersion);
  validateSyntheticObservation(patientId, payload);

  const now = new Date().toISOString();
  const fingerprint = canonicalFingerprint({ patient_id: patientId, payload });
  const existing = (await idbAll<SyntheticObservationQueueRecord>('observationQueue'))
    .filter((row) => row.payload_version === 1 && row.state !== 'acknowledged' && row.patient_id === patientId)
    .filter((row) => canonicalFingerprint({ patient_id: row.patient_id, payload: row.payload }) === fingerprint)
    .filter((row) => Date.parse(now) - Date.parse(row.locally_created_at) <= 30_000)
    .sort((a, b) => compareTimestampInstants(a.locally_created_at, b.locally_created_at));

  if (existing[0]) {
    const row = (await idbAll<OutboxOp>('outbox')).find((item) => item.key === existing[0].key);
    if (row) return { ...row, duplicatedSubmission: true };
  }

  const key = newId('op');
  const observedAt = typeof payload.recorded_at === 'string' ? payload.recorded_at : now;
  const outboxRow: OutboxOp = {
    key,
    op_type: 'observation.create',
    queued_at: now,
    payload_version: 1,
    locally_created_at: now,
    synthetic: true,
    payload: { ...payload, patient_id: patientId, is_synthetic: true },
    label: `Synthetic observation for ${patientIdentifier || patientId}`,
    patient_id: patientId,
    patient_identifier: patientIdentifier,
    state: 'pending',
    attempts: 0,
  };
  const queueRow: SyntheticObservationQueueRecord = {
    key,
    payload_version: 1,
    locally_created_at: now,
    observed_at: observedAt,
    synthetic: true,
    patient_id: patientId,
    patient_identifier: patientIdentifier,
    payload: outboxRow.payload,
    state: 'pending',
    attempts: 0,
  };

  await idbPutMany([
    { store: 'outbox', value: outboxRow },
    { store: 'observationQueue', value: queueRow },
  ]);
  notify();
  return { ...outboxRow, duplicatedSubmission: false };
}

export async function enqueueSyntheticCorrection(
  patientId: string,
  patientIdentifier: string,
  observationId: string,
  payload: Record<string, unknown>,
): Promise<OutboxOp & { duplicatedSubmission: boolean }> {
  if (!patientId.trim() || !observationId.trim()) {
    throw new InvalidSyntheticObservationError('Synthetic patient and original observation references are required.');
  }
  const correctionPayload: Record<string, unknown> = {
    ...payload,
    patient_id: patientId,
    observation_id: observationId,
    is_synthetic: true,
  };
  validateSyntheticObservation(patientId, correctionPayload);
  const fingerprint = canonicalFingerprint({
    op_type: 'observation.correct',
    patient_id: patientId,
    observation_id: observationId,
    payload: correctionPayload,
  });
  const now = new Date().toISOString();
  const matching = (await listOutbox())
    .filter((row) => row.op_type === 'observation.correct' && row.state !== 'acknowledged')
    .filter((row) => canonicalFingerprint({
      op_type: row.op_type,
      patient_id: row.patient_id,
      observation_id: row.payload.observation_id,
      payload: row.payload,
    }) === fingerprint)
    .filter((row) => Date.parse(now) - Date.parse(row.locally_created_at || row.queued_at) <= 30_000)
    .sort((a, b) => compareTimestampInstants(a.locally_created_at || a.queued_at, b.locally_created_at || b.queued_at));
  if (matching[0]) return { ...matching[0], duplicatedSubmission: true };

  const key = newId('op');
  const observedAt = typeof correctionPayload.recorded_at === 'string' ? correctionPayload.recorded_at : now;
  const outboxRow: OutboxOp = {
    key,
    op_type: 'observation.correct',
    queued_at: now,
    payload_version: 1,
    locally_created_at: now,
    synthetic: true,
    payload: correctionPayload,
    label: `Synthetic correction for ${patientIdentifier || patientId}`,
    patient_id: patientId,
    patient_identifier: patientIdentifier,
    state: 'pending',
    attempts: 0,
  };
  const queueRow: SyntheticObservationQueueRecord = {
    key,
    payload_version: 1,
    locally_created_at: now,
    observed_at: observedAt,
    synthetic: true,
    patient_id: patientId,
    patient_identifier: patientIdentifier,
    payload: correctionPayload,
    state: 'pending',
    attempts: 0,
  };
  await idbPutMany([
    { store: 'outbox', value: outboxRow },
    { store: 'observationQueue', value: queueRow },
  ]);
  notify();
  return { ...outboxRow, duplicatedSubmission: false };
}

export async function listOutbox(): Promise<OutboxOp[]> {
  const rows = await idbAll<OutboxOp>('outbox');
  return rows.sort((a, b) => compareTimestampInstants(a.queued_at, b.queued_at));
}
export async function listSyntheticObservationQueue(): Promise<SyntheticObservationQueueRecord[]> {
  const rows = await idbAll<SyntheticObservationQueueRecord>('observationQueue');
  const normalized = rows.map((row) => {
    if (!row.key || row.payload_version !== 1 || !row.synthetic || !row.patient_id || !row.payload || typeof row.payload !== 'object') {
      return {
        ...row,
        key: row.key || 'corrupt-' + Math.random().toString(36).slice(2),
        payload_version: 1 as const,
        locally_created_at: row.locally_created_at || '1970-01-01T00:00:00Z',
        observed_at: row.observed_at || '1970-01-01T00:00:00Z',
        synthetic: true as const,
        patient_id: row.patient_id || 'unknown-synthetic-patient',
        patient_identifier: row.patient_identifier || 'UNKNOWN-SYNTHETIC',
        payload: row.payload && typeof row.payload === 'object' ? row.payload : {},
        state: 'corrupt' as const,
        attempts: Number(row.attempts || 0),
        last_error: 'Unreadable or unsupported synthetic observation queue record.',
      } as SyntheticObservationQueueRecord;
    }
    return row;
  });
  return normalized.sort((a, b) => compareTimestampInstants(a.locally_created_at || '1970-01-01T00:00:00Z', b.locally_created_at || '1970-01-01T00:00:00Z'));
}
export async function updateOp(row: OutboxOp): Promise<void> {
  await idbPut('outbox', row);
  notify();
}
export async function updateSyntheticObservationQueue(row: SyntheticObservationQueueRecord): Promise<void> {
  await idbPut('observationQueue', row);
  notify();
}
export async function removeOp(key: string): Promise<void> {
  await idbDelete('outbox', key);
  notify();
}
export async function removeSyntheticObservation(key: string): Promise<void> {
  await idbDeleteMany([
    { store: 'outbox', key },
    { store: 'observationQueue', key },
  ]);
  notify();
}
export async function acknowledgeSyntheticObservation(
  row: SyntheticObservationQueueRecord,
  serverResult: Record<string, unknown>,
  acknowledgedAt: string,
): Promise<void> {
  const acknowledged: SyntheticObservationQueueRecord = {
    ...row,
    state: 'acknowledged',
    acknowledged_at: acknowledgedAt,
    next_attempt_at: undefined,
    last_error: undefined,
    server_result: serverResult,
    attempts: row.attempts + 1,
  };
  await idbPutAndDelete(
    { store: 'observationQueue', value: acknowledged },
    { store: 'outbox', key: row.key },
  );
  notify();
}
export { getDeviceId };
