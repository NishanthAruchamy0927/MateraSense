# Stage 23 Recovery Audit Report

Audit date: 2026-12-14

## Final status

**PARTIALLY VERIFIED**

The historical `notes.png` upload failure was not reproduced in a fresh, isolated browser check: the file was selected and submitted, the API returned the expected rejection, the UI displayed the rejection, and no new upload or signal record was persisted. This does not complete the original E2E workflow. Offline, reconnect, conflict, export, and later assertions remain unverified in a complete rerun, so this is not a full demo-readiness pass.

No clinical validation, medical-device readiness, or real-patient-data claim is made.

## 1. Repository state

- Requested project root exists at `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`. The shell initially started one directory above it.
- `git rev-parse --show-toplevel` resolves to `C:\Users\samik`, with the project appearing as a nested, untracked directory. The supplied report, E2E, and Stage 23 evidence paths are all reported as `??` (untracked), not tracked modifications.
- Consequently, `git diff` has no tracked baseline for those paths. The two report files are also absent from the verified release ZIP, so their prior versions and complete line-by-line diffs cannot be reconstructed from available evidence.
- The current full contents of the six requested reports were read. No older reports were rewritten.
- No Git staging, commit, reset, checkout, clean, or stash operation was performed.

## 2. Modified-file audit

### `e2e/e2e_workflow.py`

The full available baseline comparison was against `MaternaSense_AI_Research_Release/e2e/e2e_workflow.py` inside the verified release ZIP. The diff contains only test-workflow changes:

1. Adds `re` for accessible-name matching.
2. Adds the optional `E2E_SCREENSHOTS_DIR` override; without it, the script still defaults to `e2e/screenshots/`.
3. Changes the Event Timeline locator to a `tab` role and a regex accepting the dynamic `Event Timeline (n)` label, then asserts `aria-selected="true"`.
4. Changes the Research locator to a `tab` role and a regex accepting `Research` or `Research (experimental)`, then asserts `aria-selected="true"`.
5. Broadens the unsupported-file message expectation to allow “unrecognised” or “unrecognized”, case-insensitively.

The timeline locator is consistent with the dynamic tab label described in the Stage 21/22 evidence; the Research locator is consistent with the experimental tab label. Both retain an active-tab assertion. These are test-only changes. No Stage 20, Stage 22, or protected incident database path is referenced by the E2E script: it creates a fresh `maternasense_e2e_...` temporary directory and puts its test database and uploads there.

The screenshot-directory override permits a distinct output directory, but the invocation’s environment was not retained. The Stage 23 report and separate evidence directory support that the Stage 23 captures were placed under `research/stage23_final_demo_evidence/`; the script’s fallback remains capable of overwriting `e2e/screenshots/` if the override is omitted.

### `research/STAGE21_REPORT_CORRECTION.md` and `research/STAGE23_FINAL_DEMO_READINESS_REPORT.md`

Both current files were read in full. They are untracked in the resolved Git worktree and absent from the release ZIP, so no prior copy exists in the available baselines for a complete diff. Their content is treated as current evidence, not as independently diff-verified historical edits.

### Production-source boundary

The E2E-to-ZIP diff contains no production application source changes. The six current production-source files that differ from the ZIP are exactly the UI files identified as changed in the Stage 18 report (`index.css`, `AppLayout.tsx`, `LabourCareGuide.tsx`, `OverviewDashboard.tsx`, `PatientDetails.tsx`, and `PatientRegistry.tsx`). The upload component, API client, upload route, and upload-validation service match their ZIP contents by SHA-256. Because the project is untracked in the resolved Git worktree, Git cannot independently establish a complete historical source diff.

No application source was changed during this recovery audit.

## 3. Database and ZIP hash verification

| Asset | Observed SHA-256 | Expected SHA-256 | Result |
|---|---|---|---|
| Stage 20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Stage 22 backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | MATCH |
| `RELEASE_MANIFEST.md` inside ZIP | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | MATCH |

Both protected database hashes were checked again after the isolated upload reproduction and remained unchanged. No database was restored or overwritten.

The packaged original screenshots remain byte-identical to their manifest entries:

| ZIP screenshot | Bytes | Observed SHA-256 | Manifest SHA-256 | Result |
|---|---:|---|---|---|
| `e2e/screenshots/01_overview_online.png` | 190246 | `E19E42BEF08E003E0DBC7861327DBA82434CB23451E6375D19BC017E621E1EDE` | `E19E42BEF08E003E0DBC7861327DBA82434CB23451E6375D19BC017E621E1EDE` | MATCH |
| `e2e/screenshots/02_labour_care_guide.png` | 126102 | `21743BC8452E160B8642DBAE056663A02E577EE56D269CA093B1473773D8D8CC` | `21743BC8452E160B8642DBAE056663A02E577EE56D269CA093B1473773D8D8CC` | MATCH |

## 4. Screenshot and evidence inventory

All six files in `research/stage23_final_demo_evidence/` exist, are readable PNGs, and decode to 1440×900:

| File | Bytes | SHA-256 |
|---|---:|---|
| `01_overview_online.png` | 201898 | `B3B1DE1063D0A8F2FADA2F207D6E15C02CF129BD891C956561EE501ED8864358` |
| `02_labour_care_guide.png` | 130366 | `5E674AB3CC59E086B8B8FAF3FDF2C6C775A4029D0FCDD76BFAA852D1C49B40E9` |
| `03_research_panel.png` | 139352 | `717E76E408B12CDF9927D401150D9ECB8AE3856CCF57991A960276A48CD27CD2` |
| `04_alert_detail.png` | 177161 | `FB38FD69E7B7CBD25DEF41595AB792704CA28E404A5ECB30E8A3040C6926159D` |
| `05_handover.png` | 147574 | `51AC95F4FE2C037AF571A5CB70A3AED9D48BAA0B28033AE0EE164B2E7FB5808D` |
| `06_signal.png` | 128232 | `B52173E2ABCDC7C7782DC9522F93D2AED00265528F61F0B0F88ADA04B2C96922` |

These six files are in the distinct Stage 23 evidence directory and do not replace the original screenshots inside the ZIP or the Stage 18/21 evidence directories. The current working-copy `e2e/screenshots/01_overview_online.png` and `02_labour_care_guide.png` still differ from the ZIP manifest hashes (current: `0B5AB933316FC1EEE9D77BEF55EFBF8B04F4D425D3666F4FBA639CFCD92A6926` and `43532167EFB916C734A7E947E95B53EEF1535438BA1B9685FC9680396BE6BE59`). This discrepancy was already documented in Stages 21/22; the ZIP copies remain intact. The Stage 23 invocation log does not independently record the screenshot environment variable, so the exact historical output selection cannot be proven from a preserved run log.

No screenshot or evidence file was overwritten during this recovery audit.

## 5. E2E passed and failed assertion breakdown

The Stage 23 report lists the following 17 successful `check()` assertions before the invalid-file expectation:

- App and seeded synthetic patients rendered; online indicator was visible.
- Service worker/control, precache, API-cache exclusion, and IndexedDB warm-copy checks passed.
- Synthetic patient creation and duplicate-identifier protection passed.
- Observation submission, patient timeline, Research tab, and rule-trace checks passed.
- Alert detail and acknowledgement, handover completion, and server persistence checks passed.
- Valid PNG upload quality checks and the no-interpretation notice passed.

The next Playwright expectation, for unsupported-file feedback after `notes.png`, timed out. The following explicit fake-PNG `check()` and the remaining workflow were not reached. Static counting of the current script gives 47 potential `check()` executions (including the five offline route-loop iterations); only the 17 listed checks were reported as reached. The historical exact process exit code and detailed Playwright/backend logs were not retained; the uncaught Playwright timeout makes the run unsuccessful.

Not verified in that historical E2E run: remaining offline route checks, offline observation and queue behavior, reconnect/sync, warning review, conflict handling, export, demo initialization, and final no-page-error assertion.

## 6. Unsupported-file upload diagnosis

### Historical Stage 23 run

The E2E script attempted to select `notes.png`, click the upload button, and wait for unsupported-file feedback. The Stage 23 report records that feedback was not visible and that the run stopped at this expectation. No request/response capture, browser trace, or complete log from that historical run is available. Therefore, for that exact run, file selection and actual submission cannot be independently confirmed from retained evidence.

### Isolated reproduction in this recovery audit

A fresh disposable database and upload directory were created under the system temporary directory, outside the project. The run used synthetic seeded data only and was removed after inspection. It did not use either protected database, the incident database, or the release ZIP.

Observed:

1. The browser selected a 12-byte text file named `notes.png`; the browser-reported MIME type was `image/png`.
2. The same role/name button locator used by the E2E script submitted the form.
3. The browser recorded a multipart `POST` to `/api/v1/signals/upload`.
4. The backend returned HTTP 400 with a JSON detail beginning `Unsupported or unrecognised file. Supported image formats: PNG, JPEG, WebP, SVG.`
5. The frontend displayed that exact detail in its visible error container.
6. Signal count remained one (the seeded signal); the upload directory remained unchanged; a read-only database check after the request found one `uploaded_signals` row.

Code inspection agrees with that result: the file input’s `accept` list is PNG/JPEG/WebP/SVG; the frontend requires a selected file and sends it as `FormData`; it parses backend `detail` into the visible error message. Backend validation sniffs file content rather than trusting filename or MIME type, raises an HTTP 400 for unrecognized bytes, and only writes the image and creates a database row after validation succeeds.

## 7. Root-cause classification

**Historical E2E failure: non-reproduced; exact cause remains inconclusive.**

The test’s expected wording matches the current backend response, and the same selector/flow now visibly succeeds in an isolated reproduction. This evidence does not support classifying the upload component or backend validation as defective. The prior failure may have been specific to that run’s state or execution, but there is no preserved network trace to identify which. No application fix was made, and the historical E2E failure is not retroactively called a pass.

## 8. Remaining blockers

- The complete E2E workflow has not been rerun to completion; assertions after the failed upload remain unverified.
- The original upload failure lacks preserved request/response and detailed run logs, so its exact historical cause and exit code cannot be established.
- E2E screenshot output defaults to the existing `e2e/screenshots/` directory unless `E2E_SCREENSHOTS_DIR` is set; a future run must set a fresh path explicitly.
- Git’s resolved worktree does not provide a tracked baseline for the project files. The two reports’ prior contents cannot be diffed.
- Stage 22’s alert/dashboard aggregation reconciliation remains partial as described in its report; Stage 23 did not complete a new alert sweep.

## 9. Final readiness status

**PARTIALLY VERIFIED**

Evidence verifies the protected hashes, ZIP-embedded original screenshots, six Stage 23 screenshots, the repaired timeline/research locator rationale, and a successful isolated unsupported-file rejection path. The full final demo workflow is not verified, so it is not ready to be represented as a complete E2E pass.

## 10. Recommended minimal next step

Rerun the existing E2E workflow without changing application assertions or source. Set `E2E_SCREENSHOTS_DIR` to a newly named, empty evidence directory before launch, capture the complete Playwright output and request/response for `/api/v1/signals/upload`, and record the process exit code. Use only its own temporary database, then review the remaining offline/sync/conflict/export checks before changing the readiness status.
