# Independent Technical Review: MaternaSense AI Research Manuscript

## 1. Overall verdict: PASS WITH MAJOR REVISIONS

The manuscript is technically credible for the narrow claim of a synthetic software fault-injection case study. Its principal empirical totals recompute consistently, and the implementation independently supports the central commit-transaction and idempotent-receipt conclusions. Submission should wait for minor reproducibility cleanup and formal reference verification, plus an independent replication. No implementation defect that invalidates the central concurrency or rollback claims was established in the inspected code and raw evidence.

## 2. Executive assessment

The central claim is that clinical mutation, receipt, generated state, and audit can be committed atomically on a single SQLite transaction, and that browser retry uses idempotent receipts to avoid reapplication after lost answers. The implementation verifies that model for the synchronisation path: `SyncReceipt.client_op_id` is the primary key, and `process_batch` adds the receipt, audit row, and mutation effects within `atomic(db)`. Concurrent losers of the receipt key roll back and return `duplicate`.

The evidence is consistent for Experiments A, C, D, F, G, and H, and the separate B/I configurations are consistent. Experiment E is internally consistent, but its backend dependency configuration is unresolved and the backend script has reproducibility metadata that should be aligned. The browser evidence does not establish physical IndexedDB durability or power-loss durability; the manuscript currently states these limits.

## 3. Critical findings

No critical finding was established.

No inspected implementation path demonstrated an applied synchronisation operation becoming duplicated while a receipt remained committed, and no receipt-less committed sync mutation was found in the patched raw data.

## 4. Major findings

| Severity | Manuscript section or claim | Evidence inspected | Why it matters | Recommended correction | Status |
|---|---|---|---|---|---|
| Major | Reference and literature section, [8]-[10]. | [LITERATURE_REVIEW.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/LITERATURE_REVIEW.md:48-56), [REFERENCE_VERIFICATION.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/REFERENCE_VERIFICATION.md:9-15), [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:223-227). | [8] page range, [9] conference metadata, and [10] official proceedings metadata were not independently verified to the same standard as the DOI-backed journal references. [10] is also the only entry that could not be conclusively tied to the official proceedings PDF in this review. | Complete a publisher/proceedings verification for [8], [9], and [10] before submission. Do not add or retain details that cannot be confirmed. | Partially verified |
| Major | Experiment E protocol and script metadata. | [exp_e_backend.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/exp_e_backend.py:16), [expE_frontend.experiment.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/expE_frontend.experiment.ts:1-26), [expE_backend.json](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/raw_results/expE_backend.json:1-8), [expE_vectors.json](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/raw_results/expE_vectors.json). | The script sets `N = 1800`, while the retained raw experiment reports and manuscript use 1560 vectors. The actual 1560 result can arise from 1200 random vectors plus 360 DST vectors, and the script's slice could become 1800 only if more DST transitions are found. The inconsistency should not be left implicit for exact reproducibility. | Set/verify the script so the generated vector count is explicitly 1560 and documented, or explain the 1800 upper-bound variable and 1560 accepted-vector result in the reproduction documentation. Preserve the backend configuration attribution as unresolved. | Partially verified |
| Major | “Real SIGKILL” inference and rule-of-three bounds. | [exp_bi_crash_recovery.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/exp_bi_crash_recovery.py:22-75), [expBI baseline/patched raw files](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/raw_results), [EXPERIMENT_PROTOCOL.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/EXPERIMENT_PROTOCOL.md:35-38). | Eight trials create clustered kill observations; kill counts are not independent Bernoulli events by raw trial. Rule-of-three values are therefore conditional bounds, not sampling-based rates. | Keep separate configuration denominators and the independence qualification. Consider explicitly reporting kills and trials in the abstract/Results, and do not describe 3/41 or 3/51 as a general rate. | Verified in revised manuscript; evidence limitation remains |
| Major | “Every mutation” claim can be interpreted too broadly. | [DATABASE_AND_AUDIT_INTEGRITY_REPORT.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/reports/DATABASE_AND_AUDIT_INTEGRITY_REPORT.md:7-15), [routers.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\api\routers.py:442-443), [sync_service.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\services\sync_service.py:160-220). | The audited implementation covers the named clinical mutation routes and synchronisation operations, but the paper's broad wording may be read as universal coverage across every mutation in the application. It does not establish a complete formal audit-all-writes theorem. | Preserve a scope qualifier such as “evaluated mutation routes and synchronisation operations.” Do not imply every database write or external-file write is included. | Partially verified |

## 5. Minor findings

| Severity | Manuscript section or claim | Evidence inspected | Why it matters | Recommended correction | Status |
|---|---|---|---|---|---|
| Minor | Abstract and Results: “No latency penalty.” | [EXPERIMENT_RESULTS.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/EXPERIMENT_RESULTS.md:127-150), [exp_g_perf.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/exp_g_perf.py:1-80). | The final manuscript is cautious and reports mixed medians. One concern is that p95 tails worsened in some patched write/sync cases; the text does not statistically overclaim, but should remain explicit that no inferential conclusion is possible. | Retain the present caveat and continue to report n=3. | Verified |
| Minor | IndexedDB helper comment says operations resolve only after COMMIT “durably.” | [db.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\src\services\db.ts:83-104), [EXPERIMENT_PROTOCOL.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/EXPERIMENT_PROTOCOL.md:31-34). | IndexedDB `tx.oncomplete` confirms transaction completion in the browser, not OS flush or power-loss durability. The manuscript accurately retains this limit, but implementation comments could imply stronger guarantees. | Correct the helper comment to say “transaction completed” or “successfully committed to IndexedDB,” not “durably” or “COMMITTED durably.” | Verified implementation text, manuscript caveat accurate |
| Minor | Browser 10/10 offline properties. | [exp_a_offline_restart.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/exp_a_offline_restart.py:20-97), [EXPERIMENT_RESULTS.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/EXPERIMENT_RESULTS.md:24-45). | Seven properties are repeated within ten fresh profiles; they are not independent definitions of seven separate populations. Wilson intervals for 10/10 are valid for each binary property under an independence approximation but not for cross-property clinical reliability. | Retain property-level 10/10 and Wilson intervals. Do not present 10/10 as clinical or environmental generalization. | Verified |
| Minor | Table I timestamp row. | [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:155-165). | It correctly leaves backend dependency attribution unresolved, but “not applicable” in baseline/patched columns could be misread as no backend test. | Keep the Notes column and explicitly say “backend patched; dependency configuration unresolved.” | Verified |
| Minor | Reference [1] article number 31. | [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:209), [REFERENCE_VERIFICATION.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/REFERENCE_VERIFICATION.md:11). | Article number 31 was added after the earlier verification report, but the existing Crossref snippet did not expose an article-number field. | Confirm article 31 against the publisher page/PubMed metadata before final submission. | Unverified for this review |
| Minor | Reference [2] full author form. | [REFERENCE_VERIFICATION.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/REFERENCE_VERIFICATION.md:12). | Crossref metadata supports the three names. | Preserve verified full names and apply target-venue initials consistently. | Verified |
| Minor | Reference [5] and [11]. | [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:217), [offline-related-work paragraph](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:33). | Reference [5] is appropriately abbreviated in IEEE style. Reference [11] is cited in body and clearly used as practitioner guidance. | Confirm access date and stable URL before submission. | Partially verified |
| Minor | Manuscript calls the source reproducible. | [IEEE_MANUSCRIPT_FINAL_REVIEWED.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md:21), [README.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release\README.md:1-30). | “Reproducible” is consistent with scripts and raw evidence, but does not establish independent replication or public/open-source availability. | Retain “reproducible”; do not relabel the project open-source unless license and public distribution are established. | Verified |

## 6. Experiment-by-experiment evidence audit

### Experiment A — Offline Chromium restart and lost-answer recovery

- **Purpose:** Establish queue persistence, browser restart, lost first sync answer, retry, and exactly-one server record.
- **Protocol:** Fresh server, fresh disposable DB, and fresh persistent Chromium profile per trial; enter one observation offline, close and relaunch browser, deliberately lose first response, retry.
- **Configuration:** `patched_newdeps`, as explicitly established by [EXPERIMENT_PROTOCOL.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/EXPERIMENT_PROTOCOL.md:18) and [exp_a_offline_restart.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/experiments/scripts/exp_a_offline_restart.py:27).
- **Trials:** 10, no trial errors.
- **Operations/observations:** 1 synthetic observation per trial.
- **Method:** Real Chromium Playwright persistent profile and IndexedDB. The route handler calls `route.fetch()` and then aborts the browser answer, while the server request has been sent.
- **Raw files:** two seed files `expA_offline_restart_seed1.json` and `expA_offline_restart_seed8.json`.
- **Aggregation:** `analyze_rest.py`; `expRest_summary.md/json`.
- **Recalculated metrics:** 10/10 for all seven properties; Wilson [0.72246, 1.000]. Restart median 0.409 s, reconnect-to-applied 0.515 s, drain 0.713 s.
- **Manuscript match:** Verified. The manuscript now says the server committed once and the response was lost.
- **Missing metadata/reproducibility:** Chromium build 158 noted in protocol; actual raw path is recorded. No power-loss, quota, multi-tab, multi-device, or non-Chromium testing.

### Experiment B/I — Real SIGKILL process termination

- **Purpose:** Measure loss, duplication, receipt/audit consistency, and restart recovery under real process termination during sync.
- **Protocol:** 8 trials/configuration, 400 operations/trial, batch size 2, random 0.15-0.6 s kills, 30 s cap.
- **Configurations:** baseline, patched_olddeps, patched_newdeps.
- **Raw files:** `expBI_baseline.json`, `expBI_patched_olddeps.json`, `expBI_patched_newdeps.json`.
- **Aggregation:** `analyze_rest.py` and `expRest_summary.md/json`.
- **Recalculated metrics:** baseline 55 kills, 3200 operations, 17 extra, 0 missing, 0 unacked, 17 rows without receipt. Patched_olddeps 41 kills, 3200 operations, 0 extra/missing/unacked/receipt-less. Patched_newdeps 51 kills, 3200 operations, 0 extra/missing/unacked/receipt-less.
- **Manuscript match:** Verified, with separate configuration reporting.
- **Missing metadata/reproducibility:** Sparse timing means the number of kills hitting vulnerable windows is workload/machine dependent. Kills are clustered across eight trials, so rule-of-three values are not independent Bernoulli estimates. The manuscript qualifies this.

No separate Experiment I raw result set exists. B/I is the combined implementation of the script and its two labelled experiment categories.

### Experiment C — Receipt-phase and duplicate delivery

- **Purpose:** Test receipt construction fault injection, replay, and concurrent duplicate delivery.
- **Protocol:** 10 trials of 150 operations with p=0.2 receipt-phase synthetic fault; 5 replay trials of 100 operations; 5 concurrent trials of 40 operations sent six ways.
- **Configurations:** baseline and patched_olddeps only.
- **Raw files:** `expCD_*_sync*.json` for baseline and patched_olddeps.
- **Aggregation:** `analyze_cd.py`, `expCD_summary.md/json`.
- **Recalculated metrics:** baseline 277 extras, 105/1500 unacknowledged, 382 rows without receipt, 2512 attempts. Patched_olddeps 1500/1500 rows, zero extras/unacknowledged/receipt-less. Sequential replay 500/500 for both; concurrent 1024/824 extras baseline and 200/200 patched.
- **Manuscript match:** Verified.
- **Missing metadata/reproducibility:** Fault is a wrapper raising around receipt construction; it is an injected exception at a selected function, not a disk/OS crash. The concurrency test uses an in-process TestClient thread pool and should not be generalized to network or multi-process timing.

### Experiment D — Audit-write failure injection

- **Purpose:** Compare unaudited committed rows under synthetic audit-write exceptions.
- **Protocol:** 10 trials/configuration x 300 requests at p=0.2, plus 3 trials x 300 at p=0.0.
- **Configurations:** baseline and patched_olddeps.
- **Raw files:** `expCD_*_audit_n300_p*.json`.
- **Aggregation:** `analyze_cd.py`, `expCD_summary.md/json`.
- **Recalculated metrics:** baseline p=0.2 627/3000 unaudited (20.9%, Wilson [19.4827%,22.3917%]); patched_olddeps 627 injected failures, 627 rolled back, 2373 committed, zero unaudited (Wilson upper bound 0.1616%).
- **Manuscript match:** Verified.
- **Missing metadata/reproducibility:** p=0.2 is a synthetic stress probability. Baseline and patched requests are not a natural audit-failure rate sample.

### Experiment E — Timestamp consistency

- **Purpose:** Compare offset-aware timestamp representations through API, SQLite, export, sync, and frontend formatting.
- **Protocol:** 1560 resulting vectors: 1200 random plus 360 DST vectors across three DST-observing zones in the retained raw set; 49,920 generated backend/frontend comparisons.
- **Configurations:** backend raw metadata says `patched backend` only. Frontend is Node/ICU, not Chromium. Dependency attribution unresolved.
- **Raw files:** `expE_backend.json`, `expE_frontend.json`, `expE_vectors.json`.
- **Aggregation:** `analyze_rest.py` and frontend Vitest experiment script.
- **Recalculated metrics:** 10,920 backend comparisons, 39,000 frontend comparisons, zero mismatches. Backend accepted 1560 API and 1560 sync records.
- **Manuscript match:** Verified; the manuscript leaves configuration unresolved and does not call comparisons independent observations.
- **Missing metadata/reproducibility:** Backend script declares `N=1800` but the retained raw data contain 1560 vectors. The value is apparently an upper bound while the DST loop contributes 360 actual vectors, but this should be made explicit or script-aligned.

### Experiment F — Correction history and invalid requests

- **Purpose:** Verify append-only corrections and rollback of invalid observations.
- **Protocol:** 5 seeds/configuration, 150 originals, 60 invalid requests, and 100 correction attempts per seed.
- **Configurations:** baseline and patched_olddeps.
- **Raw file:** `expF_data_integrity.json`.
- **Aggregation:** `analyze_rest.py` and raw result tables.
- **Recalculated metrics:** 750 originals/configuration, zero modified, 300 invalid requests/configuration, zero invalid-request rows, 500 corrections/configuration, zero dangling targets, zero FK violations.
- **Manuscript match:** Verified. It correctly states that F is not an improvement attributable to the change.
- **Missing metadata/reproducibility:** Corrections are synthetic and append-only behavior is validated on SQLite only.

### Experiment G — Performance

- **Purpose:** Compare median/p95 latency, throughput, CPU, and RSS for read/write/sync operations.
- **Protocol:** baseline, patched_olddeps, and patched_newdeps; 4 operations; concurrency 1 and 4; 3 repeats of 5 s/cell.
- **Raw files:** `expG_baseline.json`, `expG_patched_olddeps.json`, `expG_patched_newdeps.json`.
- **Aggregation:** `analyze_g.py`, `expG_summary.md/json`.
- **Recalculated key values:** 24 runs/configuration, zero errors; mixed median ratios. Concurrency-4 write median changed 35.5 ms baseline to 23.7 ms olddeps and 20.6 ms newdeps, with p95 87.6, 108.2, and 103.7 ms.
- **Manuscript match:** Verified and appropriately cautious.
- **Missing metadata/reproducibility:** n=3 repeats; no inferential CI/significance claim; shared 1-vCPU sandbox; throughput is CPU-bound and timing order effects are possible.

### Experiment H — IndexedDB outbox volume

- **Purpose:** Measure put/getAll volume behavior and server drain throughput.
- **Protocol:** Real Chromium; 100, 1000, 5000, 10000 operations; three runs per volume; separate `exp-h-*` IndexedDB databases; server drain 100 and 1000 operations in batches of 50.
- **Backend configuration:** Browser portion has no backend configuration; server drain is not attributed to a backend configuration in the raw metadata. The protocol/script uses `patched_newdeps` server setup, but the browser volume result itself is independent of server transaction code.
- **Raw file:** `expH_storage.json`.
- **Aggregation:** `analyze_rest.py`.
- **Recalculated metrics:** 30,000 read-backs at all volumes, zero lost; put median 0.20 ms; getAll 5.9/54.5/305.7/594.9 ms; drain approximately 216 ops/s.
- **Manuscript match:** Verified and no backend configuration is incorrectly assigned.
- **Missing metadata/reproducibility:** Real quota exhaustion, power loss, and OS flush not tested; browser volume is readback behavior, not durability under crash.

## 7. Statistical audit

- **D audit proportion:** 627/3000 = 0.2090, Wilson [0.1948269,0.2239174]. Patched 0/2373, Wilson upper endpoint 0.0016163.
- **C unacknowledged:** 105/1500 = 0.07, Wilson [0.058156,0.084041]. Patched 0/1500 upper [0,0.002555].
- **Concurrent duplicate:** 824 extras over 200 unique operations is 412% extra relative to unique operations; the manuscript reports absolute 1024/200 and 824 extras, avoiding a misleading percentage claim.
- **B/I:** The 17/3200 baseline fraction is approximately 0.00531; the generated Wilson interval is a row/operation interval, not a kill fraction. The manuscript does not present it as a kill probability.
- **Rule of three:** 3/41 and 3/51 are 7.32% and 5.88%. The manuscript qualifies independence and clustered trial dependence. This is defensible as an illustrative upper bound, not a general duplicate-kill estimate.
- **A:** 10/10 Wilson [0.72246,1] is valid for each binary property under the independent-trial approximation. Seven properties are separate outcomes from the same ten profiles and are not seven independent populations.
- **E:** 49,920 = 10,920 backend + 39,000 frontend. This is a comparison count, not 49,920 independent observations. The manuscript explicitly says this is a set of path comparisons and should retain that language.
- **G:** n=3 per cell means ranges are descriptive. The manuscript avoids significance claims.
- **H:** 30,000 readbacks across nine? All volume repeats totals 300+3000+15000+30000 = 48300 attempted; the manuscript's 30,000 value is specifically the 10,000-operation repeat sum, not all readbacks. The raw and manuscript correctly scope this as 30,000 readbacks at 10,000 queued operations.

## 8. Transaction and implementation audit

- **Unit of work:** `atomic(db)` tracks nesting by `db.info` and performs one outermost commit; nested `commit_or_flush` calls flush only. An exception at outer depth calls rollback. [unit_of_work.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\core\unit_of_work.py:1-42).
- **SQLite session:** SQLite foreign keys and WAL are installed on connection; SQLAlchemy sessionmaker does not use autoflush for the session. [database.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\core\database.py:7-38).
- **Receipt uniqueness:** `SyncReceipt.client_op_id` is the SQLite primary key. [models.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\models\models.py:236-248).
- **Sync transaction:** `process_batch` checks existing receipt, enters `atomic`, applies mutation, adds conflict/applied receipt, writes audit with `commit=False`, and then exits for a commit. Rejected operations are not receipted. [sync_service.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\services\sync_service.py:160-220).
- **Concurrent handling:** IntegrityError on receipt insertion is caught after atomic rollback and requeries the receipt. A loser whose validation sees a committed winner first is converted to `_ConcurrentWinner` and duplicate. Verified in implementation and concurrent raw data.
- **Duplicate semantics:** Duplicate is returned only from an existing `SyncReceipt` or an observed winner receipt. Rejected operations are not receipted and remain retryable subject to correction; conflict outcomes are receipted and replayed as duplicates with `original_status=conflict`.
- **Remaining crash windows:** No missing receipt/mutation split was found in the sync transaction. External side effects still require separate reasoning: signal uploads are written to disk and removed in the database-failure catch; SQLite/SQLAlchemy cannot make that filesystem plus database operation a distributed transaction. The manuscript appropriately scopes this as a single-database ACID transaction, not a distributed one.
- **Exception isolation:** Generic sync exceptions are isolated per operation and a separate best-effort audit row is attempted. This does not prove successful clinical mutations were audit-complete if an exception bypassed the outer transaction, but the outer transaction is established in `process_batch`.

## 9. Browser and offline reliability audit

- **IndexedDB:** Separate stores, key-path outbox, `idbPut` and `idbDelete` resolve on `tx.oncomplete`; abort/error reject and classify storage failures. [db.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\src\services\db.ts:53-112).
- **Outbox:** Enqueue requires `idbPut` completion, and removal requires delete completion. [outbox.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\src\services\outbox.ts:24-43).
- **Lost answer:** `sync.ts` catches unreadable or network responses and keeps operations pending. Applied operations are removed only for `applied` or `duplicate`; failures, conflicts, and rejections use explicit states. [sync.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\src\services\sync.ts:29-116).
- **Restart:** Unit test uses fresh module state and the same fake IndexedDB database. It verifies the operation survives simulated reload. [offline.test.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\tests\offline.test.ts:84-104).
- **Lost answer test:** Unit test verifies server committed one record, outbox remained until retry, retry returned duplicate, and only one record existed. [offline.test.ts](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/frontend\tests\offline.test.ts:190-210).
- **Quota:** Unit tests simulate a thrown `QuotaExceededError` and transaction abort. Real browser quota exhaustion and OS flush are not tested.
- **Multi-tab:** There is an in-module `running` Promise and concurrent calls share one run, but no `BroadcastChannel`, Web Locks, or cross-tab mutex was found. Server idempotency can make submissions safe, while two tabs could each observe and mutate the same outbox state. The experiment does not establish multi-tab exclusivity or determinism.
- **Physical persistence:** The code and experiment only establish IndexedDB transaction completion/readback. The manuscript correctly retains relaxed durability and power-loss limitations.

## 10. Security and audit claims audit

- Actor names are supplied from `X-Actor` or request payload and marked `self_declared`; no authentication of actors exists. [audit_service.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\services\audit_service.py:1-15), [models.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\models\models.py:214-232).
- Optional shared bearer token is off by default and provides no roles or authorization. [core/security.py](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/backend\app\core\security.py:1-31).
- No tamper-evident cryptographic mechanism is implemented. [DATABASE_AND_AUDIT_INTEGRITY_REPORT.md](C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/reports\DATABASE_AND_AUDIT_INTEGRITY_REPORT.md:24-28).
- No application-layer encryption at rest or TLS is implemented. The manuscript does not claim these properties.
- The optional token is stored in browser localStorage in the implementation; XSS/shared-device risk is not mitigated. The manuscript states no authentication and does not overstate access control.
- The current manuscript's security language is consistent with the implementation and reports.

## 11. Clinical and ethical scope audit

The manuscript consistently states synthetic data, no human subjects, no real patient data, no clinical validation, no medical-device status, no diagnostic/predictive/outcome claim, no automated CTG interpretation, and no WHO Labour Care Guide compliance. These statements are supported by the protocol and implementation disclosures.

Future-work language appropriately conditions clinician/patient evaluation on ethics approval and data governance. No unsupported clinical claim was found in the final manuscript.

## 12. Reference and literature audit

- [1] Bedwell et al. DOI/title/authors/journal are supportable. Article number 31 could not be independently confirmed by the Crossref metadata retrieved in this review.
- [2] authors/title/journal/DOI are supported by Crossref; full names are accurate.
- [3] JMIR title/authors/DOI are supported.
- [4] complete author list/DOI/title are supported by Crossref.
- [5] DOI/title/journal/pages are supported; final complete-author vs *et al.* formatting remains venue-dependent.
- [6] DOI/title/authors/volume/pages are supported.
- [7] DOI/title/authors/conference proceedings/pages are supported.
- [8] venue and 2007 context are supported by the project's literature review, but the page range should be formally checked against official proceedings.
- [9] DOI, title, authors, LNCS volume, and page range are supported; Grenoble/13th symposium metadata should be checked against Springer/Crossref venue metadata.
- [10] official USENIX URL should remain. Final proceedings verification was not completed in this review.
- [11] official Google Developers URL is stable and in the body. It is technical guidance, not peer-reviewed evidence.

## 13. Unsupported or overstated claims

No unsupported clinical claim was found.

Two submission-sensitive areas remain:

1. The project does not demonstrate independent replication or public license availability; the final manuscript says “reproducible,” not open-source.
2. The manuscript's “all examined databases passed integrity” claim is precisely scoped to tested disposable SQLite databases, not an all-database or production guarantee.

The following statements remain defensible only with their current caveats: no median-latency penalty, real-SIGKILL zero duplicates, 49,920 timestamp comparisons, and 10/10 offline browser properties.

## 14. Required corrections before submission

1. Add a formal final proceedings verification for reference [10].
2. Verify [8] page range and [9] symposium location/title against official sources.
3. Confirm reference [1] article number 31 against the publisher/PubMed page.
4. Align Experiment E script metadata with the 1560-vector raw result; make clear that 1800 is a maximum or remove 1800 if not actually used.
5. Add an explicit statement that B/I kills are not independent within or across trials and that rule-of-three values are conditional illustrative bounds.
6. State that Experiment H readback and put results establish no power-loss or OS-flush durability.
7. State that browser lost-answer behavior was demonstrated on Chromium 158 only and with synthetic observations.
8. Keep the 49,920 comparison count explicitly as 49,920 comparisons, not observations.
9. Preserve the unresolved Experiment E backend dependency attribution.
10. Keep [11] clearly identified as technical guidance.

## 15. Questions requiring author confirmation

1. Should any of the 1560 timestamp vectors be linked to an exact Experiment E configuration (`patched_olddeps` or `patched_newdeps`) if a run log exists outside the raw JSON?
2. Was Experiment E run against a different patched dependency set, or only against the patched code's historical environment, and can the environment be recovered from raw/log metadata?
3. Is the USENIX [10] paper's exact proceedings entry and page metadata available for final citation verification?
4. Is there a formal public license or public repository supporting any future use of the word “open” or “open-source”? The current manuscript uses “reproducible,” which is adequate.
5. Are author names, affiliations, funding, conflicts, ethics, and venue details all outside the evidence and therefore to be completed by the authors rather than inferred?

## 16. Files inspected

- `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- `experiments/EXPERIMENT_PROTOCOL.md`
- `experiments/EXPERIMENT_RESULTS.md`
- `experiments/EXPERIMENT_REPRODUCTION.md`
- `experiments/scripts/common.py`
- `experiments/scripts/exp_a_offline_restart.py`
- `experiments/scripts/exp_bi_crash_recovery.py`
- `experiments/scripts/run_cd.py`
- `experiments/scripts/exp_cd_worker.py`
- `experiments/scripts/exp_e_backend.py`
- `experiments/scripts/expE_frontend.experiment.ts`
- `experiments/scripts/run_f.py`
- `experiments/scripts/exp_f_worker.py`
- `experiments/scripts/exp_g_perf.py`
- `experiments/scripts/exp_h_storage.py`
- `experiments/analysis/analyze_cd.py`
- `experiments/analysis/analyze_rest.py`
- `experiments/analysis/analyze_g.py`
- all C/D, A, B/I, E, F, G, and H raw JSON files
- `backend/app/core/unit_of_work.py`
- `backend/app/core/database.py`
- `backend/app/core/security.py`
- `backend/app/models/models.py`
- `backend/app/services/sync_service.py`
- `backend/app/services/audit_service.py`
- `backend/app/services/observation_service.py`
- relevant mutation routes in `backend/app/api/routers.py`
- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `frontend/tests/offline.test.ts`
- `reports/FULL_SYSTEM_VERIFICATION_REPORT.md`
- `reports/DATABASE_AND_AUDIT_INTEGRITY_REPORT.md`
- `reports/SECURITY_AND_PRIVACY_ASSESSMENT.md`
- `documentation/LIMITATIONS.md`
- `research/REFERENCE_VERIFICATION.md`
- `research/LITERATURE_REVIEW.md`

## 17. Evidence unavailable or unverified

- Independent external replication was not run or provided.
- Reference [10] official proceedings metadata was not fully verified in this review.
- Reference [1] article number 31 was not independently confirmed in the publisher/Crossref metadata available to this review.
- Reference [8] official page range and proceedings details are not fully verified.
- Reference [9] Grenoble/13th symposium metadata is not fully verified against an official proceedings record in this review, although DOI/title/page metadata are consistent.
- Experiment E exact dependency configuration is not recorded in raw backend metadata.
- Experiment H server-drain backend configuration is not needed for browser volume, but no standalone server-dependency label is present in its browser raw fields.
- No real power-loss, real quota exhaustion, multi-tab, multi-device, Windows/Python 3.11, or non-Chromium results are available.
- No separate Experiment I raw file exists; B/I is the only corresponding process-crash evidence.