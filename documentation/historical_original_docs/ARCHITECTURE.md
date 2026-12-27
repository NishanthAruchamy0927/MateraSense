# Architecture

```
Browser (React 18 + TypeScript + Vite + Tailwind, PWA)
 ├─ Service worker ......... precached app shell + hashed assets (no API caching)
 ├─ IndexedDB .............. cache (last server responses) · outbox (unsent work) · meta
 ├─ api.ts ................. fetch + auth/actor headers, cache fallback, queue-on-network-failure
 └─ sync.ts ................ ordered, idempotent delivery to /sync/batch
        │  same origin (/api/v1)
FastAPI backend (Python 3.11+, Pydantic v2, SQLAlchemy 2, SQLite)
 ├─ core/db_guard ........... refuses the protected incident database (fail closed)
 ├─ api/routers.py .......... patients, observations, alerts, handovers, signals, settings
 ├─ api/system_routes.py .... system info, research, alert detail, sync, export, audit, demo init
 ├─ services/ ............... validation, alert engine, observation, handover, research, sync, signals, audit
 └─ serves frontend/dist .... single origin (optional; or run Vite dev server with its /api proxy)
```

Key decisions
* **Single origin** so the service worker, relative API calls and offline behaviour are identical in dev-preview, local and Docker.
* **Append-only clinical data + server-authoritative state transitions** make offline sync safe without CRDTs (see `OFFLINE_AND_SYNC.md`).
* **Reads are pure**; alert creation from time-based rules is an explicit sweep (background task every `OVERDUE_SWEEP_SECONDS`, or `POST /monitoring/sweep`).
* **New tables only** (`audit_log`, `sync_receipts`); existing tables are unchanged, so no migration is needed.

Data model: `patients`, `observations`, `alerts`, `clinical_events`, `handovers`, `uploaded_signals`, `system_settings`, `audit_log`, `sync_receipts`.

Tests: `backend/tests` (pytest, per-test disposable databases, fail-closed isolation guard in `conftest.py`) and `e2e/e2e_workflow.py` (real Chromium, real backend on a temporary database).
