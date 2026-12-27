import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, FileHeart, RefreshCw } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, ApiError } from '../services/api';
import { ResearchPanel } from '../components/ResearchPanel';
import { SyncStatusPanel } from '../components/SyncStatusPanel';
import { getOperator } from '../services/appSettings';
import type { PatientDetailResponse } from '../types';
import {
  AlertLevelBadge,
  CategoryLabel,
  DataQualityBadge,
  SeverityBadge,
  StageBadge,
} from '../components/StatusBadges';
import {
  compareTimestampInstants,
  formatDateTime,
  formatRelativeMinutes,
  formatTimeShort,
} from '../utils/formatters';

type TabKey = 'overview' | 'labour_chart' | 'observations' | 'alerts' | 'timeline' | 'research';

export function PatientDetails() {
  const { id } = useParams<{ id: string }>();
  const [detail, setDetail] = useState<PatientDetailResponse | null>(null);
  const [tab, setTab] = useState<TabKey>('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDetail = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.getPatientDetail(id);
      setDetail(res.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load patient details.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void loadDetail();
  }, [loadDetail]);

  const chartData = useMemo(() => {
    if (!detail) return [];
    return [...detail.observations]
      .sort((a, b) => compareTimestampInstants(a.recorded_at, b.recorded_at))
      .map((obs) => ({
        time: formatTimeShort(obs.recorded_at),
        fhr: obs.fetal_heart_rate,
        pulse: obs.maternal_pulse,
        sbp: obs.systolic_bp,
        dbp: obs.diastolic_bp,
        dilation: obs.cervical_dilation_cm,
        contractions: obs.contractions_per_10min,
      }));
  }, [detail]);

  if (loading && !detail) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">
        Loading patient clinical record...
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="space-y-3">
        <Link
          to="/patients"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-sky-600 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Registry
        </Link>
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
          {error || 'Patient record not found.'}
        </div>
      </div>
    );
  }

  const { patient, summary, observations, alerts, events } = detail;

  const handleAck = async (alertId: string) => {
    await api.acknowledgeAlertOrQueue(alerts.find((a) => a.id === alertId) ?? { id: alertId, status: 'active' }, getOperator());
    await loadDetail();
  };

  const handleResolve = async (alertId: string) => {
    await api.resolveAlertOrQueue(alerts.find((a) => a.id === alertId) ?? { id: alertId, status: 'active' }, getOperator(), 'Resolved from patient workspace');
    await loadDetail();
  };

  return (
    <div className="space-y-4">
      {/* Top Patient Header Card */}
      <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Link
                to="/patients"
                className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              >
                <ArrowLeft className="h-3.5 w-3.5" /> Registry
              </Link>
              <span className="text-slate-300 dark:text-slate-700">/</span>
              <span className="tabular-nums text-sm font-semibold">{patient.patient_identifier}</span>
              <span className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
                SYNTHETIC
              </span>
              <AlertLevelBadge level={summary.current_alert_level} />
              <StageBadge stage={patient.labour_stage} />
            </div>
            <div className="mt-2 text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">{patient.display_label}</div>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
              <span>Bed: <strong className="tabular-nums text-slate-700 dark:text-slate-200">{patient.bed_number}</strong></span>
              <span>G{patient.gravida}P{patient.para}</span>
              <span>GA: {patient.gestational_age_weeks} wks</span>
              <span>Admitted: {formatDateTime(patient.admission_time)}</span>
              <span>
                Last Observation: {formatRelativeMinutes(summary.minutes_since_last_observation)}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to={`/labour-care-guide?patientId=${patient.id}`}
              className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              <FileHeart className="h-3.5 w-3.5" />
              Record Observation
            </Link>
            <button
              type="button"
              aria-label="Refresh patient details"
              onClick={() => void loadDetail()}
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="mt-4 flex flex-wrap gap-1 border-t border-slate-200 pt-3 dark:border-slate-800" role="tablist" aria-label="Patient detail sections">
          {(
            [
              { key: 'overview', label: 'Overview' },
              { key: 'labour_chart', label: 'Labour Chart' },
              { key: 'observations', label: `Observations (${observations.length})` },
              { key: 'alerts', label: `Alerts (${alerts.length})` },
              { key: 'timeline', label: `Event Timeline (${events.length})` },
              { key: 'research', label: 'Research (experimental)' },
            ] as const
          ).map((t) => (
            <button
              key={t.key}
              type="button"
              role="tab"
              aria-selected={tab === t.key}
              onClick={() => setTab(t.key)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                tab === t.key
                  ? 'bg-slate-900 text-white dark:bg-slate-800 dark:text-sky-300'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/60'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <SyncStatusPanel patientId={patient.id} compact />

      {/* Tab Content */}
      {tab === 'overview' && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 text-sm font-semibold">Latest Maternal & Fetal Snapshot</h3>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded border border-slate-200 p-3 dark:border-slate-800">
                  <div className="text-[11px] text-slate-500">Fetal Heart Rate</div>
                  <div className="mt-1 tabular-nums text-lg font-semibold tabular-nums">
                    {summary.latest_fhr !== null ? `${summary.latest_fhr} bpm` : '—'}
                  </div>
                </div>
                <div className="rounded border border-slate-200 p-3 dark:border-slate-800">
                  <div className="text-[11px] text-slate-500">Maternal Pulse</div>
                  <div className="mt-1 tabular-nums text-lg font-semibold tabular-nums">
                    {summary.latest_maternal_pulse !== null ? `${summary.latest_maternal_pulse} bpm` : '—'}
                  </div>
                </div>
                <div className="rounded border border-slate-200 p-3 dark:border-slate-800">
                  <div className="text-[11px] text-slate-500">Blood Pressure</div>
                  <div className="mt-1 tabular-nums text-lg font-semibold tabular-nums">
                    {summary.latest_systolic_bp !== null
                      ? `${summary.latest_systolic_bp}/${summary.latest_diastolic_bp}`
                      : '—'}
                  </div>
                </div>
                <div className="rounded border border-slate-200 p-3 dark:border-slate-800">
                  <div className="text-[11px] text-slate-500">Cervical Dilation</div>
                  <div className="mt-1 tabular-nums text-lg font-semibold tabular-nums">
                    {summary.latest_cervical_dilation_cm !== null
                      ? `${summary.latest_cervical_dilation_cm} cm`
                      : '—'}
                  </div>
                </div>
              </div>
              {patient.risk_notes && (
                <div className="mt-3 rounded border border-slate-200 bg-slate-50 p-2.5 text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
                  <span className="font-semibold">Context Notes:</span> {patient.risk_notes}
                </div>
              )}
            </div>

            <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 text-sm font-semibold">Fetal Heart Rate & Maternal Pulse Trajectory</h3>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                    <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                    <YAxis domain={[50, 190]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                    <Tooltip contentStyle={{ borderRadius: '9px', border: '1px solid #34475f', background: '#101b2a', color: '#e8eef6' }} />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                    <Line type="monotone" dataKey="fhr" name="FHR (bpm)" stroke="#0284c7" strokeWidth={2} />
                    <Line type="monotone" dataKey="pulse" name="Maternal Pulse" stroke="#10b981" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-2 text-sm font-semibold">Recent Clinical Events</h3>
              <div className="space-y-2.5 text-xs">
                {events.slice(0, 6).map((ev) => (
                  <div key={ev.id} className="border-l-2 border-slate-300 pl-2.5 dark:border-slate-700">
                    <div className="text-[11px] font-medium text-slate-500">
                      {formatDateTime(ev.occurred_at)} · {ev.event_type.replace(/_/g, ' ')}
                    </div>
                    <div className="text-slate-800 dark:text-slate-200">{ev.summary}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'labour_chart' && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="mb-3 text-sm font-semibold">Cervical Dilation Progression (cm)</h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <Tooltip contentStyle={{ borderRadius: '9px', border: '1px solid #34475f', background: '#101b2a', color: '#e8eef6' }} />
                  <Line
                    type="monotone"
                    dataKey="dilation"
                    name="Dilation (cm)"
                    stroke="#6366f1"
                    strokeWidth={2.5}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <h3 className="mb-3 text-sm font-semibold">Maternal Blood Pressure (mmHg)</h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <YAxis domain={[40, 200]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <Tooltip contentStyle={{ borderRadius: '9px', border: '1px solid #34475f', background: '#101b2a', color: '#e8eef6' }} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="sbp" name="Systolic" stroke="#e11d48" strokeWidth={2} />
                  <Line type="monotone" dataKey="dbp" name="Diastolic" stroke="#f59e0b" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900 lg:col-span-2">
            <h3 className="mb-3 text-sm font-semibold">Uterine Contractions (per 10 minutes)</h3>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <YAxis domain={[0, 8]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                  <Tooltip contentStyle={{ borderRadius: '9px', border: '1px solid #34475f', background: '#101b2a', color: '#e8eef6' }} />
                  <Bar dataKey="contractions" name="Contractions / 10 min" fill="#0ea5e9" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === 'observations' && (
        <div className="overflow-hidden rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                  <th className="px-4 py-2.5">Timestamp</th>
                  <th className="px-3 py-2.5">FHR</th>
                  <th className="px-3 py-2.5">Pulse</th>
                  <th className="px-3 py-2.5">BP</th>
                  <th className="px-3 py-2.5">Temp</th>
                  <th className="px-3 py-2.5">Contractions</th>
                  <th className="px-3 py-2.5">Dilation</th>
                  <th className="px-3 py-2.5">Fluid</th>
                  <th className="px-3 py-2.5">Quality</th>
                  <th className="px-4 py-2.5">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {observations.map((o) => (
                  <tr key={o.id}>
                    <td className="px-4 py-2.5 tabular-nums">{formatDateTime(o.recorded_at)}</td>
                    <td className="px-3 py-2.5 tabular-nums">{o.fetal_heart_rate ?? '—'}</td>
                    <td className="px-3 py-2.5 tabular-nums">{o.maternal_pulse ?? '—'}</td>
                    <td className="px-3 py-2.5 tabular-nums">
                      {o.systolic_bp ? `${o.systolic_bp}/${o.diastolic_bp}` : '—'}
                    </td>
                    <td className="px-3 py-2.5 tabular-nums">
                      {o.temperature_c ? `${o.temperature_c}°C` : '—'}
                    </td>
                    <td className="px-3 py-2.5 tabular-nums">
                      {o.contractions_per_10min ?? '—'}/10m ({o.contraction_duration_sec ?? '—'}s)
                    </td>
                    <td className="px-3 py-2.5 tabular-nums">
                      {o.cervical_dilation_cm !== null ? `${o.cervical_dilation_cm} cm` : '—'}
                    </td>
                    <td className="px-3 py-2.5 capitalize">
                      {o.amniotic_fluid ? o.amniotic_fluid.replace(/_/g, ' ') : '—'}
                    </td>
                    <td className="px-3 py-2.5">
                      <DataQualityBadge status={o.data_quality_status} />
                    </td>
                    <td className="px-4 py-2.5 text-slate-600 dark:text-slate-400">
                      {o.clinician_notes || '—'}
                      {o.is_correction && (
                        <div className="text-[10px] text-sky-600 dark:text-sky-400">
                          Correction: {o.correction_reason}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'alerts' && (
        <div className="space-y-2.5">
          {alerts.length === 0 ? (
            <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              No alerts recorded for this patient.
            </div>
          ) : (
            alerts.map((a) => (
              <div
                key={a.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <SeverityBadge severity={a.severity} />
                    <CategoryLabel category={a.category} />
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium uppercase dark:bg-slate-800">
                      {a.status}
                    </span>
                    <span className="text-slate-400">{formatDateTime(a.created_at)}</span>
                  </div>
                  <div className="font-medium">{a.triggering_observation}</div>
                  <div className="text-slate-500 dark:text-slate-400">{a.explanation}</div>
                </div>
                <div className="flex gap-2">
                  {a.status === 'active' && (
                    <button
                      type="button"
                      onClick={() => void handleAck(a.id)}
                      className="rounded border border-slate-300 px-2.5 py-1 font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                    >
                      Acknowledge
                    </button>
                  )}
                  {a.status !== 'resolved' && (
                    <button
                      type="button"
                      onClick={() => void handleResolve(a.id)}
                      className="rounded bg-slate-900 px-2.5 py-1 font-medium text-white hover:bg-slate-800 dark:bg-sky-600"
                    >
                      Resolve
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'research' && <ResearchPanel patientId={patient.id} />}

      {tab === 'timeline' && (
        <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="space-y-3 text-xs">
            {events.map((ev) => (
              <div
                key={ev.id}
                className="flex items-start justify-between gap-4 border-b border-slate-100 pb-3 last:border-0 last:pb-0 dark:border-slate-800"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {ev.event_type.replace(/_/g, ' ')}
                    </span>
                    <span className="text-slate-500">Actor: {ev.actor}</span>
                  </div>
                  <div className="mt-1 font-medium text-slate-800 dark:text-slate-200">
                    {ev.summary}
                  </div>
                </div>
                <div className="shrink-0 tabular-nums text-slate-500">
                  {formatDateTime(ev.occurred_at)}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
