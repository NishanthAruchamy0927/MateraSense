# Stage 25 — Independent Research Submission Readiness Audit

**Audit date:** 2026-12-14  
**Overall status:** **SUBMISSION REQUIRES MAJOR CORRECTIONS**  
**Scope:** Read-only audit. No application, experiment, manuscript, release, database, or prior-evidence files were changed. This report is the only file created for Stage 25.

## Executive summary

The current manuscript is unusually explicit about its scope: this is a synthetic-data software case study, not a clinical evaluation, validated clinical system, or medical device. Its central reliability results are materially consistent with the raw experiment files and the analysis summaries. The experimental protocol describes the fault models, seeds, environment, trial counts, and important limitations. The Stage 24 report records a complete 54/54 synthetic browser E2E run with exit code 0, and the final-run database fingerprint and screenshots agree with that report.

The submission package is not yet a coherent, submission-ready snapshot:

1. The [verified release ZIP](../../../MaternaSense_AI_Research_Release_final.zip) contains [IEEE_MANUSCRIPT_DRAFT.md](./IEEE_MANUSCRIPT_DRAFT.md), but not the current [final-reviewed manuscript](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), [revised manuscript](./IEEE_MANUSCRIPT_REVISED.md), or [submission checklist](./FINAL_SUBMISSION_CHECKLIST.md). The manuscript being audited therefore is not the manuscript in the verified ZIP.
2. The current working tree and the ZIP do not contain the same tested application: six frontend source files and the E2E test file differ from their ZIP-manifest versions. Consequently, the Stage 24 54/54 result does not establish that the exact source in the immutable ZIP passes that workflow.
3. Experiment reproduction instructions expressly overwrite shipped raw-result JSON. Reproduction is possible in principle, but the documented commands are not safe to run against the preserved evidence in place.
4. Submission metadata and process remain incomplete: author and affiliation placeholders, venue selection and formatting, independent technical review, and independent replication are still open.
5. Supporting documentation is stale or inconsistent: the reproducibility guide says 47/47 E2E checks, and the README’s “no measured median-latency cost” wording is broader than the mixed performance results.

No critical finding was identified. The appropriate status is **SUBMISSION REQUIRES MAJOR CORRECTIONS**, not a ready status based on software tests alone.

## Scope and audit methodology

The audit inspected the Stage 21–24 reports, the current manuscript and review/checklist material, protocol and reproduction documents, raw experiment JSON, analysis and figure-generation scripts, implementation paths relevant to atomic writes and synchronization, reference records, README/setup documentation, the verified ZIP and its manifest, and the Stage 21–24 evidence directories.

Checks included:

- Read-only SHA-256 comparison of the Stage 20 database, Stage 22 backup, verified ZIP, release manifest, Stage 24 run database, raw experiment outputs, scripts, analysis files, and figures.
- A read-only archive listing and comparison of manifest-listed file sizes/hashes.
- Independent aggregation of key raw experiment counts from the existing JSON artifacts, without running experiment or analysis scripts.
- Comparison of the final manuscript’s principal numbers and claims with raw results, result tables, protocol, and generated figure artifacts.
- Inspection of implementation paths for transactional boundaries, synchronization receipts, observations, generated events/alerts, and audit records.
- Bibliographic record review using the project’s existing reference verification record plus fresh publisher/DOI checks where retrieval was available.

No experiment, regression suite, or E2E workflow was rerun. Analysis scripts were not executed because their documented behavior writes generated artifacts and can overwrite shipped outputs. Wilson intervals were inspected in the included implementation and compared with the recorded results, but this audit did **not** independently recalculate every interval. The protected incident database was not opened. The Stage 21 and Stage 23 image folders were inventoried but not independently rehashed image-by-image in this audit.

### Evidence inventory

| Evidence | Audited artifact | Outcome / scope |
|---|---|---|
| Current manuscript | [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md) | Reviewed as the current candidate; author and venue fields remain placeholders. |
| Prior review and checklist | [INDEPENDENT_RESEARCH_REVIEW.md](../reports/INDEPENDENT_RESEARCH_REVIEW.md), [INDEPENDENT_TECHNICAL_REVIEW.md](../reports/INDEPENDENT_TECHNICAL_REVIEW.md), [FINAL_SUBMISSION_CHECKLIST.md](./FINAL_SUBMISSION_CHECKLIST.md) | Both “independent” review files disclose that they are same-agent self-reviews. The checklist has open author, venue, review, replication, and evidence-version items. |
| Stage reports | [Stage 24](./STAGE24_FINAL_E2E_COMPLETION_REPORT.md), [Stage 23 recovery](./STAGE23_RECOVERY_AUDIT_REPORT.md), [Stage 23 readiness](./STAGE23_FINAL_DEMO_READINESS_REPORT.md), [Stage 22](./STAGE22_DATA_INTEGRITY_AND_EVIDENCE_RECONCILIATION_REPORT.md), [Stage 21 correction](./STAGE21_REPORT_CORRECTION.md), [Stage 21 populated demo](./STAGE21_POPULATED_DEMO_VERIFICATION_REPORT.md) | Read as historical records. Stage 23’s blocked run and inconclusive original upload cause remain preserved; Stage 24 reports a later successful flow. |
| Experimental design and results | [EXPERIMENT_PROTOCOL.md](../experiments/EXPERIMENT_PROTOCOL.md), [EXPERIMENT_RESULTS.md](../experiments/EXPERIMENT_RESULTS.md), [EXPERIMENT_REPRODUCTION.md](../EXPERIMENT_REPRODUCTION.md), [REPRODUCIBILITY_GUIDE.md](./REPRODUCIBILITY_GUIDE.md) | Protocol and outputs inspected. Reproduction instructions have destructive output behavior and stale E2E count. |
| Raw data and generation | [`experiments/raw_results/`](../experiments/raw_results/), [`experiments/scripts/`](../experiments/scripts/), [`experiments/analysis/`](../experiments/analysis/) | 24 raw files, 12 script files, and 10 analysis files in these folders match their release-manifest hashes. Scripts were not run. |
| Figures | [`figures/`](./figures/) and [`make_figures.py`](../experiments/analysis/make_figures.py) | Nine current figure files exist and match release-manifest hashes. No missing manuscript figure path was identified. |
| Application and test sources | [`backend/app/`](../backend/app/), [`frontend/src/`](../frontend/src/), [`backend/tests/`](../backend/tests/), [`e2e/e2e_workflow.py`](../e2e/e2e_workflow.py) | Backend application source and backend tests match manifest-listed versions; six frontend source files and the current E2E script do not. |
| Release package | External [verified release ZIP](../../../MaternaSense_AI_Research_Release_final.zip) and root [RELEASE_MANIFEST.md](../RELEASE_MANIFEST.md) | ZIP and manifest hashes match the supplied expected values; all 273 manifest-listed archive entries matched their recorded sizes and hashes. |
| Evidence folders | [`stage21_populated_demo_evidence/`](./stage21_populated_demo_evidence/), [`stage23_final_demo_evidence/`](./stage23_final_demo_evidence/), [`stage24_final_demo_evidence/`](./stage24_final_demo_evidence/) | 44, 6, and 47 PNGs respectively were present; Stage 24 report records 15 screenshots for the final successful run and includes their hashes. |

## Repository state and preservation verification

### Git and working-tree provenance

Git resolves to `C:\Users\samik`, the home directory, rather than the project directory. The repository has no commits on its reported `master` branch and includes broad unrelated untracked content. It is therefore not a usable project-local version history or clean/dirty baseline. No Git mutation was made. This audit does not claim that Git proves the current project contents are clean or committed.

### Protected hashes

| Asset | Observed SHA-256 | Expected / recorded SHA-256 | Result |
|---|---|---|---|
| Stage 20 disposable database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |
| Stage 22 database backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | Same | MATCH |
| Release manifest | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | Same as recorded | MATCH |
| Stage 24 final run database | `1D05C32563898F3A80761E768EE96C23830B8ECC8383E80E21918F9519E3D182` | Stage 24 report, same | MATCH |

The protected incident database was not accessed. Its pre/post incident-fingerprint result is taken from the Stage 24 report, not independently rechecked here.

### ZIP contents and artifact consistency

The ZIP contains 274 entries: the manifest plus 273 listed project files. All 273 entries match the manifest’s recorded byte lengths and SHA-256 hashes. Current files in [`experiments/raw_results/`](../experiments/raw_results/) (24), [`experiments/scripts/`](../experiments/scripts/) (12), [`experiments/analysis/`](../experiments/analysis/) (10), and the nine files in [`figures/`](./figures/) match the ZIP manifest. This confirms those current artifacts remain byte-identical to the verified release snapshot.

The archive listing contained no `.venv`, `node_modules`, SQLite database, or obvious secret/credential-named file. The working directory does contain local Python cache files and development dependencies; these were not included in the ZIP. A cryptographic manifest match establishes archive integrity, not that the archive contains the latest candidate manuscript or the application revision exercised in Stage 24.

### Application and test version differences

Current frontend source hashes differ from the ZIP manifest for these six files:

| File | Current working-tree SHA-256 | ZIP-manifest SHA-256 |
|---|---|---|
| [`frontend/src/index.css`](../frontend/src/index.css) | `9971fc5dfbdc802787081b263bb6bc7dd79774ffed8559583e554bc362857d25` | `8cd01b617c86eca857f93b357c667631e2c487c08cf8d2c2577a77afd08b6583` |
| [`frontend/src/layouts/AppLayout.tsx`](../frontend/src/layouts/AppLayout.tsx) | `7ee214cf7a4dc994d4487ff286cdea37d2b4f98a6a40fec04f1c79acee4110b4` | `8d511e129cb1a9538a425bf277e88618fdbe8677668402d904809fd388152076` |
| [`frontend/src/pages/LabourCareGuide.tsx`](../frontend/src/pages/LabourCareGuide.tsx) | `dba6ed9d7937a223ffc9df6c7f91a6353fd282530e59bd5b1fdbba723c3ce1f6` | `b4928034ac9b6cfbfd90c5b23598159774ebf8cde91eec58c842b0f28fb9077d` |
| [`frontend/src/pages/OverviewDashboard.tsx`](../frontend/src/pages/OverviewDashboard.tsx) | `fd48864dcdef1d7d237b4e83ef841b0e6ef6883557af1d0d78f32cae63d1c2e0` | `a7fd6cd61691cc85ae1e898d710f2f4c493fda76bba54adc683a587318a733a5` |
| [`frontend/src/pages/PatientDetails.tsx`](../frontend/src/pages/PatientDetails.tsx) | `55f30f40833f55bf54532d178b81bfad1c584af0fe4a7baeb5ce927d1c62ce4b` | `e4703d55efa7ea360189ffa427471710ea6d739d18c8859c6d5b2ad6b5c7c17a` |
| [`frontend/src/pages/PatientRegistry.tsx`](../frontend/src/pages/PatientRegistry.tsx) | `a3c60ba5390eef73dea92e147892c043dc43c7531ba2ab89cb8d52502328bd2f` | `aacef60b4aee82d6e3159fb7c9b86a79db8a3b41a09a5bd13c9c28cc451737a7` |

The current [E2E workflow](../e2e/e2e_workflow.py) SHA-256 is `53a6933b9fa067f5538c19f36a143a4ed1e20ebb1589639821afa9ed02d83bca`; its ZIP-manifest SHA-256 is `a9b151d8b4606775c99031160cb08f32a057d0f59c5abdc4d4bdf5f216306e87`. The Stage 24 report identifies the changes made during that stage as test-only, but the archive contains an older test script and the six frontend files above do not match the final working tree. The Stage 24 result therefore validates the working-tree combination used in that run, not byte-for-byte the application and test files in the immutable ZIP.

## Manuscript and evidence consistency

### Principal numerical results

The following principal results in the abstract, results, and Table I were independently checked against the raw JSON aggregation and the stored result tables in [EXPERIMENT_RESULTS.md](../experiments/EXPERIMENT_RESULTS.md):

| Result | Manuscript claim | Raw/result evidence | Audit finding |
|---|---|---|---|
| Audit-write injection, baseline | 627 unaudited rows of 3,000 requests/committed rows (20.9%) | Baseline raw output: 627 unaudited rows; reported Wilson interval 19.48–22.39% | Consistent. |
| Audit-write injection, patched | 0 unaudited rows among 2,373 committed rows; 627 injected cases do not commit | Patched raw output: 2,373 committed rows, zero without audit | Consistent. |
| Receipt-phase injection | Baseline 1,777 rows for 1,500 operations; 277 excess, 105 unacknowledged, 382 rows without receipt; patched 1,500, zero excess/unacknowledged | Raw/result table matches all listed counts | Consistent. |
| Concurrent replay | Baseline 1,024 rows for 200 operations (824 excess); patched 200 rows | Raw/result table matches | Consistent. |
| Real SIGKILL | Baseline 17 excess rows/3,200 operations, 55 kills; patched-old-dependency 0/3,200, 41 kills; patched-new-dependency 0/3,200, 51 kills | Raw/result table matches; all reported SQLite integrity/FK checks clean | Consistent; configurations and kill counts are correctly kept separate. |
| Offline browser experiment A | Seven properties each 10/10 over the same ten fresh Chromium profiles | Raw/result table lists each property as 10/10 with individual Wilson intervals [0.722, 1.000] | Consistent; these are repeated properties over the same ten profiles, not seven independent samples. |
| Timestamp experiment E | 1,560 vectors, 49,920 path comparisons, zero mismatches | Raw/result table matches; 10 ambiguous fall-back cases | Consistent. The manuscript correctly states comparisons are not independent vector observations and the frontend used Node/ICU, not Chromium. |
| Correction/failure experiment F | 750 originals, 300 invalid requests with no new rows, 500 corrections, no dangling targets or FK violations per configuration | Raw/result table matches for baseline and patched-old-dependency | Consistent. |
| Browser outbox experiment H | Readbacks: 300/300, 3,000/3,000, 15,000/15,000, 30,000/30,000; median `getAll`: 5.9, 54.5, 305.7, 594.9 ms | Raw/result table matches | Consistent; the manuscript identifies only three repeats and does not infer a general performance benefit. |

Experiment E backend configuration attribution remains unresolved in the raw metadata; the manuscript acknowledges this rather than assigning a configuration. The final manuscript also preserves the protocol’s limits on shared 1-vCPU execution, synthetic faults, relaxed IndexedDB durability, missing real power-loss/quota tests, and untested multi-tab/multi-device behavior.

The reported experiment tables say they are generated from raw files by analysis scripts. The manuscript’s principal summary table is manually integrated rather than mechanically linked to those scripts. Its audited values agree, but a future data change could make the manuscript table stale unless the final build/check process verifies that link.

### Figures and tables

All nine files under [`figures/`](./figures/) exist, are included in the release manifest, and match the ZIP hashes. The figures generated by [`make_figures.py`](../experiments/analysis/make_figures.py) are consistent with the included summaries and manuscript descriptions. Schematic architecture/workflow figures are not experimental measurements. No absent figure or broken manuscript figure reference was found.

The table/figure generation commands write outputs; the included instructions do not provide a separate output directory or non-overwrite mode. This is a reproducibility and preservation risk, not evidence that the present figures are wrong.

### Software reliability claims

Source inspection found transactional boundaries in [unit_of_work.py](../backend/app/core/unit_of_work.py), [sync_service.py](../backend/app/services/sync_service.py), and [observation_service.py](../backend/app/services/observation_service.py). The reviewed paths coordinate mutations with related records and roll back when exceptions propagate. Receipt uniqueness and integrity-error handling support idempotency in the synchronization path. The fault-injection and live-process-kill experiments provide evidence for those paths in this application and tested environment.

These are scoped findings, not a proof of an application-wide guarantee for every mutation path, database engine, browser, or deployment. The final manuscript generally describes the tested implementation and limitations appropriately. It explicitly distinguishes self-declared actor information from authenticated identity and ordinary audit rows from cryptographically tamper-evident logging. Claims should remain limited to the tested routes and workloads.

Stage 24’s report records a complete 54/54 E2E run, exit code 0, with isolated synthetic database/upload paths and detailed request/response/database/timeline and upload checks. The report also records 56 frontend tests, TypeScript validation, a production build, and 183 backend tests. These are reported results, not tests rerun for this audit. The successful browser evidence supports the local synthetic demonstration only; it does not establish the clinical or deployment claims that the manuscript expressly disclaims.

## Experimental reproducibility and statistical review

### Reproducibility

The protocol documents configuration labels, seeds, machine/software environment, trial counts, raw artifact names, test definitions, and expected limitations. The current raw files and their analysis scripts are retained, and this audit found those files byte-identical to the verified release manifest. This supports **reproducible with documented limitations**: the shipped evidence can be inspected and the described experiments can in principle be regenerated in a compatible environment.

Independent regeneration was **not performed**. Reproduction is not safe against the existing evidence layout as documented: [EXPERIMENT_REPRODUCTION.md](../EXPERIMENT_REPRODUCTION.md), line 11, states that each command writes raw JSON into [`experiments/raw_results/`](../experiments/raw_results/) and overwrites shipped files. Analysis scripts also overwrite summaries, and [`make_figures.py`](../experiments/analysis/make_figures.py) overwrites figure PNGs. No opt-in destination, backup step, or immutable-results guard is documented. This is a major reproducibility-control issue.

Some individual experiment configuration attribution is constrained by raw metadata. The manuscript and protocol explicitly identify the unresolved backend variant for experiment E and avoid inferring it. These limits reduce provenance precision but do not invalidate the measured path comparisons.

### Statistical review

- The protocol specifies Wilson score intervals for proportions and a rule-of-three upper bound for zero events. The included `wilson` implementation and analysis call sites were inspected; reported values align with the raw counts and result tables. This audit did not independently recompute all interval endpoints.
- Experiments are descriptive reliability tests. The protocol and manuscript make no significance claim and do not report inferential p-values. No multiple-comparison correction is used. Because no family-level hypothesis test is claimed, this is not itself a statistical error; the seven experiment-A intervals are per-property intervals, not a simultaneous confidence statement.
- Experiment A has only ten profiles; 10/10 successes still yield a lower 95% Wilson bound of about 72.2%. The manuscript reports this interval and does not generalize it into a broad reliability rate.
- Experiment E’s 49,920 path comparisons are not independent observations. The manuscript and result table state this, avoiding an inflated sample-size interpretation.
- Performance experiment G has only three repeats per cell on one shared CPU. The protocol appropriately reports no confidence interval or significance test for these cells. The README’s stronger latency wording is inconsistent and should be corrected before public submission.
- Real-kill experiments comprise eight trials per configuration and multiple kills within trials. The result text identifies the independence caveat and presents the rule-of-three values as illustrative rather than as an unconditional guarantee.

Overall, statistical presentation is adequate for a bounded, descriptive engineering case study, but it does not support general population reliability, clinical effect, or comparative performance claims.

## Technical claim and ethical-scope audit

The current [manuscript](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md) states that all data are synthetic and that the system is not clinically validated or a medical device. It disclaims diagnosis, prediction, patient safety/outcome claims, automated CTG interpretation, and WHO Labour Care Guide conformance (manuscript lines 3, 139–147). It also discloses self-declared actor information, no authentication evaluation, and no cryptographic tamper-evident audit (line 43 and lines 143–147).

The text’s offline, idempotency, audit, transaction, and crash-consistency claims are tied to the named experiments and caveats. They should not be generalized to multi-device or multi-tab behavior, real power-loss durability, real network conditions, production deployment, or real clinical workflows. The manuscript explicitly lists those as untested or future work.

The evidence reviewed supports the ethical-scope wording. No real patient or human-subject evidence was found in the cited experiment design or Stage 24 synthetic demonstration. This audit did not inspect the protected incident database and did not use clinical data.

## Reference verification table

The current bibliography in [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), lines 209–229, contains eleven entries. The table below distinguishes project-record verification from fresh independent retrieval. Crossref requests for some entries were rate-limited (HTTP 429); publisher pages for some others returned HTTP 403/406. Therefore “verified” does not mean every publisher page was freshly retrieved during this audit.

| Ref. | Audit classification | Audit note |
|---|---|---|
| [1] | PARTIALLY VERIFIED | The project reference record supports author/title/journal/DOI metadata. The current checklist says article 31 was verified, while the older reference report says article number was not required for DOI verification and should be added if present. Publisher retrieval returned HTTP 406 in this audit; reconcile the record and cite the article number consistently. |
| [2] | VERIFIED | Project Crossref record and the official Frontiers article endpoint support the title, journal, year/volume, and DOI. The official page describes the scoping review. |
| [3] | VERIFIED | Project record and DOI/Crossref checks support title, authors, journal, volume/issue, article number, year, and DOI. |
| [4] | VERIFIED | Project Crossref record supports title, author list, journal, year, and DOI. The current shortened “et al.” form is a venue-style choice, not evidence of incorrect metadata. |
| [5] | PARTIALLY VERIFIED | Project Crossref record supports the title, journal, year, volume, issue, pages, and DOI. Fresh publisher access returned HTTP 403; confirm the final author-list convention against the target venue. |
| [6] | VERIFIED | Project Crossref record supports title, authors, journal, volume/issue, pages, and DOI; the online-publication year versus issue year should follow target-venue style. |
| [7] | VERIFIED | Project ACM/Crossref record supports title, authors, proceedings, pages, year, and DOI. |
| [8] | PARTIALLY VERIFIED | The official CIDR PDF URL resolves and the prior checklist marks title, author, proceedings, and pages verified. The older reference report says conference metadata only and asks for a stable proceedings location/page recheck. No DOI is asserted. Keep this discrepancy resolved in a single verification record. |
| [9] | VERIFIED | Project Crossref/Springer record and the current checklist support title, authors, LNCS volume, pages, venue, year, and DOI. Fresh Springer retrieval returned HTTP 406. |
| [10] | PARTIALLY VERIFIED | The official USENIX record was retrieved and supports the title; the checklist marks fuller conference/location/page metadata verified, while the earlier reference report calls the publisher metadata partially verified. Reconcile those records and retain the official source URL. |
| [11] | PARTIALLY VERIFIED | The Google Open Health Stack documentation endpoint is accessible and supports practitioner guidance on offline/synchronization design, not peer-reviewed clinical or efficacy evidence. The checklist still asks for final access-date/stable-URL confirmation. |

No definite incorrect bibliographic metadata was established in this audit. No reference was classified `CLAIM SUPPORT NOT ESTABLISHED`; however, the manuscript appropriately scopes claims about the literature as a limited search rather than a proof that no prior work exists. The target venue is not selected, so final IEEE-specific style and whether author lists should be shortened remain unresolved.

## Submission artifact audit

### Candidate and package mismatch

The [verified ZIP](../../../MaternaSense_AI_Research_Release_final.zip) contains [IEEE_MANUSCRIPT_DRAFT.md](./IEEE_MANUSCRIPT_DRAFT.md), but does not contain the current [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), [IEEE_MANUSCRIPT_REVISED.md](./IEEE_MANUSCRIPT_REVISED.md), or [FINAL_SUBMISSION_CHECKLIST.md](./FINAL_SUBMISSION_CHECKLIST.md). The ZIP itself is intact and its manifest is accurate; the issue is package content/version selection. The final-reviewed manuscript therefore cannot be treated as the manuscript supplied by that verified release archive.

The six frontend file hash differences and E2E script difference are listed in the preservation section. Together with the absent final manuscript, these mean that the Stage 24 report, current manuscript, current working source, and verified release ZIP are not one byte-consistent submission snapshot.

### Missing and stale supporting material

- The checklist is present in the working tree but absent from the ZIP. Its open items include author names/order/affiliations/corresponding author, funding/conflicts, target venue and formatting, independent technical review, independent replication, and evidence-version agreement.
- [REPRODUCIBILITY_GUIDE.md](./REPRODUCIBILITY_GUIDE.md), line 22, states that the E2E expectation is 47/47. The later [Stage 24 report](./STAGE24_FINAL_E2E_COMPLETION_REPORT.md), lines 7–9 and 74, reports 54/54. This is stale validation guidance.
- [README.md](../README.md), line 16, says “no measured median-latency cost.” Experiment G includes a 4-concurrent read-list median of 52.2 ms for `patched_olddeps` versus 49.4 ms baseline, and 51.3 ms for `patched_newdeps`; other results are mixed. The manuscript correctly says results are mixed and claims no general latency improvement. README wording should not imply no observed cost.
- The current manuscript is a Markdown working manuscript, explicitly not peer reviewed and still awaiting venue-specific formatting. No final venue-formatted manuscript is identified in the ZIP.
- The release archive contains experiment raw data, scripts, analysis, and figures; the data/figure inventory above found no missing manuscript figure. No separate supplementary package was identified as a required but absent item.
- The project’s two “independent” review reports explicitly describe same-agent self-review. They are useful adversarial checks but do not satisfy independent review.
- No LICENSE file was found in the project root or archive. The current manuscript’s wording does not make an explicit open-source license claim; avoid describing the software as open-source or freely reusable until licensing is established.

## Findings by severity

### Critical

None identified.

### Major

**M-01 — No single final candidate/release snapshot.** The immutable ZIP contains the draft manuscript, not the current final-reviewed candidate or checklist. Six frontend files and the E2E workflow also differ from the ZIP manifest. The exact source tested in Stage 24 is therefore not proven to be the exact source in the verified archive.  
**Evidence:** [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), lines 1–3; [Stage 24 report](./STAGE24_FINAL_E2E_COMPLETION_REPORT.md), lines 7–9 and 52–74; [RELEASE_MANIFEST.md](../RELEASE_MANIFEST.md); hash comparison table above.

**M-02 — Reproduction commands can overwrite the preserved raw evidence.** The reproduction instructions direct runs to the shipped `experiments/raw_results/` files and explicitly warn they are overwritten. Figure and summary regeneration also overwrites outputs.  
**Evidence:** [EXPERIMENT_REPRODUCTION.md](../EXPERIMENT_REPRODUCTION.md), line 11 and analysis command table; [`make_figures.py`](../experiments/analysis/make_figures.py); [EXPERIMENT_PROTOCOL.md](../experiments/EXPERIMENT_PROTOCOL.md), “Procedure and reproducibility.”

**M-03 — Author and submission process requirements remain open.** Author/affiliation/funding/conflict placeholders, venue selection/formatting, independent technical review, and independent replication remain unresolved in the candidate and checklist. These are incompatible with claiming formal submission readiness.  
**Evidence:** [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), line 3; [FINAL_SUBMISSION_CHECKLIST.md](./FINAL_SUBMISSION_CHECKLIST.md), “Author-dependent blockers,” “Venue-dependent blockers,” and “Independent-review and replication blockers.”

**M-04 — Stage 24 verification guidance is stale.** The guide expects 47/47, while the later reported workflow is 54/54. A reader following the guide cannot reproduce the documented final assertion count or know which E2E script version is intended.  
**Evidence:** [REPRODUCIBILITY_GUIDE.md](./REPRODUCIBILITY_GUIDE.md), line 22; [Stage 24 report](./STAGE24_FINAL_E2E_COMPLETION_REPORT.md), lines 7–9, 74, and 215.

### Minor

**m-01 — README latency summary overstates the performance result.** “No measured median-latency cost” is not a precise summary of mixed medians, including a higher concurrent read-list median for both patched variants. The final manuscript’s narrower wording is more accurate.  
**Evidence:** [README.md](../README.md), line 16; [EXPERIMENT_RESULTS.md](../experiments/EXPERIMENT_RESULTS.md), Experiment G table; [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](./IEEE_MANUSCRIPT_FINAL_REVIEWED.md), abstract and Experiment G discussion.

**m-02 — Reference verification records disagree for [1], [8], and [10].** The checklist marks the article number or conference metadata fully verified, while the earlier reference report describes some of those details as optional, incomplete, or partially verified. [5] and [11] also have final venue/access-date actions pending. No definite incorrect citation was proven, but one authoritative final verification record is needed.  
**Evidence:** [REFERENCE_VERIFICATION.md](./REFERENCE_VERIFICATION.md), “Reference status table”; [FINAL_SUBMISSION_CHECKLIST.md](./FINAL_SUBMISSION_CHECKLIST.md), “Bibliography status” and “Bibliography blockers.”

**m-03 — A target venue and license are not established.** Venue-specific citation/author formatting is therefore undecidable, and reuse rights are not specified. Do not imply the software is open-source or venue-ready without resolving these.

### Informational

**i-01 — Statistical scope is descriptive and appropriately caveated.** Small trial counts, shared hardware, non-independent comparisons, relaxed browser durability, and untested real power loss/quota/multi-device behavior constrain generalization. The manuscript and protocol disclose these limits; they are not evidence of a protocol violation.

**i-02 — E2E success is strong prototype evidence, not clinical or production validation.** Stage 24 documents isolation and 54 successful checks, but this is a local synthetic demo. The manuscript’s clinical and regulatory disclaimers are appropriate.

**i-03 — Git cannot establish project provenance here.** Git’s home-directory root and absent commits prevent a reliable project-specific history check; the release manifest and artifact hashes provide byte-level evidence for the ZIP but not a complete authorship/revision history.

## Assessment by dimension

| Dimension | Assessment | Basis |
|---|---|---|
| Manuscript consistency | **Mostly consistent; corrections needed in supporting documents** | Principal manuscript numbers agree with raw/result evidence. README has broader latency wording; the current manuscript is not the manuscript packaged in the ZIP. |
| Experimental reproducibility | **Reproducible with documented limitations, but unsafe to rerun in place** | Protocol, raw data, scripts, and outputs are retained and hash-consistent. Rerun commands overwrite shipped raw data and generated figures. No independent rerun was performed. |
| Statistical validity | **Adequate for descriptive engineering evidence only** | Correctly bounded claims and no significance claims; small samples and non-independent comparisons limit inference. Intervals were not all independently recalculated in this audit. |
| Technical claim accuracy | **Accurate when kept to tested paths and environment** | Transactional implementation and fault/crash evidence support scoped claims. It does not establish application-wide, cross-device, clinical, tamper-proof, or production guarantees. |
| Reference reliability | **Mostly supported; final verification pass required** | DOI-backed entries have project verification records; some external checks were blocked, and records conflict for [1], [8], and [10]. |
| Software verification evidence | **Reported strong local synthetic E2E evidence; archive/source alignment unresolved** | Stage 24 records 54/54 and regression results, but this audit did not rerun them and the ZIP contains older UI/test-file hashes. |
| Submission artifact completeness | **Incomplete** | Final-reviewed manuscript/checklist are absent from ZIP; author and venue placeholders remain; no final venue-formatted artifact identified. |
| Ethical and clinical-scope clarity | **Good** | Synthetic-only, non-clinical, non-device, and no diagnosis/prediction/safety/outcome claims are explicit. |

## Final readiness decision

**SUBMISSION REQUIRES MAJOR CORRECTIONS**

The experiments and manuscript support a carefully limited software-reliability case study. The decision is driven by submission-package and process deficiencies—not a demonstrated failure of the principal experiment counts or the Stage 24 synthetic E2E flow. Software tests passing is insufficient to establish submission readiness when the current manuscript is absent from the verified release, the tested source differs from the package, reproduction can overwrite evidence, and author/venue/review requirements remain open.

## Prioritized next actions

1. Establish one immutable submission snapshot: choose the authoritative manuscript and application revision, align the package with the source validated for Stage 24, and regenerate/verify a manifest only through an explicitly approved future release task.
2. Resolve author order, affiliations, corresponding author, funding/conflicts/ethics statements, target journal or conference, and venue-specific formatting; replace placeholders only with author-confirmed facts.
3. Make experiment and figure regeneration non-destructive before any reproduction attempt: direct all outputs to a new run directory or preserve the current files using a documented, verified copy-first workflow.
4. Update the stale 47/47 E2E guidance and reconcile the README performance summary with the reported mixed medians. Keep the historical Stage 23 failure and Stage 24 success clearly distinguished.
5. Complete a final reference check against authoritative publisher/proceedings records, reconcile [1], [8], and [10] verification notes, and confirm the access date and stable URL for [11].
6. Obtain genuinely independent technical/literature review and, if required for the intended venue, independent replication; preserve the exact source, environment, commands, outputs, and hashes for that work.

## Audit stop condition

No findings were fixed. No manuscript, source code, dependency, experiment output, protected database, ZIP, manifest, or prior evidence was modified. No experiment was rerun, no new ZIP was created, and no subsequent stage was started.
