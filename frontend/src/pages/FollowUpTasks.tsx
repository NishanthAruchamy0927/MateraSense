import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { CheckCircle2, ClipboardList, Plus, XCircle } from 'lucide-react';
import { api, ApiError } from '../services/api';
import { getOperator, setOperator } from '../services/appSettings';
import { formatDateTime } from '../utils/formatters';
import type { FollowUpTask, PatientSummaryRow } from '../types';

export function FollowUpTasks() {
  const [params] = useSearchParams();
  const [tasks, setTasks] = useState<FollowUpTask[]>([]);
  const [patients, setPatients] = useState<PatientSummaryRow[]>([]);
  const [status, setStatus] = useState<'open' | 'completed' | 'cancelled' | 'all'>('open');
  const [patientId, setPatientId] = useState(params.get('patient_id') ?? '');
  const [alertId, setAlertId] = useState(params.get('alert_id') ?? '');
  const [title, setTitle] = useState(params.get('title') ?? '');
  const [description, setDescription] = useState('');
  const [owner, setOwner] = useState(getOperator());
  const [dueAt, setDueAt] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [taskRes, patientRes] = await Promise.all([
        api.listTasks({ status: status === 'all' ? undefined : status, patient_id: patientId || undefined }),
        api.listPatients({ status: 'active' }),
      ]);
      setTasks(taskRes.data);
      setPatients(patientRes.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load follow-up tasks.');
    } finally {
      setLoading(false);
    }
  }, [status, patientId]);

  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    const refresh = () => void load();
    window.addEventListener('maternasense:tasks-changed', refresh);
    return () => window.removeEventListener('maternasense:tasks-changed', refresh);
  }, [load]);

  const overdueCount = useMemo(() => tasks.filter((t) => t.status === 'open' && t.due_at && new Date(t.due_at).getTime() < Date.now()).length, [tasks]);

  const create = async () => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await api.createTask({
        patient_id: patientId || null,
        alert_id: alertId || null,
        title,
        description: description || undefined,
        owner,
        due_at: dueAt ? new Date(dueAt).toISOString() : null,
        source_type: alertId ? 'alert' : 'manual',
        source_id: alertId || null,
      });
      setNotice('Follow-up task created.');
      setTitle('');
      setDescription('');
      setDueAt('');
      setAlertId('');
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to create task.');
    } finally {
      setSaving(false);
    }
  };

  const updateTask = async (task: FollowUpTask, action: 'complete' | 'cancel') => {
    setError(null);
    setNotice(null);
    try {
      if (action === 'complete') await api.completeTask(task.id, owner);
      else await api.cancelTask(task.id);
      setNotice(action === 'complete' ? 'Task completed.' : 'Task cancelled.');
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Failed to ${action} task.`);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Follow-up tasks & reminders</h1>
          <p className="mt-1 text-xs text-slate-500">Synthetic reminder tracking for review work. This is not an approved clinical action protocol.</p>
        </div>
        <div className="flex gap-2 text-xs">
          <span className="rounded border border-sky-300 px-2 py-1 text-sky-700 dark:border-sky-800 dark:text-sky-300">Open: {tasks.filter((t) => t.status === 'open').length}</span>
          <span className="rounded border border-rose-300 px-2 py-1 text-rose-700 dark:border-rose-800 dark:text-rose-300">Overdue: {overdueCount}</span>
        </div>
      </div>

      {notice && <div role="status" className="rounded border border-sky-300 bg-sky-50 px-3 py-2 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-100">{notice}</div>}
      {error && <div role="alert" className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">{error}</div>}

      <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold"><Plus className="h-4 w-4" /> Create follow-up</h2>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-medium" htmlFor="task-patient">Patient</label>
            <select id="task-patient" value={patientId} onChange={(e) => setPatientId(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950">
              <option value="">Ward / no specific patient</option>
              {patients.map((p) => <option key={p.id} value={p.id}>{p.patient_identifier} — Bed {p.bed_number}</option>)}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium" htmlFor="task-owner">Owner</label>
            <input id="task-owner" value={owner} maxLength={64} onChange={(e) => { setOwner(e.target.value); setOperator(e.target.value); }} className="w-full rounded border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium" htmlFor="task-due">Due time</label>
            <input id="task-due" type="datetime-local" value={dueAt} onChange={(e) => setDueAt(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium" htmlFor="task-title">Task title</label>
            <input id="task-title" value={title} minLength={3} maxLength={160} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Repeat observation review" className="w-full rounded border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div className="md:col-span-2 xl:col-span-3">
            <label className="mb-1 block text-xs font-medium" htmlFor="task-description">Description (optional)</label>
            <input id="task-description" value={description} maxLength={1000} onChange={(e) => setDescription(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <div className="flex items-end">
            <button type="button" disabled={saving || title.trim().length < 3} onClick={() => void create()} className="w-full rounded bg-sky-600 px-3 py-2 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50">
              {saving ? 'Creating…' : 'Create task'}
            </button>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
          <h2 className="flex items-center gap-2 text-sm font-semibold"><ClipboardList className="h-4 w-4" /> Task list</h2>
          <div className="flex gap-1 rounded border border-slate-200 p-0.5 text-xs dark:border-slate-700">
            {(['open', 'completed', 'cancelled', 'all'] as const).map((s) => <button key={s} type="button" aria-pressed={status === s} onClick={() => setStatus(s)} className={`rounded px-2 py-1 capitalize ${status === s ? 'bg-slate-900 text-white dark:bg-slate-700' : 'text-slate-500'}`}>{s}</button>)}
          </div>
        </div>
        {loading ? <div className="p-6 text-center text-xs text-slate-500">Loading tasks…</div> : tasks.length === 0 ? <div className="p-8 text-center text-xs text-slate-500">No tasks match this view.</div> : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {tasks.map((task) => {
              const overdue = task.status === 'open' && task.due_at && new Date(task.due_at).getTime() < Date.now();
              return (
                <div key={task.id} className="flex flex-col gap-3 p-4 text-xs sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold">{task.title}</span>
                      {overdue && <span className="rounded border border-rose-300 bg-rose-50 px-1.5 py-0.5 text-[10px] font-semibold text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">OVERDUE</span>}
                      <span className="rounded border border-slate-300 px-1.5 py-0.5 text-[10px] uppercase dark:border-slate-700">{task.status}</span>
                    </div>
                    {task.description && <p className="mt-1 text-slate-500">{task.description}</p>}
                    <div className="mt-1.5 flex flex-wrap gap-x-3 text-slate-500">
                      {task.patient_id && <Link to={`/patients/${task.patient_id}`} className="font-semibold text-sky-700 hover:underline dark:text-sky-400">{task.patient_identifier || 'Patient'}{task.bed_number ? ` · Bed ${task.bed_number}` : ''}</Link>}
                      <span>Owner: {task.owner}</span>
                      <span>{task.due_at ? `Due ${formatDateTime(task.due_at)}` : 'No due time'}</span>
                      {task.completed_by && <span>Completed by {task.completed_by}</span>}
                    </div>
                  </div>
                  {task.status === 'open' && <div className="flex shrink-0 gap-1.5">
                    <button type="button" onClick={() => void updateTask(task, 'complete')} className="inline-flex items-center gap-1 rounded border border-emerald-300 px-2.5 py-1.5 font-semibold text-emerald-700 hover:bg-emerald-50 dark:border-emerald-800 dark:text-emerald-300 dark:hover:bg-emerald-950/40"><CheckCircle2 className="h-3.5 w-3.5" /> Complete</button>
                    <button type="button" onClick={() => void updateTask(task, 'cancel')} className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1.5 font-semibold text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"><XCircle className="h-3.5 w-3.5" /> Cancel</button>
                  </div>}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
