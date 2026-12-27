# MaternaSense AI — Offline-First Labour-Observation Research Prototype

**Synthetic data only. This is research software, not a clinically validated system or medical device. It makes no diagnostic, predictive, patient-safety, clinical-outcome, or regulatory claim.**

## Snapshot and status

The verified release ZIP is an immutable earlier snapshot. It contains the original manuscript draft and earlier versions of some frontend and E2E files; it does not contain the later final-reviewed manuscript candidate or the Stage 23/24 E2E workflow. The current working tree contains documented later UI, experiment-documentation, and test-only changes. See [`research/STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md`](research/STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md) and [`research/STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md`](research/STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md) for version and preservation details. This README is a post-release documentation update; the existing ZIP and `RELEASE_MANIFEST.md` have not been regenerated.

The current manuscript candidate is [`research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`](research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md). It is an internally reviewed working manuscript, not externally peer reviewed or formatted for a selected venue. Author and venue details remain unconfirmed.

## Contents

| Path | Content |
|---|---|
| `backend/`, `frontend/`, `e2e/`, `scripts/`, Docker files | Research-prototype application and test sources. |
| `experiments/` | Protocol, scripts, preserved synthetic raw results, analyses, result tables, and original-backend comparator. |
| `research/` | Manuscript versions, literature and evidence reviews, submission checklist, stage reports, and figures. The current bibliography has eleven entries. |
| `reports/`, `documentation/` | Verification records, historical reports, and inherited documentation. |

## Experimental findings

The retained experiments use seeded synthetic workloads, injected faults, disposable SQLite databases, and browser tests. In the audit-write experiment, the original implementation had 627 unaudited rows among 3,000 committed rows. In the receipt-phase experiment it stored 277 excess rows and left 105 of 1,500 operations unacknowledged. Under six concurrent deliveries, it stored 1,024 rows for 200 unique operations. The patched implementation had zero excess rows in the corresponding tested scenarios.

For the real-process-termination experiment, the baseline recorded 17 excess rows across 3,200 operations and 55 SIGKILL events. `patched_olddeps` and `patched_newdeps` were tested separately: each had zero excess rows across 3,200 operations, with 41 and 51 kills respectively. These are configuration-specific results from this synthetic workload, not a general failure-rate estimate.

Performance results were mixed across operations and concurrency levels. Each cell had three repeats and no significance test; the results establish neither a general latency cost nor a general performance improvement. See [`experiments/EXPERIMENT_RESULTS.md`](experiments/EXPERIMENT_RESULTS.md) and the limitations in [`experiments/EXPERIMENT_PROTOCOL.md`](experiments/EXPERIMENT_PROTOCOL.md).

## Scope and ethics

All experiment data are synthetic. No human-subject evaluation or clinical validation was conducted. The application is not a medical device, provides no validated diagnosis or prediction, and makes no patient-safety or outcome claim. It does not interpret real CTG data and is not represented as conforming to the WHO Labour Care Guide. Actor identity is not authenticated by the prototype, and its audit records are not cryptographically tamper-evident. The experiments do not establish verified multi-device synchronization, real-world hospital deployment, or clinical workflow validity.

## Start here

1. Read [`INSTALLATION.md`](INSTALLATION.md) for the documented clean Linux setup and disposable demo.
2. Read [`EXPERIMENT_REPRODUCTION.md`](EXPERIMENT_REPRODUCTION.md) before any experiment. Commands overwrite fixed output paths within their working tree; follow its unique-copy workflow and do not run against the preserved project or release.
3. Read [`research/REPRODUCIBILITY_GUIDE.md`](research/REPRODUCIBILITY_GUIDE.md) for environment records, output separation, and artifact traceability.
4. Read [`research/FINAL_SUBMISSION_CHECKLIST.md`](research/FINAL_SUBMISSION_CHECKLIST.md) for open author, venue, reference, and independent-review requirements.

Relative paths are from this repository root. The immutable ZIP and its manifest remain the only verified release snapshot; this updated working tree is not a regenerated archive.
