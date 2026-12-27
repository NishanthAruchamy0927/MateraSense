### Experiment A: offline continuity, browser restart and lost-answer sync (real Chromium, persistent profile)

Trials: 10 (each: fresh server+DB+browser profile). Trial errors: 0.

| Property | Successes | Wilson 95% CI |
|---|---|---|
| queued_offline | 10/10 | [0.722, 1.000] |
| app_loads_offline_after_restart | 10/10 | [0.722, 1.000] |
| persisted_after_restart | 10/10 | [0.722, 1.000] |
| server_applied_while_answer_lost | 10/10 | [0.722, 1.000] |
| interrupted_outbox_still_has_op | 10/10 | [0.722, 1.000] |
| drained_after_retry | 10/10 | [0.722, 1.000] |
| exactly_one_record_with_expected_value | 10/10 | [0.722, 1.000] |

restart_to_outbox_readable_seconds: median 0.409s, p95 0.490s, min 0.368, max 0.512 (n=10)

reconnect_to_server_applied_seconds: median 0.515s, p95 0.574s, min 0.360, max 0.598 (n=10)

online_to_drained_seconds: median 0.713s, p95 0.813s, min 0.639, max 0.814 (n=10)

### Experiments B/I: real SIGKILL of a live server during sync (8 trials x 400 ops per config, batch 2, kills every 0.15-0.6 s)

| Config | Trials | Server kills | Ops | Extra (duplicate) rows | Missing rows | Ops unacked at end | Rows without receipt | SQLite integrity+FK clean | Restart (start->healthy) median s | Kill->healthy median s* |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 8 | 55 | 3200 | 17 (Wilson95 of ops: 0.0033-0.0085) | 0 | 0 | 17 | True | 0.65 | 0.79 |
| patched_olddeps | 8 | 41 | 3200 | 0 (Wilson95 of ops: 0.0000-0.0012) | 0 | 0 | 0 | True | 0.66 | 0.81 |
| patched_newdeps | 8 | 51 | 3200 | 0 (Wilson95 of ops: 0.0000-0.0012) | 0 | 0 | 0 | True | 0.57 | 0.71 |

*Kill->healthy includes a random 0-0.3 s delay inserted by the harness before the restart; the 'start->healthy' column is the server's own recovery time.

patched_olddeps: 0 duplicates in 41 kills -> 95% upper bound on duplicates per kill = 0.073 (rule of three).

patched_newdeps: 0 duplicates in 51 kills -> 95% upper bound on duplicates per kill = 0.059 (rule of three).

### Experiment E: timestamp consistency (instants through API, SQLite, export, sync, and frontend formatters)

Vectors: 1560 instants (seed 20260101; random 2020-2025 plus DST-transition neighbourhoods in 3 zones; offsets +-14h, 0/3/6 fractional digits). Accepted via API: 1560, via sync: 1560.

| Path | Equal | Not equal |
|---|---|---|
| backend:api_post_response | 1560 | 0 |
| backend:api_list | 1560 | 0 |
| backend:export | 1560 | 0 |
| backend:db_raw | 1560 | 0 |
| backend:sync_list | 1560 | 0 |
| backend:sync_db_raw | 1560 | 0 |
| backend:sync_export | 1560 | 0 |
| frontend:parse_server_string_to_instant(ms) | 1560 | 0 |
| frontend:local_wall_clock_matches_oracle | 9360 | 0 |
| frontend:untouched_edit_preserves_stored_value | 9360 | 0 |
| frontend:retyped_local_minute_equals_instant_truncated_to_minute | 9350 | 0 |
| frontend:formatDateTime_matches_oracle(month day hh:mm AM/PM GMT-offset) | 9360 | 0 |
| frontend:retyped_ambiguous_later_occurrence_resolves_to_earlier(policy) | 10 | 0 |

Total comparisons: 49920; mismatches: 0. Ambiguous (DST fall-back, later occurrence) cases: 10. Frontend half ran in Node (ICU), not in Chromium.

### Experiment F: correction history and failed operations (5 seeds x [150 obs, 60 invalid requests, 100 corrections])

| Config | Originals | Originals modified | Invalid requests | Rows created by invalid requests | Corrections created | Dangling correction targets | FK violations |
|---|---|---|---|---|---|---|---|
| baseline | 750 | 0 | 300 | 0 | 500 | 0 | 0 |
| patched_olddeps | 750 | 0 | 300 | 0 | 500 | 0 | 0 |

### Experiment H: IndexedDB outbox volume in real Chromium (3 repeats per volume)

| Ops queued | Median put ms | p95 put ms | Read-back count | Lost | getAll ms (median) | Serialized MB | Browser usage MB (estimate) |
|---|---|---|---|---|---|---|---|
| 100 | 0.20 | 0.50 | 300/300 | 0 | 5.9 | 0.06 | 3.5 |
| 1000 | 0.20 | 0.30 | 3000/3000 | 0 | 54.5 | 0.59 | 3.9 |
| 5000 | 0.20 | 0.30 | 15000/15000 | 0 | 305.7 | 2.96 | 5.6 |
| 10000 | 0.20 | 0.30 | 30000/30000 | 0 | 594.9 | 5.93 | 7.8 |

Server drain throughput (sequential batches of 50 through the real server): 100 ops in 0.5s (216 ops/s, applied 100); 1000 ops in 4.6s (217 ops/s, applied 1000)

Caveat: Chromium's default IndexedDB durability is 'relaxed' - tx.oncomplete confirms the browser committed the transaction, not necessarily an OS-level flush. Storage-quota exhaustion was not exercised in a real browser (BLOCKED); it is covered only by simulated-fault unit tests.
