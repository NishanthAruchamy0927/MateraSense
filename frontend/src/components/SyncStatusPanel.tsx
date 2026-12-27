import { AlertTriangle, CheckCircle2, Clock3, RefreshCw, WifiOff } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useConnection } from '../hooks/useConnection';
import { formatDateTime } from '../utils/formatters';

interface SyncStatusPanelProps {
  patientId?: string;
  compact?: boolean;
}

export function SyncStatusPanel({ patientId, compact = false }: SyncStatusPanelProps) {
  const {
    browserOnline,
    apiReachable,
    syncing,
    pendingQueue,
    reviewQueue,
    acknowledgedQueue,
    queueReadError,
    lastSync,
  } = useConnection();
  const pending = patientId
    ? pendingQueue.filter((operation) => operation.patient_id === patientId)
    : pendingQueue;
  const review = patientId
    ? reviewQueue.filter((operation) => operation.patient_id === patientId)
    : reviewQueue;
  const acknowledged = patientId
    ? acknowledgedQueue.filter((record) => record.patient_id === patientId)
    : acknowledgedQueue;
  const rejectedCount = review.filter((operation) => operation.state === 'rejected').length;
  const conflictCount = review.filter((operation) => operation.state === 'conflict').length;
  const retryCount = pending.filter((operation) => operation.state === 'error').length;
  const backendLabel = !browserOnline
    ? 'Browser offline'
    : apiReachable
      ? 'Backend reachable'
      : 'Backend unavailable';
  const BackendIcon = !browserOnline || !apiReachable ? WifiOff : CheckCircle2;

  return (
    <section
      className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
      aria-labelledby={patientId ? 'patient-sync-heading' : 'sync-status-heading'}
      data-testid={patientId ? 'patient-sync-status' : 'dashboard-sync-status'}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <h2
              id={patientId ? 'patient-sync-heading' : 'sync-status-heading'}
              className="text-sm font-semibold"
            >
              {patientId ? 'Local synchronization' : 'Offline & synchronization'}
            </h2>
            {syncing && (
              <span className="inline-flex items-center gap-1 rounded-full border border-sky-800/70 bg-sky-950/50 px-2 py-0.5 text-[10px] font-semibold text-sky-200">
                <RefreshCw className="h-3 w-3 animate-spin" aria-hidden="true" />
                Synchronizing
              </span>
            )}
          </div>
          <p
            className={`inline-flex items-center gap-1.5 text-xs ${
              browserOnline && apiReachable ? 'text-emerald-300' : 'text-amber-300'
            }`}
            role="status"
            data-testid="sync-backend-status"
          >
            <BackendIcon className="h-3.5 w-3.5" aria-hidden="true" />
            {backendLabel}
          </p>
        </div>
        <Link
          to="/settings#sync"
          className="inline-flex min-h-9 items-center rounded-md border border-slate-700 px-3 text-xs font-semibold text-slate-200 transition-colors hover:border-sky-500/60 hover:bg-slate-800"
        >
          View sync queue
        </Link>
      </div>

      <div className={`mt-4 grid grid-cols-2 gap-2 ${compact ? 'xl:grid-cols-3' : 'sm:grid-cols-3 xl:grid-cols-5'}`}>
        <div className="command-inset p-3">
          <div className="text-[11px] text-slate-400">Pending locally</div>
          <div className="mt-1 text-xl font-semibold tabular-nums text-amber-200">{pending.length}</div>
        </div>
        <div className="command-inset p-3">
          <div className="text-[11px] text-slate-400">Server acknowledged</div>
          <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-200">{acknowledged.length}</div>
        </div>
        <div className="command-inset p-3">
          <div className="text-[11px] text-slate-400">Rejected</div>
          <div className="mt-1 text-xl font-semibold tabular-nums text-rose-200">{rejectedCount}</div>
        </div>
        <div className="command-inset p-3">
          <div className="text-[11px] text-slate-400">Conflict review</div>
          <div className="mt-1 text-xl font-semibold tabular-nums text-rose-200">{conflictCount}</div>
        </div>
        <div className="command-inset p-3">
          <div className="flex items-center gap-1 text-[11px] text-slate-400">
            <Clock3 className="h-3 w-3" aria-hidden="true" />
            Retry scheduled
          </div>
          <div className="mt-1 text-xl font-semibold tabular-nums text-slate-100">{retryCount}</div>
        </div>
      </div>

      {(queueReadError || (!apiReachable && browserOnline) || !browserOnline) && (
        <div
          className="mt-3 flex items-start gap-2 rounded-md border border-amber-800/70 bg-amber-950/40 px-3 py-2 text-xs text-amber-100"
          role={queueReadError ? 'alert' : 'status'}
        >
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            {queueReadError ||
              (!browserOnline
                ? 'The browser is offline. Locally queued work remains on this device.'
                : 'The backend health check is unavailable. Local work is not server-confirmed.')}
          </span>
        </div>
      )}
      {!compact && (
        <p className="mt-3 text-[11px] text-slate-500">
          {lastSync?.at
            ? `Last synchronization attempt: ${formatDateTime(lastSync.at)}`
            : pending.length + review.length === 0
              ? 'Synchronization queue is clear. No sync attempt has been recorded in this browser.'
              : 'No completed synchronization attempt is recorded in this browser.'}
        </p>
      )}
    </section>
  );
}
