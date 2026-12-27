# Security and privacy

**Scope:** controlled research/demo use with synthetic data only. Not approved for clinical deployment.

## Implemented safeguards
| Area | Safeguard |
|---|---|
| Incident database | `db_guard.py` refuses (at import, before any connection) the legacy name `maternasense.db`, any `incident_evidence` path, and any SQLite file containing patient `MS-PH1-AUDIT-001` (read-only probe). Tested against the real evidence file and a renamed copy. |
| Destructive operations | HTTP reseed removed (`410 Gone`). `seed.py` is idempotent; reset only via CLI with `--reset --confirm-reset <exact path>`, never for protected databases. Default DB is an isolated demo database. Docker no longer reseeds on start. |
| Database path | Relative SQLite paths resolve against `backend/`, not the working directory; the active path is logged at startup. |
| Access control | Optional shared bearer token (`API_ACCESS_TOKEN`), constant-time compare; `/health` stays open. No accounts/roles. |
| Uploads | Content sniffing (PNG/JPEG/WebP/SVG) - filename and MIME are not trusted; server-generated names; size cap (streamed, 413); Pillow decode + decompression-bomb limit; SVG rejected if it has scripts, event handlers, `foreignObject`, entities/DOCTYPE, or external references; served with `nosniff`, a `default-src 'none'; sandbox` CSP, and a type derived from the stored extension. Path-traversal guard on read. |
| Input handling | Pydantic validation; search wildcards escaped; pagination caps; transition guards (409) on alerts and handovers; fail-closed warning confirmation. |
| Web | CORS restricted to configured origins and methods, no credentials; `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`; unhandled errors return a generic 500 (details only in server logs). |
| Reads are pure | GET endpoints no longer create alerts; overdue evaluation is an explicit sweep. |
| Audit | `audit_log` table (actor, action, entity, outcome; no clinical values) for mutations, sync operations, export, demo initialisation. `GET /api/v1/audit`. |
| Secrets | No secrets in the repository; token is read from the environment or entered in Settings (stored in the browser's localStorage). |

## Not implemented
User accounts, roles, per-user authorisation, device attestation, encryption at rest (SQLite and IndexedDB), TLS, rate limiting, tamper-evident audit logs, token rotation. Actor names are self-declared.

## Privacy
Use synthetic data only. The offline copy stored in the browser contains whatever the server returned; clearing site data removes it (and any unsynced work).
