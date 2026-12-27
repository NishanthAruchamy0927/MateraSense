import { detailObjectMessage } from '../utils/apiErrors';
import type {
  Alert,
  ClinicalConfig,
  ClinicalEvent,
  DashboardResponse,
  FollowUpTask,
  Handover,
  HandoverPatientBlock,
  Observation,
  ObservationCreatePayload,
  Patient,
  PatientCreatePayload,
  PatientDetailResponse,
  PatientSummaryRow,
  UploadedSignal,
  ValidationResult,
} from '../types';
import { getOperator, getToken } from './appSettings';
import { getCachedData, setCachedData } from './offlineCache';
import { enqueue as enqueueRaw, enqueueSyntheticCorrection, enqueueSyntheticObservation, listOutbox, type OutboxOp } from './outbox';
import { StorageUnavailableError } from './db';
import { compareTimestampInstants, formatDateTime, parseOffsetAwareTimestamp } from '../utils/formatters';

// Same-origin by default (backend serves the build, or Vite/nginx proxies /api). Override for split hosting.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export class ApiError extends Error {
  status: number;
  detail: unknown;
  isNetworkError: boolean;
  constructor(message: string, status: number, detail: unknown, isNetworkError = false) {
    super(message);
    this.status = status;
    this.detail = detail;
    this.isNetworkError = isNetworkError;
  }
}

export function authHeaders(): Record<string, string> {
  const h: Record<string, string> = { 'X-Actor': getOperator() };
  const t = getToken();
  if (t) h.Authorization = `Bearer ${t}`;
  return h;
}

async function rawRequest(path: string, options: RequestInit = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...authHeaders(),
        ...(options.headers || {}),
      },
    });
  } catch (err) {
    window.dispatchEvent(new CustomEvent('maternasense:api-offline'));
    throw new ApiError('Unable to reach the backend. Working from the offline copy on this device.', 0, err, true);
  }
  window.dispatchEvent(new CustomEvent('maternasense:api-online'));
  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const detail = payload && typeof payload === 'object' && 'detail' in payload ? (payload as { detail: unknown }).detail : payload;
    const msg =
      typeof detail === 'string'
        ? detail
        : detail && typeof detail === 'object' && 'message' in detail
          ? detailObjectMessage(detail)
          : Array.isArray(detail)
            ? 'Some fields are invalid. Please check the form.'
            : `Request failed (${response.status})`;
    if (response.status === 401) window.dispatchEvent(new CustomEvent('maternasense:auth-required'));
    throw new ApiError(msg, response.status, detail, false);
  }
  return response;
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  return (await (await rawRequest(path, options)).json()) as T;
}

export interface Cached<T> {
  data: T;
  fromCache: boolean;
  cachedAt?: string;
}

async function getWithCache<T>(path: string, cacheKey: string, offlineFallback?: () => Promise<T | null>): Promise<Cached<T>> {
  try {
    const data = await request<T>(path);
    await setCachedData(cacheKey, data);
    return { data, fromCache: false };
  } catch (err) {
    if (err instanceof ApiError && err.isNetworkError) {
      const cached = await getCachedData<T>(cacheKey);
      if (cached) return { data: cached.data, fromCache: true, cachedAt: cached.savedAt };
      if (offlineFallback) {
        const derived = await offlineFallback();
        if (derived) return { data: derived, fromCache: true };
      }
    }
    throw err;
  }
}

// ---------------------------------------------------------------- overlay of queued (unsynced) work
async function pendingOps(): Promise<OutboxOp[]> {
  return (await listOutbox()).filter((o) => o.state === 'pending' || o.state === 'error');
}

function pendingObservation(op: OutboxOp): Observation {
  const p = op.payload as Record<string, unknown> & ObservationCreatePayload;
  const isCorrection = op.op_type === 'observation.correct';
  return {
    id: `pending:${op.key}`,
    patient_id: String(p.patient_id),
    recorded_at: p.recorded_at ?? op.queued_at,
    fetal_heart_rate: p.fetal_heart_rate ?? null,
    maternal_pulse: p.maternal_pulse ?? null,
    systolic_bp: p.systolic_bp ?? null,
    diastolic_bp: p.diastolic_bp ?? null,
    temperature_c: p.temperature_c ?? null,
    contractions_per_10min: p.contractions_per_10min ?? null,
    contraction_duration_sec: p.contraction_duration_sec ?? null,
    cervical_dilation_cm: p.cervical_dilation_cm ?? null,
    amniotic_fluid: p.amniotic_fluid ?? null,
    maternal_symptoms: p.maternal_symptoms ?? [],
    clinician_notes: p.clinician_notes ?? null,
    data_quality_status: 'pending_sync',
    validation_warnings: [],
    is_correction: isCorrection,
    corrects_observation_id: isCorrection ? String(p.observation_id) : null,
    correction_reason: isCorrection ? String(p.correction_reason ?? '') : null,
    recorded_by: p.recorded_by ?? getOperator(),
    is_synthetic: true,
    created_at: op.queued_at,
    pending_sync: true,
  };
}

function overlayAlerts(alerts: Alert[], ops: OutboxOp[]): Alert[] {
  const byId = new Map(ops.filter((o) => o.op_type.startsWith('alert.')).map((o) => [String(o.payload.alert_id) + o.op_type, o]));
  return alerts.map((a) => {
    const resolve = byId.get(a.id + 'alert.resolve');
    const ack = byId.get(a.id + 'alert.acknowledge');
    if (resolve && a.status !== 'resolved')
      return { ...a, status: 'resolved', resolved_by: String(resolve.payload.actor ?? getOperator()), resolved_at: resolve.queued_at, resolution_notes: String(resolve.payload.notes ?? ''), pending_sync: true };
    if (ack && a.status === 'active')
      return { ...a, status: 'acknowledged', acknowledged_by: String(ack.payload.actor ?? getOperator()), acknowledged_at: ack.queued_at, pending_sync: true };
    return a;
  });
}

function overlayDetail(d: PatientDetailResponse, ops: OutboxOp[]): PatientDetailResponse {
  const mine = ops.filter((o) =>
    (o.op_type === 'observation.create' || o.op_type === 'observation.correct') &&
    o.payload.patient_id === d.patient.id
  );
  const pendingObs = mine.map(pendingObservation);
  const events: ClinicalEvent[] = mine.map((o) => ({
    id: `pending-event:${o.key}`,
    patient_id: d.patient.id,
    event_type: 'observation',
    summary: o.op_type === 'observation.correct'
      ? `Observation correction recorded offline - pending sync (FHR: ${o.payload.fetal_heart_rate ?? '-'} bpm)`
      : `Observation recorded offline - pending sync (FHR: ${o.payload.fetal_heart_rate ?? '-'} bpm)`,
    details: { pending_sync: true },
    actor: String(o.payload.recorded_by ?? getOperator()),
    occurred_at: String(o.payload.recorded_at ?? o.queued_at),
    is_synthetic: true,
  }));
  const observations = [...pendingObs, ...d.observations].sort((a, b) =>
    compareTimestampInstants(b.recorded_at, a.recorded_at)
  );
  const latest = observations[0];
  const summary = latest?.pending_sync
    ? {
        ...d.summary,
        latest_fhr: latest.fetal_heart_rate ?? d.summary.latest_fhr,
        latest_maternal_pulse: latest.maternal_pulse ?? d.summary.latest_maternal_pulse,
        latest_systolic_bp: latest.systolic_bp ?? d.summary.latest_systolic_bp,
        latest_diastolic_bp: latest.diastolic_bp ?? d.summary.latest_diastolic_bp,
        last_observation_time: latest.recorded_at,
        minutes_since_last_observation: Math.max(0, Math.floor((Date.now() - parseOffsetAwareTimestamp(latest.recorded_at)) / 60000)),
        is_overdue: false,
        data_quality_status: 'pending_sync',
      }
    : d.summary;
  return {
    ...d,
    summary,
    observations,
    events: [...events, ...d.events].sort((a, b) =>
      compareTimestampInstants(b.occurred_at, a.occurred_at)
    ),
    alerts: overlayAlerts(d.alerts, ops),
  };
}

function pendingHandover(op: OutboxOp): Handover {
  const p = op.payload as Record<string, unknown>;
  return {
    id: `pending:${op.key}`,
    patient_id: (p.patient_id as string) || null,
    scope: p.patient_id ? 'patient' : 'ward',
    outgoing_staff_id: String(p.outgoing_staff_id),
    incoming_staff_id: String(p.incoming_staff_id),
    status: 'completed',
    summary_text: String(p.summary_text),
    summary_data: p.summary_data as Handover['summary_data'],
    completed_at: op.queued_at,
    created_at: op.queued_at,
    is_synthetic: true,
    pending_sync: true,
  };
}

// ---------------------------------------------------------------- offline handover (from cached records only)
function fmt(v: unknown, unit = ''): string {
  return v === null || v === undefined ? '-' : `${v}${unit}`;
}

export async function buildOfflineHandover(patientId: string | null, outgoing: string, incoming: string): Promise<{ summary_text: string; summary_data: Handover['summary_data'] }> {
  const list = await getCachedData<PatientSummaryRow[]>('patients:');
  if (!list) throw new Error('No offline copy of the patient list is stored on this device yet. Open the app once while online.');
  const rows = list.data.filter((r) => r.status === 'active' && (!patientId || r.id === patientId));
  const ops = await pendingOps();
  const blocks: HandoverPatientBlock[] = [];
  for (const r of rows) {
    const det = await getCachedData<PatientDetailResponse>(`patient:${r.id}`);
    const d = det ? overlayDetail(det.data, ops) : null;
    const sum = d?.summary ?? r;
    const latest = d?.observations[0];
    blocks.push({
      patient_id: r.id,
      patient_identifier: r.patient_identifier,
      display_label: r.display_label,
      bed_number: r.bed_number,
      labour_stage: r.labour_stage,
      is_overdue: sum.is_overdue,
      minutes_since_last_observation: sum.minutes_since_last_observation ?? 0,
      latest_observation: latest
        ? {
            recorded_at: latest.recorded_at,
            fetal_heart_rate: latest.fetal_heart_rate,
            maternal_pulse: latest.maternal_pulse,
            systolic_bp: latest.systolic_bp,
            diastolic_bp: latest.diastolic_bp,
            temperature_c: latest.temperature_c,
            contractions_per_10min: latest.contractions_per_10min,
            cervical_dilation_cm: latest.cervical_dilation_cm,
            amniotic_fluid: latest.amniotic_fluid,
          }
        : null,
      active_alerts: (d?.alerts ?? []).filter((a) => a.status !== 'resolved').map((a) => ({ id: a.id, category: a.category, severity: a.severity, status: a.status, triggering_observation: a.triggering_observation })),
      recent_events: (d?.events ?? []).slice(0, 4).map((e) => ({ occurred_at: e.occurred_at, event_type: e.event_type, summary: e.summary })),
      pending_actions: [],
    });
  }
  const now = new Date();
  const lines = [
    'MATERNASENSE AI - SHIFT HANDOVER (RESEARCH PROTOTYPE)',
    `Generated OFFLINE on this device from locally stored records at ${formatDateTime(now.toISOString())}`,
    `Outgoing: ${outgoing}   Incoming: ${incoming}`,
    'Not a validated clinical document. Records may not include changes made on other devices.',
    '',
  ];
  for (const b of blocks) {
    const o = b.latest_observation;
    lines.push(`${b.bed_number} | ${b.patient_identifier} | ${b.labour_stage}${b.is_overdue ? ' | OBSERVATION OVERDUE' : ''}`);
    lines.push(o ? `  Latest: FHR ${fmt(o.fetal_heart_rate)}, Pulse ${fmt(o.maternal_pulse)}, BP ${fmt(o.systolic_bp)}/${fmt(o.diastolic_bp)}, Dilation ${fmt(o.cervical_dilation_cm, ' cm')} (${formatDateTime(o.recorded_at)})` : '  Latest: no observations recorded');
    lines.push(b.active_alerts.length ? `  Open alerts: ${b.active_alerts.map((a) => `${a.severity}/${a.status}`).join(', ')}` : '  Open alerts: none');
    lines.push('');
  }
  return {
    summary_text: lines.join('\n'),
    summary_data: {
      generated_at: now.toISOString(),
      patient_count: blocks.length,
      overdue_count: blocks.filter((b) => b.is_overdue).length,
      total_active_alerts: blocks.reduce((n, b) => n + b.active_alerts.length, 0),
      patients: blocks,
    },
  };
}

/** Queue an offline operation, or fail LOUDLY: if durable storage is unavailable the change is not saved and the user is told. */
async function enqueue(op: Parameters<typeof enqueueRaw>[0]): Promise<OutboxOp> {
  try {
    return await enqueueRaw(op);
  } catch (err) {
    if (err instanceof StorageUnavailableError) throw new ApiError(err.userMessage, 0, { storage: err.kind }, false);
    throw err;
  }
}

// ---------------------------------------------------------------- queue-aware mutations
export type AlertRef = { id: string; status: string; patient_id?: string | null; patient_identifier?: string | null };
export type MutationOutcome<T> = { queued: false; result: T } | { queued: true; op: OutboxOp };

async function tryOrQueue<T>(online: () => Promise<T>, queue: () => Promise<OutboxOp>): Promise<MutationOutcome<T>> {
  try {
    return { queued: false, result: await online() };
  } catch (err) {
    if (err instanceof ApiError && err.isNetworkError) return { queued: true, op: await queue() };
    throw err;
  }
}

function listQuery(params?: Record<string, string | undefined>) {
  const sp = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([k, v]) => v && sp.set(k, v));
  return sp.toString() ? `?${sp.toString()}` : '';
}

export interface SystemInfo {
  app: string;
  version: string;
  environment: string;
  disclaimer: string;
  database: { engine: string; file_name: string | null; protected_incident_database: boolean; patients: number; observations: number; alerts: number; demo_dataset: { dataset: string; seeded_at: string } | null };
  access_control: { enabled: boolean; mode: string };
  uploads: { max_bytes: number; formats: string[] };
  feature_maturity: Array<{ feature: string; status: 'implemented' | 'demonstration' | 'experimental' | 'not_implemented'; clinically_validated: boolean; note: string }>;
}

export interface ResearchAssessment {
  label: string;
  generated_at: string;
  model: { id: string; kind: string; trained: boolean; validated: boolean; training_data: string; threshold_source: string };
  window: { hours: number; observation_count: number };
  data_completeness: {
    expected_interval_minutes: number;
    interval_source: string;
    expected_observations: number;
    recorded_observations: number;
    gaps: Array<{ from: string; to: string; minutes: number; open_ended: boolean }>;
    parameter_coverage: Record<string, { label: string; recorded: number; of: number; missing: number }>;
  };
  trends: Array<{ parameter: string; label: string; unit: string; n: number; insufficient_data: boolean; first?: number; last?: number; change?: number; minimum?: number; maximum?: number; slope_per_hour?: number | null; points: Array<{ t: string; v: number }> }>;
  demo_rule_trace: Array<{ parameter: string; observed: number | null; comparison: string; rule_key: string; threshold: number; level: string; evaluated: boolean; crossed: boolean }>;
  active_alerts: Array<{ id: string; category: string; severity: string; status: string; triggering_observation: string }>;
  limitations: string[];
}

export interface AlertDetail extends Alert {
  history: ClinicalEvent[];
  supporting_observation: Observation | null;
  generated_by: string;
  is_validated_clinical_alarm: boolean;
}

export const api = {
  health: () => request<{ status: string; app: string; version: string; database_connected: boolean; patient_count: number; timestamp: string }>('/health'),
  systemInfo: () => getWithCache<SystemInfo>('/system/info', 'system-info'),

  getDashboard: () => getWithCache<DashboardResponse>('/dashboard', 'dashboard'),

  listPatients: async (params?: { status?: string; search?: string }) => {
    const qs = listQuery(params);
    const filterLocally = async (): Promise<PatientSummaryRow[] | null> => {
      const all = await getCachedData<PatientSummaryRow[]>('patients:');
      if (!all) return null;
      const term = params?.search?.trim().toLowerCase();
      return all.data.filter(
        (r) =>
          (!params?.status || r.status === params.status) &&
          (!term || [r.patient_identifier, r.display_label, r.bed_number].some((x) => x.toLowerCase().includes(term)))
      );
    };
    return getWithCache<PatientSummaryRow[]>(`/patients${qs}`, `patients:${qs}`, filterLocally).then(async (res) => {
      // Always keep an unfiltered copy so offline filtering/search works for any query.
      if (qs && !res.fromCache) void rawRequest('/patients').then((r) => r.json()).then((d) => setCachedData('patients:', d)).catch(() => undefined);
      return res;
    });
  },

  createPatient: (payload: PatientCreatePayload) => request<Patient>('/patients', { method: 'POST', body: JSON.stringify(payload) }),
  updatePatient: (id: string, payload: Partial<PatientCreatePayload>) => request<Patient>(`/patients/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  getPatientDetail: async (id: string): Promise<Cached<PatientDetailResponse>> => {
    const res = await getWithCache<PatientDetailResponse>(`/patients/${id}`, `patient:${id}`);
    return { ...res, data: overlayDetail(res.data, await pendingOps()) };
  },

  getResearchAssessment: (id: string, windowHours = 6) =>
    getWithCache<ResearchAssessment>(`/patients/${id}/research-assessment?window_hours=${windowHours}`, `research:${id}:${windowHours}`),

  validateObservation: (patientId: string, payload: ObservationCreatePayload) =>
    request<ValidationResult>(`/patients/${patientId}/observations/validate`, { method: 'POST', body: JSON.stringify(payload) }),

  submitObservation: (patientId: string, payload: ObservationCreatePayload) =>
    request<{ observation: Observation; validation: ValidationResult; generated_alerts: Alert[] }>(`/patients/${patientId}/observations`, { method: 'POST', body: JSON.stringify(payload) }),

  /** Records online; if the backend is unreachable the synthetic observation is queued durably on this device. */
  submitObservationOrQueue: (patientId: string, patientIdentifier: string, payload: ObservationCreatePayload) => {
    const stamped = {
      ...payload,
      recorded_at: payload.recorded_at ?? new Date().toISOString(),
      recorded_by: payload.recorded_by ?? getOperator(),
      is_synthetic: true,
    };
    return tryOrQueue(
      () => api.submitObservation(patientId, stamped),
      () => enqueueSyntheticObservation(patientId, patientIdentifier, stamped as unknown as Record<string, unknown>, 1)
    );
  },

  correctObservation: (observationId: string, payload: ObservationCreatePayload & { correction_reason: string }) =>
    request<{ observation: Observation; validation: ValidationResult; generated_alerts: Alert[] }>(`/observations/${observationId}/correct`, { method: 'POST', body: JSON.stringify(payload) }),

  correctObservationOrQueue: (
    patientId: string,
    patientIdentifier: string,
    observationId: string,
    payload: ObservationCreatePayload & { correction_reason: string },
  ) => {
    const stamped = {
      ...payload,
      recorded_at: payload.recorded_at ?? new Date().toISOString(),
      recorded_by: payload.recorded_by ?? getOperator(),
      is_synthetic: true,
    };
    return tryOrQueue(
      () => api.correctObservation(observationId, stamped),
      () => enqueueSyntheticCorrection(
        patientId,
        patientIdentifier,
        observationId,
        stamped as unknown as Record<string, unknown>,
      )
    );
  },

  listAlerts: async (params?: { status?: string; category?: string; patient_id?: string }): Promise<Cached<Alert[]>> => {
    const qs = listQuery(params);
    const filterLocally = async () => {
      const all = await getCachedData<Alert[]>('alerts:');
      return all ? all.data.filter((a) => (!params?.status || a.status === params.status) && (!params?.category || a.category === params.category) && (!params?.patient_id || a.patient_id === params.patient_id)) : null;
    };
    const res = await getWithCache<Alert[]>(`/alerts${qs}`, `alerts:${qs}`, filterLocally);
    if (qs && !res.fromCache) void rawRequest('/alerts').then((r) => r.json()).then((d) => setCachedData('alerts:', d)).catch(() => undefined);
    const withLocal = overlayAlerts(res.data, await pendingOps());
    return { ...res, data: params?.status ? withLocal.filter((a) => a.status === params.status) : withLocal };
  },

  getAlertDetail: (id: string) => getWithCache<AlertDetail>(`/alerts/${id}`, `alert:${id}`),

  acknowledgeAlertOrQueue: (alert: AlertRef, by: string) =>
    tryOrQueue(
      () => request<Alert>(`/alerts/${alert.id}/acknowledge`, { method: 'POST', body: JSON.stringify({ acknowledged_by: by }) }),
      () => enqueue({ op_type: 'alert.acknowledge', base_status: alert.status, payload: { alert_id: alert.id, actor: by }, label: `Acknowledge alert (${alert.patient_identifier ?? ''})`, patient_id: alert.patient_id, patient_identifier: alert.patient_identifier })
    ),

  resolveAlertOrQueue: (alert: AlertRef, by: string, notes?: string) =>
    tryOrQueue(
      () => request<Alert>(`/alerts/${alert.id}/resolve`, { method: 'POST', body: JSON.stringify({ resolved_by: by, resolution_notes: notes }) }),
      () => enqueue({ op_type: 'alert.resolve', base_status: alert.status, payload: { alert_id: alert.id, actor: by, notes }, label: `Resolve alert (${alert.patient_identifier ?? ''})`, patient_id: alert.patient_id, patient_identifier: alert.patient_identifier })
    ),

  escalateAlert: (alertId: string, actor: string, reason?: string) =>
    request<Alert>(`/alerts/${alertId}/escalate`, { method: 'POST', body: JSON.stringify({ actor, reason }) }),

  listTasks: (params?: { status?: string; patient_id?: string }) =>
    getWithCache<FollowUpTask[]>(`/tasks${listQuery(params)}`, `tasks:${listQuery(params)}`),

  createTask: (payload: { patient_id?: string | null; alert_id?: string | null; title: string; description?: string; owner: string; due_at?: string | null; source_type?: 'manual' | 'alert' | 'observation' | 'handover'; source_id?: string | null }) =>
    request<FollowUpTask>('/tasks', { method: 'POST', body: JSON.stringify(payload) }),

  completeTask: (taskId: string, completedBy: string) =>
    request<FollowUpTask>(`/tasks/${taskId}/complete`, { method: 'POST', body: JSON.stringify({ completed_by: completedBy }) }),

  cancelTask: (taskId: string) =>
    request<FollowUpTask>(`/tasks/${taskId}/cancel`, { method: 'POST' }),

  listHandovers: async (): Promise<Cached<Handover[]>> => {
    const res = await getWithCache<Handover[]>('/handovers', 'handovers');
    const pending = (await pendingOps()).filter((o) => o.op_type === 'handover.create').map(pendingHandover);
    return { ...res, data: [...pending, ...res.data] };
  },

  generateHandover: (payload: {
    patient_id?: string | null;
    outgoing_staff_id: string;
    incoming_staff_id: string;
    shift_label?: string;
    handover_notes?: string | null;
    outstanding_actions?: string[];
    save_draft?: boolean;
  }) =>
    request<Handover>('/handovers/generate', { method: 'POST', body: JSON.stringify(payload) }),

  getHandover: (handoverId: string) => request<Handover>(`/handovers/${handoverId}`),

  receiveHandover: (handoverId: string, receivedBy: string) =>
    request<Handover>(`/handovers/${handoverId}/receipt`, {
      method: 'POST',
      body: JSON.stringify({ received_by: receivedBy }),
    }),

  completeHandover: (handoverId: string, payload: { outgoing_staff_id?: string; incoming_staff_id?: string }) =>
    request<Handover>(`/handovers/${handoverId}/complete`, { method: 'POST', body: JSON.stringify(payload) }),

  /** Creates a reviewable handover draft. Offline: a local-only draft is queued for storage, not receipt confirmation. */
  createHandoverOrQueue: async (payload: { patient_id?: string | null; outgoing_staff_id: string; incoming_staff_id: string }) => {
    try {
      const draft = await api.generateHandover({ ...payload, save_draft: true });
      return { queued: false as const, result: draft };
    } catch (err) {
      if (!(err instanceof ApiError && err.isNetworkError)) throw err;
      const built = await buildOfflineHandover(payload.patient_id ?? null, payload.outgoing_staff_id, payload.incoming_staff_id);
      const op = await enqueue({
        op_type: 'handover.create',
        payload: { ...payload, patient_id: payload.patient_id ?? null, summary_text: built.summary_text, summary_data: built.summary_data },
        label: payload.patient_id ? 'Patient handover' : 'Ward handover',
        patient_id: payload.patient_id ?? null,
      });
      return { queued: true as const, op };
    }
  },

  listSignals: (patientId?: string) => {
    const qs = patientId ? `?patient_id=${encodeURIComponent(patientId)}` : '';
    return getWithCache<UploadedSignal[]>(`/signals${qs}`, `signals:${qs}`);
  },

  uploadSignal: (file: File, patientId?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (patientId) formData.append('patient_id', patientId);
    return request<UploadedSignal>('/signals/upload', { method: 'POST', body: formData });
  },

  fetchSignalImageBlobUrl: async (imageUrl: string): Promise<string> => {
    const path = imageUrl.replace(/^\/api\/v1/, '');
    const res = await rawRequest(path);
    return URL.createObjectURL(await res.blob());
  },

  updateSignalManual: (
    signalId: string,
    payload: {
      baseline_fhr?: number | null;
      variability_bpm?: number | null;
      accelerations_present?: boolean | null;
      decelerations_type?: string | null;
      contractions_per_10min?: number | null;
      signal_quality_score?: number | null;
      manual_notes?: string;
      corrected_by?: string;
    }
  ) => request<UploadedSignal>(`/signals/${signalId}/manual`, { method: 'PATCH', body: JSON.stringify(payload) }),

  getSettings: () => getWithCache<ClinicalConfig>('/settings', 'settings'),
  updateSettings: (payload: { validation?: Record<string, number>; demo_alerts?: Record<string, number>; reason?: string }) => request<ClinicalConfig>('/settings', { method: 'PUT', body: JSON.stringify(payload) }),
  resetSettings: () => request<ClinicalConfig>('/settings/reset', { method: 'POST' }),

  /** Non-destructive: only seeds when the database has no patients. */
  initializeDemoData: () => request<{ seeded: boolean; patients?: number; message?: string }>('/settings/demo-data/initialize', { method: 'POST' }),

  sweepOverdue: () => request<{ alerts_created: number }>('/monitoring/sweep', { method: 'POST' }),
  listAudit: (limit = 50) => request<Array<{ id: string; occurred_at: string; actor: string; action: string; entity_type: string | null; entity_id: string | null; outcome: string }>>(`/audit?limit=${limit}`),
  getAlertFatigue: () => request<{ designation: string; clinical_measure: boolean; alert_counts: { total: number; active: number; acknowledged: number; resolved: number; escalated: number }; acknowledgment: { counted: number; average_delay_seconds: number | null; unacknowledged: number }; duplicate_observation: { duplicate_like_rows_observed: number; method: string }; limitation: string }>('/alerts/fatigue'),

  exportAll: async (): Promise<Blob> => (await rawRequest('/export')).blob(),

  /** Fetch everything needed for offline use. Safe to call repeatedly. */
  warmOfflineCache: async (): Promise<{ patients: number }> => {
    const patients = await request<PatientSummaryRow[]>('/patients');
    await setCachedData('patients:', patients);
    await Promise.all([
      request<DashboardResponse>('/dashboard').then((d) => setCachedData('dashboard', d)),
      request<Alert[]>('/alerts').then((d) => setCachedData('alerts:', d)),
      request<Handover[]>('/handovers').then((d) => setCachedData('handovers', d)),
      request<UploadedSignal[]>('/signals').then((d) => setCachedData('signals:', d)),
      request<ClinicalConfig>('/settings').then((d) => setCachedData('settings', d)),
      request<SystemInfo>('/system/info').then((d) => setCachedData('system-info', d)),
    ]);
    for (let i = 0; i < patients.length; i += 4) {
      await Promise.all(
        patients.slice(i, i + 4).map(async (p) => {
          const d = await request<PatientDetailResponse>(`/patients/${p.id}`);
          await setCachedData(`patient:${p.id}`, d);
          await request<ResearchAssessment>(`/patients/${p.id}/research-assessment?window_hours=6`).then((r) => setCachedData(`research:${p.id}:6`, r)).catch(() => undefined);
        })
      );
    }
    await setCachedData('warm-meta', { at: new Date().toISOString(), patients: patients.length });
    return { patients: patients.length };
  },
};
