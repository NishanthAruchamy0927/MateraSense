import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  ClipboardCheck,
  ClipboardList,
  Clock3,
  HeartPulse,
  RefreshCw,
  Search,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, ApiError, type AlertDetail, type SystemInfo } from '../services/api';
import { useConnection } from '../hooks/useConnection';
import { getOperator } from '../services/appSettings';
import { formatDateTime, formatRelativeMinutes, formatStage } from '../utils/formatters';
import { filterAndRankPatients, type DashboardPatientFilter } from '../utils/dashboardPriority';
import { getLanguage, t, type InterfaceLanguage } from '../utils/i18n';
import type { Alert, DashboardResponse, Handover, PatientDetailResponse } from '../types';
import { CommandPanel, EmptyState, MetricCard, PanelHeading, StatusPill } from '../components/CommandUI';

function severityTone(severity: string) {
  if (severity === 'critical') return 'critical' as const;
  if (severity === 'high') return 'warning' as const;
  if (severity === 'medium') return 'info' as const;
  return 'neutral' as const;
}

function patientTone(level: 'critical' | 'review' | 'stable') {
  if (level === 'critical') return 'critical' as const;
  if (level === 'review') return 'warning' as const;
  return 'success' as const;
}

export function CommandDashboard() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [handovers, setHandovers] = useState<Handover[]>([]);
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [selectedId, setSelectedId] = useState<string>('');
  const [detail, setDetail] = useState<PatientDetailResponse | null>(null);
  const [selectedTab, setSelectedTab] = useState<'observations' | 'labour' | 'alerts' | 'history'>('observations');
  const [selectedAlert, setSelectedAlert] = useState<AlertDetail | null>(null);
  const [filter, setFilter] = useState<DashboardPatientFilter>('all');
  const [search, setSearch] = useState('');
  const [language, setLanguage] = useState<InterfaceLanguage>(() => getLanguage());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [fromCache, setFromCache] = useState(false);
  const [ackLoading, setAckLoading] = useState<string | null>(null);
  const { browserOnline, apiReachable, pendingQueue, reviewQueue, lastSync, syncing, syncNow } = useConnection();

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, activeAlerts, ho, sys] = await Promise.all([
        api.getDashboard(),
        api.listAlerts({ status: 'active' }),
        api.listHandovers(),
        api.systemInfo(),
      ]);
      setData(dash.data);
      setAlerts(activeAlerts.data);
      setHandovers(ho.data);
      setSystemInfo(sys.data);
      setFromCache(dash.fromCache || activeAlerts.fromCache || ho.fromCache || sys.fromCache);
      setSelectedId((current) => current || dash.data.patients[0]?.id || '');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load command-centre data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadDashboard(); }, [loadDashboard]);

  useEffect(() => {
    const updateLanguage = () => setLanguage(getLanguage());
    window.addEventListener('maternasense:settings-changed', updateLanguage);
    return () => window.removeEventListener('maternasense:settings-changed', updateLanguage);
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    let alive = true;
    api.getPatientDetail(selectedId)
      .then((res) => { if (alive) setDetail(res.data); })
      .catch(() => { if (alive) setDetail(null); });
    return () => { alive = false; };
  }, [selectedId]);

  const loadAlertDetail = async (alert: Alert) => {
    setSelectedAlert(null);
    try {
      const res = await api.getAlertDetail(alert.id);
      setSelectedAlert(res.data);
    } catch {
      setSelectedAlert({ ...alert, history: [], supporting_observation: null, generated_by: 'Unavailable offline', is_validated_clinical_alarm: false });
    }
  };

  const acknowledge = async (alert: Alert) => {
    setAckLoading(alert.id);
    try {
      await api.acknowledgeAlertOrQueue(alert, getOperator());
      await loadDashboard();
      setSelectedAlert((current) => current?.id === alert.id ? null : current);
    } finally {
      setAckLoading(null);
    }
  };

  const patients = useMemo(
    () => filterAndRankPatients(data?.patients ?? [], filter, search),
    [data, filter, search],
  );

  const stableCount = useMemo(
    () => data?.metrics.stable_patients ?? data?.patients.filter((patient) => patient.current_alert_level === 'stable').length ?? 0,
    [data],
  );

  const chartData = useMemo(() => {
    if (!detail) return [];
    return [...detail.observations]
      .sort((a, b) => a.recorded_at.localeCompare(b.recorded_at))
      .slice(-18)
      .map((observation) => ({
        time: formatDateTime(observation.recorded_at).replace(/,.*$/, ''),
        fhr: observation.fetal_heart_rate,
        pulse: observation.maternal_pulse,
        dilation: observation.cervical_dilation_cm,
      }));
  }, [detail]);

  if (loading && !data) {
    return <div className="command-panel" role="status"><div className="command-empty-state">Loading ward command data…</div></div>;
  }

  if (error && !data) {
    return (
      <CommandPanel>
        <div className="command-empty-state" role="alert">
          <AlertTriangle />
          <strong>Command data unavailable</strong>
          <span>{error}</span>
        </div>
      </CommandPanel>
    );
  }

  const metrics = data?.metrics;
  const selectedPatient = data?.patients.find((patient) => patient.id === selectedId) ?? data?.patients[0] ?? null;
  const latestObservation = detail?.observations[0] ?? null;
  const latestHandover = handovers[0] ?? null;
  const openAlerts = alerts.filter((alert) => alert.status === 'active' || alert.status === 'acknowledged');
  const acknowledgedCount = metrics?.acknowledged_alerts ?? 0;
  const dbHealthy = systemInfo?.database?.protected_incident_database === false && systemInfo.database.patients >= 0;
  const criticalAlertCount = data?.metrics.critical_alerts ?? 0;

  return (
    <div className="space-y-3">
      <section className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone="info">Synthetic command centre</StatusPill>
            {fromCache && <StatusPill tone="warning">Offline / cached copy</StatusPill>}
          </div>
          <h1 className="mt-3 text-[23px] font-bold tracking-[-0.03em] text-[#edf6ff]">Labour ward overview</h1>
          <p className="mt-1 text-[11px] text-[#9db0c7]">
            Stored observations • rule-based review • no predictive diagnosis or automated CTG interpretation
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button type="button" className="cc-action-button" onClick={() => void loadDashboard()}>
            <RefreshCw className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
          <Link to="/labour-care-guide" className="cc-action-link !border-[#347c75] !bg-[#153831] !text-[#d6fff7]">
            <HeartPulse /> Add Observation
          </Link>
        </div>
      </section>

      {error && <div className="command-status-pill command-status-warning" role="alert">{error}</div>}

      <div className="command-metrics">
        <MetricCard label="Total in labour" value={metrics?.total_active_patients ?? 0} note="Active synthetic records" tone="info" icon={<Users />} />
        <MetricCard label="Critical alerts" value={criticalAlertCount} note="Unresolved alerts by severity" tone="critical" icon={<AlertTriangle />} />
        <MetricCard label="Requires review" value={metrics?.patients_requiring_review ?? 0} note={`${metrics?.overdue_observations ?? 0} overdue`} tone="warning" icon={<Clock3 />} />
        <MetricCard label="Stable patients" value={stableCount} note="No active review flag" tone="success" icon={<ShieldCheck />} />
        <MetricCard
          label="Application health"
          value={browserOnline && apiReachable ? 'Online' : 'Degraded'}
          note={systemInfo?.database?.engine ?? 'Backend status'}
          tone={browserOnline && apiReachable ? 'success' : 'warning'}
          icon={browserOnline && apiReachable ? <Activity /> : <AlertTriangle />}
        />
      </div>

      <CommandPanel ariaLabelledBy="priority-heading">
        <PanelHeading
          eyebrow="Live priority"
          title="Patient Priority"
          action={<Link to="/patients" className="command-status-pill command-status-info">All records <ArrowUpRight /></Link>}
        />
        <div className="flex flex-wrap items-center gap-2 px-3 pt-3">
          <label className="relative min-w-[220px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#8299b2]" aria-hidden="true" />
            <span className="sr-only">Search patient priority</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              aria-label="Search patient ranking"
              placeholder={t('searchPatientRanking', language)}
              className="!min-h-9 w-full rounded-lg border border-[#263c58] bg-[#0b192a] pl-8 pr-3 text-xs text-[#edf6ff] placeholder:text-[#71869e]"
            />
          </label>
          <div className="flex flex-wrap gap-1" role="group" aria-label="Patient priority filter">
            {([
              ['all', t('allPatients', language)],
              ['critical', t('criticalReview', language)],
              ['review', t('needsReview', language)],
              ['stable', t('stableStatus', language)],
              ['overdue', t('overdue', language)],
              ['missing', t('missingObservation', language)],
            ] as const).map(([key, label]) => (
              <button
                type="button"
                key={key}
                aria-pressed={filter === key}
                onClick={() => setFilter(key)}
                className={`rounded-md border px-2 py-1.5 text-[10px] font-bold ${filter === key ? 'border-[#43d7c4]/50 bg-[#153831] text-[#d6fff7]' : 'border-[#263c58] bg-[#0d1b2d] text-[#9db0c7] hover:text-[#edf6ff]'}`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="cc-priority-strip" id="priority-heading">
          {patients.slice(0, 8).map((patient) => (
            <button
              type="button"
              key={patient.id}
              className={`cc-patient-card text-left ${selectedId === patient.id ? 'selected' : ''}`}
              onClick={() => setSelectedId(patient.id)}
            >
              <div className="cc-patient-card-top">
                <div>
                  <div className="cc-patient-id">{patient.patient_identifier}</div>
                  <div className="cc-patient-bed">Bed {patient.bed_number} • {formatStage(patient.labour_stage)}</div>
                </div>
                <StatusPill tone={patientTone(patient.current_alert_level)}>{patient.current_alert_level === 'critical' ? 'Critical review' : patient.current_alert_level === 'review' ? 'Review' : 'Stable'}</StatusPill>
              </div>
              <div className="cc-patient-grid">
                <div><label>FHR</label><strong>{patient.latest_fhr ?? '—'}{patient.latest_fhr != null ? ' bpm' : ''}</strong></div>
                <div><label>Pulse</label><strong>{patient.latest_maternal_pulse ?? '—'}{patient.latest_maternal_pulse != null ? ' bpm' : ''}</strong></div>
                <div><label>Dilation</label><strong>{patient.latest_cervical_dilation_cm ?? '—'}{patient.latest_cervical_dilation_cm != null ? ' cm' : ''}</strong></div>
              </div>
              <div className="mt-2 text-[9px] text-[#9db0c7]">
                {patient.last_observation_time ? `Last: ${formatRelativeMinutes(patient.minutes_since_last_observation)}${patient.is_overdue ? ' • OVERDUE' : ''}` : 'MISSING OBSERVATION'}
              </div>
            </button>
          ))}
          {patients.length === 0 && <EmptyState title="No patient records in this view" description="Try All patients or clear the search." />}
        </div>
      </CommandPanel>

      <div className="cc-dashboard-grid">
        <CommandPanel ariaLabelledBy="monitor-heading">
          <PanelHeading
            eyebrow="Patient workspace"
            title={selectedPatient ? `${selectedPatient.patient_identifier} • Bed ${selectedPatient.bed_number}` : 'No patient selected'}
            action={selectedPatient ? <Link to={`/patients/${selectedPatient.id}`} className="command-status-pill command-status-info">Open workspace <ArrowUpRight /></Link> : undefined}
          />
          {selectedPatient ? (
            <>
              <div className="cc-monitor-grid" id="monitor-heading">
                <div className="cc-monitor-cell"><label>Fetal heart rate</label><strong>{latestObservation?.fetal_heart_rate ?? selectedPatient.latest_fhr ?? '—'}{(latestObservation?.fetal_heart_rate ?? selectedPatient.latest_fhr) != null ? ' bpm' : ''}</strong><span>{latestObservation?.recorded_at ? formatDateTime(latestObservation.recorded_at) : 'No stored FHR'}</span></div>
                <div className="cc-monitor-cell"><label>Maternal pulse</label><strong>{latestObservation?.maternal_pulse ?? selectedPatient.latest_maternal_pulse ?? '—'}{(latestObservation?.maternal_pulse ?? selectedPatient.latest_maternal_pulse) != null ? ' bpm' : ''}</strong><span>{latestObservation?.recorded_at ? 'Stored observation' : 'No stored pulse'}</span></div>
                <div className="cc-monitor-cell"><label>Blood pressure</label><strong>{latestObservation?.systolic_bp != null && latestObservation?.diastolic_bp != null ? `${latestObservation.systolic_bp}/${latestObservation.diastolic_bp}` : selectedPatient.latest_systolic_bp != null && selectedPatient.latest_diastolic_bp != null ? `${selectedPatient.latest_systolic_bp}/${selectedPatient.latest_diastolic_bp}` : '—'}</strong><span>{latestObservation?.systolic_bp != null ? 'mmHg' : 'No stored BP'}</span></div>
                <div className="cc-monitor-cell"><label>Cervical dilation</label><strong>{latestObservation?.cervical_dilation_cm ?? selectedPatient.latest_cervical_dilation_cm ?? '—'}{(latestObservation?.cervical_dilation_cm ?? selectedPatient.latest_cervical_dilation_cm) != null ? ' cm' : ''}</strong><span>{latestObservation?.recorded_at ? 'Stored observation' : 'No stored dilation'}</span></div>
              </div>

              <div className="cc-tab-row" role="tablist" aria-label="Patient monitoring sections">
                {([
                  ['observations', 'Observations'],
                  ['labour', 'Labour Progress'],
                  ['alerts', 'Alerts'],
                  ['history', 'Actions & History'],
                ] as const).map(([key, label]) => (
                  <button key={key} type="button" role="tab" aria-selected={selectedTab === key} className={`cc-tab ${selectedTab === key ? 'active' : ''}`} onClick={() => setSelectedTab(key)}>{label}</button>
                ))}
              </div>

              <div className="p-3">
                {selectedTab === 'observations' && (
                  detail?.observations.length ? (
                    <div className="cc-chart-shell">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData}>
                          <CartesianGrid stroke="#263c58" strokeDasharray="3 3" opacity={0.7} />
                          <XAxis dataKey="time" tick={{ fill: '#8299b2', fontSize: 9 }} />
                          <YAxis tick={{ fill: '#8299b2', fontSize: 9 }} />
                          <Tooltip contentStyle={{ background: '#0b192a', border: '1px solid #263c58', borderRadius: 8, color: '#edf6ff', fontSize: 11 }} />
                          <Line type="monotone" dataKey="fhr" name="FHR (bpm)" stroke="#62a4ff" strokeWidth={2} dot={{ r: 2 }} />
                          <Line type="monotone" dataKey="pulse" name="Pulse (bpm)" stroke="#49d38a" strokeWidth={2} dot={{ r: 2 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  ) : <EmptyState title="No observation history" description="No stored observations are available for this synthetic patient." />
                )}
                {selectedTab === 'labour' && (
                  detail?.observations.length ? (
                    <div className="cc-chart-shell">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData}>
                          <CartesianGrid stroke="#263c58" strokeDasharray="3 3" opacity={0.7} />
                          <XAxis dataKey="time" tick={{ fill: '#8299b2', fontSize: 9 }} />
                          <YAxis tick={{ fill: '#8299b2', fontSize: 9 }} />
                          <Tooltip contentStyle={{ background: '#0b192a', border: '1px solid #263c58', borderRadius: 8, color: '#edf6ff', fontSize: 11 }} />
                          <Line type="monotone" dataKey="dilation" name="Cervical dilation (cm)" stroke="#f5b74a" strokeWidth={2} dot={{ r: 2 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  ) : <EmptyState title="No labour-progress records" description="Cervical dilation and contractions will appear only when recorded." />
                )}
                {selectedTab === 'alerts' && (
                  detail?.alerts.length ? (
                    <div className="cc-list">
                      {detail.alerts.slice(0, 6).map((alert) => (
                        <button type="button" key={alert.id} className="cc-list-row w-full text-left" onClick={() => void loadAlertDetail(alert)}>
                          <div className="cc-list-main"><strong>{alert.triggering_observation}</strong><span>{alert.status} • {formatDateTime(alert.created_at)}</span></div>
                          <StatusPill tone={severityTone(alert.severity)}>{alert.severity}</StatusPill>
                        </button>
                      ))}
                    </div>
                  ) : <EmptyState title="No linked alerts" description="This patient has no stored alerts in the available record." />
                )}
                {selectedTab === 'history' && (
                  detail?.events.length ? (
                    <div className="cc-table-wrap"><table className="cc-table"><thead><tr><th>Time</th><th>Event</th><th>Actor</th></tr></thead><tbody>{detail.events.slice(0, 8).map((event) => <tr key={event.id}><td>{formatDateTime(event.occurred_at)}</td><td>{event.summary}</td><td>{event.actor}</td></tr>)}</tbody></table></div>
                  ) : <EmptyState title="No action history" description="No stored events are available for this patient." />
                )}
              </div>
            </>
          ) : <EmptyState title="No patient selected" description="Select a synthetic patient in the priority strip." />}
        </CommandPanel>

        <div className="cc-stack">
          <CommandPanel>
            <PanelHeading eyebrow="Quick actions" title="Available workflows" />
            <div className="cc-quick-grid">
              <Link to="/labour-care-guide" className="cc-action-link"><span>Add observation</span><HeartPulse /></Link>
              {selectedPatient && <Link to={`/patients/${selectedPatient.id}`} className="cc-action-link"><span>Review patient</span><Users /></Link>}
              <Link to="/alerts" className="cc-action-link"><span>View alerts</span><AlertTriangle /></Link>
              <Link to={selectedPatient ? `/tasks?patient_id=${encodeURIComponent(selectedPatient.id)}` : '/tasks'} className="cc-action-link"><span>Record task</span><ClipboardList /></Link>
              <Link to="/handover" className="cc-action-link"><span>Open handover</span><ClipboardCheck /></Link>
            </div>
          </CommandPanel>

          <CommandPanel>
            <PanelHeading eyebrow="Rule-based queue" title="Alert Attention" action={<Link to="/alerts" className="command-status-pill command-status-info">All alerts</Link>} />
            {openAlerts.length ? openAlerts.slice(0, 5).map((alert) => (
              <div className="cc-alert-row" key={alert.id}>
                <StatusPill tone={severityTone(alert.severity)}>{alert.severity}</StatusPill>
                <button type="button" className="cc-alert-title text-left" onClick={() => void loadAlertDetail(alert)}>
                  <strong>{alert.triggering_observation}</strong>
                  <span>{alert.patient_identifier ?? 'Synthetic patient'} • {formatDateTime(alert.created_at)}</span>
                </button>
                {alert.status === 'active' ? (
                  <button type="button" className="cc-action-button !min-h-8 !px-2" disabled={ackLoading === alert.id} onClick={() => void acknowledge(alert)}>
                    {ackLoading === alert.id ? 'Saving…' : 'Acknowledge'}
                  </button>
                ) : <StatusPill tone="success">Acknowledged</StatusPill>}
              </div>
            )) : <EmptyState title="No active alerts" description="No unacknowledged rule-based alerts are present." />}
          </CommandPanel>
        </div>
      </div>

      <div className="cc-bottom-grid">
        <CommandPanel>
          <PanelHeading eyebrow="Shift continuity" title="Handover Summary" action={<Link to="/handover" className="command-status-pill command-status-info">Open</Link>} />
          {latestHandover ? (
            <div className="cc-list">
              <div className="cc-list-row"><div className="cc-list-main"><strong>{latestHandover.summary_data.shift_label ?? latestHandover.scope}</strong><span>{formatDateTime(latestHandover.created_at)} • {latestHandover.status}</span></div><StatusPill tone={latestHandover.status === 'completed' ? 'success' : 'warning'}>{latestHandover.status}</StatusPill></div>
              <div className="cc-list-row"><div className="cc-list-main"><strong>{latestHandover.summary_data.patient_count} synthetic patient(s) in snapshot</strong><span>{latestHandover.summary_data.overdue_count} overdue • {latestHandover.summary_data.total_active_alerts} active alert(s) at snapshot time — not a live total</span></div></div>
            </div>
          ) : <EmptyState title="No handover record" description="No existing handover is stored." />}
        </CommandPanel>

        <CommandPanel>
          <PanelHeading eyebrow="Bed distribution" title="Labour Room Overview" />
          <div className="cc-list">
            {data?.patients.map((patient) => (
              <div className="cc-list-row" key={patient.id}>
                <div className="cc-list-main"><strong>{patient.patient_identifier} • Bed {patient.bed_number}</strong><span>{formatStage(patient.labour_stage)} • {patient.last_observation_time ? 'Observation recorded' : 'Missing observation'}</span></div>
                <StatusPill tone={patientTone(patient.current_alert_level)}>{patient.current_alert_level}</StatusPill>
              </div>
            ))}
            {(!data?.patients.length) && <EmptyState title="No active ward records" description="The synthetic dashboard has no patient rows." />}
          </div>
        </CommandPanel>

        <CommandPanel>
          <PanelHeading eyebrow="Existing alerts" title="Alarm Workload" action={<Link to="/settings#fatigue-h" className="command-status-pill command-status-info">Report</Link>} />
          <div className="cc-monitor-grid !grid-cols-2">
            <div className="cc-monitor-cell"><label>Unresolved</label><strong>{metrics?.active_alerts ?? 0}</strong><span>Active + acknowledged</span></div>
            <div className="cc-monitor-cell"><label>Unacknowledged</label><strong>{metrics?.unacknowledged_alerts ?? 0}</strong><span>Waiting for action</span></div>
            <div className="cc-monitor-cell"><label>Acknowledged</label><strong>{acknowledgedCount}</strong><span>Stored status</span></div>
            <div className="cc-monitor-cell"><label>Critical alerts</label><strong>{criticalAlertCount}</strong><span>Unresolved by severity</span></div>
          </div>
        </CommandPanel>

        <CommandPanel>
          <PanelHeading eyebrow="Local system" title="System Status" action={<Link to="/settings#sync" className="command-status-pill command-status-info">Queue</Link>} />
          <div className="cc-monitor-grid !grid-cols-2">
            <div className="cc-monitor-cell"><label>Backend</label><strong>{browserOnline && apiReachable ? 'Reachable' : 'Unavailable'}</strong><span>{systemInfo?.app ?? 'No system copy'}</span></div>
            <div className="cc-monitor-cell"><label>Local database</label><strong>{dbHealthy ? 'Available' : 'Status unknown'}</strong><span>{systemInfo?.database?.patients ?? 0} synthetic / stored patients</span></div>
            <div className="cc-monitor-cell"><label>Sync queue</label><strong>{pendingQueue.length + reviewQueue.length}</strong><span>{pendingQueue.length} pending • {reviewQueue.length} review</span></div>
            <div className="cc-monitor-cell"><label>Last sync</label><strong>{lastSync?.at ? formatRelativeMinutes(Math.max(0, Math.floor((Date.now() - new Date(lastSync.at).getTime()) / 60000))) : pendingQueue.length + reviewQueue.length === 0 ? 'Queue clear' : 'No completed sync'}</strong><span>{syncing ? 'Synchronising now' : lastSync?.at ? 'Last recorded attempt' : 'No sync result recorded'}</span></div>
          </div>
          {browserOnline && pendingQueue.length > 0 && <div className="p-3 pt-0"><button type="button" className="cc-action-button w-full" onClick={() => void syncNow(true)}>Synchronise now <RefreshCw /></button></div>}
        </CommandPanel>
      </div>

      {selectedAlert && (
        <div className="fixed inset-y-0 right-0 z-[80] w-full max-w-md border-l border-[#263c58] bg-[#101e30] p-4 shadow-2xl" role="dialog" aria-modal="true" aria-labelledby="alert-detail-title">
          <div className="flex items-center justify-between border-b border-[#263c58] pb-3">
            <h2 id="alert-detail-title" className="text-sm font-bold">Alert detail</h2>
            <button type="button" className="cc-icon-button" onClick={() => setSelectedAlert(null)} aria-label="Close alert detail">×</button>
          </div>
          <div className="mt-4 space-y-3 text-xs text-[#c7d6e6]">
            <StatusPill tone={severityTone(selectedAlert.severity)}>{selectedAlert.severity}</StatusPill>
            <strong className="block text-sm text-[#edf6ff]">{selectedAlert.triggering_observation}</strong>
            <p>{selectedAlert.explanation}</p>
            {selectedAlert.supporting_observation ? (
              <div className="command-panel p-3">
                <div className="command-eyebrow">Supporting observation</div>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <span>FHR: {selectedAlert.supporting_observation.fetal_heart_rate ?? '—'} bpm</span>
                  <span>Pulse: {selectedAlert.supporting_observation.maternal_pulse ?? '—'} bpm</span>
                  <span>BP: {selectedAlert.supporting_observation.systolic_bp ?? '—'}/{selectedAlert.supporting_observation.diastolic_bp ?? '—'} mmHg</span>
                  <span>Temperature: {selectedAlert.supporting_observation.temperature_c ?? '—'} °C</span>
                </div>
              </div>
            ) : <p className="text-[#9db0c7]">No supporting observation is available offline or for this overdue-rule alert.</p>}
            <p className="command-status-pill command-status-warning">Rule-based demonstration alert — not clinically validated</p>
            {selectedAlert.status === 'active' && <button type="button" className="cc-action-button w-full" disabled={ackLoading === selectedAlert.id} onClick={() => void acknowledge(selectedAlert)}>Acknowledge alert</button>}
          </div>
        </div>
      )}
    </div>
  );
}
