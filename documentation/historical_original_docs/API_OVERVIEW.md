# API overview

All API datetime responses use UTC ISO-8601 timestamps with an explicit `+00:00` offset. Datetime request fields must include a timezone offset (for example `Z`, `+00:00`, or `+05:30`); accepted values are normalized to UTC, and naive values are rejected with HTTP 422.

Interactive docs: `http://127.0.0.1:8000/docs` (OpenAPI). Prefix `/api/v1`. When `API_ACCESS_TOKEN` is set, send `Authorization: Bearer <token>` (all routes except `GET /health`). Optional `X-Actor` header names the operator for the audit trail. List endpoints accept `limit`/`offset` and return `X-Total-Count`.

| Area | Endpoints |
|---|---|
| Health/system | `GET /health` (open) · `GET /system/info` (environment, database, access mode, feature-maturity matrix) |
| Patients | `GET/POST /patients` · `GET/PATCH /patients/{id}` · `GET /patients/{id}/timeline` · `GET /patients/{id}/observations` · *no DELETE: archive via `PATCH status=discharged`* |
| Observations | `POST /patients/{id}/observations/validate` · `POST /patients/{id}/observations` (`allow_warnings` default **false**) · `POST /observations/{id}/correct` |
| Alerts | `GET /alerts` · `GET /alerts/{id}` (why + history + supporting observation) · `POST /alerts/{id}/acknowledge\|resolve\|escalate` (409 on invalid transition) |
| Handovers | `GET /handovers` · `POST /handovers/generate` · `POST /handovers/{id}/complete` (409 if already completed) |
| Signals | `GET /signals` · `POST /signals/upload` · `GET /signals/{id}/image` · `PATCH /signals/{id}/manual` |
| Research | `GET /patients/{id}/research-assessment?window_hours=` |
| Sync | `POST /sync/batch` · `GET /sync/receipts` |
| Monitoring | `POST /monitoring/sweep` (explicit overdue evaluation) |
| Settings | `GET/PUT /settings` · `POST /settings/reset` (thresholds only) · `POST /settings/demo-data/initialize` (only seeds an empty DB) |
| Data | `GET /export` (JSON) · `GET /audit` |
| Removed | `POST /settings/reseed-demo` → `410 Gone` |
