# Stage 24A — Focused Browser Upload Validation Verification

Status: `BROWSER UPLOAD VERIFIED`

## Scope and environment

Read the complete `research/STAGE24_UPLOAD_VALIDATION_DIAGNOSTIC_REPORT.md` before testing. No application source, dependency manifest, existing report, experiment, verified ZIP, manifest, or existing evidence was modified. No Git operation was performed.

The browser tests used a newly created synthetic environment:

- Project: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Backend: `http://127.0.0.1:8000`
- Vite frontend: `http://127.0.0.1:5173`
- Disposable database: `C:\Users\samik\AppData\Local\MaternaSense\stage24a-browser\maternasense_stage24a.db`
- Upload directory: `C:\Users\samik\AppData\Local\MaternaSense\stage24a-browser\uploads`
- Fixture directory: `C:\Users\samik\AppData\Local\MaternaSense\stage24a-browser`
- The database was newly created and deterministically seeded for this stage. Neither Stage 20 nor Stage 22 database was used.
- Initial counts: 10 patients, 20 observations, 10 alerts, 1 handover, 1 seeded uploaded signal.
- Incident fingerprint patient `MS-PH1-AUDIT-001`: absent.

The backend health check returned `status=ok`, `database_connected=true`, and 10 patients. Services were stopped after testing; ports 8000 and 5173 were confirmed closed.

## Browser method and request evidence

Used a real Chromium session on `/signals`. For each selection, the browser file input's selected `File` name, MIME type and size were inspected, and the Upload button was clicked. The browser network events recorded the upload POST and its response; the visible page text was checked afterward.

Requests went to `http://127.0.0.1:5173/api/v1/signals/upload` through Vite's `/api` proxy to the Stage 24A backend. Each request used `multipart/form-data` with a browser-generated boundary. The Playwright request event did not expose a multipart request body (`postDataAvailable=false`); selected `File` metadata and the backend response are recorded instead. For accepted files, the API response echoes the submitted `original_filename` and returns the server-detected content type and byte count.

## Results

| Test | Browser-selected file | Request/response | Visible UI | Persistence |
|---|---|---|---|---|
| Text renamed `.png` | `notes.png`, `image/png`, 14 bytes | POST sent; HTTP 400. JSON detail: `Unsupported or unrecognised file. Supported image formats: PNG, JPEG, WebP, SVG. (The file content was inspected; the file name and declared type are not trusted.)` | Exact validation detail displayed below the upload form. | Signal count stayed at 1; no rejected upload record/file was created. |
| Unsupported `.txt` | `notes.txt`, `text/plain`, 24 bytes | POST sent; HTTP 400 with the same unsupported-content detail. | Exact validation detail displayed. | Signal count stayed at 1; no rejected upload record/file was created. |
| Valid PNG with misleading MIME/extension | PNG bytes named `valid-as-text.txt`, browser MIME `text/plain`, 1,952 bytes | POST sent; HTTP 201. Response `original_filename=valid-as-text.txt`, `content_type=image/png`, `file_size_bytes=1952`; signal ID `f31c276d-69f1-47d2-aa82-1616099102c4`. | Accepted and shown in Uploaded CTG Images. | One row and server-generated `.png` file created. |
| Valid PNG with matching MIME | `valid.png`, `image/png`, 1,952 bytes | POST sent; HTTP 201. Response `original_filename=valid.png`, `content_type=image/png`, `file_size_bytes=1952`; signal ID `38da23b5-11a9-4ac1-85ac-64ab667f5d85`. | Accepted and shown in Uploaded CTG Images. | One row and server-generated `.png` file created. |

Additionally reproduced the Stage 23 sequence in order: upload a valid PNG, then select and upload text bytes named `notes.png`, using the Stage 23-style broad button locator `get_by_role('button', {name:'Upload'}).first()`. The valid upload returned HTTP 201 (signal ID `35378585-1956-44a1-9956-b344a958a613`). The subsequent invalid upload returned HTTP 400, displayed the unsupported-content detail, and did not add another row. Thus, the valid-then-invalid order did not reproduce the Stage 23 failure.

In the focused sequence, input selection showed the expected filename, type and nonzero size; a `change` event was observed. For the valid-then-invalid replay, the browser selected `valid.png` (`image/png`, 1,952 bytes) and then `notes.png` (`image/png`, 14 bytes); both actions issued their corresponding POST. The diagnostic event listener had been attached more than once to the same input during that replay, so its numerical callback count is not interpreted as a count of distinct user selections.

## Console, response, and UI evidence

- Browser network responses: three HTTP 400 responses for the invalid text-content requests and three HTTP 201 responses for accepted PNG content (including the ordered replay).
- Browser console: three `Failed to load resource: the server responded with a status of 400 (Bad Request)` messages, corresponding to the expected rejected requests.
- Browser page errors: none observed.
- Invalid-file page state: the file input retained the selected `notes.png`; the validation detail was rendered visibly, and the “Select a CTG image file first” prompt was not shown.
- A browser screenshot of the live Signals page showed the selected `notes.png` and the full red validation message beneath the form. It was inspected transiently and was not saved over or alongside earlier evidence.

The browser request event API did not expose multipart bytes in this session. The response, file-input metadata, network status, and resulting persistence changes establish the tested behavior, but the raw multipart body itself was not archived.

## Record integrity and preservation checks

Final read-only Stage 24A database counts:

- Patients: 10 (unchanged)
- Observations: 20 (unchanged)
- Alerts: 10 (unchanged)
- Handovers: 1 (unchanged)
- Uploaded signals: 4 total — the seeded row plus three accepted valid-PNG uploads. Rejected files added no rows.
- Incident fingerprint patient: absent.

The three accepted upload records correspond to the API response IDs above. The malformed text files did not appear in the signal table or upload directory. No unrelated patient, observation, alert, or handover row changed during the upload tests.

Database hashes:

- Stage 24A database after service shutdown: `DF3076CBFFCA84EB0C056C259F75B55CE64E7F00D0243C16EF028A1785FB9A76`
- Stage 20 database: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 22 backup: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`

Stage 20 and Stage 22 hashes match their previously recorded values. Existing Stage 23 evidence was not changed; no new evidence file was written. The verified ZIP and manifest were not modified.

## Conclusion

The browser input selection triggers the frontend file state/change handling, the UI sends the multipart upload request, the backend rejects unsupported content with HTTP 400, and the frontend displays the backend validation detail. Rejected files do not create upload records. Valid PNG bytes are accepted whether the browser MIME and filename extension match the content or not; the backend identifies and stores them as PNG.

No application validation or frontend error-rendering defect was identified. The Stage 23 failed assertion was not reproduced in the focused browser test, including its valid-upload-then-invalid-upload sequence. Its original failure remains unexplained; the available evidence is insufficient to identify whether it was a transient test interaction/timing issue or another Stage 23 runtime condition. This focused verification does not claim the entire Stage 23 E2E suite passed.

No clinical validity or medical-device readiness claim is made.
