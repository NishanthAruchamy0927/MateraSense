# Changed files relative to the uploaded project

Computed by comparing the uploaded zip contents with this tree (backend, frontend, e2e). Not listed: new top-level directories `experiments/`, `research/`, `reports/`, `documentation/`.

| Change | File | Reason |
|---|---|---|
| MODIFIED | `backend/app/api/routers.py` | Atomic mutation+audit in every route; operation-id audit helper; settings history endpoint; typed config errors; 409 on lost duplicate-patient race; alert-create audit; signal-upload orphan cleanup |
| MODIFIED | `backend/app/api/system_routes.py` | Sweep in atomic(); 422 literal (deprecation) |
| ADDED | `backend/app/core/schema_migrations.py` | NEW additive, idempotent column migration (audit v2, config_version) |
| ADDED | `backend/app/core/unit_of_work.py` | NEW atomic()/commit_or_flush single-transaction scope |
| MODIFIED | `backend/app/main.py` | Operation-id middleware, request-size limit, startup migration, CORS expose header |
| MODIFIED | `backend/app/models/models.py` | Audit v2 columns, ConfigVersion table, config_version on alerts/observations |
| ADDED | `backend/app/schemas/config_schema.py` | NEW strict typed threshold schema and relation checks |
| MODIFIED | `backend/app/schemas/schemas.py` | ClinicalConfigUpdate now imported from the typed schema |
| MODIFIED | `backend/app/services/alert_engine.py` | commit_or_flush; config_version stamping |
| MODIFIED | `backend/app/services/audit_service.py` | Audit v2 semantics, minimised_diff, deferred commit |
| MODIFIED | `backend/app/services/config_service.py` | Validated merge, version history, hash, reset versioning |
| MODIFIED | `backend/app/services/handover_service.py` | commit_or_flush |
| MODIFIED | `backend/app/services/observation_service.py` | Observation+event+alerts in one transaction; config_version |
| MODIFIED | `backend/app/services/research_service.py` | Exclude superseded originals from descriptive statistics |
| MODIFIED | `backend/app/services/sync_service.py` | One transaction per op (mutation+receipt+audit); race and failure isolation |
| MODIFIED | `backend/requirements.txt` | Upgraded, pinned, pip-audit-clean dependencies (tested on Python 3.12) |
| ADDED | `backend/tests/test_audit_integrity.py` | NEW 23 tests (Stage 2) |
| ADDED | `backend/tests/test_config_and_research_numerics.py` | NEW 27 tests (Stage 3) |
| ADDED | `backend/tests/test_security_assessment.py` | NEW 26 tests (Stage 5) |
| MODIFIED | `frontend/package-lock.json` | Lockfile for dependency changes |
| MODIFIED | `frontend/package.json` | vitest 4.1.12, zod 4.6.7, @hookform/resolvers 5.9.2, fake-indexeddb (dev) |
| MODIFIED | `frontend/src/hooks/useConnection.tsx` | Outbox read failures no longer unhandled |
| MODIFIED | `frontend/src/layouts/AppLayout.tsx` | Storage-unavailable banner |
| MODIFIED | `frontend/src/pages/PatientRegistry.tsx` | Admission edit precision/DST policy; schema extraction; zod 4 typing |
| MODIFIED | `frontend/src/pages/SystemSettings.tsx` | Change-reason input; honest storage-mode text |
| ADDED | `frontend/src/schemas/patientForm.ts` | NEW extracted validation schema |
| MODIFIED | `frontend/src/services/api.ts` | Storage errors become explicit ApiError; structured config error message |
| MODIFIED | `frontend/src/services/db.ts` | Fail-closed IndexedDB, typed errors, probe (no memory fallback) |
| MODIFIED | `frontend/src/services/offlineCache.ts` | Advisory cache never throws; instant-based summary |
| MODIFIED | `frontend/src/services/sync.ts` | Hardened bookkeeping, unreadable-response and storage-error handling |
| ADDED | `frontend/src/utils/apiErrors.ts` | NEW error-message helper |
| MODIFIED | `frontend/src/utils/formatters.ts` | resolveEditedLocalDateTime, oldestAndNewestTimestamp |
| ADDED | `frontend/tests/apiErrors.test.ts` | NEW |
| MODIFIED | `frontend/tests/formatters.test.ts` | +14 tests (admission, DST, cache summary) |
| ADDED | `frontend/tests/offline.test.ts` | NEW 19 tests on fake-indexeddb |
| ADDED | `frontend/tests/patientSchema.test.ts` | NEW 9 tests (zod 3 vs 4 equivalence) |
| ADDED | `frontend/vitest.experiment.config.ts` | NEW config used only by Experiment E (frontend half) |
| MODIFIED | `e2e/e2e_workflow.py` | Optional CHROMIUM_PATH launch argument |

Everything else from the upload (e.g., `docs/`, Docker files, scripts) is carried over unchanged; the inherited `docs/` describe the ORIGINAL behaviour in places and are kept as `documentation/historical_original_docs/`.
