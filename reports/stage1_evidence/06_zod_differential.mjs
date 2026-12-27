import * as z3 from 'zod3';
import * as z4 from 'zod4';
const mk = (z) => z.object({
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
const s3 = mk(z3), s4 = mk(z4);
const base = { patient_identifier:'MS-SYN-011', display_label:'Synthetic A', bed_number:'B1', status:'active', labour_stage:'latent', gravida:1, para:0, gestational_age_weeks:39 };
const nums = ['', ' ', '  7 ', '1e1', '0x10', 'Infinity', '-0', null, undefined, true, false, [], [3], {}, NaN, Infinity, 1.0, '1.0', '٣'];
const strs = [null, undefined, 5, '', ' ', 'abc', 'a'.repeat(40), 'a'.repeat(41), [], {}];
let n = 0, diffs = [];
const run = (label, input) => {
  const a = s3.safeParse(input), b = s4.safeParse(input);
  n++;
  const sa = a.success ? JSON.stringify(a.data) : 'ERR:' + a.error.issues.map(i => i.path.join('.') + '|' + i.message).sort().join(';');
  const sb = b.success ? JSON.stringify(b.data) : 'ERR:' + b.error.issues.map(i => i.path.join('.') + '|' + i.message).sort().join(';');
  const okOnly = (r)=>r.success;
  if (okOnly(a) !== okOnly(b)) diffs.push({ label, accept3: a.success, accept4: b.success, s3: sa.slice(0,160), s4: sb.slice(0,160) });
  else if (a.success && sa !== sb) diffs.push({ label, kind:'data', s3: sa, s4: sb });
};
for (const f of ['gravida','para','gestational_age_weeks']) for (const v of nums) run(`${f}=${JSON.stringify(v)}`, {...base,[f]:v});
for (const f of ['patient_identifier','display_label','bed_number','admission_time','risk_notes','status','labour_stage']) for (const v of strs) run(`${f}=${JSON.stringify(v)}`, {...base,[f]:v});
run('empty', {}); run('null', null); run('array', []); run('string', 'x');
console.log(JSON.stringify({ cases: n, acceptance_or_data_differences: diffs.length }));
for (const d of diffs) console.log(JSON.stringify(d));
