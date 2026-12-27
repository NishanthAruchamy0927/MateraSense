### Experiment D: audit integrity under injected audit-write failures (synthetic faults, seeded)

| Config | p(fail) | Trials | Requests | Injected faults | Committed clinical rows | Committed rows WITHOUT audit | Fraction (Wilson 95% CI) | Orphan audit rows |
|---|---|---|---|---|---|---|---|---|
| baseline | 0.0 | 3 | 900 | 0 | 900 | 0 | 0.0000 [0.0000, 0.0043] | 0 |
| baseline | 0.2 | 10 | 3000 | 627 | 3000 | 627 | 0.2090 [0.1948, 0.2239] | 0 |
| patched_olddeps | 0.0 | 3 | 900 | 0 | 900 | 0 | 0.0000 [0.0000, 0.0043] | 0 |
| patched_olddeps | 0.2 | 10 | 3000 | 627 | 2373 | 0 | 0.0000 [0.0000, 0.0016] | 0 |

### Experiment C/B: idempotent sync under receipt-phase crash injection (p=0.2 per attempt; client retries up to 8 times)

| Config | Trials | Unique ops | Clinical rows stored | Extra rows (duplicates) | Ops never acknowledged | Rows without receipt | Send attempts |
|---|---|---|---|---|---|---|---|
| baseline | 10 | 1500 | 1777 | 277 | 105 (Wilson95 0.058-0.084) | 382 | 2512 |
| patched_olddeps | 10 | 1500 | 1500 | 0 | 0 (Wilson95 0.000-0.003) | 0 | 1898 |

### Experiment C: duplicate delivery without faults (each op sent 3x sequentially; and by 6 concurrent connections)

| Config | Mode | Trials | Unique ops | Clinical rows | Extra rows | Notes |
|---|---|---|---|---|---|---|
| baseline | sync-replay | 5 | 500 | 500 | 0 |  |
| baseline | sync-concurrent | 5 | 200 | 1024 | 824 | {'applied': 200, 'duplicate': 8, 'rejected': 168, 'error': 0, 'null': 824} |
| patched_olddeps | sync-replay | 5 | 500 | 500 | 0 |  |
| patched_olddeps | sync-concurrent | 5 | 200 | 200 | 0 | {'applied': 200, 'duplicate': 1000, 'rejected': 0, 'error': 0, 'null': 0} |
