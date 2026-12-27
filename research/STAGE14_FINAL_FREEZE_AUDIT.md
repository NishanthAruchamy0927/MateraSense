# Stage 14: Final Freeze Audit

Audit date: 2026-12-14

## 1. Scope and preservation

This audit is read-only. No source code, tests, experiment scripts, raw results, analysis scripts, figures, databases, incident evidence, dependency manifests, lockfiles, verified ZIP, release manifest, or manuscript draft was modified. No extraction was performed over the existing release directory. The ZIP was opened and inspected as an archive only.

## 2. Git scope verification

The Git repository root visible to the workspace is `C:\Users\samik`. The scoped release directory `Downloads/MaternaSense_AI_Research_Release/` is entirely untracked. A tracked-file diff and staged-file diff for that scope returned no named tracked changes, because the extracted release is outside the repository's tracked baseline.

Consequently, Git cannot independently prove the exact Stage 13 tracked-file scope from a baseline. The preserved Stage 13 correction log identifies four permitted existing files plus one new correction log:

- `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- `research/FINAL_SUBMISSION_CHECKLIST.md`
- `experiments/EXPERIMENT_PROTOCOL.md`
- `experiments/EXPERIMENT_RESULTS.md`
- New: `research/STAGE13_CORRECTION_LOG.md`

The working-copy/manifest comparison also found 16 extracted-file mismatches: 14 E2E screenshot files plus the current `experiments/EXPERIMENT_PROTOCOL.md` and `experiments/EXPERIMENT_RESULTS.md`. The protocol and results mismatches are consistent with the permitted Stage 13 text edits. The 14 screenshot mismatches are additional pre-existing or independently unexplained extracted-working-copy discrepancies; the screenshot contents were not altered by Stage 14 and require author confirmation.

No staged entries were detected. No tracked diff was available for the release directory.

## 3. Stage 13 consistency verification

Verified in the current permitted files:

- Experiment E states 1560 generated and retained vectors. It states that 1800 is an upper bound, not the executed sample size.
- 49,920 is identified as path comparisons, not independent vector observations.
- Experiment A identifies seven properties across the same ten fresh Chromium profiles.
- Experiment H identifies 30,000 readbacks across three repeated 10,000-operation runs and retains the IndexedDB power-loss/quota limitations.
- SIGKILL results remain separated by `baseline`, `patched_olddeps`, and `patched_newdeps`; rule-of-three wording is illustrative and qualified by the clustered/eight-trial structure.
- Experiment G remains descriptive, with three repeats per cell and no significance claim.
- Idempotency wording in the final manuscript is narrowed to one server-side record per unique operation in the evaluated retry/fault scenarios, rather than distributed exactly-once delivery.
- References [1], [8], [9], and [10] are consistent with the supplied verified bibliography information in the final manuscript and checklist.
- The unsupported 80-repetition claim is absent from the current candidate summary and explicitly disclaimed in Stage 13. Historical reports retain their original text and were not rewritten.

## 4. Candidate artifact integrity

### 4.1 Candidate manuscript

- Path: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- Size: 28,938 bytes
- Timestamp: 2026-12-14 04:32:44.0481341 UTC
- SHA-256: `F563BF6F24890B800D1CA1B72AA1110BEAA0D98BFA9AEF1F915ECFE5093B80BE`

### 4.2 Verified release ZIP

- Path: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip`
- Size: 3,306,440 bytes
- Timestamp: 2026-12-13 14:12:45.5517304 UTC
- Current SHA-256: `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- Recorded SHA-256: `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- Result: **MATCH**
- ZIP readability: verified by opening the archive and reading all 274 entries. It was not extracted over the existing release directory.

### 4.3 Exact extracted release manifest

- Path: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\RELEASE_MANIFEST.md`
- Size: 33,884 bytes
- Timestamp: 2026-12-13 14:28:21.2225697 UTC
- Current SHA-256: `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`
- Recorded SHA-256: `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`
- Result: **MATCH**

### 4.4 ZIP-to-manifest integrity

The exact manifest stored in the ZIP has 273 listed files. Read-only ZIP comparison found:

- Missing entries: 0
- Size mismatches: 0
- SHA-256 mismatches: 0

The verified ZIP and its standalone manifest hash are internally consistent. They do not contain the later Stage 11, Stage 12, Stage 13, or final-reviewed manuscript work.

### 4.5 Extracted working-copy/manifest integrity

The extracted working copy contains 16 manifest mismatches:

- 14 E2E screenshot files under `e2e/screenshots/`:
  - `01_overview_online.png`
  - `02_labour_care_guide.png`
  - `03_research_panel.png`
  - `04_alert_detail.png`
  - `05_handover.png`
  - `06_signal.png`
  - `07_offline_overview.png`
  - `08_offline_queued.png`
  - `09_offline_handover.png`
  - `10_offline_queue.png`
  - `11_synced.png`
  - `11a_review_warning.png`
  - `12_conflict.png`
  - `13_settings.png`
- `experiments/EXPERIMENT_PROTOCOL.md`
- `experiments/EXPERIMENT_RESULTS.md`

The two experiment-document mismatches are permitted Stage 13 edits. The screenshots were not modified by Stage 13 or Stage 14 and require author confirmation before the extracted working copy is treated as cryptographically identical to the verified ZIP.

## 5. Reference [11] status

Reference [11] is a technical-documentation citation, not an academic author article:

- Candidate title: `Design Guidelines for Offline & Sync` / `Design Guidelines for Offline and Sync`.
- Corporate author: Google.
- Publication or proceedings name: Open Health Stack documentation.
- Stable URL in the manuscript and checklist: `https://developers.google.com/open-health-stack/design/offline-sync-guideline`
- Access date in the manuscript: 2026-12-13.
- DOI: not established and not asserted.
- Year: not established by the available project evidence.
- Volume, issue, and page/article number: not applicable if this remains a web document, but no official bibliographic page/date metadata was retained.

The URL was verified as reachable and its page identifies offline app and sync-design guidance. The exact publication year and formal author metadata remain unresolved. Reference [11] should remain explicitly marked as technical documentation and should not be presented as a journal/conference DOI-backed citation.

## 6. Independent-review package inventory

| Item | Exact path | Exists | Included in verified ZIP | Known limitation |
|---|---|---|---|---|
| Final reviewed manuscript | `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` | Yes | No | New post-ZIP Stage 13 candidate; SHA recorded in this audit. |
| Experiment protocol | `experiments/EXPERIMENT_PROTOCOL.md` | Yes | Yes | ZIP contains pre-Stage-13 version; extracted working copy has Stage 13 text changes. |
| Experiment results | `experiments/EXPERIMENT_RESULTS.md` | Yes | Yes | ZIP contains pre-Stage-13 version; extracted working copy has Stage 13 text changes. |
| Raw results | `experiments/raw_results/` | Yes | Yes, per manifest | 24 raw JSON files, including A, B/I, C/D, E, F, G, H. |
| Analysis scripts | `experiments/analysis/` | Yes | Yes, per manifest | Generated summaries are also present. |
| Experiment scripts | `experiments/scripts/` | Yes | Yes, per manifest | Do not run or regenerate evidence during external review prep. |
| Backend/frontend source snapshot | `backend/`, `frontend/`, `experiments/baseline_root/` | Yes | Yes, per manifest | Release snapshot only; no independent source baseline beyond this package. |
| Independent technical review | `research/INDEPENDENT_TECHNICAL_REVIEW.md` | Yes | No | Important: this was produced in the post-ZIP documentation workflow and was not generated by an independent reviewer. |
| Stage 11 reconciliation | `research/STAGE11_REVIEW_RECONCILIATION.md` | Yes | No | Post-ZIP self-review/reconciliation artifact. |
| Stage 12 audit | `research/STAGE12_FINAL_EVIDENCE_AUDIT.md` | Yes | No | Post-ZIP evidence audit artifact. |
| Stage 13 correction log | `research/STAGE13_CORRECTION_LOG.md` | Yes | No | Post-ZIP correction record. |
| Final submission checklist | `research/FINAL_SUBMISSION_CHECKLIST.md` | Yes | No | Post-ZIP and author-dependent blockers remain. |
| Release manifest | `RELEASE_MANIFEST.md` | Yes | Yes | Standalone hash matches the recorded value. |
| Verified release ZIP | `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip` | Yes | The ZIP is the package itself | ZIP hash matches; ZIP differs from the extracted post-Stage-13 candidate set. |

## 7. Outstanding blockers

### Review and submission blockers

- Genuine independent technical review remains pending.
- Independent replication of transaction/concurrency/SIGKILL evidence remains pending.
- Author names, affiliations, corresponding author, institutional details, funding, and conflicts remain outstanding.
- Target venue and venue-specific format, bibliography, table/figure, and submission requirements remain unresolved.
- Ethics approval and data-governance statements must only be completed if they exist; none should be inferred.
- Reference [11] year and formal bibliographic metadata are unresolved.
- Reference [11] access date is present, but formal publication metadata should be externally confirmed.
- Windows/Python 3.11 compatibility remains unverified.
- Real power-loss, storage-quota, multi-tab, multi-device, multi-process, and non-Chromium evidence remains unavailable.
- Experiment E backend dependency attribution remains unresolved.
- The unsupported 80-concurrency-repetition claim remains only in historical reports and must not be reintroduced.

### Artifact blockers

- The extracted working copy differs from the verified ZIP in 14 screenshot files plus Stage 13 edits to protocol/results.
- Later Stage 11–13 research documents and the final reviewed manuscript are not included in the verified ZIP.
- A clean external-review package would need to preserve an explicit note that the ZIP is the frozen release baseline and later working-copy documents are post-ZIP evidence artifacts.

## 8. Final freeze status

**FREEZE VERIFIED WITH LIMITATIONS**

The verified ZIP and standalone release manifest hashes match their recorded values, and the ZIP's internal manifest is internally consistent. The extracted working copy is not cryptographically identical to the ZIP because of later text edits and unexplained screenshot differences. External review can proceed against a clearly identified freeze baseline, but the reviewer package must document that the final manuscript and Stage 11–13 artifacts are post-ZIP working documents.