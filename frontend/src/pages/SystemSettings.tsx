import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Database, Download, DownloadCloud, HardDrive, KeyRound, RefreshCw, RotateCcw, ShieldAlert, Trash2 } from 'lucide-react';
import { api, ApiError, type SystemInfo } from '../services/api';
import { getOperator, getToken, setOperator, setToken } from '../services/appSettings';
import { getLanguage, setLanguage, t, type InterfaceLanguage } from '../utils/i18n';
import { removeOp, updateOp, type OutboxOp } from '../services/outbox';
import { storageEstimate, requestPersistentStorage } from '../services/db';
import { cacheSummary, clearAllCachedData } from '../services/offlineCache';
import { useConnection } from '../hooks/useConnection';
import { formatDateTime } from '../utils/formatters';
import type { ClinicalConfig } from '../types';

const card = 'rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900';
const btn = 'inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-[13px] font-medium hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800';
const btnPrimary = 'inline-flex items-center gap-1.5 rounded bg-sky-700 px-3 py-1.5 text-[13px] font-semibold text-white hover:bg-sky-800 disabled:opacity-50';

const STATUS_STYLE: Record<string, string> = {
  implemented: 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200',
  demonstration: 'border-sky-300 bg-sky-50 text-sky-800 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-200',
  experimental: 'border-violet-300 bg-violet-50 text-violet-800 dark:border-violet-800 dark:bg-violet-950/40 dark:text-violet-200',
  not_implemented: 'border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300',
};

type Issue = { code: string; reason: string };
const validationOf = (o: OutboxOp) => (o.server_result?.validation ?? null) as { is_valid: boolean; errors: Issue[]; warnings: Issue[] } | null;
const issuesOf = (o: OutboxOp): Issue[] => {
  const v = validationOf(o);
  return v ? [...v.errors, ...v.warnings] : [];
};
/** Only a *valid* observation that carries warnings can be confirmed; a hard error can never be forced through. */
const canAcceptWarnings = (o: OutboxOp) =>
  (o.op_type === 'observation.create' || o.op_type === 'observation.correct') &&
  o.state === 'rejected' &&
  !!validationOf(o)?.is_valid;

function fmtBytes(n?: number) {
  if (n === undefined) return 'unknown';
  if (n > 1e9) return `${(n / 1e9).toFixed(1)} GB`;
  if (n > 1e6) return `${(n / 1e6).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(n / 1e3))} KB`;
}

export function SystemSettings() {
  const { online, browserOnline, apiReachable, pendingQueue, reviewQueue, acknowledgedQueue, outbox, syncing, syncNow, lastSync, offlineReadyAt, offlinePatients, checkHealth, warmCache, refreshQueue } = useConnection();
  const [config, setConfig] = useState<ClinicalConfig | null>(null);
  const [info, setInfo] = useState<SystemInfo | null>(null);
  const [audit, setAudit] = useState<Awaited<ReturnType<typeof api.listAudit>>>([]);
  const [fatigue, setFatigue] = useState<Awaited<ReturnType<typeof api.getAlertFatigue>> | null>(null);
  const [storage, setStorage] = useState<{ usage?: number; quota?: number; persisted?: boolean; mode: string } | null>(null);
  const [cacheInfo, setCacheInfo] = useState<{ entries: number; newest: string | null } | null>(null);
  const [operator, setOperatorState] = useState(getOperator());
  const [token, setTokenState] = useState(getToken());
  const [language, setLanguageState] = useState<InterfaceLanguage>(() => getLanguage());
  const [saving, setSaving] = useState(false);
  const [changeReason, setChangeReason] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [installEvt, setInstallEvt] = useState<Event | null>(((window as unknown) as { __installPrompt?: Event }).__installPrompt ?? null);
  const swControlled = !!navigator.serviceWorker?.controller;

  const fail = (err: unknown, fallback: string) => setError(err instanceof ApiError ? err.message : fallback);

  const load = useCallback(async () => {
    setError(null);
    api.getSettings().then((r) => setConfig(r.data)).catch((e) => fail(e, 'Failed to load configuration.'));
    api.systemInfo().then((r) => setInfo(r.data)).catch(() => undefined);
    api.listAudit(25).then(setAudit).catch(() => setAudit([]));
    api.getAlertFatigue().then(setFatigue).catch(() => setFatigue(null));
    storageEstimate().then(setStorage);
    cacheSummary().then(setCacheInfo);
  }, []);

  useEffect(() => {
    void load();
    const h = () => setInstallEvt(((window as unknown) as { __installPrompt?: Event }).__installPrompt ?? null);
    window.addEventListener('maternasense:install-available', h);
    return () => window.removeEventListener('maternasense:install-available', h);
  }, [load, online]);

  useEffect(() => {
    if (window.location.hash) document.getElementById(window.location.hash.slice(1))?.scrollIntoView();
  }, []);

  const run = async (fn: () => Promise<string | void>) => {
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const m = await fn();
      if (m) setMessage(m);
    } catch (e) {
      fail(e, 'Action failed.');
    } finally {
      setSaving(false);
    }
  };

  const updateField = (section: 'validation' | 'demo_alerts', key: string, raw: string) => {
    if (!config) return;
    const num = Number(raw);
    setConfig({ ...config, [section]: { ...config[section], [key]: Number.isNaN(num) ? 0 : num } });
  };

  return (
    <div className="space-y-5 text-[13px]">
      {/* ---- status overview ---- */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className={card}>
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Connection</div>
          <div className="mt-1 text-lg font-semibold">{online ? 'Online' : 'Offline'}</div>
          <div className="text-xs text-slate-500">Browser {browserOnline ? 'reports a network' : 'is offline'} · backend {apiReachable ? 'reachable' : 'unreachable'}</div>
          <button type="button" className={`${btn} mt-3`} onClick={() => void checkHealth()}><RefreshCw className="h-3.5 w-3.5" /> Check now</button>
        </div>
        <div className={card}>
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Offline copy</div>
          <div className="mt-1 text-lg font-semibold">{offlineReadyAt ? `${offlinePatients} patients stored` : 'Not stored yet'}</div>
          <div className="text-xs text-slate-500">{offlineReadyAt ? `Refreshed ${formatDateTime(offlineReadyAt)}` : 'Open the app online once to store a copy.'}</div>
          <div className="text-xs text-slate-500">App shell: {swControlled ? 'cached for offline start' : 'not cached yet (production build only)'}</div>
          <button type="button" className={`${btn} mt-3`} disabled={!online} onClick={() => void warmCache().then(load)}><DownloadCloud className="h-3.5 w-3.5" /> Refresh offline copy</button>
        </div>
        <div className={card}>
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Local storage</div>
          <div className="mt-1 text-lg font-semibold">{storage?.mode?.startsWith('unavailable') ? 'UNAVAILABLE (offline saving disabled)' : 'IndexedDB'}</div>
          <div className="text-xs text-slate-500">
            {storage?.mode?.startsWith('unavailable') ? 'Durable storage is unavailable: offline changes are refused (not saved) rather than held in volatile memory.' : `${fmtBytes(storage?.usage)} of ${fmtBytes(storage?.quota)} used · ${cacheInfo?.entries ?? 0} cached views`}
          </div>
          <div className="text-xs text-slate-500">Persistent storage: {storage?.persisted ? 'granted' : 'not granted (browser may evict under pressure)'}</div>
          {!storage?.persisted && <button type="button" className={`${btn} mt-3`} onClick={() => void requestPersistentStorage().then(() => load())}><HardDrive className="h-3.5 w-3.5" /> Request persistence</button>}
        </div>
        <div className={card} id="sync">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Synchronisation</div>
          <div className="mt-1 text-lg font-semibold" data-testid="pending-count">{pendingQueue.length} pending locally</div>
          <div className="text-xs text-slate-500" data-testid="sync-counts">
            {acknowledgedQueue.length} acknowledged by server · {reviewQueue.length} need review · {lastSync?.at ? `last run ${formatDateTime(lastSync.at)}` : 'never run'}
          </div>
          <button type="button" className={`${btnPrimary} mt-3`} disabled={!online || syncing || pendingQueue.length === 0} onClick={() => void syncNow(true)} data-testid="sync-now">
            <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} /> Sync now
          </button>
        </div>
      </div>

      {message && <div role="status" className="flex items-center gap-2 rounded border border-emerald-300 bg-emerald-50 px-3 py-2 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200"><CheckCircle2 className="h-4 w-4" />{message}</div>}
      {error && <div role="alert" className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">{error}</div>}

      {/* ---- sync queue ---- */}
      <section className={card} aria-labelledby="queue-h">
        <h2 id="queue-h" className="text-sm font-semibold">Sync queue</h2>
        <p className="mt-1 text-xs text-slate-500">
          Work done offline is stored here, keeps its original time, and is sent in order. Retries reuse each operation ID; the server checks the original payload before returning a duplicate receipt.
          <strong> Conflict policy:</strong> observations and handovers are append-only and never overwrite anything; alert actions are checked against the server, and if someone else already changed the alert, the server keeps its state and the item is flagged here for you to review. Nothing is dropped automatically.
        </p>
        {outbox.length === 0 ? (
          <p className="mt-3 rounded border border-dashed border-slate-300 p-4 text-center text-xs text-slate-500 dark:border-slate-700">No operations are currently awaiting sync or review.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-200 dark:divide-slate-800" data-testid="outbox-list">
            {outbox.map((o) => (
              <li key={o.key} className="flex flex-wrap items-start justify-between gap-3 py-2.5">
                <div className="min-w-0">
                  <div className="font-medium">{o.label}</div>
                  <div className="text-xs text-slate-500">
                    Queued {formatDateTime(o.queued_at)} · attempts {o.attempts}
                    {o.next_attempt_at && o.state === 'error' ? ` · retry scheduled ${formatDateTime(o.next_attempt_at)}` : ''}
                  </div>
                  {o.last_error && <div className="mt-0.5 text-xs text-rose-700 dark:text-rose-300">{o.state === 'conflict' ? 'Conflict: ' : o.state === 'rejected' ? 'Rejected by server: ' : 'Error: '}{o.last_error}</div>}
                  {issuesOf(o).map((i) => <div key={i.code + i.reason} className="mt-0.5 text-xs text-slate-700 dark:text-slate-300">• {i.reason}</div>)}
                </div>
                <div className="flex items-center gap-2">
                  <span className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold uppercase ${o.state === 'pending' ? 'border-amber-400 bg-amber-50 text-amber-900' : 'border-rose-300 bg-rose-50 text-rose-800'}`}>{o.state}</span>
                  {canAcceptWarnings(o) && (
                    <button type="button" className={btnPrimary} data-testid="accept-warnings" onClick={() => void updateOp({ ...o, state: 'pending', next_attempt_at: undefined, last_error: undefined, server_result: undefined, payload: { ...o.payload, allow_warnings: true } }).then(() => syncNow(true))}>
                      Accept warnings and resend
                    </button>
                  )}
                  {(o.state === 'rejected' || o.state === 'conflict') && (
                    <button type="button" className={btn} onClick={() => { if (window.confirm('Discard this item? The server did not apply it. This cannot be undone.')) void removeOp(o.key).then(refreshQueue); }}>
                      <Trash2 className="h-3.5 w-3.5" /> Discard after review
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className={card} id="access" aria-labelledby="who-h">
          <h2 id="who-h" className="flex items-center gap-2 text-sm font-semibold"><KeyRound className="h-4 w-4" /> Operator &amp; access</h2>
          <p className="mt-1 text-xs text-slate-500">The operator name is self-declared (there are no user accounts) and is recorded in the audit trail and on observations.</p>
          <label className="mt-3 block text-xs font-medium" htmlFor="op">Operator name</label>
          <input id="op" value={operator} maxLength={64} onChange={(e) => { setOperatorState(e.target.value); setOperator(e.target.value); }} className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
          <label className="mt-3 block text-xs font-medium" htmlFor="tok">Access token <span className="font-normal text-slate-500">(only if the backend requires one)</span></label>
          <input id="tok" type="password" autoComplete="off" value={token} onChange={(e) => { setTokenState(e.target.value); setToken(e.target.value); }} className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950" />
          <p className="mt-2 text-xs text-slate-500">Access control: <strong>{info?.access_control.mode ?? 'unknown'}</strong></p>
          <label className="mt-3 block text-xs font-medium" htmlFor="interface-language-settings">{t('language', language)}</label>
          <select id="interface-language-settings" value={language} onChange={(event) => { const next = event.target.value as InterfaceLanguage; setLanguage(next); setLanguageState(next); }} className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950">
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="gu">ગુજરાતી</option>
          </select>
          <p className="mt-2 text-xs text-slate-500">{t('noClinicalTranslation', language)}</p>
        </section>

        <section className={card} aria-labelledby="data-h">
          <h2 id="data-h" className="flex items-center gap-2 text-sm font-semibold"><Database className="h-4 w-4" /> Data &amp; demonstration set</h2>
          <dl className="mt-2 grid grid-cols-2 gap-y-1 text-xs">
            <dt className="text-slate-500">Environment</dt><dd className="font-medium">{info?.environment ?? '–'}</dd>
            <dt className="text-slate-500">Database file</dt><dd className="font-medium">{info?.database.file_name ?? '–'}</dd>
            <dt className="text-slate-500">Records</dt><dd className="font-medium">{info ? `${info.database.patients} patients · ${info.database.observations} observations · ${info.database.alerts} alerts` : '–'}</dd>
            <dt className="text-slate-500">Demo dataset</dt><dd className="font-medium">{info?.database.demo_dataset?.dataset ?? 'none seeded'}</dd>
          </dl>
          <div className="mt-3 flex flex-wrap gap-2">
            <button type="button" className={btn} disabled={!online || saving} onClick={() => void run(async () => {
              const blob = await api.exportAll();
              const a = document.createElement('a');
              a.href = URL.createObjectURL(blob);
              a.download = `maternasense-export-${new Date().toISOString().slice(0, 10)}.json`;
              a.click();
              return 'Export downloaded.';
            })}><Download className="h-3.5 w-3.5" /> Export all data (JSON)</button>
            <button type="button" className={btn} disabled={!online || saving} onClick={() => void run(async () => {
              const r = await api.initializeDemoData();
              await warmCache();
              await load();
              return r.seeded ? `Synthetic demo data created (${r.patients} patients).` : 'Nothing changed: the database already contains records. Existing data is never overwritten.';
            })}><Database className="h-3.5 w-3.5" /> Initialize demo data (only if empty)</button>
            <button type="button" className={btn} disabled={saving} onClick={() => void run(async () => { await clearAllCachedData(); await load(); return 'Cached copy cleared. Unsynced work in the queue was not touched.'; })}><Trash2 className="h-3.5 w-3.5" /> Clear cached copy</button>
            {installEvt && <button type="button" className={btnPrimary} onClick={() => { (installEvt as unknown as { prompt: () => void }).prompt(); }}><DownloadCloud className="h-3.5 w-3.5" /> Install app</button>}
          </div>
          <p className="mt-3 text-xs text-slate-500">Database reset is deliberately not available in the application. It exists only as an explicit command-line operation with path confirmation (see README).</p>
        </section>
      </div>

      <section className={card} aria-labelledby="downtime-h">
        <h2 id="downtime-h" className="text-sm font-semibold">{t('paperFallback', language)} &amp; downtime record</h2>
        <p className="mt-1 text-xs text-slate-500">Use this synthetic demonstration record only if the application is unavailable. It is not a substitute for an approved clinical paper chart or clinical decision support.</p>
        <div className="mt-3 rounded border border-slate-200 p-3 text-xs dark:border-slate-700">
          <strong>Patient:</strong> synthetic identifier / bed<br />
          <strong>Time:</strong> ____________________<br />
          <strong>FHR:</strong> ______ bpm &nbsp; <strong>Maternal pulse:</strong> ______ bpm &nbsp; <strong>BP:</strong> ____ / ____ mmHg<br />
          <strong>Contractions:</strong> ____ /10 min &nbsp; <strong>Cervical dilation:</strong> ____ cm<br />
          <strong>Recorded by:</strong> ____________________ &nbsp; <strong>Reviewed by:</strong> ____________________
        </div>
        <button type="button" className={`${btn} mt-3`} onClick={() => window.print()}>{t('printedRecord', language)}</button>
      </section>

      {fatigue && (
        <section className={card} aria-labelledby="fatigue-h">
          <h2 id="fatigue-h" className="text-sm font-semibold">Alert workload &amp; fatigue report</h2>
          <p className="mt-1 text-xs text-slate-500">Synthetic/descriptive metrics only; no clinical alarm-fatigue target is established.</p>
          <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
            <div><div className="text-slate-500">Total</div><strong className="text-base">{fatigue.alert_counts.total}</strong></div>
            <div><div className="text-slate-500">Active</div><strong className="text-base">{fatigue.alert_counts.active}</strong></div>
            <div><div className="text-slate-500">Acknowledged</div><strong className="text-base">{fatigue.alert_counts.acknowledged}</strong></div>
            <div><div className="text-slate-500">Resolved</div><strong className="text-base">{fatigue.alert_counts.resolved}</strong></div>
            <div><div className="text-slate-500">Escalated</div><strong className="text-base">{fatigue.alert_counts.escalated}</strong></div>
          </div>
          <div className="mt-3 grid gap-2 text-xs sm:grid-cols-3">
            <div className="rounded border border-slate-200 p-2 dark:border-slate-700"><span className="text-slate-500">Unacknowledged:</span> <strong>{fatigue.acknowledgment.unacknowledged}</strong></div>
            <div className="rounded border border-slate-200 p-2 dark:border-slate-700"><span className="text-slate-500">Duplicate-like rows:</span> <strong>{fatigue.duplicate_observation.duplicate_like_rows_observed}</strong></div>
            <div className="rounded border border-slate-200 p-2 dark:border-slate-700"><span className="text-slate-500">Average acknowledgement delay:</span> <strong>{fatigue.acknowledgment.average_delay_seconds == null ? '–' : `${Math.round(fatigue.acknowledgment.average_delay_seconds)} sec`}</strong></div>
          </div>
          <p className="mt-2 text-[11px] text-slate-500">{fatigue.duplicate_observation.method}</p>
        </section>
      )}

      {/* ---- maturity ---- */}
      <section className={card} aria-labelledby="mat-h">
        <h2 id="mat-h" className="flex items-center gap-2 text-sm font-semibold"><ShieldAlert className="h-4 w-4" /> What is and is not implemented</h2>
        <p className="mt-1 text-xs text-slate-500">{info?.disclaimer}</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500"><tr><th className="py-1.5 pr-3 font-semibold">Capability</th><th className="py-1.5 pr-3 font-semibold">Status</th><th className="py-1.5 pr-3 font-semibold">Clinically validated</th><th className="py-1.5 font-semibold">Note</th></tr></thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {(info?.feature_maturity ?? []).map((f) => (
                <tr key={f.feature}>
                  <td className="py-2 pr-3 font-medium">{f.feature}</td>
                  <td className="py-2 pr-3"><span className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${STATUS_STYLE[f.status]}`}>{f.status.replace('_', ' ')}</span></td>
                  <td className="py-2 pr-3">{f.clinically_validated ? 'Yes' : 'No'}</td>
                  <td className="py-2 text-slate-600 dark:text-slate-400">{f.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* ---- thresholds ---- */}
      {config && (
        <section className={card} aria-labelledby="thr-h">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
            <div>
              <h2 id="thr-h" className="text-sm font-semibold">Validation bounds &amp; demonstration alert thresholds</h2>
              <p className="text-xs text-slate-500">{config.disclaimer} These are demonstration values, not clinical guidance.</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <input aria-label="Reason for change (recorded in threshold history)" placeholder="Reason for change (optional, 3+ chars)" maxLength={300} value={changeReason} onChange={(e) => setChangeReason(e.target.value)} className="w-64 rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950" />
              <button type="button" disabled={saving || !online} className={btn} onClick={() => void run(async () => { setConfig(await api.resetSettings()); return 'Thresholds restored to defaults.'; })}><RotateCcw className="h-3.5 w-3.5" /> Reset defaults</button>
              <button type="button" disabled={saving || !online} className={btnPrimary} onClick={() => void run(async () => { setConfig(await api.updateSettings({ validation: config.validation, demo_alerts: config.demo_alerts, ...(changeReason.trim().length >= 3 ? { reason: changeReason.trim() } : {}) })); return 'Thresholds saved.'; })}>Save thresholds</button>
            </div>
          </div>
          {!online && <p className="mb-3 text-xs text-amber-800 dark:text-amber-300">Thresholds are read-only while offline.</p>}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {(['validation', 'demo_alerts'] as const).map((section) => (
              <div key={section}>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{section === 'validation' ? 'Data validation bounds' : 'Demonstration alert rules'}</h3>
                <div className="grid grid-cols-2 gap-2.5">
                  {Object.entries(config[section]).map(([k, val]) => (
                    <div key={k}>
                      <label htmlFor={`${section}-${k}`} className="mb-0.5 block break-words text-[11px] text-slate-600 dark:text-slate-400">{k}</label>
                      <input id={`${section}-${k}`} type="number" step="0.5" value={val} disabled={!online} onChange={(e) => updateField(section, k, e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2 py-1 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-950" />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ---- audit ---- */}
      <section className={card} aria-labelledby="aud-h">
        <h2 id="aud-h" className="text-sm font-semibold">Recent audit trail</h2>
        <p className="mt-1 text-xs text-slate-500">System-level record of changes (who, what, when). Operator names are self-declared.</p>
        {audit.length === 0 ? <p className="mt-3 text-xs text-slate-500">{online ? 'No audit entries yet.' : 'Audit trail is only available online.'}</p> : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500"><tr><th className="py-1 pr-3">Time</th><th className="py-1 pr-3">Actor</th><th className="py-1 pr-3">Action</th><th className="py-1">Outcome</th></tr></thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {audit.map((a) => <tr key={a.id}><td className="whitespace-nowrap py-1.5 pr-3">{formatDateTime(a.occurred_at)}</td><td className="py-1.5 pr-3">{a.actor}</td><td className="py-1.5 pr-3">{a.action}</td><td className="py-1.5">{a.outcome}</td></tr>)}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="text-xs text-slate-500">{info?.app} {info?.version}</p>
    </div>
  );
}
