import { describe, expect, it } from 'vitest';
import { patientSchema } from '../src/schemas/patientForm';

const valid = {
  patient_identifier: 'MS-SYN-011',
  display_label: 'Synthetic A',
  bed_number: 'B1',
  admission_time: '2026-03-05T10:15',
  status: 'active',
  labour_stage: 'latent',
  gravida: '2',
  para: '1',
  gestational_age_weeks: '39.5',
  risk_notes: '',
};

function issuePaths(input: unknown): string[] {
  const r = patientSchema.safeParse(input);
  return r.success ? [] : r.error.issues.map((i) => i.path.join('.')).sort();
}

describe('patientSchema (form validation behaviour must be identical across zod majors)', () => {
  it('accepts a valid form and coerces numeric strings to numbers', () => {
    const r = patientSchema.safeParse(valid);
    expect(r.success).toBe(true);
    if (r.success) {
      expect(r.data.gravida).toBe(2);
      expect(r.data.para).toBe(1);
      expect(r.data.gestational_age_weeks).toBe(39.5);
    }
  });

  it('allows admission_time and risk_notes to be omitted', () => {
    const { admission_time, risk_notes, ...rest } = valid;
    void admission_time; void risk_notes;
    expect(patientSchema.safeParse(rest).success).toBe(true);
  });

  it('reports the documented user-facing messages', () => {
    const r = patientSchema.safeParse({ ...valid, patient_identifier: 'ab', display_label: 'x', bed_number: '' });
    expect(r.success).toBe(false);
    if (!r.success) {
      const byPath = Object.fromEntries(r.error.issues.map((i) => [i.path.join('.'), i.message]));
      expect(byPath.patient_identifier).toBe('Identifier required (e.g. MS-SYN-011)');
      expect(byPath.display_label).toBe('Synthetic label required');
      expect(byPath.bed_number).toBe('Bed number required');
    }
  });

  it('enforces length and numeric bounds (inclusive edges accepted, outside rejected)', () => {
    expect(patientSchema.safeParse({ ...valid, patient_identifier: 'a'.repeat(40) }).success).toBe(true);
    expect(issuePaths({ ...valid, patient_identifier: 'a'.repeat(41) })).toEqual(['patient_identifier']);
    expect(issuePaths({ ...valid, display_label: 'a'.repeat(121) })).toEqual(['display_label']);
    expect(issuePaths({ ...valid, bed_number: 'a'.repeat(25) })).toEqual(['bed_number']);
    expect(patientSchema.safeParse({ ...valid, gravida: '1', para: '0', gestational_age_weeks: '20' }).success).toBe(true);
    expect(patientSchema.safeParse({ ...valid, gravida: '20', para: '20', gestational_age_weeks: '45' }).success).toBe(true);
    expect(issuePaths({ ...valid, gravida: '0' })).toEqual(['gravida']);
    expect(issuePaths({ ...valid, gravida: '21' })).toEqual(['gravida']);
    expect(issuePaths({ ...valid, para: '-1' })).toEqual(['para']);
    expect(issuePaths({ ...valid, gestational_age_weeks: '19.9' })).toEqual(['gestational_age_weeks']);
    expect(issuePaths({ ...valid, gestational_age_weeks: '45.1' })).toEqual(['gestational_age_weeks']);
  });

  it('requires integers for gravida and para but allows fractional gestational age', () => {
    expect(issuePaths({ ...valid, gravida: '2.5' })).toEqual(['gravida']);
    expect(issuePaths({ ...valid, para: '1.5' })).toEqual(['para']);
    expect(patientSchema.safeParse({ ...valid, gestational_age_weeks: '38.25' }).success).toBe(true);
  });

  it('rejects non-numeric text for numeric fields', () => {
    expect(issuePaths({ ...valid, gravida: 'abc', para: 'x', gestational_age_weeks: 'y' })).toEqual([
      'gestational_age_weeks',
      'gravida',
      'para',
    ]);
  });

  it('rejects unknown enum values', () => {
    expect(issuePaths({ ...valid, status: 'deceased' })).toEqual(['status']);
    expect(issuePaths({ ...valid, labour_stage: 'third' })).toEqual(['labour_stage']);
  });

  it('reports missing required fields', () => {
    expect(issuePaths({})).toEqual(
      ['bed_number', 'display_label', 'gestational_age_weeks', 'gravida', 'labour_stage', 'para', 'patient_identifier', 'status'].sort()
    );
  });

  it('ignores unknown keys (does not throw)', () => {
    expect(patientSchema.safeParse({ ...valid, extra: 'x' }).success).toBe(true);
  });
});
