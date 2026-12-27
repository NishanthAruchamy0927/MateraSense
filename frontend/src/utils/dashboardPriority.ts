import type { PatientSummaryRow } from '../types';

export type DashboardPatientFilter = 'all' | 'critical' | 'review' | 'stable' | 'overdue' | 'missing';

export function filterAndRankPatients(
  patients: PatientSummaryRow[],
  filter: DashboardPatientFilter,
  search: string,
): PatientSummaryRow[] {
  const term = search.trim().toLowerCase();
  const filtered = patients.filter((patient) => {
    if (filter === 'critical' && patient.current_alert_level !== 'critical') return false;
    if (filter === 'review' && patient.current_alert_level !== 'review') return false;
    if (filter === 'stable' && patient.current_alert_level !== 'stable') return false;
    if (filter === 'overdue' && !patient.is_overdue) return false;
    if (filter === 'missing' && !!patient.last_observation_time) return false;
    if (term) {
      const searchable = [patient.patient_identifier, patient.display_label, patient.bed_number]
        .filter((value): value is string => Boolean(value))
        .join(' ')
        .toLowerCase();
      if (!searchable.includes(term)) return false;
    }
    return true;
  });

  return [...filtered].sort((left, right) => {
    const leftMissing = left.last_observation_time == null ? 1 : 0;
    const rightMissing = right.last_observation_time == null ? 1 : 0;
    if (leftMissing !== rightMissing) return rightMissing - leftMissing;

    if (left.is_overdue !== right.is_overdue) return left.is_overdue ? -1 : 1;

    const urgencyDifference = (right.urgency_score ?? 0) - (left.urgency_score ?? 0);
    if (urgencyDifference !== 0) return urgencyDifference;

    const leftMinutes = left.minutes_since_last_observation ?? -1;
    const rightMinutes = right.minutes_since_last_observation ?? -1;
    if (leftMinutes !== rightMinutes) return rightMinutes - leftMinutes;

    return left.patient_identifier.localeCompare(right.patient_identifier);
  });
}
