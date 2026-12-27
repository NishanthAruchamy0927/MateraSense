# Stage 24 — Unsupported File Validation Diagnostic

Status: `INCONCLUSIVE — BLOCKED`

## Scope and preservation

The Stage 21 populated demo report, Stage 22 reconciliation report, and Stage 23 readiness report were read before testing. No application source, dependency manifest, existing report, experiment, verified ZIP, manifest, or existing screenshot was modified. No Git command was run. No protected database was used.

The browser automation action for interacting with the shared browser was denied. It was not retried through another browser tool or another browser automation method. Consequently, this diagnostic did not capture a Stage 24 browser-visible error, browser console, or browser-originated request.

## Exact Stage 23 failure

Stage 23 failed at `e2e/e2e_workflow.py` line 211:

```python
expect(page.get_by_text(re.compile(r"Unsupported or (?:unrecognised|unrecognized) file", re.I))).to_be_visible()
```

The test had just set a text file named `notes.png` on `input[type=file]` and clicked the Upload button. Its expected result was visible unsupported-file feedback. Stage 23 recorded that the expected text did not appear; the browser snapshot instead included “Select a CTG image file (PNG, JPEG, WebP, or SVG) first.” This points toward the frontend file-selection guard being reached, but without request/response evidence it does not prove whether the file selection event or upload request occurred.

## Validation contract from source

- The upload control is the file input in `frontend/src/pages/SignalAnalysis.tsx`. Its `accept` hint is `image/png,image/jpeg,image/webp,image/svg+xml`, and its `onChange` handler assigns the selected file to React state.
- The upload handler returns a “Select a CTG image file…” error if that state is empty. Otherwise it calls `api.uploadSignal`.
- The API client sends the file as `FormData`. For non-2xx responses it reads the JSON `detail` and throws an `ApiError` whose message is that detail.
- `SignalAnalysis.tsx` catches the upload error and renders its message in the page.
- The backend reads the file bytes and calls `validate_upload`. It detects PNG, JPEG, WebP, and SVG signatures/content. It does not trust the filename or declared MIME type. Unsupported content returns HTTP 400 with a JSON `detail`; valid content is stored using a server-generated name and content type inferred from the bytes.
- The HTML `accept` attribute is a file-picker hint, not the backend validation boundary.

## Isolated backend probe

Backend probes used a new Stage 24 disposable database and upload directory outside the project:

- Database: `C:\Users\samik\AppData\Local\MaternaSense\stage24-diagnostic\maternasense_stage24.db`
- Upload directory: `C:\Users\samik\AppData\Local\MaternaSense\stage24-diagnostic\uploads`
- Initial counts: 10 patients, 20 observations, 10 alerts, 1 handover, 1 uploaded synthetic signal.
- Incident fingerprint patient `MS-PH1-AUDIT-001`: absent (count 0).
- Final read-only counts: 10 patients, 20 observations, 17 alerts, 1 handover, 2 uploaded signals. Alerts changed during runtime processing; the upload probes did not directly modify alert rows. This count change does not affect the upload validation result.
- Final Stage 24 database SHA-256: `2414C16CAB3ECC55811C2BF54DC9A208DBD6C7791F7063B9F8F6B6464F5B2581`

Direct HTTP results against `http://127.0.0.1:8000/api/v1/signals/upload`:

| Input | Result | Response/persistence evidence |
|---|---|---|
| Plain text bytes named `notes.png`, declared `image/png` | Rejected, HTTP 400 | `{"detail":"Unsupported or unrecognised file. Supported image formats: PNG, JPEG, WebP, SVG. (The file content was inspected; the file name and declared type are not trusted.)"}` No corresponding signal row or stored upload was present. |
| Valid PNG bytes named `valid.png`, declared `text/plain` | Accepted, HTTP 201 | Response identified `content_type: image/png`, returned a signal ID, and reported 1,819 bytes. Read-only database query found the corresponding row; the server-generated PNG was present in the Stage 24 upload directory. |
| Plain text bytes named `notes.txt`, declared `text/plain` | Rejected, HTTP 400 | Same unsupported-content response. No corresponding signal row or stored upload was present. |

These direct requests verify that backend validation is based on content rather than extension or declared MIME type, and that rejected content is not persisted. A valid PNG with a misleading MIME type is accepted and normalized to `image/png`, as intended by the inspected backend contract.

## Browser and network evidence

The Stage 24 backend health endpoint returned status `ok` with a connected database and 10 patients. The direct HTTP responses above were captured, but they were produced by `curl`, not by the browser UI.

The Stage 23 report's accessible snapshot showed the file-selection prompt after the failed assertion. The Stage 24 browser interaction was not performed because permission was denied. Therefore:

- Whether Stage 23's browser file input actually dispatched a change event is unverified.
- Whether a browser-originated POST was issued is unverified.
- Browser request payload, response, console output, and a fresh live rendered error are unavailable.
- Frontend display behavior is supported by source inspection but was not independently exercised in Stage 24.

## Protected-state hashes and evidence

- Stage 20 database SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 22 backup SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Hashes match the Stage 23 report and each other.
- The six existing Stage 23 evidence screenshots retained their recorded SHA-256 hashes during this diagnostic. No screenshot was captured or overwritten for Stage 24.
- No request was made to either Stage 20 or Stage 22 database.

## Root-cause classification and next action

**Backend validation defect: not identified.** Direct probes show correct rejection of text content under both `.png` and `.txt` names, and acceptance of a real PNG with a misleading MIME type.

**E2E interaction versus frontend feedback: unresolved.** The Stage 23 snapshot's file-selection prompt is consistent with the E2E interaction failing to put a file into the component's React state, before the backend request. However, Stage 24 could not verify that interpretation in a live browser. The test expectation itself matches the backend's rejection wording; there is no evidence that the wording is the defect.

Recommended minimal next action: with browser permission, run a focused UI-only check in a new disposable environment that records (1) the file input's selected filename after `set_input_files`, (2) whether the upload POST is issued, (3) its status and JSON detail, and (4) the rendered frontend error. Do not rerun the full E2E workflow until this interaction is isolated. If no POST occurs, correct only the E2E file-selection/submit interaction. If HTTP 400 occurs but the UI text is absent, investigate frontend error rendering. No source correction is recommended from the backend evidence in this diagnostic.

## Limitations

- Browser-level upload behavior could not be observed because the requested browser action was denied.
- No frontend or backend regression suite was rerun; the narrow backend HTTP probes exercised the three upload cases directly.
- The result does not establish a complete E2E pass and does not remove Stage 23's blocker.
- No clinical validity or medical-device readiness claim is made.

Diagnostic Uvicorn and Vite processes were stopped. The Stage 24 disposable database and upload evidence remain outside the project for review.
