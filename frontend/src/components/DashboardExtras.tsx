import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import type { Handover, UploadedSignal } from '../types';
import { PendingSyncBadge } from './StatusBadges';
import { formatDateTime } from '../utils/formatters';

const panel = 'rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900';

/** Recent handovers + signal-quality overview, both computed from stored records only. */
export function DashboardExtras({ refreshKey }: { refreshKey: unknown }) {
  const [handovers, setHandovers] = useState<Handover[]>([]);
  const [signals, setSignals] = useState<UploadedSignal[]>([]);

  useEffect(() => {
    api.listHandovers().then((r) => setHandovers(r.data.slice(0, 4))).catch(() => setHandovers([]));
    api.listSignals().then((r) => setSignals(r.data)).catch(() => setSignals([]));
  }, [refreshKey]);

  const assessed = signals.filter((s) => s.extracted_values.image_quality?.assessed);
  const withWarnings = assessed.filter((s) => s.extracted_values.image_quality!.checks.some((c) => c.status === 'warn'));
  const manual = signals.filter((s) => s.extraction_status === 'manually_annotated');

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className={panel}>
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
          <h3 className="text-sm font-semibold">Recent handovers</h3>
          <Link to="/handover" className="text-xs font-semibold text-sky-700 hover:underline dark:text-sky-400">All handovers</Link>
        </div>
        {handovers.length === 0 ? (
          <p className="p-4 text-xs text-slate-500">No handovers recorded yet.</p>
        ) : (
          <ul className="divide-y divide-slate-200 dark:divide-slate-800">
            {handovers.map((h) => (
              <li key={h.id} className="flex items-start justify-between gap-3 px-4 py-2.5 text-xs">
                <div>
                  <div className="font-medium">{h.outgoing_staff_id} → {h.incoming_staff_id}</div>
                  <div className="text-slate-500">{formatDateTime(h.created_at)} · {h.summary_data.patient_count} patient(s) · {h.summary_data.total_active_alerts} open alert(s)</div>
                </div>
                <div className="flex items-center gap-1.5">
                  {h.pending_sync && <PendingSyncBadge />}
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase dark:bg-slate-800">{h.status}</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className={panel}>
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
          <h3 className="text-sm font-semibold">Signal uploads: image-file quality</h3>
          <Link to="/signals" className="text-xs font-semibold text-sky-700 hover:underline dark:text-sky-400">Signal analysis</Link>
        </div>
        {signals.length === 0 ? (
          <p className="p-4 text-xs text-slate-500">No CTG images uploaded yet.</p>
        ) : (
          <div className="grid grid-cols-3 gap-3 p-4 text-center">
            <div><div className="text-2xl font-semibold">{signals.length}</div><div className="text-[11px] text-slate-500">uploaded</div></div>
            <div><div className="text-2xl font-semibold">{assessed.length - withWarnings.length}<span className="text-sm text-slate-400">/{assessed.length}</span></div><div className="text-[11px] text-slate-500">raster images passing all checks</div></div>
            <div><div className="text-2xl font-semibold">{manual.length}</div><div className="text-[11px] text-slate-500">manually annotated</div></div>
          </div>
        )}
        <p className="border-t border-slate-200 px-4 py-2 text-[11px] text-slate-500 dark:border-slate-800">Describes image files only. No automated CTG interpretation exists.</p>
      </div>
    </div>
  );
}
