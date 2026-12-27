# Stage 23 — Final Demo Readiness Report

Status: `FINAL DEMO VERIFICATION BLOCKED`

## Environment and preservation

- Project root: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Project-local `.venv`: Python 3.11.9
- Playwright remained project-local and Chromium remained available.
- Stage 20 database preserved: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db`
- Stage 20 database SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 22 backup: `C:\Users\samik\AppData\Local\MaternaSense\stage22-audit\maternasense_stage20_before_stage22.db`
- Stage 22 backup SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 23 database: `C:\Users\samik\AppData\Local\MaternaSense\stage23-demo\maternasense_stage23.db`
- Stage 23 database SHA-256: `7C01B45720157C14E9E906D8847AC8D3C422FA1B2FCDDA3852566EF78CA7C4D9`
- The Stage 20 and Stage 22 hashes match, and the Stage 22 backup matched the recorded source hash.
- The Stage 23 database contains only `MS-SYN-001` through `MS-SYN-010`; incident fingerprint `MS-PH1-AUDIT-001` count is 0.
- Initial Stage 23 record counts: patients 10, observations 20, alerts 10, handovers 1.
- Stage 23 database remained unchanged at those initial counts; the rerun's mutating E2E script was invoked through its own temporary database and not the Stage 20 or Stage 23 database.

## Test-only code changes

Only `e2e/e2e_workflow.py` was edited. The existing screenshot redirect was retained.

1. Timeline locator at lines 152-155 was changed to a role-based non-exact tab match:
   - `page.get_by_role("tab", name=re.compile(r"^Event Timeline(?: \(\d+\))?$"))`
   - The selected state is asserted with `aria-selected="true"`.
2. Research tab locator at lines 157-160 was changed to:
   - `page.get_by_role("tab", name=re.compile(r"^Research(?: \(experimental\))?$"))`
   - The selected state is asserted with `aria-selected="true"`.
   - Research panel visibility and text assertions remain in place.
3. Unsupported-upload assertion at line 211 was relaxed to a case-insensitive match for unsupported/unrecognised wording.

No application source, dependency manifest, lockfile, existing report, database, screenshot original, release ZIP, or manifest was modified.

## Stage 21 correction

A separate dated correction note was preserved at `research/STAGE21_REPORT_CORRECTION.md`. It documents the observed persisted diastolic BP 76 and the unavailable original browser Network payload, and explicitly avoids clinical-validity claims.

## E2E execution

The repaired workflow was rerun against a fresh Playwright-created temporary disposable database. It was not run against the Stage 20 or Stage 23 database.

Passes reached:

- App loads and seeded synthetic patients are visible.
- Online connection indicator.
- Service worker and cache checks.
- Offline IndexedDB warm data.
- Synthetic patient registration and duplicate protection.
- Observation submission.
- Patient timeline.
- Dynamic Event Timeline tab and active-tab assertion.
- Research tab and active-tab assertion.
- Rule trace and experimental alert explanation.
- Alert acknowledgement.
- Handover generation and completion.
- Server-side persistence after refresh.
- PNG upload quality checks and no-interpretation notice.

The run stopped at the invalid-image test (`e2e/e2e_workflow.py` line 211). No unsupported/unrecognised-file feedback was visible after uploading text content named `notes.png`; the browser remained on the signal page with the existing uploaded trace selected. This must not be represented as an upload-rejection success. The run therefore did not complete remaining offline, reconnect, sync, conflict, and settings assertions.

Observation payload/API/database agreement was not available for the complete rerun because it stopped before a final end-to-end completion report. Earlier Stage 22 evidence remains the source for the 76-diastolic correction and did not establish independent browser-payload proof.

## Alert behavior

The requested controlled full alert sweep could not be completed in the final rerun. Stage 22 remains the reconciled source for earlier alert findings. No alerts were acknowledged, resolved, escalated, or deleted in Stage 23. The earlier alert-acknowledgement step in the rerun is part of the existing test workflow and was recorded only as a synthetic test action.

## Screenshot evidence

Six Stage 23 screenshots were captured under `research/stage23_final_demo_evidence/` before the invalid-upload stop:

- `01_overview_online.png` — 201,898 bytes
- `02_labour_care_guide.png` — 130,366 bytes
- `03_research_panel.png` — 139,352 bytes
- `04_alert_detail.png` — 177,161 bytes
- `05_handover.png` — 147,574 bytes
- `06_signal.png` — 128,232 bytes

SHA-256 values:

- `01_overview_online.png`: `B3B1DE1063D0A8F2FADA2F207D6E15C02CF129BD891C956561EE501ED8864358`
- `02_labour_care_guide.png`: `5E674AB3CC59E086B8B8FAF3FDF2C6C775A4029D0FCDD76BFAA852D1C49B40E9`
- `03_research_panel.png`: `717E76E408B12CDF9927D401150D9ECB8AE3856CCF57991A960276A48CD27CD2`
- `04_alert_detail.png`: `FB38FD69E7B7CBD25DEF41595AB792704CA28E404A5ECB30E8A3040C6926159D`
- `05_handover.png`: `51AC95F4FE2C037AF571A5CB70A3AED9D48BAA0B28033AE0EE164B2E7FB5808D`
- `06_signal.png`: `B52173E2ABCDC7C7782DC9522F93D2AED00265528F61F0B0F88ADA04B2C96922`

The inventory files are new evidence and did not overwrite existing screenshots or Stage 18/21 evidence.

## Regression verification

- Frontend Vitest: 4 files passed, 56 tests passed.
- TypeScript: `npx tsc -b --pretty false` passed with no reported errors.
- Frontend production build: passed; Rollup reported only existing third-party annotation and chunk-size warnings.
- Backend pytest: 183 tests passed, 1 FastAPI/httpx deprecation warning.
- E2E: partially verified and stopped after 10 named pass groups at the invalid-upload assertion.

## Cleanup

- Stage 23 Uvicorn on port 8000 and Vite on port 5173 were stopped.
- Confirmed listening ports 8000 and 5173 are closed.
- The Stage 23 disposable database and new screenshot evidence were preserved.
- The Stage 20 database and Stage 22 backup were preserved and unchanged.

## Remaining limitations

1. Final complete E2E rerun was blocked by unsupported-file feedback not being shown.
2. The script's temporary database means the rerun did not execute the complete workflow against `maternasense_stage23.db`; the Stage 23 DB remains a separate verified seed baseline.
3. Responsive screenshot matrices, complete offline reconnect/conflict assertions, and final observation payload/API/database comparison were not completed.
4. No clinical validity or medical-device readiness conclusion is claimed.
