# Technical Review (Stage 10)

**Independence statement.** This review was performed **by the same AI agent that implemented the changes**, using a deliberately adversarial checklist after implementation and after generating results. It is a *self-review*, **not** an independent review. A genuinely independent review (another engineer or reviewer) has **not** been performed and is recommended before any submission.

| # | Review item | Finding | Resolution |
|---|---|---|---|
| T1 | Hidden data loss in `atomic()` | Reviewed nested depth handling; a failed commit inside an outer scope rolls back everything; tests inject failures at audit/receipt/clinical phases | No loss path found; covered by 12 failure-injection tests |
| T2 | Original tests lacked power to detect the defects | Negative control: 11/12 new fault tests fail on the original code | Confirms test sensitivity |
| T3 | False-positive test confidence | Found and removed a flaky substring assertion (matched random UUID digits); found 3 harness bugs in experiments | Fixed; concurrency tests repeated 80x |
| T4 | Frontend tests that grep source text (correction path, "uses formatter") | Weak: can pass while behaviour is wrong | **Open**: not rewritten |
| T5 | `compareTimestampInstants` throws on a malformed timestamp | One corrupt cached record could break a chart/outbox sort | **Open** design decision (fail loud vs degrade) |
| T6 | Config `reason` optional | Provenance may be missing | Open policy decision; flagged in report |
| T7 | `GET /patients/{id}/observations` is unpaginated | Unbounded response for long stays; my first experiment hung on this assumption | **Open** (not changed; out of scope) |
| T8 | `getAll` of the whole outbox on every refresh | 595 ms at 10,000 ops | **Open**: paginate/count-only for large queues |
| T9 | Migration runs at startup on whatever DB is configured | Additive only and tested; but it will alter the user's demo DB on first run | Disclosed; user should back up first; never run against protected DBs by this work |
| T10 | Documentation vs code | READMEs inherited from the original describe the original behaviour in places (e.g., offline storage, audit) | Release README and documentation/ updated; inherited `docs/` files marked as historical in the release README |
| T11 | Dependency upgrade breadth | fastapi 0.115 -> 0.168 and starlette 0.41 -> 1.10 are large jumps | 183 tests pass on both old and new sets; only Python 3.12 verified |
| T12 | Hard-coded paths in scripts | Found `/home/claude/...` defaults | Replaced by environment variables |
| T13 | `sync_batch` uses `assert` for validation | Removed under `python -O` | Open (low) |
| T14 | Concurrency tests are in-process threads | Do not prove behaviour across processes | Real-server SIGKILL tests complement; multi-process concurrency NOT TESTED |
| T15 | Audit not tamper-evident | By design | Documented |
