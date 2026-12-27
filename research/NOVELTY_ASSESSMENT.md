# Novelty Assessment

**Bottom line (honest):** I found **no defensible novelty in any individual component** (digital labour monitoring, offline-first design, idempotent receipts, audit logging, deterministic rule traces). All are established. A **narrow, modest contribution** may be defensible, and only as an *evidence-backed engineering case study*, subject to the search gaps listed in `LITERATURE_REVIEW.md` section D.

## What is already established
* Digital/electronic partographs and decision-support labour tools exist and have been evaluated for feasibility and acceptability [2][3][4]; the WHO Labour Care Guide is the current WHO design [5].
* Offline-first / local-first design [7]; conflict-free replication [9]; idempotent message handling by remembering processed operations [8]; ACID transactions (textbook).
* EHR audit logging is mandated and widely studied [6]; tamper-evident logging is a separate, studied problem [10].

## What the retrieved literature does not adequately address (not proven absent)
1. Labour-monitoring papers I retrieved evaluate usability, acceptability, adherence and feasibility; **none that I found reports crash-consistency, duplicate-record or audit-completeness measurements** of the software.
2. I found no retrieved source that **quantifies** how an offline clinical queue behaves under real process crashes with and without a same-database receipt+audit transaction.

## Contribution candidates and verdicts
| Candidate (from the master prompt) | Verdict | Evidence |
|---|---|---|
| 1. Integrated offline-first workflow | **Not independently novel.** Defensible only as part of the case study. | Established principle [7]; E2E 47/47 and Exp. A 10/10 show it works, not that it is new. |
| 2. Transactionally consistent, traceable observation/correction history | **Not novel (standard ACID).** Defensible as a *documented defect-and-fix with measurements*. | Exp. D: 627/3,000 unaudited rows before vs 0/2,373 after under p=0.2 injection; Exp. F shows history preservation was already correct before the change. |
| 3. Deterministic descriptive analysis with transparent rule traces | **Not novel.** Similar rule-based reminders/alerts exist [4]; this one is explicitly non-predictive and non-clinical. | Hand-calculated numeric tests; no clinical validation. |
| 4. Reproducible evaluation of offline continuity, sync recovery, audit integrity, consistency | **Most defensible**, as a *methodological/engineering contribution*: a documented, scripted, fault-injection + real-kill evaluation with raw data and a comparator (the same product before the fix). | Exp. A-I with raw results; baseline vs patched; real SIGKILL: 17 extra rows from 55 kills (original) vs 0 in 92 kills (patched). |

## Which claims must be weakened or removed
* **Remove**: any claim that offline-first, audit logging, explainability or idempotency are novel; any "first" claim; any clinical, outcome, safety, compliance or regulatory claim; any claim of tamper-evident or authenticated audit.
* **Weaken**: "eliminates duplicates/unaudited rows" -> "no duplicates/unaudited rows were observed in these specific synthetic experiments (0 in 2,373 rows; 0 in 92 kills)". The 95% upper bounds (Wilson 0.16% of rows; rule-of-three 3.3% per kill over 92 kills) must accompany it.
* **Scope**: results are for one code base, SQLite, one machine, synthetic faults; they do not generalise to other systems.

## Recommended narrower contribution
"An open, reproducible fault-injection evaluation showing that a single-database transaction around mutation, idempotency receipt and audit record closes a measurable duplicate/unaudited-write window in an offline-first clinical-observation PWA, compared against the same system before the change." Frame it as a **case study / engineering experience report**, not as a new architecture.

## Open threats to this assessment
Incomplete literature search (no IEEE/ACM databases; no health-IT sync systems such as DHIS2/OpenMRS/CommCare technical papers; no medical-device software standards). A competent reviewer could easily point to prior work on offline-capable health apps; the authors must complete that search.
