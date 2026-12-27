import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  AlertCircle,
  BedDouble,
  CheckCircle2,
  Clock,
  HeartPulse,
  RefreshCw,
  Search,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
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
import { getOperator } from '../services/appSettings';
import { DashboardExtras } from '../components/DashboardExtras';
import { SyncStatusPanel } from '../components/SyncStatusPanel';
import type { Alert, DashboardResponse, FollowUpTask } from '../types';
import {
  AlertLevelBadge,
  DataQualityBadge,
  SeverityBadge,
  StageBadge,
} from '../components/StatusBadges';
import { formatDateTime, formatRelativeMinutes } from '../utils/formatters';
import { filterAndRankPatients, type DashboardPatientFilter } from '../utils/dashboardPriority';
import { getLanguage, t, type InterfaceLanguage } from '../utils/i18n';

export function OverviewDashboard() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [tasks, setTasks] = useState<FollowUpTask[]>([]);
  const [fromCache, setFromCache] = useState(false);
  const [cachedAt, setCachedAt] = useState<string | undefined>();
  const [filter, setFilter] = useState<DashboardPatientFilter>('all');
  const [patientSearch, setPatientSearch] = useState('');
  const [language, setLanguage] = useState<InterfaceLanguage>(() => getLanguage());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ackLoading, setAckLoading] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dashRes, alertsRes, tasksRes] = await Promise.all([
        api.getDashboard(),
        api.listAlerts({ status: 'active' }),
        api.listTasks({ status: 'open' }),
      ]);
      setData(dashRes.data);
      setAlerts(alertsRes.data);
      setTasks(tasksRes.data);
      setFromCache(dashRes.fromCache || alertsRes.fromCache);
      setCachedAt(dashRes.cachedAt || alertsRes.cachedAt);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    const updateLanguage = () => setLanguage(getLanguage());
    window.addEventListener('maternasense:settings-changed', updateLanguage);
    return () => window.removeEventListener('maternasense:settings-changed', updateLanguage);
  }, []);

  const handleQuickAcknowledge = async (alertId: string) => {
    setAckLoading(alertId);
    try {
      await api.acknowledgeAlertOrQueue({ id: alertId, status: 'active' }, getOperator());
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to acknowledge alert.');
    } finally {
      setAckLoading(null);
    }
  };

  const filteredPatients = useMemo(
    () => filterAndRankPatients(data?.patients ?? [], filter, patientSearch),
    [data, filter, patientSearch],
  );

  if (loading && !data) {
    return (
      <div role="status" aria-live="polite" className="rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
        Loading ward command metrics from database...
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
        {error}
      </div>
    );
  }

  const metrics = data?.metrics;
  const stablePatients = data?.patients.filter((patient) => patient.current_alert_level === 'stable').length ?? 0;
  const highlightedPatient = data?.patients[0];

  return (
    <div className="space-y-5">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-800/70 bg-sky-950/40 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-sky-200">
              <span className="h-1.5 w-1.5 rounded-full bg-sky-300" />
              Research command centre
            </span>
            <span className="text-[11px] text-slate-500">Synthetic cohort · not for clinical use</span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-50 sm:text-[28px]">
            Labour ward overview
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm leading-6 text-slate-400">
            Rule-based review of stored maternal and labour observations, active alerts, and recording cadence.
            No predictive diagnosis or automated CTG interpretation.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="rounded-lg border border-slate-700 bg-slate-900/70 px-3 py-2 text-right">
            <div className="text-[10px] font-semibold uppercase tracking-[0.12em] text-slate-500">Data snapshot</div>
            <div className="mt-0.5 text-xs font-medium text-slate-200">
              {fromCache ? 'Cached copy' : 'Backend data'}
            </div>
            <div className="text-[10px] text-slate-500">{formatDateTime(fromCache ? cachedAt : data?.generated_at)}</div>
          </div>
          <Link
            to="/labour-care-guide"
            className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-sky-600 px-3.5 text-xs font-semibold text-white shadow-lg shadow-sky-950/30 transition-colors hover:bg-sky-500"
          >
            <HeartPulse className="h-4 w-4" aria-hidden="true" />
            Record observation
          </Link>
          <button
            type="button"
            onClick={() => void loadData()}
            aria-label="Refresh dashboard data"
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-700 bg-slate-900/70 text-slate-300 transition-colors hover:border-slate-500 hover:bg-slate-800"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </section>

      {error && (
        <div role="alert" aria-live="assertive" className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          {
            label: 'Total patients',
            value: metrics?.total_active_patients ?? 0,
            note: 'Active synthetic records',
            icon: Users,
            tone: 'text-sky-200 bg-sky-500/10 ring-sky-400/20',
          },
          {
            label: 'Critical review',
            value: metrics?.critical_review_patients ?? 0,
            note: 'Rule-based status',
            icon: AlertCircle,
            tone: 'text-rose-200 bg-rose-500/10 ring-rose-400/20',
          },
          {
            label: 'Requires monitoring',
            value: metrics?.patients_requiring_review ?? 0,
            note: `${metrics?.overdue_observations ?? 0} overdue observation(s)`,
            icon: Clock,
            tone: 'text-amber-200 bg-amber-500/10 ring-amber-400/20',
          },
          {
            label: 'Stable status',
            value: stablePatients,
            note: 'No active review flag',
            icon: ShieldCheck,
            tone: 'text-emerald-200 bg-emerald-500/10 ring-emerald-400/20',
          },
        ].map((metric) => {
          const Icon = metric.icon;
          return (
            <div key={metric.label} className="command-surface min-w-0 p-4 sm:p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-[0.1em] text-slate-400">{metric.label}</div>
                  <div className="mt-2 text-3xl font-semibold tracking-tight tabular-nums text-slate-50">{metric.value}</div>
                </div>
                <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ring-1 ${metric.tone}`}>
                  <Icon className="h-[18px] w-[18px]" aria-hidden="true" />
                </span>
              </div>
              <div className="mt-2 text-[11px] text-slate-500">{metric.note}</div>
            </div>
          );
        })}
      </div>

      <section aria-labelledby="bed-overview-title" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="bed-overview-title" className="text-sm font-semibold text-slate-100">Patient bed overview</h2>
            <p className="mt-0.5 text-[11px] text-slate-500">Live summary from available stored records; all demo records are synthetic.</p>
          </div>
          <Link to="/patients" className="inline-flex items-center gap-1 text-xs font-semibold text-sky-300 hover:text-sky-200">
            All patient records <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 2xl:grid-cols-4">
          {filteredPatients.slice(0, 4).map((patient) => (
            <Link
              key={patient.id}
              to={`/patients/${patient.id}`}
              className="command-surface group block min-w-0 p-4 transition-colors hover:border-sky-500/50"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-slate-300">
                    <BedDouble className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-slate-100">{patient.patient_identifier}</div>
                    <div className="truncate text-[11px] text-slate-500">Bed {patient.bed_number} · synthetic</div>
                  </div>
                </div>
                <AlertLevelBadge level={patient.current_alert_level} />
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-slate-700/70 pt-3 text-[11px] text-slate-400">
                <span>{patient.labour_stage.replace(/_/g, ' ')}</span>
                <span className="tabular-nums">{patient.latest_cervical_dilation_cm ?? '—'} cm</span>
              </div>
              <div className="mt-2 grid grid-cols-3 gap-2 text-[10px]">
                <div><span className="block text-slate-500">FHR</span><span className="font-semibold tabular-nums text-slate-200">{patient.latest_fhr ?? '—'}</span></div>
                <div><span className="block text-slate-500">Pulse</span><span className="font-semibold tabular-nums text-slate-200">{patient.latest_maternal_pulse ?? '—'}</span></div>
                <div><span className="block text-slate-500">BP</span><span className="font-semibold tabular-nums text-slate-200">{patient.latest_systolic_bp !== null && patient.latest_diastolic_bp !== null ? `${patient.latest_systolic_bp}/${patient.latest_diastolic_bp}` : '—'}</span></div>
              </div>
            </Link>
          ))}
          {filteredPatients.length === 0 && (
            <div className="command-surface p-5 text-sm text-slate-400 sm:col-span-2 2xl:col-span-4">
              No active synthetic patient records are available in this view.
            </div>
          )}
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.55fr)_minmax(280px,0.8fr)]">
        <div className="command-surface command-grid min-w-0 p-4 sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.13em] text-slate-400">
                <HeartPulse className="h-3.5 w-3.5 text-sky-300" aria-hidden="true" />
                Patient monitoring snapshot
              </div>
              <h2 className="mt-2 text-lg font-semibold text-slate-100">
                {highlightedPatient ? highlightedPatient.patient_identifier : 'No patient selected'}
              </h2>
              <p className="mt-0.5 text-xs text-slate-400">
                {highlightedPatient
                  ? `Bed ${highlightedPatient.bed_number} · ${highlightedPatient.labour_stage.replace(/_/g, ' ')} stage`
                  : 'Add or select a synthetic record to view stored measurements.'}
              </p>
            </div>
            {highlightedPatient && (
              <div className="flex items-center gap-2">
                <AlertLevelBadge level={highlightedPatient.current_alert_level} />
                <Link to={`/patients/${highlightedPatient.id}`} className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-700 text-slate-300 hover:bg-slate-800" aria-label="Open highlighted patient details">
                  <ArrowUpRight className="h-4 w-4" />
                </Link>
              </div>
            )}
          </div>
          <div className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
            {[
              ['Fetal heart rate', highlightedPatient?.latest_fhr != null ? `${highlightedPatient.latest_fhr} bpm` : '—'],
              ['Maternal pulse', highlightedPatient?.latest_maternal_pulse != null ? `${highlightedPatient.latest_maternal_pulse} bpm` : '—'],
              ['Blood pressure', highlightedPatient?.latest_systolic_bp != null && highlightedPatient.latest_diastolic_bp != null ? `${highlightedPatient.latest_systolic_bp}/${highlightedPatient.latest_diastolic_bp}` : '—'],
              ['Last observation', highlightedPatient?.minutes_since_last_observation != null ? formatRelativeMinutes(highlightedPatient.minutes_since_last_observation) : 'No data'],
            ].map(([label, value]) => (
              <div key={label} className="command-inset p-3">
                <div className="text-[10px] text-slate-500">{label}</div>
                <div className="mt-1.5 break-words text-base font-semibold tabular-nums text-slate-100">{value}</div>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[10px] text-slate-500">
            Values are the latest stored entries and do not represent a continuous bedside monitor.
          </p>
        </div>
        <div className="rounded-lg border border-slate-700 bg-[#101b2a] p-4 sm:p-5">
          <div className="flex items-center gap-2 text-sky-200">
            <HeartPulse className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold">Assistant tools</h2>
          </div>
          <p className="mt-1 text-[11px] text-slate-500">Available prototype workflows</p>
          <p className="mt-4 text-sm leading-6 text-slate-300">
            Voice input, camera processing, OCR, automated CTG interpretation, and predictive alerts are not implemented.
            Enter observations manually and review existing rule-based alerts.
          </p>
          <div className="mt-4 grid grid-cols-1 gap-2">
            <Link to="/labour-care-guide" className="inline-flex min-h-10 items-center justify-between rounded-lg border border-sky-800/60 bg-sky-950/35 px-3 text-xs font-semibold text-sky-100 hover:bg-sky-950/60">
              Manual observation entry <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
            <Link to="/signals" className="inline-flex min-h-10 items-center justify-between rounded-lg border border-slate-700 px-3 text-xs font-semibold text-slate-200 hover:bg-slate-800">
              Signal upload & annotation <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold">Open follow-up tasks</h2>
            <p className="mt-0.5 text-xs text-slate-500">Synthetic reminders and recorded follow-up actions.</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded border border-sky-300 px-2 py-1 text-xs font-semibold text-sky-700 dark:border-sky-800 dark:text-sky-300">{tasks.length} open</span>
            <Link to="/tasks" className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:underline dark:text-sky-400">Review tasks <ArrowUpRight className="h-3.5 w-3.5" /></Link>
          </div>
        </div>
      </section>

      {/* Patient Urgency Ranking Table */}
      <section className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
          <div>
            <h2 className="text-sm font-semibold">Patient Urgency Ranking</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Ordered deterministically by active demonstration alerts, overdue interval, and stage.
            </p>
          </div>
          <div className="relative min-w-[210px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            <input
              type="search"
              value={patientSearch}
              onChange={(event) => setPatientSearch(event.target.value)}
              aria-label="Search patient ranking"
              placeholder={t('searchPatientRanking', language)}
              className="min-h-10 w-full rounded-md border border-slate-200 bg-white pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/30 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
          </div>
          <div className="flex flex-wrap items-center gap-1 rounded-md border border-slate-200 bg-slate-50 p-0.5 dark:border-slate-700 dark:bg-slate-950" role="group" aria-label="Patient urgency filter">
            {(
              [
                { id: 'all', label: t('allPatients', language) },
                { id: 'critical', label: t('criticalReview', language) },
                { id: 'review', label: t('needsReview', language) },
                { id: 'stable', label: t('stableStatus', language) },
                { id: 'overdue', label: t('overdue', language) },
                { id: 'missing', label: t('missingObservation', language) },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                type="button"
                aria-pressed={filter === opt.id}
                onClick={() => setFilter(opt.id)}
                className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                  filter === opt.id
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                <th className="px-4 py-2.5">Patient ID</th>
                <th className="px-3 py-2.5">Bed</th>
                <th className="px-3 py-2.5">Labour Stage</th>
                <th className="px-3 py-2.5">Latest FHR</th>
                <th className="px-3 py-2.5">Pulse</th>
                <th className="px-3 py-2.5">BP</th>
                <th className="px-3 py-2.5">Last Observation</th>
                <th className="px-3 py-2.5">Data Quality</th>
                <th className="px-3 py-2.5">Alert Level</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {filteredPatients.length === 0 ? (
                <tr>
                  <td
                    colSpan={10}
                    className="px-4 py-6 text-center text-slate-500 dark:text-slate-400"
                  >
                    No patients match the selected filter.
                  </td>
                </tr>
              ) : (
                filteredPatients.map((p) => (
                  <tr
                    key={p.id}
                    className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40"
                  >
                    <td className="px-4 py-2.5">
                      <Link
                        to={`/patients/${p.id}`}
                        className="tabular-nums font-semibold text-sky-700 hover:underline dark:text-sky-400"
                      >
                        {p.patient_identifier}
                      </Link>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400">
                        {p.display_label}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 tabular-nums font-medium">{p.bed_number}</td>
                    <td className="px-3 py-2.5">
                      <StageBadge stage={p.labour_stage} />
                    </td>
                    <td className="px-3 py-2.5 tabular-nums tabular-nums">
                      {p.latest_fhr !== null ? `${p.latest_fhr} bpm` : '—'}
                    </td>
                    <td className="px-3 py-2.5 tabular-nums tabular-nums">
                      {p.latest_maternal_pulse !== null ? `${p.latest_maternal_pulse} bpm` : '—'}
                    </td>
                    <td className="px-3 py-2.5 tabular-nums tabular-nums">
                      {p.latest_systolic_bp !== null && p.latest_diastolic_bp !== null
                        ? `${p.latest_systolic_bp}/${p.latest_diastolic_bp}`
                        : '—'}
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="tabular-nums">
                        {formatRelativeMinutes(p.minutes_since_last_observation)}
                      </div>
                      {p.is_overdue && (
                        <span className="text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                          OVERDUE (&gt;{p.overdue_threshold_minutes}m)
                        </span>
                      )}
                      {!p.last_observation_time && (
                        <span className="block text-[10px] font-semibold text-amber-700 dark:text-amber-300">
                          MISSING OBSERVATION
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5">
                      <DataQualityBadge status={p.data_quality_status} />
                    </td>
                    <td className="px-3 py-2.5">
                      <AlertLevelBadge level={p.current_alert_level} />
                      {p.active_alert_count > 0 && (
                        <div className="mt-0.5 text-[10px] text-slate-500 dark:text-slate-400">
                          {p.active_alert_count} active ({p.unacknowledged_alert_count} unack)
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="flex justify-end gap-1.5">
                        <Link
                          to={`/patients/${p.id}`}
                          className="rounded border border-slate-200 px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                        >
                          Chart
                        </Link>
                        <Link
                          to={`/labour-care-guide?patientId=${p.id}`}
                          className="rounded border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] font-medium text-sky-700 hover:bg-sky-100 dark:border-sky-800/70 dark:bg-sky-950/60 dark:text-sky-300"
                        >
                          Log Obs
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Trends Row */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold">Fetal Heart Rate Trend (Stored Observations)</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Recent ward FHR entries in bpm across active synthetic patients.
              </p>
            </div>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.fhr_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                <YAxis domain={[70, 190]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                <Tooltip
                  contentStyle={{
                    fontSize: '12px',
                    borderRadius: '9px',
                    border: '1px solid #34475f',
                    background: '#101b2a',
                    color: '#e8eef6',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="fhr"
                  name="FHR (bpm)"
                  stroke="#0284c7"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3">
            <h3 className="text-sm font-semibold">Maternal Vital Trends (Stored Observations)</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Recent maternal pulse and blood pressure readings.
            </p>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.maternal_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#52647a" strokeOpacity={0.35} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                <YAxis domain={[40, 185]} tick={{ fontSize: 11, fill: '#9aa9bd' }} axisLine={{ stroke: '#52647a' }} />
                <Tooltip
                  contentStyle={{
                    fontSize: '12px',
                    borderRadius: '9px',
                    border: '1px solid #34475f',
                    background: '#101b2a',
                    color: '#e8eef6',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="systolic_bp"
                  name="Systolic BP"
                  stroke="#e11d48"
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
                <Line
                  type="monotone"
                  dataKey="diastolic_bp"
                  name="Diastolic BP"
                  stroke="#f59e0b"
                  strokeWidth={1.5}
                  dot={{ r: 2 }}
                />
                <Line
                  type="monotone"
                  dataKey="pulse"
                  name="Maternal Pulse"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row: Unacknowledged Alerts & Recent Clinical Events */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">Alert Acknowledgement Queue</h3>
            <Link
              to="/alerts"
              className="text-xs font-medium text-sky-600 hover:underline dark:text-sky-400"
            >
              View all alerts
            </Link>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {alerts.length === 0 ? (
              <div className="flex items-center gap-2 p-4 text-xs text-slate-500 dark:text-slate-400">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                <span>All active alerts have been acknowledged.</span>
              </div>
            ) : (
              alerts.slice(0, 6).map((a) => (
                <div key={a.id} className="flex items-start justify-between gap-3 px-4 py-3 text-xs">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <SeverityBadge severity={a.severity} />
                      <Link
                        to={`/patients/${a.patient_id}`}
                        className="tabular-nums font-semibold text-slate-900 hover:underline dark:text-slate-100"
                      >
                        {a.patient_identifier}
                      </Link>
                      <span className="text-slate-500 dark:text-slate-400">
                        Bed {a.bed_number}
                      </span>
                    </div>
                    <div className="font-medium text-slate-800 dark:text-slate-200">
                      {a.triggering_observation}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      {a.explanation}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={ackLoading === a.id}
                    onClick={() => void handleQuickAcknowledge(a.id)}
                    className="shrink-0 rounded border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                  >
                    {ackLoading === a.id ? 'Saving...' : 'Acknowledge'}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">Recent Clinical Events</h3>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {(data?.recent_events || []).slice(0, 7).map((ev) => (
              <div key={ev.id} className="flex items-start justify-between gap-3 px-4 py-2.5 text-xs">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="tabular-nums font-semibold text-sky-700 dark:text-sky-400">
                      {ev.patient_identifier}
                    </span>
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {ev.event_type.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <div className="text-slate-700 dark:text-slate-300">{ev.summary}</div>
                </div>
                <span className="shrink-0 text-[11px] tabular-nums text-slate-500 dark:text-slate-400">
                  {formatDateTime(ev.occurred_at)}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
      <DashboardExtras refreshKey={data?.generated_at} />
      <SyncStatusPanel />
    </div>
  );
}
