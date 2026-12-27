# MaternaSense AI — Project Baseline Audit (Stage 0)

Status: **Stage 0 only.** No source file was modified. No Stage 1–12 deliverable exists yet.
Audit performed on a scratch extraction of `MaternaSense_AI_Complete_Research_Prototype__2_.zip`
(the uploaded zip itself was not touched). No Git command was run.

## 0. Environment differences from the master prompt (must be known before continuing)

| Prompt assumes | What I actually have |
|---|---|
| Work in `C:\Users\samik\Downloads\...` on Windows | Linux sandbox, Python 3.12.3, Node 22.23.5, npm 10.9.9. The project was developed on Python 3.11 / Windows. |
| Original incident DB `backend\maternasense.db` present | **Not in the upload.** Only `backend/data/demo/maternasense_demo.db` (+ -wal/-shm) is present. |
| `MaternaSense_INCIDENT_EVIDENCE_PRESERVED.zip` present | **Not in the upload.** `incident_evidence/` holds only `MANIFEST.sha256`, `README.md`, `verify_incident_evidence.py`. |
| `.venv`, `.venv-py313t-failed` usable | Present in the zip but are Windows venvs (unusable here, left untouched). |
| No Git activity | A `.git/` directory ships inside the zip. I did not read or alter it. |
| Real browser, real hardware for experiments | Sandbox only; no Windows hardware, browser restart/storage-quota experiments need a real browser (Playwright/Chromium availability not yet checked). |

Consequence: any experiment or release I produce here describes the **sandbox** environment, not your
laptop. The release ZIP must not claim your protected evidence is inside it; that stays on your machine.

## 1. Verified baseline (commands I ran)

| Check | Command | Result |
|---|---|---|
| Backend suite | `pytest -q -p no:cacheprovider` (fresh venv from `requirements.txt`) | **107 passed, 0 failed, 0 skipped, 1 warning** (Starlette/AnyIO `BlockingPortal` deprecation). Matches the reported figure. |
| Demo DB untouched by tests | `sha256sum -c` before/after | OK (tests use disposable DBs via `conftest.py`) |
| Frontend tests | `npm ci && npm test` | **12 passed** (1 file: `formatters.test.ts`) |
| Frontend build | `npm run build` | `tsc -b` + Vite build OK. Main JS chunk 875.68 kB (241 kB gzip) — large-chunk warning risk. |
| npm audit | `npm audit` | **7 vulnerabilities (3 moderate, 2 high, 2 critical)** — reproduces the reported count. |

Not yet verified: end-to-end script `e2e/e2e_workflow.py` (needs a browser + running server; deliberately not started).

## 2. Architecture (as read from source)

```
Browser (React 18 + TS + Vite PWA)
  pages/*  ->  services/api.ts  --(Bearer token optional, X-Actor self-declared)-->  FastAPI /api/v1
  services/db.ts (IndexedDB: cache | outbox | meta)   <-- offline overlay, outbox of queued ops
  services/sync.ts -> POST sync batch (client_op_id idempotency key)
                                   |
FastAPI (backend/app)             v
  api/routers.py (845 lines) , api/system_routes.py
  services/: observation, alert_engine, sync, handover, research, signal, config, audit, validation
  core/: config, database (SQLite WAL, FK on), db_guard (refuses incident DB), security (shared token), time_utils
  models: Patient, Observation, Alert, ClinicalEvent, Handover, UploadedSignal, SystemSetting, AuditLog, SyncReceipt
SQLite file (data/demo/maternasense_demo.db) + upload dir (CTG images)
```

Size: ~12.1k lines (backend app ~4.9k, backend tests ~1.6k, frontend src ~5.1k, frontend tests 101).
Stack versions: fastapi 0.115.6, SQLAlchemy 2.0.36, pydantic 2.10.4, React ^18.3.1, Vite ^6.0.5, Vitest ^2.1.9, zod ^3.24.1, TS ~5.6.2.

## 3. Capabilities

**Implemented (source seen, backend tests pass):** patient CRUD-ish, observation create/validate/correct
(correction = new row with `corrects_observation_id`, original retained), alert generation/ack/resolve/escalate,
clinical event timeline, shift handover generate/complete, CTG image upload + manual annotation, descriptive
research assessment, settings/threshold storage, data export, shared-token access control, protected-DB guard,
timestamp contract (backend), offline outbox + idempotent sync receipts, PWA.

**Partially implemented / weak:** configuration (`SystemSetting` is untyped JSON, no versioning/provenance);
audit (system-level log, no before/after, no operation id); offline storage durability (see F2);
frontend test coverage (formatters only).

**Missing:** authentication/roles, transactional audit, threshold versioning, sync conflict test matrix with fault
injection, frontend component/offline tests, browser E2E in CI, any experiment harness, literature work, manuscript.

## 4. Findings (source-backed; severity is my assessment)

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| F1 | **High** | **Clinical mutation and audit are committed separately everywhere.** A crash/exception between them leaves an unaudited clinical change. | `audit_service.write_audit(commit=True)` default; `routers.py` e.g. lines 216→218, 323→325, 486→490, 554 (alert create has no audit call visible), 568/582/596; `observation_service.record_observation` commits at L73 then `evaluate_observation_alerts` commits again. |
| F2 | **High** | **Silent fallback to volatile in-memory storage** when IndexedDB fails. The prompt forbids this for queued clinical ops: data in the outbox would vanish on refresh while the user believes it is queued. A `storageMode` flag exists, but the write path continues without failing. | `frontend/src/services/db.ts` lines ~6, 14, 19, 34–35, 56–58, 64–65, 79–80. |
| F3 | **High** | **Sync crash window:** in `process_batch`, the clinical commit happens inside `_apply_*`, the `SyncReceipt` commit afterwards, then audit commit. A crash after the clinical commit and before the receipt commit means a retry **re-applies the operation (duplicate observation / duplicate handover)**. Alert transitions are protected by state checks; observation and handover creates are not. | `sync_service.py` `process_batch`; `observation_service.py` L73; `_apply_handover` commit before receipt. |
| F4 | Med | Audit rows for errors are written after `db.rollback()` but a failure of that audit write itself is unhandled (batch aborts, later ops lost). | `sync_service.py` except-branch. |
| F5 | Med | Actor identity is entirely self-declared (`X-Actor` header, `recorded_by` body field, `acknowledged_by`). Audit trail is attributable only to a claim. Already disclosed in `security.py`; must be repeated in the paper. | `core/security.py`, `routers.py`. |
| F6 | Med | Access control is one optional shared bearer token, **off by default**; when on, the token sits in browser `localStorage` (XSS-readable). No roles, no rate limiting seen. | `core/config.py` L86–87, `appSettings.ts`. |
| F7 | Med | Config/threshold changes are untyped JSON with no reason, version, or previous-value reference. | `models.SystemSetting`, `config_service.py`, `PUT /settings`. |
| F8 | Med | `AuditLog.details` deliberately excludes clinical values → no before/after for corrections/updates; `patient.update` cannot be reconstructed. | `audit_service.py` docstring. |
| F9 | Low | `routers.py` has 845 lines mixing validation, commit and audit — the reason F1 is repeated at many sites. | file size |
| F10 | Low | Test DB-safety fixture hard-codes the Windows backup path `C:\Users\samik\...`; harmless on Linux but not portable. | `tests/conftest.py` L13–15 |
| F11 | Info | Reproducible `npm audit` items (below). | see §5 |
| F12 | Info | `incident_evidence/MANIFEST.sha256` exists but the referenced bundle is not here, so I cannot run `verify_incident_evidence.py`. | |

Timestamp contract: backend verified by running its 17 tests as part of the 107; frontend formatting verified by the 12 tests.
I have **not** yet confirmed the reported open items (admission-edit seconds truncation, DST fall-back) in source; they go to Stage 1.

## 5. npm vulnerabilities (initial triage, not yet remediated)

| Package | Sev | Path | Notes / smallest-fix hypothesis |
|---|---|---|---|
| tinypool ≤2.1.1 (via vitest) | critical | **dev-only** (test runner) | RCE needs attacker control of worker options; not in the shipped bundle. Candidate fix: move to a Vitest line that pulls patched tinypool; must verify the version actually fixes it. |
| @vitest/mocker, vitest, vite-node, nested vite/esbuild | moderate | dev-only | Dev-server request/ file-read advisories; apply only when dev server/mocking is exposed. |
| esbuild ≤0.24.2 (nested under vitest/vite-node) | moderate | dev-only | Top-level Vite 6 may already use a patched esbuild; nested copies are the issue. |
| zod <4.6.6 | **high** | **runtime dependency** (`zod ^3.24.1`, used with react-hook-form resolvers) | Memory exhaustion on oversized constrained collections; only matters if zod validates attacker-supplied large arrays client-side. npm's only offered fix is a major bump to zod 4 (breaking with `@hookform/resolvers@3`). Needs reachability check and possibly a 3.x patch release if one exists. |

`npm audit fix --force` (Vitest 5, zod 4) is **not** applied. Reachability and compatibility work is Stage 1.

## 6. Protected files and data (will not be modified)

`backend/data/demo/maternasense_demo.db*` (hash recorded: see `/home/claude/demo_db_before.sha` in my scratch, unchanged after tests),
`incident_evidence/*`, `docs/DATABASE_INCIDENT_REVIEW.md`, `docs/RECOVERY_ASSESSMENT.md`, `.venv*`, `.git/`, `.env*`,
`backend/data/demo/uploads/*`. Any destructive/ initialisation endpoint is off-limits for runtime testing.

## 7. Files expected to change per stage

- S1: `frontend/src/utils/formatters.ts`, `PatientDetails.tsx`/`PatientRegistry.tsx` (admission edit), `tests/*`, `package.json`, lockfile.
- S2: `audit_service.py`, `observation_service.py`, `alert_engine.py`, `handover_service.py`, `routers.py`, `models.py` (audit columns: operation_id, source, before/after), new tests.
- S3: `config_service.py`, `schemas.py`, `models.py` (versioned settings), `SystemSettings.tsx`.
- S4: `db.ts`, `outbox.ts`, `sync.ts`, `sync_service.py`, new fault-injection tests.
- S5–S12: reports, `experiments/`, `research/`, release packaging.

## 8. Dependency and research notes

Research opportunities that look defensible after this audit (hypotheses, **not** novelty claims): a measured crash-window
analysis and fix for idempotent offline sync with transactional audit in a small clinical PWA (F1/F3); a controlled
fault-injection evaluation. Offline-first, audit logging and rule explainability are each well-established individually;
the literature stage must decide whether the *combination plus measurement* is distinguishable.

## 9. Proposed execution order and required decisions

1. **S1** frontend completion + npm triage → 2. **S2** transactional audit (fixes F1, F4, F8) → 3. **S4** sync (fixes F2, F3) before S3, because S3 is lower risk and S4 supports the central claim → 4. S3 → 5. S5 → 6. S6 → 7. S7 → 8. S8–S9 → 9. S10 → 10. S11 → 11. S12.

Decisions I need from you:
1. Proceed with Stage 1 now in this sandbox on the scratch copy, delivering a patched source tree rather than editing your Windows folder in place? (Recommended; you then copy changes back.)
2. Literature review (Stage 8) requires live web search to verify every reference; I will only list papers I can actually retrieve and will not cite from memory. Acceptable?
3. Browser-level experiments (restart, quota) need Chromium via Playwright in this sandbox; if not installable, those experiments will be marked BLOCKED rather than simulated.

## 10. Checklist status after Stage 0

| Item | Status |
|---|---|
| Backend baseline (107 tests) | VERIFIED COMPLETE (re-run, this environment) |
| Frontend baseline (12 tests, build) | VERIFIED COMPLETE (re-run) |
| npm vulnerabilities reproduced | VERIFIED COMPLETE (triage only; remediation NOT IMPLEMENTED) |
| Everything in Stages 1–12 | NOT IMPLEMENTED |
