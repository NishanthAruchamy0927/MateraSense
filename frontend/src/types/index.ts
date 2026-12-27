export type LabourStage = 'latent' | 'active_first' | 'second_stage' | 'postpartum';
export type PatientStatus = 'active' | 'discharged';
export type AmnioticFluidType = 'intact' | 'clear' | 'meconium_stained' | 'blood_stained' | 'absent';
export type AlertCategory =
  | 'critical_review'
  | 'urgent_review'
  | 'observation_overdue'
  | 'data_quality_warning'
  | 'labour_progression_concern';
export type AlertSeverity = 'critical' | 'high' | 'medium' | 'low';
export type AlertStatus = 'active' | 'acknowledged' | 'resolved';

export interface Patient {
  id: string;
  patient_identifier: string;
  display_label: string;
  bed_number: string;
  admission_time: string;
  status: PatientStatus;
  labour_stage: LabourStage;
  gravida: number;
  para: number;
  gestational_age_weeks: number;
  risk_notes?: string | null;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface PatientCreatePayload {
  patient_identifier: string;
  display_label: string;
  bed_number: string;
  admission_time?: string;
  status: PatientStatus;
  labour_stage: LabourStage;
  gravida: number;
  para: number;
  gestational_age_weeks: number;
  risk_notes?: string;
  is_synthetic?: boolean;
}

export interface PatientSummaryRow {
  id: string;
  patient_identifier: string;
  display_label: string;
  bed_number: string;
  labour_stage: LabourStage;
  status: PatientStatus;
  admission_time: string;
  latest_fhr: number | null;
  latest_maternal_pulse: number | null;
  latest_systolic_bp: number | null;
  latest_diastolic_bp: number | null;
  latest_cervical_dilation_cm: number | null;
  last_observation_time: string | null;
  minutes_since_last_observation: number | null;
  is_overdue: boolean;
  overdue_threshold_minutes: number;
  data_quality_status: string;
  current_alert_level: 'critical' | 'review' | 'stable';
  active_alert_count: number;
  unacknowledged_alert_count: number;
  urgency_score: number;
  is_synthetic: boolean;
}

export interface ValidationIssue {
  field: string;
  code: string;
  reason: string;
  suggested_correction: string;
}

export interface ValidationResult {
  is_valid: boolean;
  status: 'valid' | 'warning' | 'rejected';
  errors: ValidationIssue[];
  warnings: ValidationIssue[];
}

export interface Observation {
  id: string;
  patient_id: string;
  recorded_at: string;
  fetal_heart_rate: number | null;
  maternal_pulse: number | null;
  systolic_bp: number | null;
  diastolic_bp: number | null;
  temperature_c: number | null;
  contractions_per_10min: number | null;
  contraction_duration_sec: number | null;
  cervical_dilation_cm: number | null;
  amniotic_fluid: string | null;
  maternal_symptoms: string[];
  clinician_notes: string | null;
  data_quality_status: string;
  validation_warnings: ValidationIssue[];
  is_correction: boolean;
  corrects_observation_id: string | null;
  correction_reason: string | null;
  recorded_by: string;
  is_synthetic: boolean;
  created_at: string;
  pending_sync?: boolean;
}

export interface ObservationCreatePayload {
  recorded_at?: string;
  fetal_heart_rate?: number | null;
  maternal_pulse?: number | null;
  systolic_bp?: number | null;
  diastolic_bp?: number | null;
  temperature_c?: number | null;
  contractions_per_10min?: number | null;
  contraction_duration_sec?: number | null;
  cervical_dilation_cm?: number | null;
  amniotic_fluid?: AmnioticFluidType | null;
  maternal_symptoms?: string[];
  clinician_notes?: string;
  recorded_by?: string;
  allow_warnings?: boolean;
  is_synthetic?: boolean;
}

export interface Alert {
  id: string;
  patient_id: string;
  patient_identifier?: string | null;
  bed_number?: string | null;
  observation_id: string | null;
  category: AlertCategory;
  severity: AlertSeverity;
  triggering_observation: string;
  explanation: string;
  rule_metadata?: Record<string, unknown>;
  status: AlertStatus;
  escalation_level: number;
  acknowledged_by: string | null;
  acknowledged_at: string | null;
  resolved_by: string | null;
  resolved_at: string | null;
  resolution_notes: string | null;
  pending_sync?: boolean;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClinicalEvent {
  id: string;
  patient_id: string;
  patient_identifier?: string | null;
  bed_number?: string | null;
  event_type: string;
  summary: string;
  details: Record<string, unknown>;
  actor: string;
  occurred_at: string;
  is_synthetic: boolean;
}

export interface ImageQualityCheck {
  key: string;
  label: string;
  status: 'pass' | 'warn';
  value: string | number;
  note: string;
}
export interface ImageQuality {
  assessed: boolean;
  reason?: string;
  width?: number;
  height?: number;
  checks: ImageQualityCheck[];
  passed?: number;
  total?: number;
  disclaimer: string;
}

export interface UploadedSignal {
  id: string;
  patient_id: string | null;
  original_filename: string;
  stored_filename: string;
  content_type: string;
  file_size_bytes: number;
  extraction_status: string;
  status_message: string;
  signal_quality_score: number | null;
  confidence_score: number | null;
  uncertainty_note: string;
  extracted_values: {
    baseline_fhr?: number | null;
    variability_bpm?: number | null;
    accelerations_present?: boolean | null;
    decelerations_type?: string | null;
    contractions_per_10min?: number | null;
    manual_notes?: string;
    manually_verified_by?: string;
    extraction_algorithm_implemented?: boolean;
    image_quality?: ImageQuality;
  };
  image_url: string;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface DashboardResponse {
  prototype_notice: string;
  generated_at: string;
  metrics: {
    total_active_patients: number;
    patients_requiring_review: number;
    critical_review_patients: number;
    stable_patients: number;
    critical_alerts: number;
    active_alerts: number;
    unacknowledged_alerts: number;
    acknowledged_alerts: number;
    overdue_observations: number;
  };
  patients: PatientSummaryRow[];
  recent_events: ClinicalEvent[];
  fhr_trends: Array<{
    time: string;
    timestamp: string;
    patient_identifier: string;
    fhr: number;
  }>;
  maternal_trends: Array<{
    time: string;
    timestamp: string;
    patient_identifier: string;
    pulse: number | null;
    systolic_bp: number | null;
    diastolic_bp: number | null;
  }>;
}

export interface PatientDetailResponse {
  patient: Patient;
  summary: PatientSummaryRow;
  observations: Observation[];
  alerts: Alert[];
  events: ClinicalEvent[];
  signals: UploadedSignal[];
}

export interface FollowUpTask {
  id: string;
  patient_id: string | null;
  patient_identifier: string | null;
  bed_number: string | null;
  alert_id: string | null;
  title: string;
  description: string | null;
  owner: string;
  status: 'open' | 'completed' | 'cancelled';
  due_at: string | null;
  source_type: 'manual' | 'alert' | 'observation' | 'handover';
  source_id: string | null;
  completed_at: string | null;
  completed_by: string | null;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface HandoverPatientBlock {
  patient_id: string;
  patient_identifier: string;
  display_label: string;
  bed_number: string;
  labour_stage: string;
  is_overdue: boolean;
  minutes_since_last_observation: number;
  latest_observation: {
    recorded_at: string;
    fetal_heart_rate: number | null;
    maternal_pulse: number | null;
    systolic_bp: number | null;
    diastolic_bp: number | null;
    temperature_c: number | null;
    contractions_per_10min: number | null;
    cervical_dilation_cm: number | null;
    amniotic_fluid: string | null;
  } | null;
  recent_observations?: Array<{
    id: string;
    recorded_at: string;
    fetal_heart_rate: number | null;
    maternal_pulse: number | null;
    systolic_bp: number | null;
    diastolic_bp: number | null;
    temperature_c: number | null;
    contractions_per_10min: number | null;
    cervical_dilation_cm: number | null;
    amniotic_fluid: string | null;
  }>;
  active_alerts: Array<{
    id: string;
    category: string;
    severity: string;
    status: string;
    triggering_observation: string;
    explanation?: string;
    created_at?: string;
    acknowledged_by?: string | null;
    acknowledged_at?: string | null;
  }>;
  open_tasks?: Array<{
    id: string;
    title: string;
    description: string | null;
    owner: string;
    status: string;
    due_at: string | null;
    created_at: string;
    alert_id: string | null;
  }>;
  recent_events: Array<{
    occurred_at: string;
    event_type: string;
    summary: string;
  }>;
  pending_actions: string[];
}

export interface Handover {
  id: string;
  patient_id: string | null;
  scope: string;
  outgoing_staff_id: string;
  incoming_staff_id: string;
  status: 'draft' | 'completed';
  summary_text: string;
  summary_data: {
    generated_at: string;
    shift_label?: string;
    handover_notes?: string | null;
    outstanding_actions?: string[];
    patient_count: number;
    overdue_count: number;
    total_active_alerts: number;
    patients: HandoverPatientBlock[];
  };
  confirmed_snapshot?: Handover['summary_data'] | null;
  received_by?: string | null;
  received_at?: string | null;
  completed_at: string | null;
  created_at: string;
  is_synthetic: boolean;
  pending_sync?: boolean;
}

export interface ClinicalConfig {
  disclaimer: string;
  validation: Record<string, number>;
  demo_alerts: Record<string, number>;
}
