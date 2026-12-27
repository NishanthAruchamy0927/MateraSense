# Stage 13 Evidence-Based Correction Log

Date: 2026-12-14

## Purpose

This log records the minimal current-document corrections justified by Stage 12. It does not rewrite historical audit reports or regenerate evidence.

## Experiment E sample count

- Updated `experiments/EXPERIMENT_PROTOCOL.md` to state that `N=1800` is a configured upper bound, while 1200 random vectors plus 360 DST-targeted vectors produced 1560 generated and retained vectors.
- Updated `experiments/EXPERIMENT_RESULTS.md` to state that no 240-vector loss is indicated and that 49,920 is a count of path comparisons, not independent vector observations.
- Updated `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` to preserve unresolved backend dependency attribution and describe 1560 base vectors with 49,920 path comparisons.

No script or raw JSON was changed.

## Unsupported 80-concurrency-repetition claim

The claim appeared in:

- `reports/INDEPENDENT_TECHNICAL_REVIEW.md`: “concurrency tests repeated 80x”.
- `reports/DATABASE_AND_AUDIT_INTEGRITY_REPORT.md`: “concurrency tests ran 80 times with 0 failures”.

Retained evidence includes:

- ThreadPoolExecutor tests for duplicate patients and duplicate sync operations in `backend/tests/test_audit_integrity.py`.
- In-process concurrent Experiment C trials.
- Real-SIGKILL Experiment B/I trials.

Retained evidence does not contain a command, script, test log, raw result, or result table establishing 80 independent repetitions. It is not possible to determine whether “80” meant test invocations, individual operations, independent trials, or source-bucket repetitions.

Disposition: the unsupported 80-repetition wording is not added to current evidence summaries and must not be relabelled as a reproducible result. Historical reports remain unchanged; the current submission checklist records the claim as unsupported and independent review as pending.

## Bibliography updates

The current manuscript and checklist now distinguish verified metadata:

- [1] Springer article, article 31, volume 17, issue 1, 2017, DOI and official URL.
- [8] Pat Helland, CIDR 2007, pages 132–141, and official CIDR PDF.
- [9] Shapiro et al., SSS 2011, Grenoble, France, LNCS 6976, pages 386–400, DOI, and Springer proceedings URL.
- [10] Crosby and Wallach, 18th USENIX Security Symposium, 2009, Montreal, Quebec, pages 317–334, official USENIX record and paper PDF. No DOI was asserted.

## Statistical and claim clarifications

- Experiment A is described as seven properties measured across the same ten fresh browser profiles.
- Experiment H is described as repeated readback measurements, including 30,000 readbacks across three 10,000-operation runs.
- Experiment B/I remains split by dependency configuration, and rule-of-three wording is conditional on an independence assumption and clustered-trial caveat.
- Experiment G remains a descriptive n=3-per-cell result with no significance claim.
- Idempotency language is narrowed to one server-side record per unique operation in the evaluated retry/fault scenarios rather than distributed exactly-once delivery.

## Files changed

Existing files permitted for correction:

- `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- `research/FINAL_SUBMISSION_CHECKLIST.md`
- `experiments/EXPERIMENT_PROTOCOL.md`
- `experiments/EXPERIMENT_RESULTS.md`

New file:

- `research/STAGE13_CORRECTION_LOG.md`

No source code, tests, scripts, raw results, analysis scripts, figures, databases, incident evidence, ZIP, or manifest was modified.