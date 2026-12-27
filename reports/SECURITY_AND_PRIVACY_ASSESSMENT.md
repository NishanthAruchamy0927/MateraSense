# Security and Privacy Assessment (Stage 5)

**Scope and honesty.** A source review plus executable evidence on disposable databases, by the same agent that implemented the changes (not an independent penetration test). The system is a research prototype using synthetic data. **No claim is made of encryption, authorization, regulatory compliance or security certification.**

## Threat model (assumptions)
Assets: synthetic patient records, audit trail, configuration. Actors: (a) an unauthenticated network client, (b) a holder of the shared API token acting beyond their role, (c) a person with browser access (XSS or shared workstation), (d) a person with file/database access to the server. Out of scope: physical attacks, supply-chain compromise beyond dependency scanning, denial of service at network level.

## Findings
| # | Finding | Severity | Component | Preconditions | Impact | Evidence | Mitigation / status | Remaining limitation |
|---|---|---|---|---|---|---|---|---|
| 1 | Access control is one **optional** shared bearer token, off by default | High (deployment) | `core/security.py`, config | API reachable | Full read/write of all data without credentials when disabled | Test: with token on, **every** `/api/v1` route except `/health` returns 401 (route-enumerating test); constant-time compare verified by 9 malformed-credential tests | Not changed; documented | No users, roles, per-user tokens or authorization. Enable the token and put the service behind HTTPS |
| 2 | Actor identity is self-declared (`X-Actor`/body) | Medium | audit, all mutations | Any caller | Attribution can be spoofed | Test demonstrates spoofed actor in audit | `actor_identity=self_declared` recorded; documented | No authentication; do not treat audit as identity evidence |
| 3 | Shared token kept in browser `localStorage` (source reading, Stage 0) | Medium | frontend | XSS or shared device | Token theft | Source inspection only (not exploited) | Not fixed | No CSP hardening beyond existing headers; no token expiry |
| 4 | No rate limiting | Medium | API | Any caller | Brute force of token; resource exhaustion | Probe: 400 rapid requests, all HTTP 200, 0 x 429 (`reports/stage5_evidence/rate_limit_probe.log`) | Not implemented (documented) | Use a reverse proxy |
| 5 | Unbounded request bodies | Medium | API | Any caller | Memory exhaustion | Test: 3 MiB JSON now rejected 413; sync batch capped at 100 ops | **Fixed** via Content-Length limit (JSON 2 MiB; upload `MAX_UPLOAD_BYTES`+64 KiB) | Chunked requests without Content-Length are not caught; proxy limit needed |
| 6 | Vulnerable Python dependencies (original pins): `pillow` 11.1.0 (72 entries), `starlette` 0.41.3 (14), `python-multipart` 0.0.20 (12), `pytest` 8.3.4 (2) per `pip-audit` (counts include alias duplicates) | High | backend | Upload parsing/decoding of crafted input | Varies by advisory (not individually analysed) | `reports/stage5_evidence/pip_audit_before.json` | **Fixed** by upgrading to tested pins; `pip-audit` on the new requirements: no known vulnerabilities (`pip_audit_after.log`); 183 backend tests pass | Tested on Python 3.12 only; re-audit regularly; individual advisories not triaged for reachability |
| 7 | npm vulnerabilities (7 originally) | see Stage 1 | frontend | - | - | Stage 1 report | **Fixed**: 0 now | Advisory databases change |
| 8 | Error responses | Low | global handler | Trigger an exception | Info leak | Test: 500 body is a fixed message; no stack, path or secret | OK | - |
| 9 | CORS | Low | middleware | Cross-origin page | CSRF-like reads | Test: unlisted origin gets no ACAO header; `DELETE` not allowed | OK | Bearer tokens (not cookies) reduce CSRF risk |
| 10 | Injection via search strings | Low | `/patients?search=` | Any caller | SQL injection | 7 hostile strings return 200/422; data intact (ORM parameterisation) | OK | LIKE wildcards `%`/`_` behave as wildcards (not a security issue) |
| 11 | Data at rest unencrypted (SQLite file, IndexedDB, uploads) | Medium | storage | File/browser access | Disclosure | Source | Not implemented | No encryption claim; use OS/disk encryption |
| 12 | No TLS in the app | Medium | transport | Network observer | Token/data disclosure | Source | Not implemented | Deploy behind HTTPS |
| 13 | `/export` returns all tables incl. audit | Medium | system routes | Token holder or no token | Bulk exfiltration | Protected by token when enabled (test) | Documented | No per-role export control |
| 14 | Upload validation (magic-byte sniffing, size) | Low-Med | signals upload | Crafted file | Parser exploits | Existing tests; Pillow now patched; orphan file removed on DB failure (new) | Partial | Decompression-bomb limits not verified |
| 15 | `assert` used for input checks in sync route | Low | system_routes | Python `-O` | Checks stripped | Source | Not changed (schema validation also applies) | - |
| 16 | Destructive/demo endpoints | Info | system routes | Token or none | Data reset | Not invoked in any experiment; protected-database guard prevents use of the incident database | - | - |

## Privacy
Synthetic data only. Audit minimisation (no names, notes, clinical values) reduces secondary exposure; observation rows and exports contain clinical data and are not de-identified. No consent, retention or deletion workflow exists. Human-subject use would require ethics approval and a data-governance review that this work does not provide.

## Residual risk summary
Unauthenticated-by-default API; unauthenticated actors; no rate limiting; no TLS or encryption at rest in the app; mutable (non-tamper-evident) audit log; token in `localStorage`.
