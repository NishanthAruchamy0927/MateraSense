import { z } from 'zod';

/** Registry form validation. Strings, enums and numbers only: no z.array/z.set/z.map anywhere. */
export const patientSchema = z.object({
  patient_identifier: z.string().min(3, 'Identifier required (e.g. MS-SYN-011)').max(40),
  display_label: z.string().min(2, 'Synthetic label required').max(120),
  bed_number: z.string().min(1, 'Bed number required').max(24),
  admission_time: z.string().optional(),
  status: z.enum(['active', 'discharged']),
  labour_stage: z.enum(['latent', 'active_first', 'second_stage', 'postpartum']),
  gravida: z.coerce.number().int().min(1).max(20),
  para: z.coerce.number().int().min(0).max(20),
  gestational_age_weeks: z.coerce.number().min(20).max(45),
  risk_notes: z.string().optional(),
});

export type PatientFormValues = z.infer<typeof patientSchema>;
/** Raw form-control values (z.coerce makes numeric inputs `unknown` in zod 4). */
export type PatientFormInput = z.input<typeof patientSchema>;
