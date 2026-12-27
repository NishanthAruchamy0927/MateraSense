# Experimental Evaluation Report (Stage 7)

Protocol: `experiments/EXPERIMENT_PROTOCOL.md`. Numbers: `experiments/EXPERIMENT_RESULTS.md` (generated from `experiments/raw_results/`). Comparator: the original backend ("original") vs the patched backend. **Synthetic data and synthetic faults (D, C-injection); real SIGKILLs (B/I); one shared 1-vCPU sandbox.** No clinical validity is implied.

## Summary of findings
| Exp. | Question | Result (this environment) | Strength / caveat |
|---|---|---|---|
| D | Unaudited committed rows under p=0.2 injected audit failures | Original 627 / 3,000 (20.9%, Wilson 95% CI 19.5-22.4%); patched 0 / 2,373 (upper bound 0.16%); 0 / 900 for both with no faults | Strong contrast; faults are synthetic, p=0.2 is a stress value |
| C | Duplicate clinical rows | Receipt-phase injection (1,500 ops): original +277 rows and 105 ops never acknowledged; patched +0 / 0. 3x sequential replays: 0 vs 0. 6 concurrent replays (200 ops): original 1,024 rows (+824), patched 200 | In-process concurrency (threads in one process); realistic trigger: two tabs sharing one outbox |
| B/I | Real SIGKILLs during sync (8 trials x 400 ops) | Original: 17 extra rows from 55 kills; patched (old deps): 0 from 41; patched (new deps): 0 from 51; no losses; SQLite integrity and FK checks clean in all 24 runs; server restart (start-to-healthy) median 0.57-0.66 s | Which kills hit the window depends on workload/timing; 95% upper bound for patched is about 3/92 = 3.3% per kill |
| A | Offline continuity, browser restart, lost sync answer | 10/10 on each of 7 properties (Wilson 95% lower bound 0.72); reconnect-to-applied median 0.52 s; to drained 0.71 s | Single configuration (no comparator), Chromium only, one scenario |
| E | Instant equivalence | 49,920 comparisons, 0 mismatches (7 backend paths x 1,560 instants; frontend vs Python `zoneinfo` oracle); 10 ambiguous fall-back cases follow the documented policy | Frontend half in Node ICU, not Chromium; `formatDateTime` omits the year |
| F | Correction history / rollback | Original and patched both: 0 of 750 originals modified; 300 invalid requests created 0 rows; 500 corrections linked correctly | Shared property, not an improvement |
| G | Cost | No measurable latency penalty from the transactional design at concurrency 1 (median ratios 0.86-0.98 of original). At concurrency 4 median write latency is lower for patched (19.0-26.5 ms vs 34.8-48.6 ms across 3 repeats; ranges do not overlap; same for sync ops 20.4-23.7 vs 30.4-35.8 ms), plausibly from fewer commits per request. **Tail latency is not improved**: median p95 at concurrency 4 was 108 ms (patched) vs 88 ms (original) for writes and 107 vs 103 ms for sync ops. Throughput is CPU-bound (~0.9 of the single core) and similar | n=3 repeats, no significance claim; 1 vCPU shared with the load generator |
| H | Outbox growth (Chromium) | 10,000 queued ops: 0 lost; put median 0.2 ms; `getAll` 595 ms; 5.9 MB serialized | Relaxed durability; quota exhaustion not tested |

## Reading the results carefully
* The large baseline defects are consequences of *known* design choices in the original code (separate commits), reproduced by deliberate fault injection. They show that the fix matters **under those faults**; they do not estimate how often such faults occur in practice.
* Experiment B/I is the most realistic evidence (real process kills) and the pooled "0 in 92 kills" is a *zero-observation* result with a wide upper bound; it should be reported with that bound.
* Several harness defects were found and fixed during development (wrong pagination loop, incomplete-vitals fixture, falsy-empty-list drain check, DST-less zones, export structure); every reported number comes from runs of the final scripts, and raw files for superseded runs were deleted or overwritten.
* A first Exp. B/I run of the patched code with sparse kills (0 kills fired) was discarded as uninformative before the final denser-kill runs.

## Not tested
Multi-tab/multi-device runs, real power loss, real quota exhaustion, other browsers, Windows/Python 3.11, long-duration soak, larger concurrency, real clinical workloads, usability.
