# Stage50A — CTG Research Pipeline Report

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** `CTG PIPELINE IMPLEMENTED WITH DATASET OR VALIDATION LIMITATIONS`

## Executive summary

Stage50A adds an isolated, standard-library CTG research foundation for synthetic and format-validated engineering data. It does not train a model or add a patient/alert integration.

Implemented:

- JSON v1 ingestion;
- conservative WFDB format-16 ingestion;
- SHA-256 checksums;
- explicit missing segments;
- parameterized discontinuity detection;
- odd-window moving-average preprocessing;
- mathematical feature extraction;
- a separate React research visualization route;
- deterministic backend and frontend tests.

The public dataset licence and governed research data status remain unresolved. Therefore no public or institutional clinical recording was downloaded or accepted as governed Stage50A evidence.

## Architecture boundary

Backend module:

- `backend/app/ctg_research/`

Frontend visualization:

- `frontend/src/research/ctgVisualization.ts`
- `frontend/src/pages/CtgResearch.tsx`
- Route `/ctg-research`

No clinical route, patient model, database field, alert engine, threshold or sync behavior uses this module.

## Dataset decision

CTU-UHB is a public candidate with 552 CTG recordings, FHR/UC channels and 4 Hz metadata. The official page does not provide an explicit verified license text in this stage's reviewed source, and no dataset was downloaded.

UCI Cardiotocography is tabular, not continuous waveform data. ADFECGDB is fetal ECG/EDF, not a complete CTG/UC outcome cohort. Its five-record size and format limitations prevent it from being used as clinical validation.

## Supported input formats

1. **MaternaSense synthetic JSON v1** — fully validated and tested.
2. **WFDB format 16 subset** — header, channel count, sampling, gain, unit, identity, `.dat` size and 16-bit signed values are validated.

The implementation intentionally rejects other WFDB formats and missing channel identity.

## Quality and preprocessing

- Missing values remain `null`.
- Missing segments are reported, not interpolated.
- Moving-average preprocessing preserves raw samples and records provenance.
- Discontinuity thresholds are explicitly caller-configured.
- No resampling or clinical-quality filtering is implemented.

## Feature definitions

Features are count, missing fraction/count, mean, median, min, max, population variance, population standard deviation, RMS and explicit discontinuity count.

These features are engineering summaries and not clinical indicators.

## Testing

### Backend CTG module

Command:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini backend\tests\stage50a\test_stage50a_ctg_research.py
```

Result: `18 passed`, `0 failed`, exit code `0`.

### Existing signal/API regressions

Command:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini backend\tests\test_signals_security.py backend\tests\test_api.py
```

Result: `39 passed`, `0 failed`, exit code `0`, one existing Starlette/httpx deprecation warning.

### Frontend

Command:

```powershell
npm test -- --reporter=dot
```

Result: `97 passed`, `0 failed`, across `8` test files, exit code `0`.

Command:

```powershell
npm run build
```

Result: TypeScript/Vite production build passed, exit code `0`. Existing Zod PURE-comment and bundle-size warnings remain.

## Modified files

- `backend/app/ctg_research/__init__.py`
- `backend/app/ctg_research/contracts.py`
- `backend/app/ctg_research/ingestion.py`
- `backend/app/ctg_research/quality.py`
- `backend/app/ctg_research/features.py`
- `backend/tests/stage50a/test_stage50a_ctg_research.py`
- `frontend/src/research/ctgVisualization.ts`
- `frontend/src/pages/CtgResearch.tsx`
- `frontend/src/App.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/utils/connectionStatus.ts`
- `frontend/sw-template.js`
- `frontend/tests/appShellRoutes.test.ts`
- `frontend/tests/connectionStatus.test.ts`
- `frontend/tests/ctgResearch.test.ts`
- Five Stage50A reports and evidence directory.

The frontend build regenerated `frontend/dist/` and hashed assets.

## Preservation verification

- No protected database or incident evidence was accessed.
- No existing browser profile or IndexedDB was accessed.
- No application server was started.
- No migration or seed was run.
- No patient record or clinical alert was created by the CTG module.
- No existing alert threshold or clinical recommendation changed.
- No previous milestone evidence was modified.
- No Git command was run.
- No dataset was downloaded.

## Limitations

- No governed real CTG data was available or accepted.
- No explicit license text for candidates was verified.
- No actual public dataset file was parsed in this stage.
- WFDB support is limited to format 16 and known FHR/UC identities.
- No clinical feature, interpretation or alarm exists.
- Synthetic test success is not clinical accuracy evidence.

## Recommended next milestone

Obtain explicit clinical/data-governance approval and an independently verifiable licence, then add a narrow public-dataset ingestion fixture or governed institution dataset. After format and label provenance are confirmed, separate model and validation work may begin under a future approved stage.
