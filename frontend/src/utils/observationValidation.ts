const integerFields = new Set([
  'fetal_heart_rate',
  'maternal_pulse',
  'systolic_bp',
  'diastolic_bp',
  'contractions_per_10min',
  'contraction_duration_sec',
]);

const numericFields = new Set([
  ...integerFields,
  'temperature_c',
  'cervical_dilation_cm',
]);

const measurementFields = [
  ...numericFields,
  'amniotic_fluid',
] as const;

const allowedFields = new Set([
  ...numericFields,
  'recorded_at',
  'amniotic_fluid',
  'maternal_symptoms',
  'clinician_notes',
  'recorded_by',
  'allow_warnings',
  'is_synthetic',
  'patient_id',
  'observation_id',
  'correction_reason',
]);

export function parseObservationNumber(
  field: string,
  raw: string,
): { value: number | null; error?: string } {
  const value = raw.trim();
  if (!value) return { value: null };
  const pattern = integerFields.has(field)
    ? /^-?\d+$/
    : /^-?(?:\d+(?:\.\d*)?|\.\d+)$/;
  if (!pattern.test(value)) {
    return {
      value: null,
      error: `${field.replace(/_/g, ' ')} must be entered as a ${integerFields.has(field) ? 'whole number' : 'finite decimal'}; the value was not changed.`,
    };
  }
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    return { value: null, error: `${field.replace(/_/g, ' ')} must be finite.` };
  }
  return { value: parsed };
}

export function observationPayloadIssues<T extends object>(input: T): string[] {
  const payload = input as Record<string, unknown>;
  const issues: string[] = [];
  for (const key of Object.keys(payload)) {
    if (!allowedFields.has(key)) issues.push(`Unsupported field "${key}". Units are fixed by the displayed field labels.`);
  }

  for (const field of numericFields) {
    const value = payload[field];
    if (value === undefined || value === null) continue;
    if (typeof value !== 'number' || !Number.isFinite(value)) {
      issues.push(`${field.replace(/_/g, ' ')} must be a finite number.`);
    } else if (integerFields.has(field) && !Number.isInteger(value)) {
      issues.push(`${field.replace(/_/g, ' ')} must be a whole number.`);
    }
  }

  const timestamp = payload.recorded_at;
  if (typeof timestamp !== 'string' || !/(?:Z|[+-]\d{2}:\d{2})$/i.test(timestamp) || !Number.isFinite(Date.parse(timestamp))) {
    issues.push('Observation timestamp must be a valid ISO timestamp with a timezone.');
  }

  if (payload.is_synthetic !== true) issues.push('Only synthetic demonstration observations can be recorded.');
  if (typeof payload.recorded_by !== 'string' || payload.recorded_by.trim().length < 2) {
    issues.push('Enter a self-declared demo staff identifier (at least 2 characters).');
  }

  const hasSystolic = payload.systolic_bp !== undefined && payload.systolic_bp !== null;
  const hasDiastolic = payload.diastolic_bp !== undefined && payload.diastolic_bp !== null;
  if (hasSystolic !== hasDiastolic) {
    issues.push('Enter systolic and diastolic blood pressure together.');
  }

  const hasMeasurement = measurementFields.some((field) => {
    const value = payload[field];
    return value !== undefined && value !== null && value !== '';
  });
  if (!hasMeasurement) issues.push('Enter at least one measurement or select a fluid observation.');

  if (payload.amniotic_fluid !== undefined && payload.amniotic_fluid !== null &&
      !['intact', 'clear', 'meconium_stained', 'blood_stained', 'absent'].includes(String(payload.amniotic_fluid))) {
    issues.push('Select a supported amniotic-fluid category.');
  }
  if (payload.maternal_symptoms !== undefined &&
      (!Array.isArray(payload.maternal_symptoms) || payload.maternal_symptoms.some((item) => typeof item !== 'string'))) {
    issues.push('Maternal symptoms must be a list of text values.');
  }
  if (payload.clinician_notes !== undefined && payload.clinician_notes !== null &&
      typeof payload.clinician_notes !== 'string') {
    issues.push('Clinician notes must be text.');
  }
  if (payload.correction_reason !== undefined &&
      (typeof payload.correction_reason !== 'string' || payload.correction_reason.trim().length < 3 || payload.correction_reason.length > 500)) {
    issues.push('Correction reason must contain 3 to 500 characters.');
  }
  return issues;
}
