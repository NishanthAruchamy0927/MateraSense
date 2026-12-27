# MaternaSense AI — Stage 1 Frontend Completion Report

Scope: Stage 1 only. Work was done on a scratch extraction; your Windows project was not touched.
No Git/GitHub command was run (a `.git/` folder inside the zip was not read or modified). No database was opened
by the application, no seeding/reset endpoint was called, `incident_evidence/` is unchanged.
Environment: Linux sandbox, Node 22.23.5, npm 10.9.9, Python 3.12.3 (backend venv built from `requirements.txt`).
**Not verified on your Windows machine or in a real browser.**

## 1. Outcome in one table

| Metric | Stage 0 baseline | After Stage 1 |
|---|---|---|
| Frontend tests | 12 passed (1 file) | **35 passed (2 files)** |
| `tsc -b` + `vite build` | pass | pass (same 875.68 kB main chunk warning) |
| `npm audit` | 7 (3 moderate, 2 high, 2 critical) | **0 vulnerabilities** |
| Backend suite | 107 passed, 1 warning | **107 passed, 1 warning** (no backend change) |
| Demo DB hash | — | unchanged (sha256 verified) |

Raw logs: `reports/stage1_evidence/` (01 npm ci, 02 timestamp tests, 03 full tests, 04 build, 05 audit text+JSON,
06 zod differential script+output, 07 backend pytest, `stage1_frontend.diff`).

## 2. Exact changed files (8)

| File | Change | Reason |
|---|---|---|
| `frontend/src/utils/formatters.ts` | + `resolveEditedLocalDateTime()`, + `oldestAndNewestTimestamp()` | Admission precision / DST fix; instant-based cache summary |
| `frontend/src/pages/PatientRegistry.tsx` | keeps stored admission instant in state, uses helper on edit; schema import; `useForm<PatientFormInput, unknown, PatientFormValues>` | Precision fix; zod 4 typing |
| `frontend/src/services/offlineCache.ts` | `cacheSummary` uses `oldestAndNewestTimestamp` instead of string `.sort()` | Removes reliance on lexicographic ISO ordering |
| `frontend/src/schemas/patientForm.ts` (new) | schema moved out of the page, unchanged rules; + `PatientFormInput` type | Testable in isolation |
| `frontend/tests/formatters.test.ts` | +14 tests (admission, DST, cache summary) | Coverage |
| `frontend/tests/patientSchema.test.ts` (new) | 9 characterization tests | Proves zod 3 → 4 keeps form behaviour |
| `frontend/package.json`, `package-lock.json` | dependency changes in §4 | Vulnerability remediation |

Patched files are in `stage1_patched_source/frontend/` (same relative paths) and as a unified diff. `tsconfig.tsbuildinfo`
changes from building were excluded. Backend: **zero** files changed.

## 3. Review of the Phase 2 timestamp work

| Item | Result | Evidence / caveat |
|---|---|---|
| UTC / offset-aware parsing | VERIFIED | existing tests (Z, +00:00, +05:30 same instant) |
| Local display with offset + zone name | VERIFIED | test with explicit zone |
| Invalid and timezone-less input | VERIFIED | tests: "Timezone required" / "Invalid timestamp" |
| datetime-local ↔ UTC conversion | VERIFIED | round-trip tests; gap forward-adjustment test |
| **Admission edit precision** | **FIXED, helper-verified** | see below |
| Correction timestamp preserved | PARTIALLY VERIFIED | helper tested; the "submission path" test is only a **source-text grep** for one string, not behaviour (weak test, see §6) |
| Sorting (offline overlay, outbox, chart) | PARTIALLY VERIFIED | comparator tested; the four call sites use it (read in source) but none is exercised by a behavioural test (needs IndexedDB/jsdom mocks) |

**Admission precision.** Bug confirmed by a test: a stored `10:15:42.123Z` was displayed as `10:15` and saved back as
`10:15:00.000Z`, so merely editing another field changed the admission time. Fix: if the control still equals the
minute-precision rendering of the stored instant, the stored string is sent back unchanged; otherwise it is a deliberate edit and is converted.
The create path is unchanged. Semantics for deliberate edits are unchanged.

**DST policy (documented in code and tested).**
- Newly typed time in a repeated fall-back hour → the **earlier** instant (e.g. 01:30 New York on 2026-11-01 → 05:30Z).
- Spring-forward gap → moves forward (browser-compatible; existing test).
- Untouched stored value → preserved exactly. This also fixes a real bug: an admission in the *second* 01:30 (06:30Z) was
  silently shifted one hour earlier on every unrelated edit. Test added.
- Known limitation (tested and labelled): the control cannot distinguish the two occurrences, so a user cannot deliberately select the later one by typing.
  Resolving that needs an offset selector or a seconds/offset-bearing control — a UI decision for you.

**Residual `Date` usage audit.** Remaining `new Date()` calls only generate "now" ISO strings or filenames. One lexicographic sort
(`offlineCache.cacheSummary`) was replaced. Minor: default "now" in entry forms is truncated to the minute.

## 4. Dependency changes (exact)

| Package | Before | After | Type |
|---|---|---|---|
| vitest | ^2.1.9 (2.1.9) | **^4.1.12 (4.1.12)** | devDependency |
| zod | ^3.24.1 (3.25.76) | **^4.6.7 (4.6.7)** | runtime |
| @hookform/resolvers | ^3.9.1 (3.10.0) | **^5.9.2 (5.9.2)** | runtime |
| react-hook-form, vite (6.4.6), React, TS | unchanged | unchanged | — |

Lockfile: 312 → 260 packages; 59 removed (old vitest 2 tree: tinypool, vite-node, nested vite 5.4.21/esbuild 0.21.5), 7 added, 15 version changes — all within vitest/zod/resolvers dependency trees (full list in diff).

### 4a. Runtime: zod (GHSA-mrhx-c7xc-m3w5, high)
- Installed 3.25.76. Affected range is `<4.6.6` — **every 3.x release**; no 3.x backport exists (latest 3.25.76).
- Mechanism (OSV text): the array-validation path accumulates issues for every failing element without a cap.
- **Reachability: not reachable.** Only one schema (`patientSchema`) exists; it uses only string/enum/number — no `z.array/set/map`. Input is a person's own form.
  Practical exploitability was therefore very low, and I treat this as low-reachability, not as proven safe.
- Source conflict I could not resolve: npm/GitHub advisory data (used by `npm audit`) lists it active; GitLab's advisory page lists the
  CVE alias as **withdrawn** (Nov 2026). I did not rely on either; the upgrade was done on compatibility merits.
- Decision: upgrade, because the schema is tiny and could be fully characterized. Proof: 9 schema tests identical under both majors, plus
  a **differential run of the same schema under 3.25.76 and 4.6.7 over 131 edge inputs (blank/whitespace/hex/Infinity/NaN/arrays/null/over-length/etc.) → 0 differences in accept/reject or parsed data**.
- Required code change: zod 4 types `z.coerce.number()` input as `unknown`, which broke React Hook Form typing (2 TS errors). Fixed by the 3-generic `useForm<Input, unknown, Output>`.
- Not compared: default error text of checks without custom messages (numeric bounds); wording could differ in the UI.

### 4b. Dev tooling (6 advisories: tinypool critical, vitest critical, vite high, @vitest/mocker, esbuild, vite-node moderate)
- All reached via `vitest@2.1.9`. The "vite high" was the **nested vite 5.4.21 under vitest**; the project's own top-level vite 6.4.6 was not in the vulnerable range.
- Reachability: test runner / dev-server only; nothing here ships in `dist/`. Risk is to a developer machine (e.g. running Vitest UI or exposed dev server), not to deployed users.
- Fix: vitest 4.1.12 is the lowest release outside the `@vitest/mocker` range (`<4.1.12`; 3.2.7 would have left it). Vitest 4 no longer uses tinypool and shares the top-level vite 6.4.6, which removed the nested copies. npm's suggestion (vitest 5.1.2) was not needed.
- `vitest.config.ts` needed no change; the 12 original tests pass unmodified.

### 4c. Process note
`npm install vitest@4.1.12` crashed npm 10.9.9 (arborist `edgesOut` null error while resolving vitest's optional peers) twice with no manifest change.
I used `--legacy-peer-deps` once to write the lockfile, then ran the zod change with normal `npm install`, then **rebuilt from the final lock with plain `npm ci`** and confirmed `npm ls` shows no invalid/missing packages. `npm audit fix --force` was never run.

## 5. Remaining vulnerabilities
`npm audit`: **0** (advisory database state at the time of my run). This says nothing about unknown or unreported issues, or about Python dependencies (not audited in Stage 1).

## 6. Regressions and unresolved risks
1. **No regression observed** in 35 frontend tests, the build, 107 backend tests; but frontend coverage is still unit-level only: no component, IndexedDB, or browser tests.
2. Weak tests I did not rewrite: the correction-path test and three "uses formatDateTime" tests are source-text greps (can pass while behaviour is wrong). Replace with behavioural tests in Stage 6.
3. `compareTimestampInstants` **throws** on a malformed timestamp; a single bad cached record could make a chart/outbox sort fail rather than degrade. Not exercised; decide fail-loud vs degrade in Stage 4.
4. Admission fix verified at helper level and by reading the wiring; the actual form interaction was not run in a browser.
5. Lockfile generated on Linux/npm 10.9.9 with Node 22; **please run `npm ci && npm test && npm run build` on your Windows/Node setup** and report differences. Vitest 4 / Vite 6 Node requirements for your version were not checked.
6. zod 4 + resolvers 5.9.2 are large jumps on a runtime path; default (non-custom) validation messages may read differently.
7. Main JS chunk 875.68 kB (241 kB gzip) warning unchanged — offline PWA load cost; not addressed.
8. Stage 0 findings F1–F12 (transactional audit, silent in-memory fallback in `db.ts`, sync crash window) are **untouched** and still open.

## 7. Stage 1 checklist

| Item | Status |
|---|---|
| Timestamp utilities (parse/format/invalid/zoneless/convert) | VERIFIED COMPLETE |
| Admission minute-precision issue | IMPLEMENTED, helper VERIFIED; form interaction NOT VERIFIED in browser |
| DST policy documented | VERIFIED COMPLETE (limitation stated) |
| Correction timestamp / sort call sites | PARTIALLY COMPLETE |
| Frontend tests, TS check, build | VERIFIED COMPLETE (this environment) |
| npm vulnerabilities triaged and remediated | VERIFIED COMPLETE (npm audit 0; Windows install NOT VERIFIED) |
| Backend baseline preserved | VERIFIED COMPLETE (107 passed) |

**Stopped here. Stage 2 is not started and awaits your review.**
