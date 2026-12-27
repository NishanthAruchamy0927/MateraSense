import { useEffect, useState } from 'react';
import { FlaskConical } from 'lucide-react';
import { api, ApiError, type ResearchAssessment } from '../services/api';
import { formatDateTime } from '../utils/formatters';

function Spark({ points }: { points: Array<{ t: string; v: number }> }) {
  if (points.length < 2) return <span className="text-slate-400">–</span>;
  const vs = points.map((p) => p.v);
  const min = Math.min(...vs);
  const max = Math.max(...vs);
  const span = max - min || 1;
  const d = points.map((p, i) => `${(i / (points.length - 1)) * 96 + 2},${22 - ((p.v - min) / span) * 18}`).join(' ');
  return (
    <svg width="100" height="24" role="img" aria-label="Trend sparkline" className="text-sky-700 dark:text-sky-400">
      <polyline points={d} fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function ResearchPanel({ patientId }: { patientId: string }) {
  const [hours, setHours] = useState(6);
  const [data, setData] = useState<ResearchAssessment | null>(null);
  const [fromCache, setFromCache] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setError(null);
    api
      .getResearchAssessment(patientId, hours)
      .then((r) => {
        setData(r.data);
        setFromCache(r.fromCache);
      })
      .catch((e) => {
        setData(null);
        setError(e instanceof ApiError && e.isNetworkError ? 'This view was not stored on the device for this time window.' : 'Could not load the research assessment.');
      });
  }, [patientId, hours]);

  return (
    <div className="space-y-4 text-xs" data-testid="research-panel">
      <div className="flex items-start gap-2 rounded-lg border border-violet-300 bg-violet-50 px-4 py-3 text-violet-950 dark:border-violet-800 dark:bg-violet-950/30 dark:text-violet-100">
        <FlaskConical className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          <div className="text-sm font-semibold">Experimental research output: not validated, not a clinical alarm</div>
          <p className="mt-0.5">Descriptive statistics and a rule trace computed from stored observations. There is no trained model, no risk score, and no prediction. It must not influence patient care.</p>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <label htmlFor="win" className="font-medium">Window</label>
          <select id="win" value={hours} onChange={(e) => setHours(Number(e.target.value))} className="rounded border border-slate-300 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-900">
            {[3, 6, 12, 24].map((h) => <option key={h} value={h}>last {h} h</option>)}
          </select>
        </div>
        {data && <span className="text-slate-500">Computed {formatDateTime(data.generated_at)}{fromCache ? ' · copy stored on this device' : ''}</span>}
      </div>

      {error && <div className="rounded border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">{error}</div>}

      {data && (
        <>
          <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="text-sm font-semibold">Method</h3>
            <dl className="mt-2 grid grid-cols-[auto,1fr] gap-x-4 gap-y-1">
              <dt className="text-slate-500">Analysis</dt><dd>{data.model.kind} ({data.model.id})</dd>
              <dt className="text-slate-500">Trained / validated</dt><dd>{data.model.trained ? 'Yes' : 'No'} / {data.model.validated ? 'Yes' : 'No'}</dd>
              <dt className="text-slate-500">Training data</dt><dd>{data.model.training_data}</dd>
              <dt className="text-slate-500">Thresholds</dt><dd>{data.model.threshold_source}</dd>
            </dl>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="text-sm font-semibold">Data completeness</h3>
            <p className="mt-1">
              <strong>{data.data_completeness.recorded_observations}</strong> observation(s) recorded in the window versus about <strong>{data.data_completeness.expected_observations}</strong> expected at the configured {data.data_completeness.expected_interval_minutes}-minute demonstration interval
              <span className="text-slate-500"> ({data.data_completeness.interval_source})</span>.
            </p>
            {data.data_completeness.gaps.length > 0 ? (
              <ul className="mt-2 list-disc pl-5">
                {data.data_completeness.gaps.map((g) => (
                  <li key={g.from}>No observation for {g.minutes} min ({formatDateTime(g.from)} → {g.open_ended ? 'now' : formatDateTime(g.to)})</li>
                ))}
              </ul>
            ) : <p className="mt-2 text-slate-500">No gaps longer than the configured interval.</p>}
            <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-slate-600 dark:text-slate-400">
              {Object.values(data.data_completeness.parameter_coverage).map((c) => (
                <span key={c.label}>{c.label}: {c.recorded}/{c.of}{c.missing ? ` (${c.missing} missing)` : ''}</span>
              ))}
            </div>
            <p className="mt-2 text-slate-500">Missing data is reported as missing; it is never assumed to be normal.</p>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="text-sm font-semibold">Trend descriptors</h3>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full text-left">
                <thead className="text-slate-500"><tr><th className="py-1 pr-3">Parameter</th><th className="pr-3">n</th><th className="pr-3">First → last</th><th className="pr-3">Min–max</th><th className="pr-3">Slope / h</th><th>Shape</th></tr></thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {data.trends.map((t) => (
                    <tr key={t.parameter}>
                      <td className="py-1.5 pr-3 font-medium">{t.label} <span className="text-slate-400">{t.unit}</span></td>
                      <td className="pr-3">{t.n}</td>
                      {t.insufficient_data ? <td colSpan={3} className="pr-3 text-slate-500">Needs at least 3 values</td> : (<><td className="pr-3">{t.first} → {t.last} ({(t.change ?? 0) > 0 ? '+' : ''}{t.change})</td><td className="pr-3">{t.minimum}–{t.maximum}</td><td className="pr-3">{t.slope_per_hour ?? '–'}</td></>)}
                      <td><Spark points={t.points} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-2 text-slate-500">Least-squares slope over sparse manual observations. Direction is not interpreted.</p>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="text-sm font-semibold">Demonstration rule trace (latest observation)</h3>
            <p className="mt-1 text-slate-500">Every comparison the demonstration alert rules make, with the configurable threshold used. Highlighted rows were crossed.</p>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full text-left">
                <thead className="text-slate-500"><tr><th className="py-1 pr-3">Parameter</th><th className="pr-3">Observed</th><th className="pr-3">Rule</th><th className="pr-3">Setting</th><th>Result</th></tr></thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {data.demo_rule_trace.map((r) => (
                    <tr key={r.rule_key} className={r.crossed ? 'bg-amber-50 font-semibold dark:bg-amber-950/30' : ''}>
                      <td className="py-1.5 pr-3">{r.parameter}</td>
                      <td className="pr-3">{r.observed ?? 'not recorded'}</td>
                      <td className="pr-3">{r.comparison}</td>
                      <td className="pr-3 text-slate-500">{r.rule_key}</td>
                      <td>{!r.evaluated ? 'not evaluated' : r.crossed ? `crossed (${r.level})` : 'not crossed'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="text-sm font-semibold">Limitations</h3>
            <ul className="mt-1 list-disc pl-5 text-slate-600 dark:text-slate-400">{data.limitations.map((l) => <li key={l}>{l}</li>)}</ul>
          </section>
        </>
      )}
    </div>
  );
}
