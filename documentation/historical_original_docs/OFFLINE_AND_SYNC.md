# Offline-first behaviour and synchronisation

## Layers
| Layer | Mechanism | Where |
|---|---|---|
| App shell + all built assets | Service worker **precache** (list generated at build time, content-hashed cache name) | `frontend/sw-template.js`, `frontend/vite.config.ts` |
| Server data for reading | **IndexedDB** `cache` store, refreshed on connect and every 5 min | `src/services/offlineCache.ts`, `api.warmOfflineCache` |
| Unsent work | **IndexedDB** `outbox` store (survives refresh/restart) | `src/services/outbox.ts` |
| Delivery | `POST /api/v1/sync/batch`, idempotent | `src/services/sync.ts`, `backend/app/services/sync_service.py` |

API responses are never stored in the HTTP cache by the service worker; offline data lives only in IndexedDB.

## What works offline (verified in a real browser: `e2e/e2e_workflow.py`)
Open/reload the app, navigate every page, patient list and search, patient detail, alerts list and detail (if previously viewed), research view (6 h window), observation entry, alert acknowledge/resolve, shift-handover creation, viewing the queue, and persistence of the queue across refresh.

Requires a connection: patient registration, threshold edits, escalation, CTG upload/annotation, export, demo initialisation.

## Operation types
`observation.create`, `alert.acknowledge`, `alert.resolve`, `handover.create`. Each carries a client-generated `client_op_id`, the time it was queued, and (for alert actions) the alert status the user saw. Datetime inputs must include an offset. Handover completion time and the supported summary timestamps (`generated_at`, patient `latest_observation.recorded_at`, and `recent_events[].occurred_at`) are normalized to UTC; unrelated summary fields are preserved.

## Rules
1. **Idempotency.** The server records a receipt per `client_op_id` for applied and conflict outcomes; a replay returns `duplicate` and applies nothing. Concurrent client syncs share a single run.
2. **Original time is kept.** Observations keep their recorded time; alert actions record the time they were performed offline (and `via: offline_sync`, `synced_at` in history).
3. **Append-only data never conflicts.** Observations and handovers cannot overwrite anything.
4. **Server-authoritative state transitions.** If an alert was already acknowledged/resolved by someone else, the offline action is reported as `conflict`; the server state is kept and the item stays in the review queue.
5. **Nothing is dropped automatically.** `rejected` (validation) and `conflict` items remain visible in *Settings → Sync queue* until a person discards them. A rejected observation that is valid but carries warnings can be explicitly confirmed (**Accept warnings and resend**); hard validation errors cannot be forced.
6. **Network failure is not an outcome.** If the request fails, all items stay `pending` and are retried (every 20 s while online, and on reconnect).
7. **Ordering.** Operations are processed in the order queued, each in its own transaction; one failure does not block others.

## Local view of unsent work
Queued observations appear in the patient's history and timeline marked **Pending sync**; queued alert actions show the new status with a Pending-sync badge; queued handovers appear in history.

## Storage status
Settings shows storage mode (IndexedDB vs volatile memory fallback), usage, whether persistent storage is granted, the age of the offline copy, and the queue.

## Limits
See `docs/KNOWN_LIMITATIONS.md` (single-device scope, stale offline copy, browser eviction, no encryption).
