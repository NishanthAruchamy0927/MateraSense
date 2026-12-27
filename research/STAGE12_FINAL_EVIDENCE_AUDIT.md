# Stage 12: Final Evidence and Submission-Claim Audit

## 1. Executive verdict

**READY WITH DOCUMENTED LIMITATIONS FOR INDEPENDENT REVIEW.**

The available evidence supports the manuscript's principal numerical claims and the distinction between the synthetic evidence and clinically generalizable evidence. No manuscript claim was found that is contradicted by the retained raw JSON or implementation. The principal unresolved technical issue is reproducibility: Experiment E's script declares `N=1800` while the executed/retained set contains 1560 vectors. This is explainable from the script, but the protocol should state that 1800 was an upper bound and 1560 was the actual generated/retained sample. The 80-concurrency-repetition claim is not reproducibly supported. Reference [10] remains the only bibliographic item whose official proceedings metadata could not be fully verified in this pass.

## 2. Experiment E discrepancy analysis

### 2.1 Script and result

The backend script contains:

- `N, SEED = 1800, 20260101` at `experiments/scripts/exp_e_backend.py:16`.
- 1200 random vectors added at lines 35-38.
- DST vectors added in a loop over five zones at lines 40-47:
  - America/New_York: 120
  - Europe/London: 120
  - Asia/Kolkata: none (no DST transitions)
  - Australia/Lord_Howe: 120
  - Asia/Kathmandu: none (no DST transitions)
- Generation total: 1200 + 120 + 120 + 120 = 1560.
- The list is shuffled and then sliced with `vectors[:N]`; because `len(vectors)==1560<N`, no vector is removed by this slice.

The retained `experiments/raw_results/expE_backend.json` reports `n: 1560`; `expE_vectors.json` contains 1560 vectors. `expE_frontend.json` confirms 1560 frontend base vectors.

**Conclusion:** 1800 was a configured upper bound or maximum, not the actual executed sample size. The retained result is not evidence of 240 executed vectors that were later filtered. The script generated 1560 vectors and then had a slicing upper bound of 1800. A protocol clarification is the smallest necessary correction: state explicitly that the script declares an upper bound of 1800 but 1560 vectors were generated and retained under the 20260101 seed.

### 2.2 Missing 240 vectors

No 240-vector loss or filter is present. The script never created 1800 vectors. The DST loop creates 360 DST vectors, while the 1200 random vectors create 1560 total. The only vector list after generation is shuffled and then assigned `[0:1800]`; this retains all 1560 entries.

**Evidence unavailable:** there is no prior-run log showing an intended but unexecuted 240-vector batch. No separate 1800-vector raw file exists.

### 2.3 49,920 comparison reconstruction

The retained backend result reconstructs:

- Seven backend paths x 1560 = 10,920 comparisons.
- Frontend comparisons = 39,000:
  - parse: 1560
  - local wall clock: 9360
  - untouched edit: 9360
  - retyped local minute: 9350
  - format: 9360
  - ambiguous later occurrence: 10
- Total = 10,920 + 39,000 = 49,920.

This reconstruction matches `expE_backend.json`, `expE_frontend.json`, `expE_vectors.json`, `EXPERIMENT_RESULTS.md`, and `analyze_rest.py`.

The 49,920 figure is therefore reproducible from the retained vectors, but it is a comparison tally, not 49,920 independent vector observations.

### 2.4 Backend/frontend vector identity

`exp_e_backend.py` writes `expE_vectors.json` using only vectors for which `server_iso` was set. Both API and sync acceptance were 1560, so all 1560 vectors have backend server ISO values and are usable by the frontend script. `expE_frontend.experiment.ts` reads the complete retained vector file. Therefore, the retained evidence establishes that the frontend used the same 1560 retained server-returned vectors.

### 2.5 Dependency configuration

`expE_backend.json` contains `env_note: "patched backend, in-process TestClient, disposable SQLite DB"` and no `config`, `requirements`, or dependency-set field. The script itself is run as a backend script with the selected interpreter but does not write the dependency configuration. Therefore, `patched_olddeps` versus `patched_newdeps` remains unresolved.

## 3. Concurrency 80-repetition claim audit

### 3.1 Locations

The claim appears in:

- `reports/INDEPENDENT_TECHNICAL_REVIEW.md:9`: “concurrency tests repeated 80x”.
- `reports/DATABASE_AND_AUDIT_INTEGRITY_REPORT.md:25`: “concurrency tests ran 80 times with 0 failures”.
- `FINAL_VERIFICATION_REPORT.md:11` links the result to 23 tests but does not independently state 80 repetitions.

### 3.2 Retained support

The project contains:

- `backend/tests/test_audit_integrity.py:223-244`: one concurrent duplicate-patient test using 8 threads.
- `backend/tests/test_audit_integrity.py:306-318`: one concurrent sync test using 6 threads.
- `experiments/scripts/exp_cd_worker.py` and concurrent C raw results with 5 trials of 40 operations or 10 trials of 150 operations in different modes.
- No shell loop, pytest repetition, repeated-concurrency script, 80-run raw log, or result table labeled 80 repetitions.

No retained evidence distinguishes whether “80” means 80 invocations of a test, 80 individual operations, 80 independent trials, or 80 source-bucket repetitions.

**Verdict: NOT REPRODUCIBLE.** The 80-repetition statement should be removed or explicitly qualified as an unsupported narrative summary unless an exact command and retained log are restored to evidence.

## 4. Bibliography verification table

| Ref | Verified title / authors / venue / year | DOI or official URL | Pages / article / issue | Status and remaining uncertainty |
|---|---|---|---|---|
| [1] | Bedwell, Levin, Pett, Lavender. Title: “A realist review of the partograph: when and how does it work for labour monitoring?” Venue: *BMC Pregnancy and Childbirth*. Year: 2017. Official PMC/Crossref/OpenAlex records agree on the title, authors, DOI, journal, and publication date 2017-01-13. | `10.1186/s12884-016-1213-4`; official PMC article `PMC5237234`. | Vol. 17, issue 1. Article number 31 is consistent with the publisher article identity but was not independently exposed in the record data retrieved for this audit. | **Title/authors/venue/year/DOI verified.** Article number 31 remains **unconfirmed at this pass** against the official rendered article header. |
| [8] | P. Helland. Title: “Life beyond Distributed Transactions: an Apostate's Opinion.” Official CIDR PDF is present at the CIDR 2007 program location. | Official CIDR PDF: `cidr07p15.pdf`; no DOI was verified. | The project manuscript states pp. 132–141. This page range was not independently verified from extracted official PDF text in this pass. | **Title/author/venue/year partially verified.** Page range remains **uncertain** without a text-readable official proceedings record. |
| [9] | Marc Shapiro, Nuno Preguiça, Carlos Baquero, Marek Zawirski. Title: “Conflict-Free Replicated Data Types.” Crossref confirms the chapter, Springer publisher, LNCS 6976, 2011, and pp. 386–400. | DOI `10.1007/978-3-642-24550-3_29`; Springer official chapter DOI record. | pp. 386–400; LNCS volume 6976. | **Title/authors/year/pages/volume/DOI verified.** The exact 13th Symposium, Grenoble, France event context is supported by the conference identity but was not independently extracted from the official Springer record in this pass. |
| [10] | S. A. Crosby and D. S. Wallach. Title: “Efficient Data Structures for Tamper-Evident Logging.” USENIX Security '09 venue is official. | Official USENIX conference URL `https://www.usenix.org/conference/usenixsecurity09`; the manuscript's legacy-style paper URL remains to be confirmed. | 2009, pp. 317–334 as used by the existing project documentation. | **Authors/title/year/venue partially verified.** Official proceedings PDF/paper record could not be resolved conclusively in this pass; pages and location require final official-program verification. |

## 5. Statistical denominator and independence audit

### 5.1 Experiment E

Supported: 1560 base vectors, 49,920 generated comparisons. The denominator is 49,920 comparisons, not 49,920 independent observations. The base vectors are reused across seven backend paths and six zones for several frontend checks, creating correlated repeated comparisons.

### 5.2 Experiment A

Ten fresh profiles are the unit of analysis for each 10/10 property. The seven properties are measured within the same ten profiles, not seven independent trials. Wilson [72.2%,100%] is reasonable for each property under an independence approximation across profiles, but it does not establish cross-browser or clinical generalization.

### 5.3 Wilson intervals

Audit and offline results use Wilson intervals on binary or proportion denominators. The exact units are committed clinical rows or operations, not kill events. Baseline 627/3000, patched 0/2373, C 105/1500, and A 10/10 are internally consistent.

### 5.4 Experiment B/I

The two patched configurations must remain separate. The 41 and 51 kills occur across eight trials per configuration, so kills within a trial and across a configuration are not independent sample units. Rule-of-three values 3/41 and 3/51 are conditional illustrative upper bounds, not random-sampling estimates of a production kill rate.

### 5.5 Experiment G

Only three repeats per cell are available. Medians and ranges are descriptive. No confidence interval or significance test is justified. Shared 1-vCPU scheduling and run order make general performance claims unsupported.

### 5.6 Experiment H

The 30,000 readbacks refer to the 10,000-operation volume repeated three times: 3 x 10,000 = 30,000. The three browser repeats are the unit of aggregation, not 30,000 independent observations. The 595 ms getAll result is a synthetic readback/volume observation in Chromium and does not demonstrate OS flush or power-loss durability.

## 6. Manuscript claim consistency findings

### Exactly-once / idempotency

The manuscript's “server committed the operation exactly once” and “exactly one server record” are supported for the 10-trial lost-answer Chromium setup and by the receipt implementation. They should remain narrowly scoped; no distributed exactly-once language was found.

### Universal atomicity

The manuscript says the patched mutation path and named sync/mutation operations use one transaction. It also says “placing mutation, receipt, generated state, and audit writing” removed the specified outcomes. These passages are scoped by implementation and experiments. No inspected passage claims a formal universal transaction theorem for every database write or filesystem side effect.

### Audit tamper resistance

The manuscript states that audit rows are not tamper-evident and actors are self-declared. No immutable/tamper-proof claim was found.

### Multi-process / distributed concurrency

The manuscript does not claim multi-process, multi-instance, or distributed concurrency. It retains in-process, real-SIGKILL, and one-SQLite limits.

### Offline durability

The manuscript retains relaxed IndexedDB durability and no power-loss claim. Experiment A demonstrates browser restart/readback continuity, not OS-level persistence.

### Clinical / safety claims

No diagnostic, predictive, outcome, safety, WHO compliance, or medical-device claim was found. The manuscript repeatedly identifies the work as synthetic and non-clinically validated.

### Scalability

The manuscript reports H latency and explicitly frames it as a limitation. It does not claim general production scalability. The `getAll` whole-outbox behavior remains a P3 engineering limitation.

### Independent review / replication

The manuscript states that independent review and Windows/Python 3.11 are incomplete, and does not claim independent reviewer completion. It does not claim an independent replication.

## 7. Minimal required corrections, ranked P0–P3

### P0

- No new P0 submission blocker was found. The existing P0 items remain: preserve protected-database, synthetic-data, startup-migration, and no-clinical-validity statements.

### P1

- Clarify that Experiment E's script `N=1800` is an upper bound and that 1560 vectors were actually generated/retained.
- Remove or replace the unsupported 80-concurrency-repetition claim until an exact command and retained log exist.
- Complete official verification of reference [10] and the legacy URL/page details.
- Verify reference [1] article number 31 against the official article header before final venue formatting.
- Verify reference [8] page 132–141 against official proceedings text.
- Verify reference [9] exact 13th symposium/Grenoble wording against Springer or the official conference proceedings, while retaining verified DOI/pages/volume.

### P2

- Retain a sentence that Experiment E uses one patched backend build and that dependency attribution is unresolved.
- Keep 49,920 explicitly identified as 49,920 comparisons in protocol and manuscript.
- Keep H identified as 30,000 readbacks across three repeated 10,000-operation runs, not independent observations.
- Keep the seven A properties linked to the same ten browser profiles.

### P3

- Add pagination for patient observations and outbox reads.
- Add real quota/power-loss, multi-tab, multi-process, and multi-device tests.
- Replace source-text frontend assertions with stronger behavioral tests.

## 8. Remaining independent-review requirements

A genuine independent reviewer should repeat or audit:

- Original-versus-patched C/D and transaction rollback evidence.
- 11/12 negative-control sensitivity and exact passing test.
- In-process and real-server concurrency scope.
- B/I raw kill counts and dependent trial structure.
- Experiment E vector generation and backend/frontend identity.
- Experiment G three-repeat performance spread and shared 1-vCPU environment.
- Experiment H Chromium readback and the absence of physical-persistence evidence.
- Startup migration behavior on disposable legacy SQLite databases.
- Official reference records [1], [8], [9], and [10].

## Final verdict

**READY WITH DOCUMENTED LIMITATIONS FOR INDEPENDENT REVIEW.**

This is not a finding of formal submission readiness. The 1800/1560 discrepancy is reproducibly explained, the 49,920 result reconstructs, and unsupported 80-repetition wording is identifiable. Reference and independent-review work remain before formal submission.