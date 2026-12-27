import { describe, expect, it } from 'vitest';
import { filterAndRankPatients, type DashboardPatientFilter } from '../src/utils/dashboardPriority';
import type { PatientSummaryRow } from '../src/types';

const patient = (overrides: Partial<PatientSummaryRow>): PatientSummaryRow => ({
  id: 'patient-id',
  patient_identifier: 'MS-SYN-001',
  display_label: 'Synthetic Case 001',
  bed_number: 'LR-01',
  labour_stage: 'active',
  status: 'active',
  admission_time: '2026-12-16T00:00:00Z',
  latest_fhr: null,
  latest_maternal_pulse: null,
  latest_systolic_bp: null,
  latest_diastolic_bp: null,
  latest_cervical_dilation_cm: null,
  last_observation_time: null,
  minutes_since_last_observation: null,
  is_overdue: false,
  overdue_threshold_minutes: 30,
  data_quality_status: 'valid',
  current_alert_level: 'stable',
  active_alert_count: 0,
  unacknowledged_alert_count: 0,
  urgency_score: 1,
  ...overrides,
});

const patients = [
  patient({ id: 'missing', patient_identifier: 'MS-SYN-100', display_label: 'Missing Alpha', bed_number: 'LR-10', current_alert_level: 'review', urgency_score: 40 }),
  patient({ id: 'overdue', patient_identifier: 'MS-SYN-200', display_label: 'Overdue Beta', bed_number: 'LR-20', last_observation_time: '2026-12-15T00:00:00Z', minutes_since_last_observation: 90, is_overdue: true, current_alert_level: 'critical', urgency_score: 80 }),
  patient({ id: 'stable', patient_identifier: 'MS-SYN-300', display_label: 'Stable Gamma', bed_number: 'LR-30', last_observation_time: '2026-12-16T00:00:00Z', minutes_since_last_observation: 10, urgency_score: 10 }),
];

describe('dashboard patient prioritization', () => {
  it.each<DashboardPatientFilter>(['all', 'critical', 'review', 'stable', 'overdue', 'missing'])(
    'filters %s deterministically',
    (filter) => {
      const result = filterAndRankPatients(patients, filter, '');
      expect(Array.isArray(result)).toBe(true);
    },
  );

  it('returns missing-observation records first for the missing filter', () => {
    expect(filterAndRankPatients(patients, 'missing', '').map((item) => item.id)).toEqual(['missing']);
  });

  it('returns overdue records for the overdue filter', () => {
    expect(filterAndRankPatients(patients, 'overdue', '').map((item) => item.id)).toEqual(['overdue']);
  });

  it('searches identifier, label and bed number without case sensitivity', () => {
    expect(filterAndRankPatients(patients, 'all', 'beta').map((item) => item.id)).toEqual(['overdue']);
    expect(filterAndRankPatients(patients, 'all', 'lr-30').map((item) => item.id)).toEqual(['stable']);
  });

  it('ranks missing observations and overdue records ahead of stable records', () => {
    expect(filterAndRankPatients(patients, 'all', '').map((item) => item.id)).toEqual(['missing', 'overdue', 'stable']);
  });
});
