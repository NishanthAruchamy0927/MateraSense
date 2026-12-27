> **DRAFT: pending author review, venue selection and venue-specific template.** Not peer reviewed. Not clinically validated. All data are synthetic. Author names, affiliations, funding and ethics statements are placeholders for the authors. References marked in section "Unverified items" must be re-checked before submission.

# Closing the Commit-Receipt-Audit Crash Window in an Offline-First Labour-Observation Prototype: A Fault-Injection Case Study

*(Provisional working title was "MaternaSense AI: An Offline-First, Auditable and Explainable Architecture for Digital Labour Monitoring". The literature review and results did not support an architecture-novelty claim, so the focus was narrowed.)*

**Authors:** [to be completed by the authors]

## Abstract
Digital labour-monitoring tools are increasingly proposed for low-connectivity settings, yet the software-reliability properties of their offline queues and audit trails are rarely reported. We describe a research prototype (React/TypeScript PWA with an IndexedDB outbox; FastAPI/SQLite back end) whose original implementation committed the clinical mutation, the idempotency receipt and the audit record in separate transactions. Using seeded **synthetic** workloads, deliberately injected faults and real `SIGKILL`s of a live server, we compared the original code with a patched version that places all three in a single database transaction and makes browser storage fail closed. Under injected audit-write failures (p=0.2), 627 of 3,000 committed clinical rows (20.9%) lacked an audit record in the original code versus 0 of 2,373 after the change. With 6 concurrent deliveries of the same synchronised operation, the original stored 1,024 rows for 200 operations; the patched code stored 200. Across 55 real server kills the original produced 17 duplicate rows in 3,200 operations; across 92 kills the patched code produced none (6,400 operations), with intact SQLite integrity checks. In a real Chromium browser with a persistent profile, 10 of 10 trials completed offline entry, full browser restart and recovery from a lost synchronisation answer with exactly one server record. 49,920 timestamp comparisons across API, storage, export, sync and frontend formatting showed no mismatch. No latency penalty was measured. These results are specific to one code base and synthetic faults; the work makes **no clinical, outcome, safety or regulatory claim**.

**Keywords:** offline-first, digital partograph, labour monitoring, idempotent synchronisation, audit logging, fault injection, progressive web application.

## I. Introduction
Monitoring labour is central to intrapartum care, and the paper partograph has long been recommended for it, although evidence of its effect on outcomes is inconclusive and its use is often poor [1]. Digital partographs and decision-support tools have been proposed to address documentation and usability problems [2], [3], [4]. A 2017 scoping review found most computerised labour-monitoring tools at design or implementation stage, with no clinical-outcome studies [3]; a 2025 scoping review of 13 studies still concluded that more research is needed [2]. The literature we retrieved evaluates feasibility, acceptability and adherence; we did not find reports quantifying crash consistency, duplicate records or audit completeness of the software itself. (This is a statement about our limited search, not proof of absence; see Section IX.)

**Contribution (deliberately modest).** We do not claim a new architecture. Offline-first design [7], idempotent processing by remembering processed operations [8], conflict-free replication [9] and audit logging [6] are established. Our contribution is an **open, reproducible fault-injection and real-crash evaluation of one concrete design change**, measured against the same system before the change, together with the defects the evaluation exposed.

## II. Problem statement and motivation
An offline client queues observations and later synchronises them. Three records must stay consistent through failures: the clinical row, the receipt that makes retries safe, and the audit record. If they are committed separately, a crash between commits can create duplicates (clinical row without receipt), unaudited changes (clinical row without audit) or stuck operations. In the original prototype, the in-browser queue additionally fell back silently to volatile memory when IndexedDB failed, so a clinician could believe an entry was saved when it was not.

## III. Related work and research gap
*Digital labour monitoring.* The ePartogram, a tablet decision-support tool with reminders and alerts, was found feasible and acceptable in a mixed-methods study of 23 skilled birth attendants and 103 women, but quality of care was not measured [4]. mLabour, DAKSH and others are reported in pilots (partly grey literature, Section "Unverified items"). The WHO Labour Care Guide, a paper-based next-generation partograph, was evaluated across 12 facilities in 6 countries (136 practitioners, 1,226 women) for usability and feasibility [5]. *Offline and sync.* Local-first software proposes seven ideals including offline operation [7] and discusses CRDTs [9]; practitioner guidance recommends that primary workflows finish offline with visible sync status [11]. Idempotent processing by recording processed operations is a standard pattern [8]. *Audit and provenance.* EHR audit logs are mandated and heavily reused for research [6]; tamper-evident logging is a distinct problem [10]. **Gap:** in the sources we retrieved, none reports a measurement of crash-consistency, duplicate-record or audit-completeness behaviour of an offline labour-monitoring queue. We therefore frame the study as a case study, not as filling an established gap.

## IV. System and method
**Architecture** (Fig. 1). A React 18/TypeScript PWA stores a read cache, a durable outbox and metadata in IndexedDB; a FastAPI service with SQLAlchemy persists to SQLite (WAL, foreign keys on). The clinical workflow is shown in Fig. 2; it is a research workflow, not a clinical protocol, and its alerts are demonstration rules.

**Transactional change** (Fig. 4). Every mutation runs inside `atomic()`: the clinical change, generated alerts/events, the audit record and, for synchronised operations, the receipt are flushed and committed once; any exception rolls everything back. A concurrent loser of the receipt primary key rolls back and returns `duplicate`. This is a single-database ACID transaction, **not** a distributed transaction; browser and server are coordinated by idempotent retry. Audit records (schema v2) carry an operation id, a source, a self-declared actor flag and minimised before/after values; they are **not tamper-evident** and actors are **not authenticated**.

**Synchronisation and recovery** (Fig. 3). Each queued operation has a client-generated id. The browser removes it only after the server answers `applied` or `duplicate`. Conflict policy: observations and handovers are append-only; alert transitions are server-arbitrated, and a late transition on a resolved alert returns `conflict` and stays visible. Storage is **fail-closed**: when IndexedDB is unavailable, full or blocked, the write is refused with an explicit message.

**Configuration governance.** Threshold updates are type- and relation-validated and recorded in an append-only version history; observations and alerts are stamped with the version in force. (Bounds are technical sanity limits, not clinical recommendations.)

## V. Experimental setup
Experiments (Fig. 5) used **synthetic** data (seeded generators; no real patient data) in a single shared Linux container with 1 vCPU and about 4 GB RAM (Python 3.12.3, Node 22, Chromium 158). Comparator: the original backend ("original") vs the patched backend, each on a fresh disposable SQLite database. *Injected faults are synthetic*: seeded exceptions in the audit write (D) or receipt construction (C) with p=0.2. *Real faults*: `SIGKILL` of a live server every 0.15-0.6 s while a client pushed 400 operations (B/I; 8 trials per configuration; original and patched code were also run with the patched code on both old and upgraded dependency sets). Browser experiment A used Playwright-driven Chromium with a persistent profile (10 trials). Timestamp experiment E used 1,560 instants (random plus DST-neighbourhood, offsets +-14 h, 0/3/6 fractional digits) with an independent oracle (integer-microsecond arithmetic; Python `zoneinfo`). Proportions use Wilson 95% intervals; zero-event results use the rule-of-three bound; performance uses medians/percentiles with ranges over 3 repeats; no significance tests were run.

## VI. Results
**Audit integrity (D).** With no faults both versions had 0 of 900 committed rows unaudited. With p=0.2 injected audit-write failures, the original committed 3,000 rows of which 627 (20.9%, Wilson 95% CI 19.5-22.4%) had no audit record; the patched code committed 2,373 rows, 0 unaudited (upper bound 0.16%), because failed requests rolled back entirely (Fig. 6).

**Idempotency and recovery (C, B/I).** Under receipt-phase injection (1,500 unique operations, retried up to 8 times) the original stored 277 extra rows and never acknowledged 105 operations; the patched code stored none and acknowledged all. With 6 concurrent deliveries of one operation (200 operations) the original stored 1,024 rows; the patched code, 200. Sequential triple delivery produced no duplicates in either version. Under real kills the original produced 17 extra rows over 3,200 operations and 55 kills; the patched code produced 0 extra and 0 missing rows over 6,400 operations and 92 kills (two dependency sets), and every database passed `integrity_check` and the foreign-key check (Fig. 6). The 95% upper bound on duplicates per kill for the patched code is about 3/92 = 3.3%. Server start-to-healthy time had a median of 0.57-0.66 s.

**Offline continuity (A).** In 10 of 10 fresh trials (Wilson 95% lower bound 0.72), an observation entered offline was queued, survived a complete browser restart, was applied by the server while its answer was deliberately lost, and the retry produced exactly one record; the outbox drained a median of 0.71 s after reconnection. (Single configuration, no comparator.)

**Timestamps (E).** All 49,920 comparisons agreed: seven backend paths for 1,560 instants, and frontend parsing, local wall-clock conversion, edit round-trip and display against the oracle. Ten fall-back cases followed the documented earlier-instant policy. (The frontend half ran in Node, not Chromium.)

**Data integrity (F).** Both versions preserved originals when correcting (0 of 750 modified) and rejected 300 invalid requests without creating rows; correction preservation is therefore not an improvement of this work.

**Cost (G, H).** Transactional commits did not increase median latency (median ratios 0.86-0.98 of the original at concurrency 1); at concurrency 4 median write latency was lower (19.0-26.5 ms vs 34.8-48.6 ms across 3 repeats), but p95 was not (108 ms vs 88 ms). Throughput was CPU-bound. In Chromium, 10,000 queued operations were stored without loss (put median 0.2 ms) but reading the whole outbox took 595 ms (Fig. 7).

## VII. Discussion
The measurements support a narrow engineering conclusion: in this code base, separate commits for mutation, receipt and audit produced reproducible duplicate and unaudited-write windows that real process kills reached, and a single transaction removed them in the tested scenarios without measurable median-latency cost. The concurrent-replay result is practically relevant because several browser tabs share one outbox. Two findings were not about concurrency or crashes: a silent volatile-storage fallback in the browser and a research-summary double-count of corrected observations; both were fixed. We do not claim that the original design's failure rates represent other systems; injected-fault percentages are stress settings.

## VIII. Limitations and threats to validity
Synthetic data and faults; one code base, SQLite and machine; 1 vCPU shared by client and server; no Windows, Python 3.11, other browsers, multi-tab, multi-device, power-loss, or real storage-quota tests; relaxed IndexedDB durability; only 3 repeats for performance; frontend timestamp half in Node; the comparator is the same product before the change; no authentication, no tamper evidence, no rate limiting, no TLS or encryption at rest; thresholds are demonstration values; the dependency set was also upgraded (isolated by a separate configuration). Development required repairs of several harness defects; only results from the final scripts are reported.

## IX. Ethical considerations
No human subjects and no real patient data were used. Any evaluation with clinicians or patients would require institutional ethics approval and data-governance review. The prototype is not clinically validated, makes no diagnostic or predictive claim, performs no automated CTG interpretation, does not claim conformance with the WHO Labour Care Guide, and is not a medical device.

## X. Conclusion and future work
Placing mutation, receipt and audit in one database transaction, and failing closed on browser storage errors, removed measurable duplicate and unaudited-write windows in an offline-first labour-observation prototype under synthetic faults and real server crashes. Future work: independent replication, multi-tab/multi-device and real power-loss tests, storage-quota tests, authentication and tamper-evident audit, a complete literature search (IEEE Xplore, ACM DL, health-IT synchronisation systems), usability and clinical-governance studies with ethics approval.

## Figures
![Fig. 1 System architecture](figures/fig_architecture.png)
![Fig. 2 Clinical workflow (research prototype)](figures/fig_workflow.png)
![Fig. 3 Offline synchronisation and recovery](figures/fig_sync.png)
![Fig. 4 Audit transaction](figures/fig_audit_txn.png)
![Fig. 5 Experimental workflow](figures/fig_experiment_flow.png)
![Fig. 6a Audit completeness under injected faults](figures/fig_audit_integrity.png)
![Fig. 6b Duplicate clinical rows](figures/fig_sync_duplicates.png)
![Fig. 7a Latency by configuration](figures/fig_performance.png)
![Fig. 7b Outbox growth in Chromium](figures/fig_outbox_volume.png)

Table I (all values from `experiments/EXPERIMENT_RESULTS.md`): see Section VI; full tables with confidence intervals are in that file.

## References (verified from retrieved pages; re-verify before submission)
[1] C. Bedwell, K. Levin, C. Pett, and T. Lavender, "A realist review of the partograph: when and how does it work for labour monitoring?," *BMC Pregnancy and Childbirth*, 2017, doi: 10.1186/s12884-016-1213-4.
[2] Demissie, Kaura and Schreve (full author list not verified), "Mapping innovations in partograph technologies: a scoping review from 2000 to 2025," *Frontiers in Global Women's Health*, 2025, doi: 10.3389/fgwh.2025.1618317.
[3] M. S. Balikuddembe, N. M. Tumwesigye, P. K. Wakholi, and T. Tylleskär, "Computerized childbirth monitoring tools for health care providers managing labor: a scoping review," *JMIR Med. Inform.*, vol. 5, no. 2, p. e14, 2017, doi: 10.2196/medinform.6959.
[4] L. E. Litwin *et al.*, "Use of an electronic Partograph: feasibility and acceptability study in Zanzibar, Tanzania," *BMC Pregnancy and Childbirth*, 2018, doi: 10.1186/s12884-018-1760-y.
[5] J. P. Vogel *et al.*, "Usability, acceptability, and feasibility of the World Health Organization Labour Care Guide: a mixed-methods, multicountry evaluation," *Birth*, vol. 48, no. 1, pp. 66-75, 2021, doi: 10.1111/birt.12511.
[6] A. Rule, M. F. Chiang, and M. R. Hribar, "Using electronic health record audit logs to study clinical activity: a systematic review of aims, measures, and methods," *J. Am. Med. Inform. Assoc.*, vol. 27, no. 3, pp. 480-490, 2020, doi: 10.1093/jamia/ocz196.
[7] M. Kleppmann, A. Wiggins, P. van Hardenberg, and M. McGranaghan, "Local-first software: you own your data, in spite of the cloud," in *Proc. Onward! 2019 (ACM SIGPLAN)*, Athens, Greece, 2019, pp. 154-178, doi: 10.1145/3359591.3359737.
[8] P. Helland, "Life beyond distributed transactions: an apostate's opinion," in *Proc. 3rd Biennial Conf. Innovative Data Systems Research (CIDR)*, Asilomar, CA, USA, Jan. 2007.
[9] M. Shapiro, N. Preguiça, C. Baquero, and M. Zawirski, "Conflict-free replicated data types," in *Stabilization, Safety, and Security of Distributed Systems (SSS 2011)*, LNCS 6976, Springer, 2011, pp. 386-400, doi: 10.1007/978-3-642-24550-3_29.
[10] S. A. Crosby and D. S. Wallach, "Efficient data structures for tamper-evident logging," in *Proc. 18th USENIX Security Symp.*, Montreal, QC, Canada, Aug. 2009, pp. 317-334.
[11] Google, "Design guidelines for offline & sync," Open Health Stack documentation, https://developers.google.com/open-health-stack/design/offline-sync-guideline (technical documentation; accessed during this work).

## Unverified items (not cited as evidence above)
mLabour (Schweers, Khalid, Underwood; *Procedia Engineering* 2016; DOI/pages not verified; grey-literature reports of nurse trials and an 18% adherence figure); DAKSH pilot (authors/venue not verified); *PLOS ONE* 2019 electronic-vs-paper partograph crossover study (doi 10.1371/journal.pone.0222314; authors not verified); *Cureus* 2025 systematic review (doi 10.7759/cureus.82295; authors not verified).

## Supplementary materials
Source, tests, raw results, scripts and analyses: release package (`experiments/`, `reports/`).
