import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Clock, Edit3, ShieldCheck, X } from 'lucide-react';
import { api, ApiError } from '../services/api';
import { getOperator } from '../services/appSettings';
import { useConnection } from '../hooks/useConnection';
import type {
  Alert,
  AmnioticFluidType,
  Observation,
  ObservationCreatePayload,
  PatientSummaryRow,
  ValidationResult,
} from '../types';
import { DataQualityBadge } from '../components/StatusBadges';
import {
  formatDateTime,
  formatRelativeMinutes,
  getBrowserTimeZone,
  preserveOffsetAwareTimestamp,
  toLocalDateTimeInput,
  toUtcIsoFromLocalDateTime,
} from '../utils/formatters';
import { observationPayloadIssues, parseObservationNumber } from '../utils/observationValidation';

function nowLocalInput(): string {
  return toLocalDateTimeInput(new Date().toISOString());
}

const SYMPTOM_OPTIONS = [
  'headache',
  'blurred_vision',
  'epigastric_pain',
  'vaginal_bleeding',
  'fever_chills',
  'reduced_fetal_movement',
];

export function LabourCareGuide() {
  const [searchParams] = useSearchParams();
  const { online, outbox } = useConnection();
  const queuedObservations = outbox.filter((row) =>
    (row.op_type === 'observation.create' || row.op_type === 'observation.correct') && row.synthetic
  );
  const [patients, setPatients] = useState<PatientSummaryRow[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string>('');
  const [observations, setObservations] = useState<Observation[]>([]);
  const [selectedPatientSummary, setSelectedPatientSummary] =
    useState<PatientSummaryRow | null>(null);

  // Form fields
  const [recordedAt, setRecordedAt] = useState<string>(nowLocalInput());
  const [fhr, setFhr] = useState<string>('');
  const [pulse, setPulse] = useState<string>('');
  const [sbp, setSbp] = useState<string>('');
  const [dbp, setDbp] = useState<string>('');
  const [temp, setTemp] = useState<string>('');
  const [contractions, setContractions] = useState<string>('');
  const [durationSec, setDurationSec] = useState<string>('');
  const [dilation, setDilation] = useState<string>('');
  const [amnioticFluid, setAmnioticFluid] = useState<AmnioticFluidType | ''>('');
  const [symptoms, setSymptoms] = useState<string[]>([]);
  const [notes, setNotes] = useState<string>('');
  const [recordedBy, setRecordedBy] = useState<string>(getOperator());

  // Validation / result state
  const [validation, setValidation] = useState<ValidationResult | null>(null);
  const [generatedAlerts, setGeneratedAlerts] = useState<Alert[]>([]);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);
  const [needsConfirm, setNeedsConfirm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [technicalErrors, setTechnicalErrors] = useState<string[]>([]);
  const [reviewPayload, setReviewPayload] = useState<ObservationCreatePayload | null>(null);
  const submissionInFlight = useRef(false);

  // Correction modal state
  const [correctingObs, setCorrectingObs] = useState<Observation | null>(null);
  const [correctionReason, setCorrectionReason] = useState('');
  const [corrFhr, setCorrFhr] = useState('');
  const [corrPulse, setCorrPulse] = useState('');
  const [corrSbp, setCorrSbp] = useState('');
  const [corrDbp, setCorrDbp] = useState('');
  const [corrDilation, setCorrDilation] = useState('');
  const [corrError, setCorrError] = useState<string | null>(null);
  const [correctionReview, setCorrectionReview] =
    useState<(ObservationCreatePayload & { correction_reason: string }) | null>(null);
  const [correctionValidation, setCorrectionValidation] = useState<ValidationResult | null>(null);
  const [correctionNeedsConfirm, setCorrectionNeedsConfirm] = useState(false);
  const [correctionSubmitting, setCorrectionSubmitting] = useState(false);
  const correctionInFlight = useRef(false);

  const loadPatients = useCallback(async () => {
    const res = await api.listPatients({ status: 'active' });
    setPatients(res.data);
    const paramId = searchParams.get('patientId');
    if (paramId && res.data.some((p) => p.id === paramId)) {
      setSelectedPatientId(paramId);
    } else if (!selectedPatientId && res.data.length > 0) {
      setSelectedPatientId(res.data[0].id);
    }
  }, [searchParams, selectedPatientId]);

  const loadPatientObservations = useCallback(async (pid: string) => {
    if (!pid) return;
    try {
      const res = await api.getPatientDetail(pid);
      setObservations(res.data.observations);
      setSelectedPatientSummary(res.data.summary);
    } catch {
      // Handled by connection banner if offline
    }
  }, []);

  useEffect(() => {
    void loadPatients();
  }, [loadPatients]);

  useEffect(() => {
    if (selectedPatientId) {
      void loadPatientObservations(selectedPatientId);
    }
  }, [selectedPatientId, loadPatientObservations]);

  const buildPayload = (confirmWarnings = false): { payload: ObservationCreatePayload; errors: string[] } => {
    const errors: string[] = [];
    const numeric = (key: string, value: string) => {
      const parsed = parseObservationNumber(key, value);
      if (parsed.error) errors.push(parsed.error);
      return parsed.value;
    };
    let timestamp = '';
    try {
      if (recordedAt.trim()) timestamp = toUtcIsoFromLocalDateTime(recordedAt);
    } catch {
      errors.push('Enter a valid observation date and time.');
    }
    const payload: ObservationCreatePayload = {
      recorded_at: timestamp,
      fetal_heart_rate: numeric('fetal_heart_rate', fhr),
      maternal_pulse: numeric('maternal_pulse', pulse),
      systolic_bp: numeric('systolic_bp', sbp),
      diastolic_bp: numeric('diastolic_bp', dbp),
      temperature_c: numeric('temperature_c', temp),
      contractions_per_10min: numeric('contractions_per_10min', contractions),
      contraction_duration_sec: numeric('contraction_duration_sec', durationSec),
      cervical_dilation_cm: numeric('cervical_dilation_cm', dilation),
      amniotic_fluid: amnioticFluid || null,
      maternal_symptoms: symptoms,
      clinician_notes: notes.trim() || undefined,
      recorded_by: recordedBy.trim(),
      allow_warnings: confirmWarnings,
      is_synthetic: true,
    };
    errors.push(...observationPayloadIssues(payload as Record<string, unknown>));
    return { payload, errors: [...new Set(errors)] };
  };

  const handleValidatePreview = async () => {
    if (!selectedPatientId) return;
    setSubmitError(null);
    setSubmitSuccess(null);
    const built = buildPayload(true);
    setTechnicalErrors(built.errors);
    if (built.errors.length) return;
    try {
      const res = await api.validateObservation(selectedPatientId, built.payload);
      setValidation(res);
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : 'Validation check failed.');
    }
  };

  const handleReviewSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatientId || submissionInFlight.current) return;
    setSubmitError(null);
    setSubmitSuccess(null);
    setValidation(null);
    setGeneratedAlerts([]);
    setNeedsConfirm(false);
    const built = buildPayload();
    setTechnicalErrors(built.errors);
    if (built.errors.length) return;
    setReviewPayload(built.payload);
  };

  const handleSubmit = async (confirmWarnings = false) => {
    if (!selectedPatientId || !reviewPayload || submissionInFlight.current) return;
    submissionInFlight.current = true;
    setSubmitting(true);
    setSubmitError(null);
    setSubmitSuccess(null);
    setGeneratedAlerts([]);
    setNeedsConfirm(false);

    const payload = { ...reviewPayload, allow_warnings: confirmWarnings };
    const pt = patients.find((p) => p.id === selectedPatientId);

    try {
      const out = await api.submitObservationOrQueue(selectedPatientId, pt?.patient_identifier || selectedPatientId, payload);
      if (out.queued) {
        const duplicate = 'duplicatedSubmission' in out.op && out.op.duplicatedSubmission;
        setSubmitSuccess(
          duplicate
            ? `A matching synthetic observation is already pending on this device (${out.op.key}). No duplicate queue entry was created.`
            : `Saved on this device as a pending synthetic observation (${out.op.key}). The backend is unreachable; this record is not server-acknowledged and keeps its original observation time.`
        );
      } else {
        const res = out.result;
        setValidation(res.validation);
        setGeneratedAlerts(res.generated_alerts);
        setSubmitSuccess(
          `Observation saved (${res.validation.status.toUpperCase()}). ${
            res.generated_alerts.length > 0 ? `${res.generated_alerts.length} demonstration alert(s) triggered.` : 'No new alerts triggered.'
          }`
        );
      }
      setReviewPayload(null);
      setRecordedAt(nowLocalInput());
      setFhr(''); setPulse(''); setSbp(''); setDbp(''); setTemp('');
      setContractions(''); setDurationSec(''); setDilation(''); setAmnioticFluid('');
      setSymptoms([]); setNotes(''); setTechnicalErrors([]);
      await loadPatientObservations(selectedPatientId);
      await loadPatients();
    } catch (err) {
      if (err instanceof ApiError && err.status === 422 && err.detail && typeof err.detail === 'object') {
        const d = err.detail as { message?: string; validation?: ValidationResult };
        if (d.validation) {
          setValidation(d.validation);
          // Valid but carrying warnings: require an explicit, informed confirmation before saving.
          if (d.validation.is_valid && d.validation.warnings.length > 0) {
            setNeedsConfirm(true);
            setSubmitError('Review the data-quality warnings below. Nothing has been saved yet.');
            return;
          }
        }
        setSubmitError(d.message || 'Observation rejected by validation service.');
      } else {
        setSubmitError(err instanceof ApiError ? err.message : 'Failed to save observation.');
      }
    } finally {
      submissionInFlight.current = false;
      setSubmitting(false);
    }
  };

  const resetEntryForm = () => {
    setRecordedAt(nowLocalInput());
    setFhr(''); setPulse(''); setSbp(''); setDbp(''); setTemp('');
    setContractions(''); setDurationSec(''); setDilation(''); setAmnioticFluid('');
    setSymptoms([]); setNotes(''); setValidation(null); setGeneratedAlerts([]); setNeedsConfirm(false);
    setSubmitError(null); setSubmitSuccess(null); setTechnicalErrors([]); setReviewPayload(null);
  };

  const openCorrection = (obs: Observation) => {
    setCorrectingObs(obs);
    setCorrectionReason('');
    setCorrFhr(obs.fetal_heart_rate !== null ? String(obs.fetal_heart_rate) : '');
    setCorrPulse(obs.maternal_pulse !== null ? String(obs.maternal_pulse) : '');
    setCorrSbp(obs.systolic_bp !== null ? String(obs.systolic_bp) : '');
    setCorrDbp(obs.diastolic_bp !== null ? String(obs.diastolic_bp) : '');
    setCorrDilation(obs.cervical_dilation_cm !== null ? String(obs.cervical_dilation_cm) : '');
    setCorrError(null);
    setCorrectionReview(null);
    setCorrectionValidation(null);
    setCorrectionNeedsConfirm(false);
  };

  const handleSaveCorrection = (e: React.FormEvent) => {
    e.preventDefault();
    if (!correctingObs || correctionInFlight.current) return;
    setCorrError(null);
    const parsed = [
      ['fetal_heart_rate', corrFhr],
      ['maternal_pulse', corrPulse],
      ['systolic_bp', corrSbp],
      ['diastolic_bp', corrDbp],
      ['cervical_dilation_cm', corrDilation],
    ] as const;
    const values: Record<string, number | null> = {};
    const errors: string[] = [];
    for (const [field, raw] of parsed) {
      const result = parseObservationNumber(field, raw);
      if (result.error) errors.push(result.error);
      values[field] = result.value;
    }
    if (!correctionReason.trim()) errors.push('Enter a reason for correction.');
    if (correctionReason.trim().length > 500) errors.push('Correction reason must be 500 characters or fewer.');
    if (recordedBy.trim().length < 2) errors.push('Enter a self-declared demo staff identifier (at least 2 characters).');
    const payload: ObservationCreatePayload & { correction_reason: string } = {
      recorded_at: preserveOffsetAwareTimestamp(correctingObs.recorded_at),
      ...values,
      temperature_c: correctingObs.temperature_c,
      contractions_per_10min: correctingObs.contractions_per_10min,
      contraction_duration_sec: correctingObs.contraction_duration_sec,
      amniotic_fluid: (correctingObs.amniotic_fluid as AmnioticFluidType) || null,
      maternal_symptoms: correctingObs.maternal_symptoms,
      clinician_notes: correctingObs.clinician_notes || undefined,
      recorded_by: recordedBy.trim(),
      correction_reason: correctionReason.trim(),
      is_synthetic: true,
    };
    errors.push(...observationPayloadIssues(payload));
    if (errors.length) {
      setCorrError([...new Set(errors)].join(' '));
      return;
    }
    setCorrectionReview(payload);
    setCorrectionValidation(null);
    setCorrectionNeedsConfirm(false);
  };

  const confirmCorrection = async (allowWarnings = false) => {
    if (!correctingObs || !correctionReview || correctionInFlight.current) return;
    correctionInFlight.current = true;
    setCorrectionSubmitting(true);
    setCorrError(null);
    try {
      const patient = patients.find((item) => item.id === correctingObs.patient_id);
      const out = await api.correctObservationOrQueue(
        correctingObs.patient_id,
        patient?.patient_identifier || correctingObs.patient_id,
        correctingObs.id,
        { ...correctionReview, allow_warnings: allowWarnings },
      );
      if (out.queued) {
        const duplicate = 'duplicatedSubmission' in out.op && out.op.duplicatedSubmission;
        setSubmitSuccess(duplicate
          ? `This correction is already pending on this device (${out.op.key}); no duplicate was queued.`
          : `Correction saved on this device as pending sync (${out.op.key}). The original observation remains unchanged.`);
      } else {
        setCorrectionValidation(out.result.validation);
        setGeneratedAlerts(out.result.generated_alerts);
        setSubmitSuccess(`Correction saved (${out.result.validation.status.toUpperCase()}); the original observation remains unchanged.`);
      }
      setCorrectingObs(null);
      setCorrectionReview(null);
      await loadPatientObservations(selectedPatientId);
    } catch (err) {
      if (err instanceof ApiError && err.status === 422 && err.detail && typeof err.detail === 'object') {
        const detail = err.detail as { message?: string; validation?: ValidationResult };
        if (detail.validation) {
          setCorrectionValidation(detail.validation);
          if (detail.validation.is_valid && detail.validation.warnings.length > 0) {
            setCorrectionNeedsConfirm(true);
            setCorrError('Review the data-quality warnings below. Nothing has been saved yet.');
            return;
          }
        }
        setCorrError(detail.message || err.message);
      } else {
        setCorrError(err instanceof ApiError ? err.message : 'Failed to record correction. The entered values remain available for retry.');
      }
    } finally {
      correctionInFlight.current = false;
      setCorrectionSubmitting(false);
    }
  };

  const toggleSymptom = (sym: string) => {
    setSymptoms((prev) =>
      prev.includes(sym) ? prev.filter((s) => s !== sym) : [...prev, sym]
    );
  };

  const activePatient = patients.find((patient) => patient.id === selectedPatientId);
  const reviewMeasurements = reviewPayload ? [
    ['Fetal heart rate', reviewPayload.fetal_heart_rate, 'bpm'],
    ['Maternal pulse', reviewPayload.maternal_pulse, 'bpm'],
    ['Blood pressure', reviewPayload.systolic_bp !== null && reviewPayload.diastolic_bp !== null
      ? `${reviewPayload.systolic_bp}/${reviewPayload.diastolic_bp}` : null, 'mmHg'],
    ['Temperature', reviewPayload.temperature_c, '°C'],
    ['Contractions', reviewPayload.contractions_per_10min, 'count/10 min'],
    ['Contraction duration', reviewPayload.contraction_duration_sec, 'seconds'],
    ['Cervical dilation', reviewPayload.cervical_dilation_cm, 'cm'],
    ['Amniotic fluid', reviewPayload.amniotic_fluid?.replace(/_/g, ' '), ''],
  ] as const : [];

  return (
    <div className="space-y-4">
      {/* Patient Selector & Last Observation Status Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-xs font-semibold text-slate-600 dark:text-slate-300" htmlFor="labourcareguide-active-patient">
            Active Patient:
          </label>
          <select id="labourcareguide-active-patient"
            value={selectedPatientId}
            onChange={(e) => {
              setSelectedPatientId(e.target.value);
              setValidation(null);
              setSubmitError(null);
              setSubmitSuccess(null);
              setReviewPayload(null);
              setTechnicalErrors([]);
            }}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
          >
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.patient_identifier} · Bed {p.bed_number} ({p.labour_stage.replace('_', ' ')})
              </option>
            ))}
          </select>
          {activePatient && (
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Synthetic patient: {activePatient.patient_identifier} · {activePatient.display_label}
            </span>
          )}
        </div>

        {selectedPatientSummary && (
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <div className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <Clock className="h-3.5 w-3.5" />
              <span>
                Last observation:{' '}
                <strong className="tabular-nums">
                  {formatRelativeMinutes(selectedPatientSummary.minutes_since_last_observation)}
                </strong>
              </span>
            </div>
            {selectedPatientSummary.is_overdue ? (
              <span className="rounded border border-rose-300 bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300">
                OVERDUE (&gt;{selectedPatientSummary.overdue_threshold_minutes}m)
              </span>
            ) : (
              <span className="rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
                Within interval
              </span>
            )}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Entry Form */}
        <form data-testid="observation-form"
          onSubmit={handleReviewSubmit}
          className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900 xl:col-span-7"
        >
          <div className="flex items-center justify-between border-b border-slate-200 pb-2.5 dark:border-slate-800">
            <div>
              <h2 className="text-sm font-semibold">
                Labour Observation — Prototype Entry Form
              </h2>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Synthetic research/demo entry. At least one measurement is required; each individual field is optional. Fixed units are shown beside fields.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setRecordedAt(nowLocalInput())}
                className="rounded border border-slate-200 px-2 py-1 text-[11px] font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Set Now
              </button>
              <button
                type="button"
                onClick={resetEntryForm}
                className="rounded border border-slate-200 px-2 py-1 text-[11px] font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Clear entry
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-medium" htmlFor="labourcareguide-observation-timestamp">Observation Timestamp (local: {getBrowserTimeZone()})</label>
              <input id="labourcareguide-observation-timestamp"
                type="datetime-local"
                value={recordedAt}
                onChange={(e) => setRecordedAt(e.target.value)}
                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium" htmlFor="labourcareguide-recorded-by-demo-staff-id">Recorded By (Demo Staff ID)</label>
              <input id="labourcareguide-recorded-by-demo-staff-id"
                type="text"
                value={recordedBy}
                onChange={(e) => setRecordedBy(e.target.value)}
                className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          </div>

          <fieldset className="space-y-3 rounded-md border border-slate-200 p-3 dark:border-slate-700">
            <legend className="px-1 text-xs font-semibold">Fetal and labour observations</legend>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-fetal-heart-rate-bpm">Fetal Heart Rate (bpm) · optional</label>
                <input id="labourcareguide-fetal-heart-rate-bpm" type="number" step="any" inputMode="numeric" placeholder="e.g. 136" value={fhr} onChange={(e) => setFhr(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-cervical-dilation-cm">Cervical Dilation (cm) · optional</label>
                <input id="labourcareguide-cervical-dilation-cm" type="number" step="any" inputMode="decimal" placeholder="Enter observed value" value={dilation} onChange={(e) => setDilation(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-contractions-10-min">Contractions (count/10 min) · optional</label>
                <input id="labourcareguide-contractions-10-min" type="number" step="any" inputMode="numeric" placeholder="Count during 10 minutes" value={contractions} onChange={(e) => setContractions(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-contraction-duration-s">Contraction Duration (seconds) · optional</label>
                <input id="labourcareguide-contraction-duration-s" type="number" step="any" inputMode="numeric" placeholder="Duration in seconds" value={durationSec} onChange={(e) => setDurationSec(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-amniotic-fluid">Amniotic Fluid · optional</label>
                <select id="labourcareguide-amniotic-fluid" value={amnioticFluid} onChange={(e) => setAmnioticFluid(e.target.value as AmnioticFluidType | '')} className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950">
                  <option value="">Not recorded</option>
                  <option value="intact">Intact Membranes</option>
                  <option value="clear">Clear Liquor</option>
                  <option value="meconium_stained">Meconium-Stained</option>
                  <option value="blood_stained">Blood-Stained</option>
                  <option value="absent">Absent</option>
                </select>
              </div>
            </div>
          </fieldset>

          <fieldset className="space-y-3 rounded-md border border-slate-200 p-3 dark:border-slate-700">
            <legend className="px-1 text-xs font-semibold">Maternal observations</legend>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-maternal-pulse-bpm">Maternal Pulse (bpm) · optional</label>
                <input id="labourcareguide-maternal-pulse-bpm" type="number" step="any" inputMode="numeric" placeholder="e.g. 84" value={pulse} onChange={(e) => setPulse(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-temperature-c">Temperature (°C) · optional</label>
                <input id="labourcareguide-temperature-c" type="number" step="any" inputMode="decimal" placeholder="e.g. 36.8" value={temp} onChange={(e) => setTemp(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-systolic-bp-mmhg">Systolic BP (mmHg) · optional</label>
                <input id="labourcareguide-systolic-bp-mmhg" type="number" step="any" inputMode="numeric" placeholder="e.g. 118" value={sbp} onChange={(e) => setSbp(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-diastolic-bp-mmhg">Diastolic BP (mmHg) · optional</label>
                <input id="labourcareguide-diastolic-bp-mmhg" type="number" step="any" inputMode="numeric" placeholder="e.g. 76" value={dbp} onChange={(e) => setDbp(e.target.value)} className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950" />
              </div>
            </div>
          </fieldset>

          <div>
            <label className="mb-1.5 block font-medium">Maternal Symptoms</label>
            <div className="flex flex-wrap gap-2">
              {SYMPTOM_OPTIONS.map((sym) => {
                const active = symptoms.includes(sym);
                return (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => toggleSymptom(sym)}
                    className={`rounded border px-2.5 py-1 text-[11px] font-medium capitalize ${
                      active
                        ? 'border-sky-500 bg-sky-50 text-sky-800 dark:border-sky-600 dark:bg-sky-950/60 dark:text-sky-200'
                        : 'border-slate-200 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800'
                    }`}
                  >
                    {sym.replace(/_/g, ' ')}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="mb-1 block font-medium" htmlFor="labourcareguide-clinician-notes">Clinician Notes</label>
            <textarea id="labourcareguide-clinician-notes"
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Optional clinical context or positioning notes..."
              className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>

          {technicalErrors.length > 0 && (
            <div role="alert" className="rounded border border-rose-300 bg-rose-50 px-3 py-2 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
              <strong>Technical entry errors — nothing was saved.</strong>
              <ul className="mt-1 list-disc pl-5">
                {technicalErrors.map((error) => <li key={error}>{error}</li>)}
              </ul>
            </div>
          )}

          {/* Server-side data-quality review. These warnings are not clinical assessments. */}
          {validation && (
            <div
              className={`rounded-md border p-3 ${
                validation.status === 'rejected'
                  ? 'border-rose-300 bg-rose-50 dark:border-rose-800 dark:bg-rose-950/50'
                  : validation.status === 'warning'
                    ? 'border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950/40'
                    : 'border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/40'
              }`}
            >
              <div className="mb-1.5 flex items-center gap-1.5 font-semibold">
                {validation.status === 'rejected' ? (
                  <AlertTriangle className="h-4 w-4 text-rose-600" />
                ) : (
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                )}
                <span>Data-quality status: {validation.status.toUpperCase()} (not a clinical assessment)</span>
              </div>

              {validation.errors.map((err, i) => (
                <div key={i} className="mt-1.5 rounded bg-white/70 p-2 text-[11px] text-rose-800 dark:bg-slate-900/70 dark:text-rose-200">
                  <div>
                    <strong>Rejected ({err.field}):</strong> {err.reason}
                  </div>
                  <div className="mt-0.5 text-slate-700 dark:text-slate-300">
                    <strong>Suggested correction:</strong> {err.suggested_correction}
                  </div>
                </div>
              ))}

              {validation.warnings.map((w, i) => (
                <div key={i} className="mt-1.5 rounded bg-white/70 p-2 text-[11px] text-amber-900 dark:bg-slate-900/70 dark:text-amber-200">
                  <div>
                    <strong>Warning ({w.field}):</strong> {w.reason}
                  </div>
                  <div className="mt-0.5 text-slate-700 dark:text-slate-300">
                    <strong>Suggested action:</strong> {w.suggested_correction}
                  </div>
                </div>
              ))}
            </div>
          )}

          {submitError && (
            <div role="alert" className="rounded border border-rose-300 bg-rose-50 px-3 py-2 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
              {submitError}
            </div>
          )}

          {submitSuccess && (
            <div role="status" aria-live="polite" className="rounded border border-emerald-300 bg-emerald-50 px-3 py-2 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200">
              <div className="flex items-center gap-1.5 font-medium">
                <CheckCircle2 className="h-4 w-4" />
                <span>{submitSuccess}</span>
              </div>
              {generatedAlerts.length > 0 && (
                <ul className="mt-1.5 list-disc pl-5 text-[11px]">
                  {generatedAlerts.map((a) => (
                    <li key={a.id}>
                      <strong>[{a.severity.toUpperCase()}]</strong> {a.triggering_observation} —{' '}
                      {a.explanation}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {queuedObservations.length > 0 && (
            <div role="status" className="rounded border border-sky-300 bg-sky-50 px-3 py-2 text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-200">
              <strong>{queuedObservations.length} synthetic observation or correction(s) retained locally.</strong>
              <ul className="mt-1 space-y-1 text-[11px]">
                {queuedObservations.slice(0, 5).map((row) => (
                  <li key={row.key}>
                    <span className="font-mono">{row.key}</span> — {row.state === 'pending' ? 'Pending sync' : row.state === 'acknowledged' ? 'Acknowledged' : row.state === 'rejected' ? 'Rejected — manual review' : row.state === 'conflict' ? 'Conflict — manual review' : row.state === 'corrupt' ? 'Corrupt/unreadable — preserved for review' : 'Error — retained for retry'}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap justify-end gap-2 border-t border-slate-200 pt-3 dark:border-slate-800">
            <button
              type="button"
              onClick={() => void handleValidatePreview()}
              className="rounded border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Validate Values
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded bg-slate-900 px-4 py-1.5 font-medium text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              {online ? 'Review before saving' : 'Review before local save'}
            </button>
          </div>
        </form>

        {/* Previous Observations List */}
        <div className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 xl:col-span-5">
          <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">Previous Observations</h3>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Audit-logged entries. Use &ldquo;Correct&rdquo; to append a tracked correction record.
            </p>
          </div>
          <div className="max-h-[620px] divide-y divide-slate-200 overflow-y-auto dark:divide-slate-800">
            {observations.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500">
                No observations recorded for this patient yet.
              </div>
            ) : (
              observations.map((obs) => (
                <div key={obs.id} className="space-y-1.5 p-3.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium tabular-nums">
                      {formatDateTime(obs.recorded_at)}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <DataQualityBadge status={obs.data_quality_status} />
                      <button
                        type="button"
                        onClick={() => openCorrection(obs)}
                        className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-0.5 text-[11px] font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                      >
                        <Edit3 className="h-3 w-3" />
                        Correct
                      </button>
                    </div>
                  </div>
                  <div className="grid grid-cols-3 gap-2 rounded bg-slate-50 p-2 tabular-nums text-[11px] dark:bg-slate-950">
                    <div>FHR: {obs.fetal_heart_rate ?? '—'} bpm</div>
                    <div>Pulse: {obs.maternal_pulse ?? '—'} bpm</div>
                    <div>
                      BP: {obs.systolic_bp ? `${obs.systolic_bp}/${obs.diastolic_bp}` : '—'}
                    </div>
                    <div>Dil: {obs.cervical_dilation_cm ?? '—'} cm</div>
                    <div>Cont: {obs.contractions_per_10min ?? '—'}/10m</div>
                    <div>Temp: {obs.temperature_c ?? '—'} °C</div>
                  </div>
                  {obs.is_correction && (
                    <div className="text-[11px] text-sky-700 dark:text-sky-300">
                      Audit correction reason: {obs.correction_reason}
                    </div>
                  )}
                  {obs.clinician_notes && (
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      Note: {obs.clinician_notes}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {reviewPayload && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/60 p-4" role="presentation">
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="observation-review-title"
            data-testid="observation-review"
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-lg border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
              <h2 id="observation-review-title" className="text-sm font-semibold">Review observation before saving</h2>
              <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                Confirm these entered values. Technical validation does not establish clinical safety.
              </p>
            </div>
            <div className="space-y-4 p-4 text-xs">
              <dl className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <div><dt className="text-slate-500">Synthetic patient</dt><dd className="font-medium">{activePatient?.patient_identifier} · {activePatient?.display_label}</dd></div>
                <div><dt className="text-slate-500">Observation time ({getBrowserTimeZone()})</dt><dd className="font-medium tabular-nums">{formatDateTime(reviewPayload.recorded_at || '')}</dd></div>
                <div><dt className="text-slate-500">Self-declared demo staff</dt><dd className="font-medium">{reviewPayload.recorded_by}</dd></div>
                <div><dt className="text-slate-500">Symptoms</dt><dd className="font-medium">{reviewPayload.maternal_symptoms?.length ? reviewPayload.maternal_symptoms.join(', ') : 'None recorded'}</dd></div>
              </dl>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {reviewMeasurements.map(([label, value, unit]) => (
                  <div key={label} className="flex items-center justify-between gap-3 rounded bg-slate-50 px-3 py-2 dark:bg-slate-950">
                    <span className="text-slate-600 dark:text-slate-300">{label}</span>
                    <strong className="text-right tabular-nums">
                      {value === null || value === undefined || value === '' ? 'Not recorded' : `${value}${unit ? ` ${unit}` : ''}`}
                    </strong>
                  </div>
                ))}
              </div>
              <div className="rounded border border-slate-200 p-3 dark:border-slate-700">
                <div className="font-medium">Notes</div>
                <p className="mt-1 whitespace-pre-wrap text-slate-600 dark:text-slate-300">{reviewPayload.clinician_notes || 'No notes entered.'}</p>
              </div>

              {validation && (
                <div className={`rounded border p-3 ${validation.errors.length ? 'border-rose-300 bg-rose-50 text-rose-900 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-100' : 'border-amber-300 bg-amber-50 text-amber-950 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-100'}`}>
                  <strong>Data-quality review — not a clinical alert or safety determination.</strong>
                  {[...validation.errors, ...validation.warnings].map((issue) => (
                    <p key={`${issue.code}-${issue.field}`} className="mt-1">{issue.field}: {issue.reason}</p>
                  ))}
                </div>
              )}
              {submitError && <div role="alert" className="rounded border border-rose-300 bg-rose-50 px-3 py-2 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">{submitError}</div>}
              <div className="flex flex-wrap justify-end gap-2 border-t border-slate-200 pt-3 dark:border-slate-700">
                <button type="button" disabled={submitting} onClick={() => { setReviewPayload(null); setNeedsConfirm(false); }} className="rounded border border-slate-300 px-3 py-1.5 font-medium dark:border-slate-700">Edit values</button>
                {needsConfirm ? (
                  <button type="button" disabled={submitting} onClick={() => void handleSubmit(true)} data-testid="confirm-warnings" className="rounded border border-amber-500 bg-amber-100 px-3 py-1.5 font-semibold text-amber-950 disabled:opacity-50">
                    {submitting ? 'Saving…' : 'Confirm data-quality warnings and save'}
                  </button>
                ) : (
                  <button type="button" disabled={submitting} onClick={() => void handleSubmit(false)} className="rounded bg-slate-900 px-4 py-1.5 font-medium text-white disabled:opacity-50 dark:bg-sky-600">
                    {submitting ? 'Saving…' : online ? 'Confirm and save' : 'Save to offline queue'}
                  </button>
                )}
              </div>
            </div>
          </section>
        </div>
      )}

      {/* Audit Correction Modal */}
      {correctingObs && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
          <div className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-lg border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
              <h3 className="text-sm font-semibold">Audited Observation Correction</h3>
              <button
                type="button"
                onClick={() => setCorrectingObs(null)}
                className="rounded p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {correctionReview ? (
              <div className="space-y-3 p-4 text-xs">
                <p className="rounded border border-amber-300 bg-amber-50 p-3 text-amber-950 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100">
                  Review the correction for {formatDateTime(correctingObs.recorded_at)}. Confirming appends a new record; it does not edit the original.
                </p>
                <dl className="grid grid-cols-2 gap-2">
                  {([
                    ['FHR', correctionReview.fetal_heart_rate, 'bpm'],
                    ['Pulse', correctionReview.maternal_pulse, 'bpm'],
                    ['Blood pressure', correctionReview.systolic_bp !== null && correctionReview.diastolic_bp !== null
                      ? `${correctionReview.systolic_bp}/${correctionReview.diastolic_bp}` : 'Not recorded', 'mmHg'],
                    ['Temperature', correctionReview.temperature_c, '°C'],
                    ['Contractions', correctionReview.contractions_per_10min, 'count/10 min'],
                    ['Contraction duration', correctionReview.contraction_duration_sec, 'sec'],
                    ['Cervical dilation', correctionReview.cervical_dilation_cm, 'cm'],
                    ['Amniotic fluid', correctionReview.amniotic_fluid, ''],
                  ] as const).map(([label, value, unit]) => (
                    <div key={label} className="rounded bg-slate-50 p-2 dark:bg-slate-950">
                      <dt className="text-slate-500">{label}</dt>
                      <dd className="font-semibold">{value === null || value === undefined || value === '' ? 'Not recorded' : `${value}${unit ? ` ${unit}` : ''}`}</dd>
                    </div>
                  ))}
                </dl>
                <p><strong>Maternal symptoms:</strong> {correctionReview.maternal_symptoms?.length ? correctionReview.maternal_symptoms.join(', ') : 'None recorded'}</p>
                <p><strong>Notes:</strong> {correctionReview.clinician_notes || 'None recorded'}</p>
                <p><strong>Reason:</strong> {correctionReview.correction_reason}</p>
                {correctionValidation && [...correctionValidation.errors, ...correctionValidation.warnings].map((issue) => (
                  <p key={`${issue.code}-${issue.field}`} className="rounded bg-amber-50 p-2 text-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
                    Data-quality review (not a clinical alert): {issue.field}: {issue.reason}
                  </p>
                ))}
                {corrError && <div role="alert" className="text-rose-600">{corrError}</div>}
                <div className="flex flex-wrap justify-end gap-2 pt-2">
                  <button type="button" disabled={correctionSubmitting} onClick={() => { setCorrectionReview(null); setCorrectionValidation(null); setCorrectionNeedsConfirm(false); setCorrError(null); }} className="rounded border border-slate-300 px-3 py-1.5 font-medium dark:border-slate-700">Edit correction</button>
                  <button type="button" disabled={correctionSubmitting} onClick={() => void confirmCorrection(correctionNeedsConfirm)} className="rounded bg-slate-900 px-3 py-1.5 font-medium text-white disabled:opacity-50 dark:bg-sky-600">
                    {correctionSubmitting ? 'Saving…' : online ? (correctionNeedsConfirm ? 'Confirm warnings and append' : 'Confirm and append') : 'Save correction to offline queue'}
                  </button>
                </div>
              </div>
            ) : (
            <form onSubmit={handleSaveCorrection} className="space-y-3 p-4 text-xs">
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Original observation at {formatDateTime(correctingObs.recorded_at)} remains preserved in audit history.
              </p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-medium" htmlFor="labourcareguide-fhr-bpm">FHR (bpm)</label>
                  <input id="labourcareguide-fhr-bpm"
                    type="number"
                    value={corrFhr}
                    onChange={(e) => setCorrFhr(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="labourcareguide-maternal-pulse-bpm-2">Maternal Pulse (bpm)</label>
                  <input id="labourcareguide-maternal-pulse-bpm-2"
                    type="number"
                    value={corrPulse}
                    onChange={(e) => setCorrPulse(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="labourcareguide-systolic-bp">Systolic BP (mmHg)</label>
                  <input id="labourcareguide-systolic-bp"
                    type="number"
                    value={corrSbp}
                    onChange={(e) => setCorrSbp(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="labourcareguide-diastolic-bp">Diastolic BP (mmHg)</label>
                  <input id="labourcareguide-diastolic-bp"
                    type="number"
                    value={corrDbp}
                    onChange={(e) => setCorrDbp(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium" htmlFor="labourcareguide-dilation-cm">Dilation (cm)</label>
                  <input id="labourcareguide-dilation-cm"
                    type="number"
                    step="0.5"
                    value={corrDilation}
                    onChange={(e) => setCorrDilation(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block font-medium" htmlFor="labourcareguide-reason-for-correction-requir">Reason for Correction (Required)</label>
                <input id="labourcareguide-reason-for-correction-requir"
                  type="text"
                  required
                  minLength={3}
                  value={correctionReason}
                  onChange={(e) => setCorrectionReason(e.target.value)}
                  placeholder="e.g. Transposed FHR and maternal pulse digits"
                  className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              {corrError && <div className="text-rose-600">{corrError}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => { setCorrectingObs(null); setCorrectionReview(null); }}
                  className="rounded border border-slate-300 px-3 py-1.5 font-medium dark:border-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={correctionSubmitting}
                  className="rounded bg-slate-900 px-3 py-1.5 font-medium text-white disabled:opacity-50 dark:bg-sky-600"
                >
                  Review correction
                </button>
              </div>
            </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
