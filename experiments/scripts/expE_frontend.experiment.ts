// Experiment E (frontend half): the SHIPPED formatter code vs an independent oracle (Python zoneinfo) over server-returned timestamps.
// Run:  cd frontend && npx vitest run --config vitest.experiment.config.ts
import { it } from 'vitest';
import { readFileSync, writeFileSync } from 'node:fs';
import {
  formatDateTime, parseOffsetAwareTimestamp, resolveEditedLocalDateTime, toLocalDateTimeInput, toUtcIsoFromLocalDateTime,
} from '../../frontend/src/utils/formatters';

const RAW = '../experiments/raw_results';
interface V { kind: string; instant_us: number; server_iso: string; oracle_local: Record<string, string>; oracle_offset_min: Record<string, number>;
  oracle_ambiguous: Record<string, boolean>; oracle_fold: Record<string, number>; }
const { zones, vectors } = JSON.parse(readFileSync(`${RAW}/expE_vectors.json`, 'utf8')) as { zones: string[]; vectors: V[] };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

it('timestamp consistency: frontend vs oracle', () => {
  const tally: Record<string, { ok: number; bad: number; examples: unknown[] }> = {};
  const rec = (k: string, ok: boolean, ex: unknown) => {
    const t = (tally[k] ??= { ok: 0, bad: 0, examples: [] });
    if (ok) t.ok++; else { t.bad++; if (t.examples.length < 5) t.examples.push(ex); }
  };
  let ambiguousLater = 0;
  for (const v of vectors) {
    const wantMs = Math.floor(v.instant_us / 1000);
    rec('parse_server_string_to_instant(ms)', parseOffsetAwareTimestamp(v.server_iso) === wantMs, v.server_iso);
    for (const z of zones) {
      const local = toLocalDateTimeInput(v.server_iso, z);
      rec('local_wall_clock_matches_oracle', local === v.oracle_local[z], { z, got: local, want: v.oracle_local[z], iso: v.server_iso });
      // untouched edit control must round-trip byte-for-byte (incl. second occurrence of an ambiguous hour)
      rec('untouched_edit_preserves_stored_value', resolveEditedLocalDateTime(local, v.server_iso, z) === v.server_iso, { z, iso: v.server_iso });
      // deliberate re-entry of the displayed minute
      const back = parseOffsetAwareTimestamp(toUtcIsoFromLocalDateTime(local, z));
      const truncMs = Math.floor(wantMs / 60000) * 60000;
      const later = v.oracle_ambiguous[z] && v.oracle_fold[z] === 1;
      if (later) {
        ambiguousLater++;
        rec('retyped_ambiguous_later_occurrence_resolves_to_earlier(policy)', back < truncMs, { z, iso: v.server_iso });
      } else {
        rec('retyped_local_minute_equals_instant_truncated_to_minute', back === truncMs, { z, iso: v.server_iso, back, truncMs });
      }
      // display string: month/day/12h time and GMT offset label vs oracle
      const [d, t] = v.oracle_local[z].split('T'); const [Y, M, D] = d.split('-').map(Number); const [H, Mi] = t.split(':').map(Number);
      const h12 = H % 12 === 0 ? 12 : H % 12; const ap = H < 12 ? 'AM' : 'PM'; const off = v.oracle_offset_min[z];
      const sign = off < 0 ? '-' : '+'; const a = Math.abs(off); const gmt = `GMT${sign}${Math.floor(a / 60)}${a % 60 ? ':' + String(a % 60).padStart(2, '0') : ''}`;
      const expected = `${MON[M - 1]} ${String(D).padStart(2, '0')}, ${String(h12).padStart(2, '0')}:${String(Mi).padStart(2, '0')} ${ap} ${gmt}`;
      void Y;
      const shown = formatDateTime(v.server_iso, z);
      rec('formatDateTime_matches_oracle(month day hh:mm AM/PM GMT-offset)', shown.startsWith(expected), { z, shown, expected });
    }
  }
  const out = { vectors: vectors.length, zones, ambiguous_later_occurrence_cases: ambiguousLater, results: tally,
    note: 'formatDateTime omits the year by design; year equality is covered by parse_server_string_to_instant.' };
  writeFileSync(`${RAW}/expE_frontend.json`, JSON.stringify(out, null, 2));
});
