import { describe, expect, it } from 'vitest';
import { observationPayloadIssues, parseObservationNumber } from '../src/utils/observationValidation';

const payload = {
  recorded_at: '2026-12-16T04:30:00.000Z',
  fetal_heart_rate: 136,
  maternal_pulse: 82,
  recorded_by: 'RN-DEMO',
  is_synthetic: true,
};

describe('observation technical validation', () => {
  it('accepts a well-shaped synthetic measurement without asserting clinical safety', () => {
    expect(observationPayloadIssues(payload)).toEqual([]);
  });

  it('requires at least one explicitly entered measurement and does not rely on a default fluid value', () => {
    expect(observationPayloadIssues({
      recorded_at: payload.recorded_at,
      recorded_by: payload.recorded_by,
      is_synthetic: true,
    })).toContain('Enter at least one measurement or select a fluid observation.');
  });

  it('rejects non-finite, malformed and fractional integer input without coercion', () => {
    expect(parseObservationNumber('fetal_heart_rate', '96.5').error).toMatch(/whole number/);
    expect(parseObservationNumber('temperature_c', 'Infinity').error).toMatch(/finite decimal/);
    expect(observationPayloadIssues({ ...payload, temperature_c: Number.NaN })).toContain(
      'temperature c must be a finite number.',
    );
  });

  it('rejects missing timezone and unmatched blood-pressure values', () => {
    expect(observationPayloadIssues({ ...payload, recorded_at: '2026-12-16T04:30:00' })).toContain(
      'Observation timestamp must be a valid ISO timestamp with a timezone.',
    );
    expect(observationPayloadIssues({ ...payload, systolic_bp: 118, diastolic_bp: null })).toContain(
      'Enter systolic and diastolic blood pressure together.',
    );
  });

  it('rejects unit fields rather than silently treating alternate units as canonical values', () => {
    expect(observationPayloadIssues({ ...payload, temperature_unit: 'F' })).toContain(
      'Unsupported field "temperature_unit". Units are fixed by the displayed field labels.',
    );
  });
});
