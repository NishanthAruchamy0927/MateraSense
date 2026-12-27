import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { patientSchema, type PatientFormInput, type PatientFormValues } from '../schemas/patientForm';
import { Edit2, Plus, Search, X } from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { PatientSummaryRow } from '../types';
import { AlertLevelBadge, StageBadge } from '../components/StatusBadges';
import {
  formatDateTime,
  getBrowserTimeZone,
  resolveEditedLocalDateTime,
  toLocalDateTimeInput,
  toUtcIsoFromLocalDateTime,
} from '../utils/formatters';


function nowLocalDatetimeInput(): string {
  return toLocalDateTimeInput(new Date().toISOString());
}

export function PatientRegistry() {
  const [patients, setPatients] = useState<PatientSummaryRow[]>([]);
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'discharged'>('active');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  // Stored admission instant of the record being edited; lets an untouched control keep full precision.
  const [originalAdmission, setOriginalAdmission] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<PatientFormInput, unknown, PatientFormValues>({
    resolver: zodResolver(patientSchema),
    defaultValues: {
      patient_identifier: '',
      display_label: '',
      bed_number: '',
      admission_time: nowLocalDatetimeInput(),
      status: 'active',
      labour_stage: 'latent',
      gravida: 1,
      para: 0,
      gestational_age_weeks: 39.0,
      risk_notes: '',
    },
  });

  const loadPatients = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listPatients({
        status: statusFilter === 'all' ? undefined : statusFilter,
        search: search.trim() || undefined,
      });
      setPatients(res.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load patients.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search]);

  useEffect(() => {
    void loadPatients();
  }, [loadPatients]);

  const openCreateModal = () => {
    setEditingId(null);
    setOriginalAdmission(null);
    const nextNum = String(patients.length + 11).padStart(3, '0');
    reset({
      patient_identifier: `MS-SYN-${nextNum}`,
      display_label: `Synthetic Case ${nextNum} (Demo)`,
      bed_number: `LR-${nextNum.slice(-2)}`,
      admission_time: nowLocalDatetimeInput(),
      status: 'active',
      labour_stage: 'latent',
      gravida: 1,
      para: 0,
      gestational_age_weeks: 39.0,
      risk_notes: 'Synthetic demonstration entry',
    });
    setModalOpen(true);
  };

  const openEditModal = async (patientId: string) => {
    try {
      const detail = await api.getPatientDetail(patientId);
      const p = detail.data.patient;
      setEditingId(p.id);
      setOriginalAdmission(p.admission_time);
      reset({
        patient_identifier: p.patient_identifier,
        display_label: p.display_label,
        bed_number: p.bed_number,
        admission_time: toLocalDateTimeInput(p.admission_time),
        status: p.status,
        labour_stage: p.labour_stage,
        gravida: p.gravida,
        para: p.para,
        gestational_age_weeks: p.gestational_age_weeks,
        risk_notes: p.risk_notes || '',
      });
      setModalOpen(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not load patient record.');
    }
  };

  const onSubmit = async (values: PatientFormValues) => {
    setError(null);
    try {
      const isoAdmission = values.admission_time
        ? editingId
          ? resolveEditedLocalDateTime(values.admission_time, originalAdmission)
          : toUtcIsoFromLocalDateTime(values.admission_time)
        : undefined;
      if (editingId) {
        await api.updatePatient(editingId, {
          display_label: values.display_label,
          bed_number: values.bed_number,
          admission_time: isoAdmission,
          status: values.status,
          labour_stage: values.labour_stage,
          gravida: values.gravida,
          para: values.para,
          gestational_age_weeks: values.gestational_age_weeks,
          risk_notes: values.risk_notes,
        });
      } else {
        await api.createPatient({
          ...values,
          admission_time: isoAdmission,
          is_synthetic: true,
        });
      }
      setModalOpen(false);
      await loadPatients();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to save patient.');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              aria-label="Search patients"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search ID, label, or bed..."
              className="w-64 rounded-md border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-sky-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
          </div>
          <div className="flex items-center gap-1 rounded-md border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-900" role="group" aria-label="Patient status filter">
            {(['active', 'discharged', 'all'] as const).map((st) => (
              <button
                key={st}
                type="button"
                aria-pressed={statusFilter === st}
                onClick={() => setStatusFilter(st)}
                className={`rounded px-2.5 py-1 text-xs font-medium capitalize ${
                  statusFilter === st
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                    : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>

        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 dark:bg-sky-600 dark:hover:bg-sky-500"
        >
          <Plus className="h-3.5 w-3.5" />
          Add Synthetic Patient
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                <th className="px-4 py-2.5">Identifier</th>
                <th className="px-3 py-2.5">Synthetic Label</th>
                <th className="px-3 py-2.5">Bed</th>
                <th className="px-3 py-2.5">Admission Time</th>
                <th className="px-3 py-2.5">Stage</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Alert Level</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-6 text-center text-slate-500">
                    Loading registry...
                  </td>
                </tr>
              ) : patients.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-6 text-center text-slate-500">
                    No matching synthetic patients found.
                  </td>
                </tr>
              ) : (
                patients.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-2.5 tabular-nums font-semibold text-sky-700 dark:text-sky-400">
                      <Link to={`/patients/${p.id}`} className="hover:underline">
                        {p.patient_identifier}
                      </Link>
                    </td>
                    <td className="px-3 py-2.5">
                      <span>{p.display_label}</span>
                      <span className="ml-2 rounded border border-slate-200 bg-slate-100 px-1 py-0.5 text-[10px] text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        SYNTHETIC
                      </span>
                    </td>
                    <td className="px-3 py-2.5 tabular-nums">{p.bed_number}</td>
                    <td className="px-3 py-2.5 tabular-nums text-slate-600 dark:text-slate-400">
                      {formatDateTime(p.admission_time)}
                    </td>
                    <td className="px-3 py-2.5">
                      <StageBadge stage={p.labour_stage} />
                    </td>
                    <td className="px-3 py-2.5 capitalize">{p.status}</td>
                    <td className="px-3 py-2.5">
                      <AlertLevelBadge level={p.current_alert_level} />
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="flex justify-end gap-1.5">
                        <Link
                          to={`/patients/${p.id}`}
                          className="rounded border border-slate-200 px-2 py-1 text-[11px] font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                        >
                          View
                        </Link>
                        <button
                          type="button"
                          onClick={() => void openEditModal(p.id)}
                          className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-[11px] font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                        >
                          <Edit2 className="h-3 w-3" />
                          Edit
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add / Edit Patient Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
          <div className="w-full max-w-lg rounded-lg border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
              <h2 className="text-sm font-semibold">
                {editingId ? 'Edit Synthetic Patient' : 'Register Synthetic Patient'}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-3 p-4 text-xs">
              <div className="rounded border border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
                Use synthetic identifiers only. Do not enter real patient names or PII.
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-patient-identifier">Patient Identifier</label>
                  <input id="patientregistry-patient-identifier"
                    {...register('patient_identifier')}
                    disabled={Boolean(editingId)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums disabled:bg-slate-100 dark:border-slate-700 dark:bg-slate-950 dark:disabled:bg-slate-800"
                  />
                  {errors.patient_identifier && (
                    <p className="mt-0.5 text-[11px] text-rose-600">
                      {errors.patient_identifier.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-bed-number">Bed Number</label>
                  <input id="patientregistry-bed-number"
                    {...register('bed_number')}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                  {errors.bed_number && (
                    <p className="mt-0.5 text-[11px] text-rose-600">{errors.bed_number.message}</p>
                  )}
                </div>
              </div>

              <div>
                <label className="mb-1 block font-medium" htmlFor="patientregistry-synthetic-display-label">Synthetic Display Label</label>
                <input id="patientregistry-synthetic-display-label"
                  {...register('display_label')}
                  className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                />
                {errors.display_label && (
                  <p className="mt-0.5 text-[11px] text-rose-600">{errors.display_label.message}</p>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-labour-stage">Labour Stage</label>
                  <select id="patientregistry-labour-stage"
                    {...register('labour_stage')}
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="latent">Latent</option>
                    <option value="active_first">Active 1st Stage</option>
                    <option value="second_stage">Second Stage</option>
                    <option value="postpartum">Postpartum</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-status">Status</label>
                  <select id="patientregistry-status"
                    {...register('status')}
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="active">Active</option>
                    <option value="discharged">Discharged</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-admission-time">Admission Time (local: {getBrowserTimeZone()})</label>
                  <input id="patientregistry-admission-time"
                    type="datetime-local"
                    {...register('admission_time')}
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-gravida">Gravida</label>
                  <input id="patientregistry-gravida"
                    type="number"
                    {...register('gravida')}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-para">Para</label>
                  <input id="patientregistry-para"
                    type="number"
                    {...register('para')}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="patientregistry-gest-age-wks">Gest. Age (wks)</label>
                  <input id="patientregistry-gest-age-wks"
                    type="number"
                    step="0.1"
                    {...register('gestational_age_weeks')}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block font-medium" htmlFor="patientregistry-pregnancy-prototype-context-">Pregnancy / Prototype Context Notes</label>
                <textarea id="patientregistry-pregnancy-prototype-context-"
                  rows={2}
                  {...register('risk_notes')}
                  className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>

              <div className="flex justify-end gap-2 border-t border-slate-200 pt-3 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="rounded border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="rounded bg-slate-900 px-3 py-1.5 font-medium text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-sky-600 dark:hover:bg-sky-500"
                >
                  {isSubmitting ? 'Saving...' : editingId ? 'Save Changes' : 'Create Patient'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
