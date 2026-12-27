import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Check, CheckCheck, Info, RefreshCw, ShieldAlert, X } from 'lucide-react';
import { api, ApiError, type AlertDetail } from '../services/api';
import { getOperator, setOperator } from '../services/appSettings';
import type { Alert } from '../types';
import { CategoryLabel, PendingSyncBadge, SeverityBadge } from '../components/StatusBadges';
import { formatDateTime } from '../utils/formatters';
import { useConnection } from '../hooks/useConnection';

const EVENT_LABEL: Record<string, string> = {
  alert_triggered: 'Alert raised',
  alert_acknowledged: 'Acknowledged',
  alert_resolved: 'Resolved',
  alert_escalated: 'Escalated (simulated)',
};

function AlertDrawer({ alert, onClose }: { alert: Alert; onClose: () => void }) {
  const [detail, setDetail] = useState<AlertDetail | null>(null);
  const [fromCache, setFromCache] = useState(false);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    setDetail(null);
    setUnavailable(false);
    api
      .getAlertDetail(alert.id)
      .then((r) => {
        setDetail(r.data);
        setFromCache(r.fromCache);
      })
      .catch(() => setUnavailable(true));
  }, [alert.id, alert.status]);

  const obs = detail?.supporting_observation;
  const ruleMetadata = alert.rule_metadata ?? {};
  const ruleId = typeof ruleMetadata.rule_id === 'string' ? ruleMetadata.rule_id : 'unknown';
  const approvalStatus = typeof ruleMetadata.approval_status === 'string'
      ? ruleMetadata.approval_status
      : 'UNVERIFIED — DEMONSTRATION RULE ONLY';
  return (
    <aside className="fixed inset-y-0 right-0 z-40 flex w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900" aria-label="Alert details" data-testid="alert-drawer">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
        <h2 className="text-sm font-semibold">Alert details</h2>
        <button type="button" onClick={onClose} className="rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-800" aria-label="Close details">
          <X className="h-4 w-4" />
        </button>
      </div>
      <div className="flex-1 space-y-4 overflow-y-auto p-4 text-[13px]">
        <div className="flex flex-wrap items-center gap-2">
          <SeverityBadge severity={alert.severity} />
          <CategoryLabel category={alert.category} />
          <span className="rounded border border-slate-300 px-1.5 py-0.5 text-[11px] font-semibold uppercase">{alert.status}</span>
          {alert.pending_sync && <PendingSyncBadge />}
        </div>
        <p className="text-sm font-medium">{alert.triggering_observation}</p>

        <section className="rounded-md border border-amber-300/70 bg-amber-50 p-3 text-amber-950 dark:border-amber-800/60 dark:bg-amber-950/30 dark:text-amber-100">
          <div className="mb-1 flex items-center gap-1.5 font-semibold"><Info className="h-3.5 w-3.5" /> Why this alert was generated</div>
          <p>{alert.explanation}</p>
          <p className="mt-2 text-xs">
            {detail ? detail.generated_by : 'Configurable demonstration rule'}. This is <strong>not a validated clinical alarm</strong>; the thresholds are editable demonstration values.
          </p>
          <p className="mt-2 text-xs"><strong>Rule:</strong> {ruleId} · {approvalStatus}</p>
        </section>

        {obs ? (
          <section>
            <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Supporting observation</h3>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-1 rounded-md border border-slate-200 p-3 dark:border-slate-700">
              <dt className="text-slate-500">Recorded</dt><dd>{formatDateTime(obs.recorded_at)}</dd>
              <dt className="text-slate-500">FHR</dt><dd>{obs.fetal_heart_rate ?? '–'} bpm</dd>
              <dt className="text-slate-500">Maternal pulse</dt><dd>{obs.maternal_pulse ?? '–'} bpm</dd>
              <dt className="text-slate-500">Blood pressure</dt><dd>{obs.systolic_bp ?? '–'}/{obs.diastolic_bp ?? '–'} mmHg</dd>
              <dt className="text-slate-500">Temperature</dt><dd>{obs.temperature_c ?? '–'} °C</dd>
              <dt className="text-slate-500">Contractions</dt><dd>{obs.contractions_per_10min ?? '–'} /10 min</dd>
              <dt className="text-slate-500">Recorded by</dt><dd>{obs.recorded_by}</dd>
            </dl>
          </section>
        ) : (
          <p className="text-xs text-slate-500">{alert.category === 'observation_overdue' ? 'This alert is based on the absence of a recent observation, so there is no supporting observation.' : unavailable ? 'Supporting observation is not available offline for this alert.' : 'Loading…'}</p>
        )}

        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Status history</h3>
          {detail ? (
            <ol className="space-y-2 border-l-2 border-slate-200 pl-3 dark:border-slate-700">
              {detail.history.map((h) => (
                <li key={h.id}>
                  <div className="font-medium">{EVENT_LABEL[h.event_type] ?? h.event_type}</div>
                  <div className="text-xs text-slate-500">{formatDateTime(h.occurred_at)} · {h.actor}{(h.details as { via?: string }).via === 'offline_sync' ? ' · recorded offline, synced later' : ''}</div>
                </li>
              ))}
              {alert.pending_sync && <li className="text-xs font-medium text-amber-800 dark:text-amber-300">Latest change is saved on this device and waiting to sync.</li>}
            </ol>
          ) : (
            <p className="text-xs text-slate-500">{unavailable ? 'Detailed history was not stored on this device. Open this alert once while online to keep a copy.' : 'Loading…'}</p>
          )}
          {fromCache && detail && <p className="mt-2 text-xs text-slate-500">Showing the copy stored on this device.</p>}
        </section>
        <div className="flex flex-wrap gap-3">
          <Link to={`/patients/${alert.patient_id}`} className="inline-block text-xs font-semibold text-sky-700 underline dark:text-sky-400">Open patient workspace</Link>
          <Link to={`/tasks?patient_id=${encodeURIComponent(alert.patient_id)}&alert_id=${encodeURIComponent(alert.id)}&title=${encodeURIComponent(`Review ${ruleId} alert`)}`} className="inline-block text-xs font-semibold text-sky-700 underline dark:text-sky-400">Create follow-up task</Link>
        </div>
      </div>
    </aside>
  );
}

export function ClinicalAlerts() {
  const { online } = useConnection();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'acknowledged' | 'resolved'>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [actorId, setActorId] = useState(getOperator());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [fromCache, setFromCache] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [selected, setSelected] = useState<Alert | null>(null);

  const loadAlerts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listAlerts({
        status: statusFilter === 'all' ? undefined : statusFilter,
        category: categoryFilter === 'all' ? undefined : categoryFilter,
      });
      setAlerts(res.data);
      setFromCache(res.fromCache);
      setSelected((cur) => (cur ? res.data.find((a) => a.id === cur.id) ?? cur : cur));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load alerts.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, categoryFilter]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts, online]);

  const runAction = async (a: Alert, fn: () => Promise<{ queued: boolean } | unknown>) => {
    setBusyId(a.id);
    setError(null);
    setNotice(null);
    try {
      const out = await fn();
      if (out && typeof out === 'object' && 'queued' in out && (out as { queued: boolean }).queued) setNotice('Saved on this device. It will be sent when the connection returns.');
      await loadAlerts();
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : 'Action failed.';
      setError(err instanceof ApiError && err.status === 409 ? `${msg} The list has been refreshed with the current state.` : msg);
      if (err instanceof ApiError && err.status === 409) await loadAlerts();
    } finally {
      setBusyId(null);
    }
  };
  const actor = () => actorId.trim() || getOperator();

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-2 rounded-lg border border-amber-300/70 bg-amber-50 px-4 py-2.5 text-[13px] text-amber-950 dark:border-amber-900/70 dark:bg-amber-950/40 dark:text-amber-100">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          <strong>These are not validated clinical alarms.</strong> Alerts come from configurable demonstration rules and exist to demonstrate the review workflow. Never rely on them for patient care.
        </span>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1 rounded-md border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-900" role="group" aria-label="Status filter">
            {(['all', 'active', 'acknowledged', 'resolved'] as const).map((st) => (
              <button key={st} type="button" onClick={() => setStatusFilter(st)} aria-pressed={statusFilter === st}
                className={`rounded px-2.5 py-1 text-xs font-medium capitalize ${statusFilter === st ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100' : 'text-slate-600 dark:text-slate-400'}`}>
                {st}
              </button>
            ))}
          </div>
          <select aria-label="Category filter" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900">
            <option value="all">All categories</option>
            <option value="critical_review">Critical review</option>
            <option value="urgent_review">Urgent review</option>
            <option value="observation_overdue">Observation overdue</option>
            <option value="data_quality_warning">Data quality warning</option>
            <option value="labour_progression_concern">Labour progression concern</option>
          </select>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <label htmlFor="operator" className="text-slate-500 dark:text-slate-400">Acting as</label>
          <input id="operator" type="text" value={actorId} maxLength={64}
            onChange={(e) => { setActorId(e.target.value); setOperator(e.target.value); }}
            className="w-32 rounded border border-slate-200 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-900" />
          <button type="button" onClick={() => void loadAlerts()} className="inline-flex items-center gap-1 rounded border border-slate-200 bg-white px-2.5 py-1 font-medium hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900">
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
          </button>
        </div>
      </div>

      {fromCache && <div className="rounded border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100">Showing the copy of alerts stored on this device. Actions you take are queued.</div>}
      {notice && <div role="status" className="rounded border border-sky-300 bg-sky-50 px-3 py-2 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-100">{notice}</div>}
      {error && <div role="alert" className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">{error}</div>}

      <div className="space-y-2.5" data-testid="alert-list">
        {loading && alerts.length === 0 ? (
          <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">Loading alerts…</div>
        ) : alerts.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center dark:border-slate-700 dark:bg-slate-900">
            <div className="text-sm font-medium">No alerts match these filters</div>
            <div className="mt-1 text-xs text-slate-500">Alerts appear here when a demonstration rule is triggered by a recorded observation.</div>
          </div>
        ) : (
          alerts.map((a) => (
            <div key={a.id} className={`rounded-lg border bg-white p-4 text-[13px] dark:bg-slate-900 ${selected?.id === a.id ? 'border-sky-500' : 'border-slate-200 dark:border-slate-800'}`} data-testid="alert-row">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <SeverityBadge severity={a.severity} />
                    <CategoryLabel category={a.category} />
                    <span className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[11px] font-semibold uppercase dark:border-slate-700 dark:bg-slate-800" data-testid="alert-status">{a.status}</span>
                    {a.pending_sync && <PendingSyncBadge />}
                    {a.escalation_level > 0 && <span className="rounded border border-rose-300 bg-rose-50 px-1.5 py-0.5 text-[11px] font-semibold text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">Escalation L{a.escalation_level}</span>}
                    <Link to={`/patients/${a.patient_id}`} className="font-semibold text-sky-700 hover:underline dark:text-sky-400">{a.patient_identifier || a.patient_id}</Link>
                    {a.bed_number && <span className="whitespace-nowrap text-slate-500">Bed {a.bed_number}</span>}
                    <span className="text-slate-400">{formatDateTime(a.created_at)}</span>
                  </div>
                  <div className="text-sm font-medium">{a.triggering_observation}</div>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                    {a.acknowledged_by && <span>Acknowledged by <strong>{a.acknowledged_by}</strong> {formatDateTime(a.acknowledged_at)}</span>}
                    {a.resolved_by && <span>Resolved by <strong>{a.resolved_by}</strong> {formatDateTime(a.resolved_at)}{a.resolution_notes ? ` (${a.resolution_notes})` : ''}</span>}
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <button type="button" onClick={() => setSelected(a)} className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800">Why &amp; history</button>
                  {a.status === 'active' && (
                    <button type="button" disabled={busyId === a.id} onClick={() => void runAction(a, () => api.acknowledgeAlertOrQueue(a, actor()))}
                      className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800">
                      <Check className="h-3.5 w-3.5" /> Acknowledge
                    </button>
                  )}
                  {a.status !== 'resolved' && (
                    <>
                      <button type="button" disabled={busyId === a.id || !online} title={!online ? 'Escalation requires a connection' : undefined} onClick={() => void runAction(a, () => api.escalateAlert(a.id, actor(), 'Simulated ward escalation'))}
                        className="inline-flex items-center gap-1 rounded border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100 disabled:opacity-50 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200">
                        <ArrowUpRight className="h-3.5 w-3.5" /> Escalate (simulated)
                      </button>
                      <button type="button" disabled={busyId === a.id} onClick={() => void runAction(a, () => api.resolveAlertOrQueue(a, actor(), 'Reviewed and closed in prototype workflow'))}
                        className="inline-flex items-center gap-1 rounded bg-sky-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-sky-800 disabled:opacity-50">
                        <CheckCheck className="h-3.5 w-3.5" /> Resolve
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
      {selected && <AlertDrawer alert={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}
