# Closing the Commit-Receipt-Audit Crash Window in an Offline-First Labour-Observation Prototype: A Fault-Injection Case Study

**Submission status:** Working manuscript; author review, institutional details, venue selection, and venue-specific formatting remain required. Not peer reviewed. Not clinically validated. All experimental data are synthetic. Author names, affiliations, funding, and ethics statements are placeholders for completion by the authors.

## Abstract

In one synthetic-data labour-observation prototype, we evaluated whether uncoordinated mutation, idempotency, and audit writes could lose or duplicate state during process failures. We compared the original implementation with patched variants in a React/TypeScript progressive web application and FastAPI/SQLite back end. The patched variants commit synchronisation receipts, clinical mutations, generated alerts or events, and audit records in one database transaction, and reject queued writes when IndexedDB storage is unavailable. The study used seeded synthetic workloads, injected receipt-construction and audit-write exceptions, real SIGKILL termination of a live server, and browser experiments in Chromium. Under synthetic audit-write failures with p=0.2, 627 of 3000 committed clinical rows in the original implementation lacked an audit record (20.9%; Wilson 95% confidence interval [19.5%, 22.4%]), compared with zero unaudited rows among 2373 committed rows after the transactional change (Wilson upper bound 0.16%). Under receipt-phase injection, the original implementation stored 277 excess rows and left 105 of 1500 unique operations unacknowledged, whereas the patched implementation stored no excess rows and left no operation unacknowledged. Under six concurrent deliveries of 200 unique operations, the original stored 1024 clinical rows and the patched implementation stored 200.

Across the real-process-crash experiment, the original implementation produced 17 excess rows in 3200 operations and 55 SIGKILL events. `patched_olddeps` produced zero excess rows in 3200 operations with 41 kills, and `patched_newdeps` produced zero excess rows in another 3200 operations with 51 kills. We report these configurations separately because they do not constitute repeated trials of one identical configuration. All examined databases passed SQLite integrity and foreign-key checks.

Across ten fresh Chromium profiles, seven properties each achieved 10/10: a synthetic observation entered offline was retained through a full browser restart, and the server committed one server-side record per unique operation before the synchronisation response was lost and retried. The Wilson 95% confidence interval for each reported property was [72.2%, 100%]. A timestamp experiment produced 49,920 comparisons across backend storage/API/export/synchronisation paths and frontend parsing/formatting paths, with zero mismatches. Performance measurements showed mixed medians over only three repeats per cell and no statistical significance testing; no general latency or throughput improvement is claimed. The study is specific to this software and environment and makes no clinical, safety, diagnostic, predictive, outcome, or regulatory claim.

**Keywords:** offline-first, labour-observation prototype, idempotent synchronisation, audit logging, crash consistency, fault injection, progressive web application.

## I. INTRODUCTION

Research on labour monitoring includes partograph reviews and digital labour-monitoring approaches [1]-[4]. The sources cited here do not establish that every approach operated offline or was evaluated under intermittent connectivity. The reliability of application state is distinct from clinical validity: an observation, synchronisation receipt, and audit record must remain consistent even when the client or server loses a process during a write or retry. This paper examines that software-reliability property in one research prototype.

Studies of partograph technologies and electronic labour-monitoring approaches include feasibility and acceptability work [2]-[4]. Separately, the WHO Labour Care Guide evaluation [5] reports usability, acceptability, and feasibility findings; it is not evidence that the guide was an offline digital application or that this prototype conforms to it. A 2017 scoping review, based on literature published through May 2016, found most tools at the design or implementation stage and retrieved no documentation on clinical-outcome studies [3]. A later scoping review again emphasized the need for further evidence [2]. Neither this limited search nor the current study establishes a broader absence of crash-consistency evaluations. The evidence gap addressed here is narrower: no source retrieved during this project provides a reproducible measurement of duplicate, unaudited, or unacknowledged state under explicit database-failure experiments for this design.

**Contribution.** The contribution is deliberately modest. Local-first software [7], conflict-free replicated data types [9], and the use of health-record audit logs in research [6] provide relevant prior context. The prototype does not claim to implement a CRDT or tamper-evident logging. It uses client-generated operation identifiers and server-side receipts to recognize retries; the specific support for that receipt pattern from [8] remains unverified. This work presents a documented fault-injection and real-process-crash evaluation of a concrete commit-transaction design against the same project before and after a targeted change, and documents the failure modes exposed by the evaluation and its limits.

## II. PROBLEM STATEMENT AND MOTIVATION

In the tested browser workflows, supported operations can be queued offline and synchronized after reconnection. Three forms of server-side state must remain consistent: the clinical mutation, the idempotency receipt that recognizes a retry, and the audit record. Separate commits create intermediate states. A process may terminate after the clinical mutation but before the receipt or audit commit, producing duplicated or unaudited state. A browser can also lose queued work if an application silently substitutes volatile memory when IndexedDB is unavailable.

These failure modes are engineering hypotheses about crash consistency, not evidence that real-world clinical operations or patient outcomes have been affected. All workload values and fault points are synthetic.

## III. RELATED WORK AND RESEARCH GAP

Research in this area spans general partograph reviews [1], reviews of partograph technologies [2], scoping work on computerized childbirth-monitoring tools [3], a tablet-based ePartogram feasibility study [4], and a multicountry evaluation of the WHO Labour Care Guide [5]. The ePartogram study [4] evaluates feasibility and acceptability; the Labour Care Guide study [5] evaluates usability, acceptability, and feasibility. Neither establishes offline digital behavior or conformance by this prototype. These sources establish the application context but do not provide the software-failure measurements reported here.

Local-first software and offline/synchronization guidance provide context for local operation and eventual synchronization [7], [11]. This prototype uses client-generated operation identifiers and server-side receipts to recognize retries; the project has not established that [8] specifically supports this operation-receipt pattern. Conflict-free replicated data types describe a wider class of reconciliation mechanisms [9], but this prototype does not implement a CRDT. Health-record audit logs are used in research [6], while tamper-evident logging is a distinct subject [10]; the prototype's audit records are not tamper-evident.

The current literature search was not systematic and may omit relevant software-reliability reports. Therefore, the study frames itself as a fault-injection case study rather than a systematic review or a demonstration of novelty.

## IV. SYSTEM AND METHOD

**Architecture.** As shown in Fig. 1, the system comprises a React 18/TypeScript progressive web application with an IndexedDB cache, IndexedDB-backed outbox, and metadata store, together with a FastAPI/SQLAlchemy service that persists data to SQLite with WAL mode and foreign-key enforcement. The research workflow is shown in Fig. 2.

**Transactional change (Fig. 4).** The patched mutation path executes the clinical mutation, generated alerts or events, audit record, and synchronisation receipt in one SQLAlchemy transaction. The implementation flushes and commits once; an exception rolls the group back. A concurrent process that loses the receipt primary-key race rolls back and returns `duplicate`. This is an atomic database transaction, not a distributed transaction. Browser and server remain consistent by idempotent retry.

**Audit scope.** Audit rows contain an operation identifier, source, self-declared actor flag, and an allow-list of before/after values. The system does not authenticate actors, and the audit data are not cryptographically tamper-evident.

**Synchronisation and recovery (Fig. 3).** Every queued operation carries a client-generated identifier. The browser removes an operation only after `applied` or `duplicate` is returned. Observations and handovers are append-only; alert transitions use server-arbitrated state and a later transition on an already resolved alert returns `conflict`. Storage is fail-closed: unavailable, blocked, full, or otherwise unusable IndexedDB storage prevents the queued write and returns an explicit result rather than silently switching to volatile memory.

**Configuration governance.** Threshold updates are type- and relation-validated and appended to version history. Observations and alerts record the configuration version in force. The configured bounds are technical demonstration values, not clinical recommendations.

## V. EXPERIMENTAL SETUP

### V-A. Configurations

Three configurations were compared:

* **baseline:** original backend implementation, with original pinned dependencies (for example, FastAPI 0.115.6, SQLAlchemy 2.0.36, and Pillow 11.1.0).
* **patched_olddeps:** patched backend using the original dependency set; this configuration isolates code changes from dependency upgrades.
* **patched_newdeps:** patched backend using the upgraded pinned dependencies in `backend/requirements.txt`; this configuration assesses the final dependency set, which combines code and dependency changes.

Fig. 5 summarizes the experimental configurations and workflow. Each server used a fresh temporary SQLite database. No protected database or original incident evidence was opened. The baseline is the pre-change implementation of this project, not a general competitor.

### V-B. Fault-injection experiments

Experiments C and D used seeded synthetic exceptions inside code paths. Receipt construction received p=0.2 fault probability in Experiment C. Audit-write failure probability was p=0.2 in Experiment D. These probabilities are stress settings, not estimates of production failure rates.

Experiment C tested 150 unique operations for 10 trials under receipt-phase injection, then 500 operations for five replay trials and 200 operations for five concurrent-delivery trials. Experiment D submitted 300 requests in each of 10 trials at p=0.2 and 300 requests in each of three p=0.0 trials.

### V-C. Process-crash experiments

Experiment B/I sent 400 operations to a live uvicorn server in eight trials per configuration and issued real SIGKILL signals at random intervals from 0.15 to 0.60 seconds. It reported 55 kills for baseline, 41 for patched_olddeps, and 51 for patched_newdeps. Restart timing was recorded separately as server start-to-healthy and kill-to-healthy. The latter includes a harness-inserted 0-300 ms delay.

### V-D. Browser, timestamp, integrity, storage, and performance experiments

Experiment A used the explicitly assigned `patched_newdeps` configuration. It ran ten fresh Playwright-controlled Chromium profiles with persistent browser storage. It tested offline entry, full restart, lost synchronisation response, retry, and one server-side record per unique operation in the evaluated scenarios.

Experiment E accepted 1560 vectors containing random dates from 2020-2025, DST-neighbourhood cases, offsets from -14 to +14 hours, and 0/3/6 fractional digits. Backend comparisons used an independent integer-microsecond oracle. Frontend comparisons used Node.js/ICU rather than Chromium.

Experiment F ran both `baseline` and `patched_olddeps`, with five seeds of 150 originals, 60 invalid requests, and 100 corrections. Experiment G, summarized in Fig. 7(a), measured four operations at concurrency one and four for three 5-second repeats per configuration. Experiment H is a browser-outbox experiment (Fig. 7(b)) with no backend configuration metadata; it queued 100, 1000, 5000, and 10000 operations in real Chromium, three repeats per volume, and drained server batches of 50 operations.

### V-E. Environment and statistics

Reported runs used Linux, 1 shared logical CPU, approximately 4 GB RAM, Python 3.12.3, Node 22, and Chromium 158. Absolute timings are therefore indicative. Wilson 95% intervals were calculated for proportions and zero-event bounds used 3/n rule-of-three calculations. Performance estimates used median latencies and p95/p99 values with ranges over three independent repeats; no confidence interval or significance test was calculated. Bootstrap intervals were not used for n=3 performance cells.

## VI. RESULTS

The principal results are summarized in Table I.

### VI-A. Audit integrity (Fig. 6(a))

With p=0.0, the baseline and patched_olddeps configurations each committed 900 rows and recorded zero unaudited rows. With p=0.2, the baseline committed 3000 rows, of which 627 (20.9%) lacked an audit record; Wilson 95% CI was [19.48%, 22.39%]. The same 627 faults were injected in patched_olddeps, but 627 requests rolled back, leaving 2373 committed rows and zero unaudited rows. The Wilson upper bound was 0.001616, or 0.16%.

### VI-B. Receipt and duplicate recovery (Fig. 6(b))

Under receipt-phase injection, baseline trials used 1500 unique operations and stored 1777 rows: 277 excess rows. They also left 105 operations unacknowledged (7.0%; Wilson [5.82%, 8.40%]) and recorded 382 rows without receipts. Patched_olddeps stored exactly 1500 rows, left zero of 1500 operations unacknowledged, and recorded zero rows without receipts. The Wilson 95% upper bound for unacknowledged operations was 0.255% for the patched result.

Sequential delivery of the same operation three times produced zero excess rows for 500 unique operations in both baseline and patched_olddeps. Under six concurrent deliveries of 200 unique operations, baseline stored 1024 rows (824 excess), while patched_olddeps stored exactly 200 rows (zero excess). The baseline response histogram contained 200 applied, 8 duplicate, 168 rejected, and 824 null responses; patched_olddeps returned 200 applied and 1000 duplicate responses.

### VI-C. Real process termination

Baseline sustained 55 real SIGKILL events and produced 17 excess rows across 3200 operations. Patched_olddeps sustained 41 kills and patched_newdeps 51 kills, each across 3200 operations, and neither produced excess, missing, unacknowledged, or receipt-less rows. SQLite integrity and foreign-key checks passed in all examined trials.

The two patched configurations are reported separately. The kills occurred within eight trials per configuration and may not be independent. Under an additional independence assumption, rule-of-three values of 3/41 = 7.32% and 3/51 = 5.88% are illustrative per-kill upper bounds for patched_olddeps and patched_newdeps, respectively. These are broad upper bounds for this experiment, not estimates of real-world kill rates or application error probabilities. The baseline and patched configurations should not be pooled into a single 92-kill repeated-treatment sample.

Restart-to-healthy median time was 0.65 s baseline, 0.66 s patched_olddeps, and 0.57 s patched_newdeps. Harness-adjusted kill-to-healthy median time was 0.79 s, 0.81 s, and 0.71 s, respectively.

### VI-D. Offline browser continuity (Fig. 3)

Across ten fresh Chromium trials, seven properties were measured: in all ten profiles, observations were queued offline and survived a complete browser restart, were applied once per unique operation while the response was lost, and produced one server-side record after retry. Wilson 95% intervals for these properties were [72.2%, 100%]. Median restart-to-outbox-read time was 0.409 s; reconnect-to-applied time was 0.515 s; and reconnect-to-drained time was 0.713 s.

This is a 10-trial browser result. The browser had a persistent profile and a fresh server/database for each trial, but it does not establish behavior across power loss, storage quotas, real networks, additional browsers, or multi-device deployments.

### VI-E. Timestamp consistency

Experiment E used a patched backend for the backend half, but the raw backend metadata reports only “patched backend” and does not independently establish whether it was patched_olddeps or patched_newdeps. The backend script declares an upper bound of 1800; with 1200 random vectors and 360 DST-targeted vectors, it generated and retained 1560 vectors. No 240-vector loss is indicated by the evidence. Experiment E accepted those 1560 timestamp vectors through the API and 1560 through sync. The backend contributed 7 paths x 1560 = 10,920 comparisons. The frontend contributed 1560 parse comparisons, 9360 wall-clock comparisons, 9360 untouched-edit comparisons, 9350 truncated retype comparisons, 9360 display-format comparisons, and 10 ambiguous later-occurrence comparisons, totaling 39,000. Across 49,920 generated path comparisons, zero mismatches were observed; all ten fall-back cases followed the earlier-instant policy.

The backend oracle used Python integer-microsecond arithmetic and zoneinfo. The frontend timestamp half ran in Node.js/ICU and not in Chromium.

### VI-F. Correction history and invalid requests

Across five seeds, both baseline and patched_olddeps preserved 750 original rows per configuration and modified zero originals. Each configuration rejected 300 invalid requests and created zero rows from those requests. Each created 500 valid corrections and had zero dangling correction targets or foreign-key violations. These results establish unchanged correction behavior rather than an improvement from the transactional change.

### VI-G. Performance and storage (Figs. 7(a) and 7(b))

Experiment G (Fig. 7(a)) used three 5-second repeats per operation/concurrency/configuration. Median-latency code-effect ratios (patched_olddeps/baseline) were 0.98, 1.06 at concurrency 1 and 4 for read_list; 0.86, 0.94 for read_detail; 0.90, 0.67 for write_observation; and 0.97, 0.67 for sync_op. Dependency-effect ratios (patched_newdeps/patched_olddeps) were similarly mixed. For write observation at concurrency 4, median per-repeat latency was lower in the patched configurations (19.0-26.5 ms) than baseline (34.8-48.6 ms), but the median p95 was 87.6 ms baseline versus 103.7-108.2 ms patched. With only three repeats per cell, these results do not establish a median or tail-latency improvement or inferential significance.

Across G cells, server CPU use was approximately 0.84-0.92 of one wall-clock core and throughput ranges overlapped. Thus the measurements do not support a general throughput or resource-cost claim.

Experiment H (Fig. 7(b)) measured 30,000 readback records across three repeated runs at 10,000 queued operations, plus readbacks across three repeats at 100, 1000, and 5000 queued volumes, with zero losses. Median put latency was 0.20 ms at every volume. Median getAll time was 5.9 ms, 54.5 ms, 305.7 ms, and 594.9 ms for 100 through 10000 operations, respectively. Server batch drain measured approximately 216 ops/s for both 100 and 1000 operations. IndexedDB's `tx.oncomplete` does not prove OS-level flush; Chromium's default durability was not evaluated under power loss or storage-quota exhaustion.

## VII. DISCUSSION

The experiments support a narrow engineering conclusion for this code base: separate commits for mutation, receipt, and audit exposed reproducible duplicate and unaudited-state windows, while a single transaction removed those outcomes in the injected-fault and real-kill scenarios examined. Sequential replay and concurrent replay differed substantially in the original implementation; concurrent delivery is directly relevant to concurrent retries and may also inform multi-tab use, but multi-tab behavior was not itself tested.

The browser storage and timestamp findings are separate from the database transaction. Fail-closed browser writes address silent loss of queued state, and the timestamp experiment found no mismatch across the tested conversions and formatting paths. Neither finding establishes clinical workflow correctness or real-time safety.

The comparison is limited by a single machine and environment. Injected-fault probabilities are stress parameters; real kill fractions are workload- and timing-dependent; performance has only three repeats; and browser storage and power-loss limitations remain. Development scripts required defects to be corrected during this project, and only final scripts and raw results are used here.

## VIII. LIMITATIONS AND THREATS TO VALIDITY

The data are synthetic and the workflow is not clinically validated. The system was evaluated on Linux with a shared 1-vCPU container and not on Windows, Python 3.11, real clinical hardware, or dedicated production-class infrastructure. The frontend timestamp half ran in Node rather than Chromium. Real Chromium power-loss and storage-quota exhaustion were not tested. Multi-tab, multi-device, additional-browser, network-fault, and real-world concurrency studies remain incomplete.

Only three independent repeats were used for performance; no significance claim is made. SQLite and this implementation are the only database and code base examined. Dependency upgrades were confounded in patched_newdeps and isolated by patched_olddeps. The baseline is not a different system or a claimed state-of-the-art comparator.

Actor identity is self-declared, audit logging is not tamper-evident, no authentication is evaluated, and no TLS or at-rest encryption deployment was tested. Demonstration thresholds are not clinical guidance. Kill timing, synthetic workloads, and shared CPU scheduling limit external validity.

## IX. ETHICAL AND CLINICAL SCOPE

No human subjects, real patient data, or protected incident evidence were used. No ethics approval for a human-subject evaluation is documented for this synthetic-data study. Any future evaluation involving clinicians or patients requires institutional ethics review and data-governance review. The prototype is not a medical device, has not been clinically validated, performs no automated cardiotocography interpretation, makes no diagnostic or predictive claim, makes no patient-safety or outcome claim, and should not be represented as compliant with clinical standards or the WHO Labour Care Guide.

## X. CONCLUSION AND FUTURE WORK

In this labour-observation research prototype, placing mutation, receipt, generated state, and audit writing in one database transaction and refusing unsafe browser-storage fallback removed duplicate and unaudited-write outcomes in the specified injected-fault and process-termination experiments. The evidence is engineering reliability evidence for a synthetic case study, not clinical-effectiveness evidence.

Future work should include independent replication, additional browser and database implementations, multi-tab and multi-device synchronisation, real power-loss testing, storage-quota testing, authentication and tamper-evident audit, complete literature searches, and—if ethically approved—workflow validation with appropriately governed evaluation participants.

## Table I. Principal Experimental Results

| Experiment | Baseline / comparator | Patched_olddeps | Patched_newdeps | Notes |
|---|---|---|---|---|
| Audit, p=0.2 | 627/3000 unaudited; [19.48%,22.39%] | 0/2373 unaudited; upper bound 0.16% | Not tested | Injected audit-write failure p=0.2. |
| Receipt injection | 277 extra; 105/1500 unacknowledged | 0 extra; 0/1500 unacknowledged | Not tested | Synthetic receipt-phase injection p=0.2. |
| Concurrent 6x delivery | 1024 for 200 operations; 824 extra | 200 for 200 operations; 0 extra | Not tested | No fault injection; concurrent delivery pattern. |
| Real SIGKILL | 17 extra/3200 operations; 55 kills | 0 extra/3200; 41 kills | 0 extra/3200; 51 kills | Eight trials per configuration; configurations reported separately. |
| Offline Chromium | Not applicable | Not tested | 10/10 all properties | Explicitly assigned `patched_newdeps`. |
| Timestamp | Not applicable | Not applicable | Not applicable | Backend was patched, but its dependency configuration could not be independently established; 1560 base vectors, 49,920 path comparisons, 0 mismatch. |
| Correction history | 0/750 originals modified; 0 invalid-request rows | 0/750 originals modified; 0 invalid-request rows | Not tested | Baseline and `patched_olddeps`; five seeds. |

## FIGURES AND TABLES

**Fig. 1.** System architecture.

![System architecture](figures/fig_architecture.png)

**Fig. 2.** Labour-observation workflow represented in the research prototype.

![Clinical workflow](figures/fig_workflow.png)

**Fig. 3.** Offline synchronisation and recovery.

![Offline synchronisation](figures/fig_sync.png)

**Fig. 4.** Audit transaction.

![Audit transaction](figures/fig_audit_txn.png)

**Fig. 5.** Experimental workflow.

![Experimental workflow](figures/fig_experiment_flow.png)

**Fig. 6(a).** Audit completeness under injected audit-write failures, expressed as committed rows without audit.

![Audit completeness](figures/fig_audit_integrity.png)

**Fig. 6(b).** Duplicate clinical rows under concurrent delivery.

![Duplicate clinical rows](figures/fig_sync_duplicates.png)

**Fig. 7(a).** Median latency by configuration and concurrency. Error bars summarize measured repeat ranges and are not confidence intervals.

![Performance](figures/fig_performance.png)

**Fig. 7(b).** IndexedDB outbox growth in Chromium.

![Outbox volume](figures/fig_outbox_volume.png)

**Table I.** Principal experimental results, with configuration attribution where established by the raw metadata.

## REFERENCES

[1] C. Bedwell, K. Levin, C. Pett, and T. Lavender, "A realist review of the partograph: when and how does it work for labour monitoring?," *BMC Pregnancy and Childbirth*, vol. 17, no. 1, art. no. 31, Jan. 2017, doi: 10.1186/s12884-016-1213-4. [Online]. Available: https://link.springer.com/article/10.1186/s12884-016-1213-4

[2] D. B. Demissie, D. K. Kaura, and K. Schreve, "Mapping innovations in partograph technologies: a scoping review from 2000 to 2025," *Frontiers in Global Women's Health*, vol. 6, art. no. 1618317, Dec. 2025, doi: 10.3389/fgwh.2025.1618317.

[3] M. S. Balikuddembe, N. M. Tumwesigye, P. K. Wakholi, and T. Tylleskär, "Computerized childbirth monitoring tools for health care providers managing labor: a scoping review," *JMIR Med. Inform.*, vol. 5, no. 2, p. e14, 2017, doi: 10.2196/medinform.6959.

[4] L. E. Litwin, C. Maly, A. R. Khamis, C. Hiner, J. Zoungrana, K. Mohamed, M. Drake, M. Machaku, M. Njozi, S. A. Muhsin, Y. K. Kulindwa, and P. P. Gomez, "Use of an electronic Partograph: feasibility and acceptability study in Zanzibar, Tanzania," *BMC Pregnancy and Childbirth*, vol. 18, no. 1, art. no. 147, 2018, doi: 10.1186/s12884-018-1760-y.

[5] J. P. Vogel et al., "Usability, acceptability, and feasibility of the World Health Organization Labour Care Guide: a mixed-methods, multicountry evaluation," *Birth*, vol. 48, no. 1, pp. 66--75, 2021, doi: 10.1111/birt.12511.

[6] A. Rule, M. F. Chiang, and M. R. Hribar, "Using electronic health record audit logs to study clinical activity: a systematic review of aims, measures, and methods," *J. Am. Med. Inform. Assoc.*, vol. 27, no. 3, pp. 480--490, 2020, doi: 10.1093/jamia/ocz196.

[7] M. Kleppmann, A. Wiggins, P. van Hardenberg, and M. McGranaghan, "Local-first software: you own your data, in spite of the cloud," in *Proc. 2019 ACM SIGPLAN Int. Symp. New Ideas, New Paradigms, and Reflections on Programming and Software (Onward!)*, pp. 154--178, 2019, doi: 10.1145/3359591.3359737.

[8] P. Helland, "Life beyond Distributed Transactions: an Apostate's Opinion," in *Proc. 3rd Biennial Conf. Innovative Data Systems Res. (CIDR)*, Asilomar, CA, USA, 2007, pp. 132--141. [Online]. Available: https://ics.uci.edu/~cs223/papers/cidr07p15.pdf

[9] M. Shapiro, N. Preguiça, C. Baquero, and M. Zawirski, "Conflict-Free Replicated Data Types," in *Proc. 13th Int. Symp. Stabilization, Safety, and Security of Distributed Systems (SSS 2011)*, Grenoble, France, 2011, in Lecture Notes in Computer Science, vol. 6976, Springer, pp. 386--400, doi: 10.1007/978-3-642-24550-3_29. [Online]. Available: https://link.springer.com/book/10.1007/978-3-642-24550-3

[10] S. A. Crosby and D. S. Wallach, "Efficient Data Structures for Tamper-Evident Logging," in *Proc. 18th USENIX Security Symp.*, Montreal, Quebec, Canada, Aug. 2009, pp. 317--334. [Online]. Available: https://www.usenix.org/conference/usenixsecurity09/technical-sessions/presentation/efficient-data-structures-tamper-evident; official paper PDF: https://static.usenix.org/events/sec09/tech/full_papers/crosby.pdf

[11] Google, "Design guidelines for offline and sync," Open Health Stack documentation. [Online]. Available: https://developers.google.com/open-health-stack/design/offline-sync-guideline (accessed Dec. 13, 2026).
