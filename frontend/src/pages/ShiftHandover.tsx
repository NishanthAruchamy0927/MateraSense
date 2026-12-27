import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, ClipboardCheck, FileText, Printer } from 'lucide-react';
import { api, ApiError, buildOfflineHandover } from '../services/api';
import { enqueue } from '../services/outbox';
import { getOperator } from '../services/appSettings';
import { PendingSyncBadge } from '../components/StatusBadges';
import { useConnection } from '../hooks/useConnection';
import type { Handover, PatientSummaryRow } from '../types';
import { formatDateTime, formatStage } from '../utils/formatters';

export function ShiftHandover() {
  const [patients, setPatients] = useState<PatientSummaryRow[]>([]);
  const [handovers, setHandovers] = useState<Handover[]>([]);
  const [activeHandover, setActiveHandover] = useState<Handover | null>(null);
  const [scopePatientId, setScopePatientId] = useState<string>('');
  const [shiftLabel, setShiftLabel] = useState('');
  const [handoverNotes, setHandoverNotes] = useState('');
  const [outstandingActions, setOutstandingActions] = useState('');
  const [outgoingStaff, setOutgoingStaff] = useState(getOperator());
  const [incomingStaff, setIncomingStaff] = useState('');
  const [receiptIdentity, setReceiptIdentity] = useState('');
  const [viewMode, setViewMode] = useState<'structured' | 'text'>('structured');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const { online } = useConnection();

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ptsRes, hoRes] = await Promise.all([
        api.listPatients({ status: 'active' }),
        api.listHandovers(),
      ]);
      setPatients(ptsRes.data);
      setHandovers(hoRes.data);
      setActiveHandover((current) => current || hoRes.data[0] || null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load handover workspace.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    setNotice(null);
    const outgoing = outgoingStaff.trim() || getOperator();
    const incoming = incomingStaff.trim();
    if (incoming.length < 2) {
      setError('Enter the incoming staff member.');
      setGenerating(false);
      return;
    }
    if (shiftLabel.trim().length < 2) {
      setError('Enter a shift identifier before generating the handover.');
      setGenerating(false);
      return;
    }
    try {
      const ho = await api.generateHandover({
        patient_id: scopePatientId || null,
        outgoing_staff_id: outgoing,
        incoming_staff_id: incoming,
        shift_label: shiftLabel.trim(),
        handover_notes: handoverNotes.trim() || null,
        outstanding_actions: outstandingActions.split(/\r?\n/).map((action) => action.trim()).filter(Boolean),
        save_draft: true,
      });
      setActiveHandover(ho);
      setReceiptIdentity('');
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.isNetworkError) {
        // Offline: build the summary on this device from the locally stored records (labelled as such).
        try {
          const built = await buildOfflineHandover(scopePatientId || null, outgoing, incoming);
          setActiveHandover({
            id: 'local:draft', patient_id: scopePatientId || null, scope: scopePatientId ? 'patient' : 'ward',
            outgoing_staff_id: outgoing, incoming_staff_id: incoming, status: 'draft', summary_text: built.summary_text,
            summary_data: {
              ...built.summary_data,
              shift_label: shiftLabel.trim(),
              handover_notes: handoverNotes.trim() || null,
              outstanding_actions: outstandingActions.split(/\r?\n/).map((action) => action.trim()).filter(Boolean),
            },
            confirmed_snapshot: null, received_by: null, received_at: null, completed_at: null,
            created_at: new Date().toISOString(), is_synthetic: true,
          });
          setNotice('Offline: this review is local only. Incoming staff receipt must be confirmed while online.');
        } catch (e2) {
          setError(e2 instanceof Error ? e2.message : 'Could not build an offline handover.');
        }
      } else {
        setError(err instanceof ApiError ? err.message : 'Handover generation failed.');
      }
    } finally {
      setGenerating(false);
    }
  };

  const handleReceipt = async () => {
    if (!activeHandover) return;
    setError(null);
    if (!online || activeHandover.id === 'local:draft') {
      setError('Connect to the application to persist and confirm incoming staff receipt.');
      return;
    }
    if (receiptIdentity.trim() !== activeHandover.incoming_staff_id) {
      setError('The receipt identity must match the self-declared incoming staff member.');
      return;
    }
    try {
      const updated = await api.receiveHandover(activeHandover.id, receiptIdentity.trim());
      setActiveHandover(updated);
      setHandovers((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice('Incoming staff receipt was recorded. This historical snapshot is read-only.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not record incoming staff receipt.');
    }
  };

  const handleQueueOfflineDraft = async () => {
    if (!activeHandover || activeHandover.id !== 'local:draft') return;
    try {
      await enqueue({
        op_type: 'handover.create',
        payload: {
          patient_id: activeHandover.patient_id,
          outgoing_staff_id: activeHandover.outgoing_staff_id,
          incoming_staff_id: activeHandover.incoming_staff_id,
          summary_text: activeHandover.summary_text,
          summary_data: activeHandover.summary_data,
        },
        label: activeHandover.patient_id ? 'Patient handover draft' : 'Ward handover draft',
        patient_id: activeHandover.patient_id,
      });
      setNotice('Handover draft queued for sync. Incoming staff must review and confirm receipt online.');
      setActiveHandover(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not queue the offline handover draft.');
    }
  };

  return (
    <div className="space-y-4">
      {/* Generator Controls */}
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold">Shift handover</h2>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Compiled from stored observations, open alerts and recent events using a fixed template. It is not an independent clinical assessment.
            </p>
          </div>
        </div>

        <p className="mb-3 text-[11px] text-amber-700 dark:text-amber-300">
          Staff names are self-declared demonstration identities, not authenticated accounts or clinical accountability.
        </p>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block font-medium" htmlFor="shifthandover-scope">Scope</label>
            <select id="shifthandover-scope"
              value={scopePatientId}
              onChange={(e) => setScopePatientId(e.target.value)}
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="">All Active Ward Patients</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.patient_identifier} (Bed {p.bed_number})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block font-medium" htmlFor="shifthandover-outgoing-staff">Outgoing staff</label>
            <input id="shifthandover-outgoing-staff"
              type="text"
              value={outgoingStaff}
              onChange={(e) => setOutgoingStaff(e.target.value)}
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium" htmlFor="shifthandover-incoming-staff">Incoming staff</label>
            <input id="shifthandover-incoming-staff"
              type="text"
              value={incomingStaff}
              onChange={(e) => setIncomingStaff(e.target.value)}
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium" htmlFor="shifthandover-shift">Shift identifier</label>
            <input id="shifthandover-shift" type="text" value={shiftLabel} onChange={(e) => setShiftLabel(e.target.value)}
              placeholder="e.g. Night shift 19:00-07:00"
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div className="flex items-end">
            <button
              type="button"
              disabled={generating}
              onClick={() => void handleGenerate()}
              className="w-full rounded bg-slate-900 px-3 py-1.5 font-medium text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              {generating ? 'Generating…' : online ? 'Generate summary' : 'Generate summary (offline)'}
            </button>
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block font-medium" htmlFor="shifthandover-notes">Handover notes</label>
            <textarea id="shifthandover-notes" rows={2} maxLength={2000} value={handoverNotes}
              onChange={(e) => setHandoverNotes(e.target.value)}
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block font-medium" htmlFor="shifthandover-actions">Outstanding actions (one per line)</label>
            <textarea id="shifthandover-actions" rows={2} value={outstandingActions}
              onChange={(e) => setOutstandingActions(e.target.value)}
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
          </div>
        </div>
      </div>

      {notice && <div role="status" className="rounded border border-sky-300 bg-sky-50 px-3 py-2 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-100">{notice}</div>}
      {error && (
        <div role="alert" className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Handover Preview */}
        <div className="space-y-3 lg:col-span-8">
          {loading && !activeHandover ? (
            <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              Loading handover records...
            </div>
          ) : !activeHandover ? (
            <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              Generate a shift handover summary from current database records.
            </div>
          ) : (
            <div className="print-area rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900" data-testid="handover-preview">
              <div className="hidden print:block">
                <h1 className="text-lg font-bold">MaternaSense AI - Shift handover</h1>
                <p className="text-xs">Research prototype, synthetic data. Not a validated clinical document. Printed {formatDateTime(new Date().toISOString())}.</p>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <ClipboardCheck className="h-4 w-4 text-sky-600" />
                    <span className="text-sm font-semibold">
                      Handover Review ({activeHandover.summary_data.patient_count} patient(s))
                    </span>
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                        activeHandover.status === 'completed'
                          ? 'border-emerald-300 bg-emerald-50 text-emerald-700 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300'
                          : 'border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-300'
                      }`}
                    >
                      {activeHandover.status}
                    </span>
                    {activeHandover.pending_sync && <PendingSyncBadge />}
                    {activeHandover.id === 'local:draft' && <span className="rounded border border-amber-400 bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-amber-900">built offline</span>}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {activeHandover.summary_data.shift_label || 'Unspecified shift'} ·{' '}
                    {activeHandover.outgoing_staff_id} → {activeHandover.incoming_staff_id} ·{' '}
                    {formatDateTime(activeHandover.created_at)}
                  </div>
                </div>

                <div className="no-print flex items-center gap-2">
                  <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800">
                    <Printer className="h-3.5 w-3.5" /> Print / PDF
                  </button>
                  <div className="flex rounded border border-slate-200 p-0.5 text-[11px] dark:border-slate-700">
                    <button
                      type="button"
                      onClick={() => setViewMode('structured')}
                      className={`rounded px-2 py-0.5 font-medium ${
                        viewMode === 'structured'
                          ? 'bg-slate-900 text-white dark:bg-slate-800'
                          : 'text-slate-600 dark:text-slate-400'
                      }`}
                    >
                      Structured
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode('text')}
                      className={`rounded px-2 py-0.5 font-medium ${
                        viewMode === 'text'
                          ? 'bg-slate-900 text-white dark:bg-slate-800'
                          : 'text-slate-600 dark:text-slate-400'
                      }`}
                    >
                      Plain Text
                    </button>
                  </div>

                </div>
              </div>

              <div className="border-b border-slate-200 px-4 py-3 text-xs dark:border-slate-800">
                {activeHandover.status === 'completed' ? (
                  <p role="status" className="font-medium text-emerald-700 dark:text-emerald-300">
                    Receipt confirmed by {activeHandover.received_by || activeHandover.incoming_staff_id}
                    {activeHandover.received_at ? ` · ${formatDateTime(activeHandover.received_at)}` : ''}
                    {' '}· historical record is read-only
                  </p>
                ) : activeHandover.id === 'local:draft' ? (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                    <p className="text-amber-800 dark:text-amber-200">Offline review only; receipt cannot be confirmed until this draft is stored by the server.</p>
                    <button type="button" onClick={() => void handleQueueOfflineDraft()}
                      className="rounded border border-amber-400 px-3 py-1.5 text-xs font-medium text-amber-900 dark:text-amber-200">
                      Queue draft for sync
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
                    <div className="flex-1">
                      <label className="mb-1 block font-medium" htmlFor="handover-receipt-identity">
                        Incoming staff receipt identity
                      </label>
                      <input id="handover-receipt-identity" type="text" value={receiptIdentity}
                        onChange={(e) => setReceiptIdentity(e.target.value)}
                        placeholder={activeHandover.incoming_staff_id}
                        className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
                      <p className="mt-1 text-[11px] text-slate-500">Re-enter the declared incoming identity after reviewing this snapshot.</p>
                    </div>
                    <button type="button" disabled={!online || receiptIdentity.trim() !== activeHandover.incoming_staff_id}
                      onClick={() => void handleReceipt()}
                      className="inline-flex items-center justify-center gap-1 rounded bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Confirm receipt
                    </button>
                  </div>
                )}
              </div>

              {(activeHandover.summary_data.handover_notes || activeHandover.summary_data.outstanding_actions?.length) && (
                <div className="space-y-2 border-b border-slate-200 bg-slate-50 px-4 py-3 text-xs dark:border-slate-800 dark:bg-slate-950">
                  {activeHandover.summary_data.handover_notes && (
                    <div><strong>Handover notes:</strong> {activeHandover.summary_data.handover_notes}</div>
                  )}
                  {!!activeHandover.summary_data.outstanding_actions?.length && (
                    <div>
                      <strong>Outstanding actions:</strong>
                      <ul className="ml-5 mt-1 list-disc">
                        {activeHandover.summary_data.outstanding_actions.map((action, index) => <li key={`${index}-${action}`}>{action}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {viewMode === 'text' ? (
                <pre className="max-h-[580px] overflow-auto whitespace-pre-wrap bg-slate-50 p-4 tabular-nums text-[11px] leading-relaxed text-slate-800 dark:bg-slate-950 dark:text-slate-200">
                  {activeHandover.summary_text}
                </pre>
              ) : (
                <div className="divide-y divide-slate-200 dark:divide-slate-800">
                  {activeHandover.summary_data.patients.map((b) => (
                    <div key={b.patient_id} className="space-y-2 p-4 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="tabular-nums font-semibold text-sky-700 dark:text-sky-400">
                            {b.patient_identifier}
                          </span>
                          <span className="tabular-nums text-slate-500">Bed {b.bed_number}</span>
                          <span className="rounded border border-slate-200 px-1.5 py-0.5 text-[11px] dark:border-slate-700">
                            {formatStage(b.labour_stage)}
                          </span>
                          {b.is_overdue && (
                            <span className="rounded border border-rose-300 bg-rose-50 px-1.5 py-0.5 text-[10px] font-semibold text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
                              OVERDUE ({b.minutes_since_last_observation}m)
                            </span>
                          )}
                        </div>
                        <span className="text-[11px] text-slate-500">
                          {b.active_alerts.length} active alert(s)
                        </span>
                      </div>

                      {b.latest_observation ? (
                        <div className="rounded bg-slate-50 p-2 tabular-nums text-[11px] dark:bg-slate-950">
                          <div className="mb-1 text-slate-500">Latest observation · {formatDateTime(b.latest_observation.recorded_at)}</div>
                          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                          <div>FHR: {b.latest_observation.fetal_heart_rate ?? '—'}</div>
                          <div>Pulse: {b.latest_observation.maternal_pulse ?? '—'}</div>
                          <div>
                            BP:{' '}
                            {b.latest_observation.systolic_bp
                              ? `${b.latest_observation.systolic_bp}/${b.latest_observation.diastolic_bp}`
                              : '—'}
                          </div>
                          <div>Dil: {b.latest_observation.cervical_dilation_cm ?? '—'} cm</div>
                          <div>Cont: {b.latest_observation.contractions_per_10min ?? '—'}/10m</div>
                          </div>
                        </div>
                      ) : (
                        <div className="text-[11px] italic text-slate-500">
                          No stored observations yet.
                        </div>
                      )}

                      {b.active_alerts.length > 0 && (
                        <div className="space-y-1 text-[11px] text-rose-700 dark:text-rose-300">
                          <strong>Unresolved alerts:</strong>
                          {b.active_alerts.map((alert) => (
                            <div key={alert.id} className="rounded border border-rose-200 px-2 py-1 dark:border-rose-900">
                              [{alert.severity.toUpperCase()} / {alert.status}] {alert.triggering_observation}
                              {alert.acknowledged_by && <span> · acknowledged by {alert.acknowledged_by}{alert.acknowledged_at ? ` at ${formatDateTime(alert.acknowledged_at)}` : ''}</span>}
                            </div>
                          ))}
                        </div>
                      )}

                      {!!b.open_tasks?.length && (
                        <div className="space-y-1 text-[11px] text-amber-800 dark:text-amber-200">
                          <strong>Open follow-up tasks:</strong>
                          {b.open_tasks.map((task) => (
                            <div key={task.id} className="rounded border border-amber-200 px-2 py-1 dark:border-amber-900">
                              {task.title} · owner: {task.owner} · due: {task.due_at ? formatDateTime(task.due_at) : 'not set'}
                            </div>
                          ))}
                        </div>
                      )}

                      {!!b.recent_observations?.length && b.recent_observations.length > 1 && (
                        <details className="text-[11px] text-slate-600 dark:text-slate-300">
                          <summary className="cursor-pointer">Recent observations ({b.recent_observations.length})</summary>
                          <ul className="mt-1 space-y-1">
                            {b.recent_observations.slice(1).map((observation) => (
                              <li key={observation.id}>
                                {formatDateTime(observation.recorded_at)} · FHR {observation.fetal_heart_rate ?? '—'} · Pulse {observation.maternal_pulse ?? '—'}
                              </li>
                            ))}
                          </ul>
                        </details>
                      )}

                      <div className="text-[11px] text-slate-600 dark:text-slate-300">
                        <strong>Pending Actions:</strong> {b.pending_actions.join(' ')}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Handover History */}
        <div className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:col-span-4">
          <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">Handover History</h3>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {handovers.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => setActiveHandover(h)}
                className={`flex w-full items-start justify-between gap-2 px-4 py-3 text-left text-xs hover:bg-slate-50 dark:hover:bg-slate-800/50 ${
                  activeHandover?.id === h.id ? 'bg-slate-50 dark:bg-slate-800/70' : ''
                }`}
              >
                <div className="space-y-0.5">
                  <div className="flex items-center gap-1.5 font-medium">
                    <FileText className="h-3.5 w-3.5 text-slate-400" />
                    <span>
                      {h.outgoing_staff_id} → {h.incoming_staff_id}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {formatDateTime(h.created_at)} · {h.summary_data.patient_count} patient(s)
                  </div>
                </div>
                {h.pending_sync && <PendingSyncBadge />}
                <span
                  className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                    h.status === 'completed'
                      ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                      : 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300'
                  }`}
                >
                  {h.status}
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
