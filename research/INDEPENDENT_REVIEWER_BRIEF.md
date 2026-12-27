# Independent Reviewer Brief: MaternaSense AI

## Purpose

This brief describes the evidence package for an external technical reviewer who did not implement the system or generate the experiments. It is not an endorsement or a claim of successful independent review.

## 1. Research question and claimed contribution

The project studies consistency between three server-side states during offline synchronisation:

1. the clinical mutation;
2. the idempotency receipt used to recognize retries; and
3. the audit record.

The narrow contribution is a reproducible fault-injection and real-process-crash case study comparing the original implementation with a patched implementation. The evidence is synthetic and not clinically validated. It does not establish novelty in individual mechanisms such as offline-first queues, ACID transactions, or audit logging.

## 2. System architecture and commit–receipt–audit problem

The system is a React/TypeScript progressive web application with an IndexedDB cache and outbox, backed by FastAPI/SQLAlchemy and SQLite. The patched design places synchronisation mutations, receipts, generated alerts/events, and audit records in one SQLite transaction per operation.

A receipt primary key allows duplicate deliveries to return a stored duplicate result instead of applying the operation again. Rejected operations are not receipted. The system is explicitly a single-database implementation, not a distributed transaction system.

## 3. Offline-first behavior

The browser stores queued operations in IndexedDB and sends them in batches of up to 50. On network failure or unreadable response, operations remain queued. When the server has applied an operation but the answer is lost, the client may retry and receive `duplicate`. The client removes an operation only after `applied` or `duplicate` is returned.

IndexedDB `tx.oncomplete` is transaction completion in the browser, not proof of OS-level flush or power-loss durability. Real storage-quota exhaustion, power loss, multi-tab exclusivity, and multi-device behavior were not established.

## 4. Experiment overview

### Experiment A — Offline browser restart and lost response

Ten fresh Chromium profiles used one synthetic observation. The protocol tested queue persistence, full browser restart, lost first sync response, retry, and exactly one server-side record per unique operation in the evaluated run.

### Experiments B/I — Real process termination

Eight trials per configuration sent 400 operations and issued real SIGKILL signals. Separate raw files cover `baseline`, `patched_olddeps`, and `patched_newdeps`. Results include 55 kills baseline, 41 kills patched_olddeps, and 51 kills patched_newdeps. The two patched configurations are not pooled as an inferential sample.

### Experiment C — Receipt and duplicate delivery

Receipt-phase fault injection, sequential replay, and six-way concurrent delivery were tested. Baseline and patched_olddeps raw results are retained. Concurrency was in-process and should not be generalized to multi-process deployments.

### Experiment D — Audit-write failure injection

Synthetic audit-write exceptions at p=0.2 were applied to baseline and patched_olddeps. The p=0.2 values are stress settings, not real-world failure rates.

### Experiment E — Timestamp consistency

One seed, 1560 generated and retained vectors, 49,920 path comparisons, and zero mismatches were retained. The 49,920 number is not 49,920 independent observations. The backend dependency attribution remains unresolved. The frontend half ran in Node/ICU, not Chromium.

### Experiment F — Corrections and invalid requests

Five seeds in baseline and patched_olddeps tested 150 original observations, 60 invalid requests, and 100 correction attempts per seed. The configuration showed unchanged append-only correction behavior.

### Experiment G — Performance

Four operations, concurrency 1 and 4, and three 5-second repeats per cell were measured in a shared 1-vCPU Linux sandbox. No significance testing or general throughput claim is supported.

### Experiment H — IndexedDB outbox volume

Three real-Chromium repeats were used for 100, 1000, 5000, and 10000 queued operations. The 10,000-operation volume produced 30,000 readbacks across repeated runs, not 30,000 independent observations. Browser quota exhaustion and power loss were not tested.

### Experiment I

No separate Experiment I artifact or protocol table was retained. I is represented within the B/I process-crash evidence and documentation.

## 5. Evidence locations

- Final manuscript: `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- Protocol: `experiments/EXPERIMENT_PROTOCOL.md`
- Experiment results: `experiments/EXPERIMENT_RESULTS.md`
- Raw results: `experiments/raw_results/`
- Analysis scripts: `experiments/analysis/`
- Experiment drivers: `experiments/scripts/`
- Backend implementation: `backend/app/`
- Frontend implementation: `frontend/src/`
- Frontend offline tests: `frontend/tests/offline.test.ts`
- Backend tests: `backend/tests/test_audit_integrity.py`
- Stage reviews: `reports/`, `research/STAGE11_REVIEW_RECONCILIATION.md`, `research/STAGE12_FINAL_EVIDENCE_AUDIT.md`, `research/STAGE13_CORRECTION_LOG.md`
- Submission checklist: `research/FINAL_SUBMISSION_CHECKLIST.md`
- Verified release snapshot: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip`
- Extracted release manifest: `RELEASE_MANIFEST.md`

## 6. Important methodological caveats

- Synthetic faults and workloads do not estimate real clinical failure frequencies.
- SIGKILL kills are sparse and timing-dependent; kill counts are clustered within trials.
- Most performance evidence has only three repeats.
- Timestamp comparisons are repeated path checks and are not independent samples.
- The browser evidence is Chromium-only and persistent-profile-only.
- `tx.oncomplete` does not establish physical storage durability.
- In-process thread concurrency is not a multi-process or multi-instance concurrency proof.
- Baseline is the same project before the change, not a state-of-the-art competitor.
- The literature search is explicitly incomplete.

## 7. Explicit non-claims

- No clinical validation or patient-safety improvement is claimed.
- No medical-device status or regulatory compliance is claimed.
- No diagnostic, predictive, or automated-CTG interpretation capability is claimed.
- No real-patient or human-subject evaluation is claimed.
- No tamper-evident, immutable, or cryptographically signed audit log is claimed.
- No distributed exactly-once guarantee is claimed.
- No general multi-process or multi-instance correctness claim is claimed.
- No production scalability guarantee is claimed.
- The prior technical review was a same-agent self-review, not genuine independent review.

## 8. Reviewer tasks

Please:

1. Reproduce or inspect selected C/D audit and sync experiments and compare raw JSON to aggregate tables.
2. Trace Experiment E's 1560 retained vectors to all 49,920 path comparisons and confirm the backend/frontend vector set.
3. Review SQLAlchemy and SQLite transaction boundaries, including nested `atomic()`, rollback, and receipt uniqueness.
4. Inspect concurrent request handling and distinguish in-process threads from multi-process correctness.
5. Inspect browser IndexedDB transactions, outbox retry, lost-answer handling, and quota/fail-closed behavior.
6. Verify that real-SIGKILL results and rule-of-three bounds are not overstated.
7. Assess whether the three-repeat performance experiments support only descriptive conclusions.
8. Check the dependency and environment records for old/new pinned configurations and Python/Node/Chromium provenance.
9. Verify bibliography [1], [8], [9], and [10], and identify whether reference [11] needs an author, year, volume, page, DOI, or access-date completion.
10. Identify unsupported novelty, clinical, safety, durability, concurrency, and scalability claims.

## 9. Reviewer feedback template

### Major issues

- Issue:
- Evidence:
- Why it matters:
- Recommended correction:
- Confidence:

### Minor issues

- Issue:
- Evidence:
- Recommended correction:

### Reproducibility findings

- Successfully reproduced:
- Could not reproduce:
- Missing metadata:

### Evidence gaps

- Missing experiment:
- Missing configuration:
- Missing raw record:

### Recommendation

- Accept as a research case study.
- Revise and return.
- Reject or materially narrow.

### Overall rationale

Provide a concise evidence-grounded rationale. Include any claim that remains too strong for the available evidence.
