# Stage40A — Authentication, Device Identity and Security Readiness Assessment

**Assessment type:** Read-only  
**Project:** MaternaSense AI Research Release  
**Final status:** `NOT READY — SECURITY ARCHITECTURE GAPS`  
**Data boundary:** No patient database, incident evidence, browser profile, IndexedDB, or queued operation was opened or modified. No tests, migrations, seeds, or runtime services were run.

## Executive summary

The current application is a synthetic-data research prototype, not an authenticated or authorized clinical system. The backend has an optional shared bearer token. When it is unset (the default), the API router access dependency allows requests through. When enabled, the same bearer token protects routes but does not identify a staff member, assign a role, bind a request to an enrolled device, or provide individual revocation. The browser stores that token, a self-declared operator name, and a randomly generated device identifier in `localStorage`.

The Stage39 sync engine provides useful **operation-level idempotency**: it retains client operation IDs, server-fingerprints payloads, and stores successful/conflict outcomes with the operation transaction. This mitigates duplicate application on retry. It is not authentication, authorization, device proof, or protection against a malicious authorized-network client. Current receipts are not bound to an authenticated user or an enrolled device identity.

There are no staff accounts, password/credential records, role-permission assignments, sessions, device enrollment records, device revocation, per-user patient scope, TLS configuration, or tamper-evident audit chain in the inspected implementation. Browser offline storage retains data and queued work but has no application-level user boundary or offline-authentication policy. These gaps, together with unresolved hospital/operator decisions, block security implementation readiness for any real clinical deployment.

This assessment does **not** recommend altering the Stage37–39 queue. Any future identity change must preserve existing operation IDs, payloads, pending records, receipt validation, retry behavior, and acknowledgement semantics. The two uncertain-provenance Stage39 records remain unresolved and untouched.

## Scope and evidence

### Required reports reviewed

- [Stage35 edge architecture design](./STAGE35_EDGE_ARCHITECTURE_DESIGN.md)
- [Stage35A architecture decision closure](./STAGE35A_ARCHITECTURE_DECISION_CLOSURE.md)
- [Stage38 edge persistence report](./STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md)
- [Stage39 sync engine report](./STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md)
- [Stage39A post-redesign integration report](./STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md)

Stage35/35A are design and decision artifacts, not proof that their proposed security controls exist. Stage38/39/39A report synthetic, isolated tests and explicitly retain the security limitations identified here. Stage39A records two operations of uncertain provenance (`op-db43b930-6913-4137-a13a-fdb35d8d3bb3` and `op-45f8fcf3-034b-4e05-a7df-8438e4db2f56`). They were not accessed in this assessment.

### Current implementation inspected

- Backend: `backend/app/core/security.py`, `config.py`, `main.py`; `backend/app/api/routers.py`, `system_routes.py`; `backend/app/models/models.py`; `backend/app/services/audit_service.py`, `sync_service.py`.
- Frontend: `frontend/src/services/appSettings.ts`, `api.ts`, `sync.ts`; `frontend/src/services/db.ts`, `outbox.ts`; `frontend/src/hooks/useConnection.tsx`.
- Configuration: `.env.example`, `Dockerfile`, `docker-compose.yml`, `backend/requirements.txt`.

This was a static source/configuration review only. No protected database, existing browser profile, IndexedDB contents, release ZIP, or incident evidence was inspected.

## Phase 1 — Current security assessment

| Area | Verified implementation | Assessment |
|---|---|---|
| Authentication | `require_access` checks a shared `API_ACCESS_TOKEN` only when configured. An unset token returns without rejecting the request. Default configuration sets it to `None`. | No individual staff authentication; the optional shared token is a gate, not identity. |
| Authorization and staff roles | No user, role, permission, ward-scope, or patient-scope model/dependency was found. All application API routes share the same optional access dependency. | No role-based or record-level authorization. Frontend visibility is not an authorization boundary. |
| API write protection | Protected routers apply `Depends(require_access)`, including the sync/system router. `/health` is intentionally public. The guard is optional and all protected routes use the same token. | In default configuration, API writes are not authenticated. With the token enabled, any token holder has the same route-level access, including broad export/configuration actions. |
| Credential storage | The frontend stores the optional bearer token in `localStorage` as `maternasense_token`. No password storage, password hashing, OAuth/OIDC flow, or credential vault was found. | Same-origin script access can expose the stored token; no user-specific credential lifecycle or individual revocation exists. |
| Session management | No server-issued staff session, expiry, logout/revocation endpoint, idle timeout, or session refresh model was found. | A saved shared token remains usable until changed at the server/client; no per-user expiration or revocation. |
| Actor attribution | `X-Actor` is read as text; sync operations also carry actor-like values in their payloads. Audit rows explicitly set `actor_identity="self_declared"`. | Audit names are unverified input and must not be presented as authenticated authorship. |
| Device identity | `getDeviceId()` creates a random client-side ID and persists it in `localStorage`. Sync requests submit that `device_id`. No server registration, challenge, key/certificate, device ownership, or revocation model was found. | The ID is a client label, not proof of device identity; it can be copied, replaced, or impersonated. |
| Sync replay/idempotency | Server receipts use `client_op_id` as a primary key and store a server-computed canonical payload hash. Same-ID/same-payload retries return duplicate results; changed payload/type returns conflict. Receipts store the submitted device ID but not authenticated user or verified device binding. | Good duplicate-replay protection for the tested operation contract; no authenticated origin or authorization binding. Do not describe this as protection from all replay or forged requests. |
| Local server identity / transport | The inspected Dockerfile runs Uvicorn on `0.0.0.0:8000`; Compose publishes `8000:8000`. No TLS termination, certificate provisioning, mTLS, or HTTPS redirect is configured in these files. | LAN confidentiality and server authenticity depend on infrastructure not present in the release configuration. Do not expose the service to an untrusted network. |
| CORS and API access | CORS has an explicit localhost-origin default list and `allow_credentials=False`; allowed headers include `Authorization` and `X-Actor`. | This is a browser cross-origin policy, not authentication or a network firewall. Non-browser callers are not constrained by CORS. Defaults are local development/demo origins, not a deployment trust policy. |
| Audit logging | Mutations write minimized audit information and are transactionally coupled with relevant operations. Rows include operation IDs and an explicit self-declared identity marker. | No cryptographic chaining, signatures, separate protected audit store, or immutable retention mechanism was found. A database-level administrator can alter the same SQLite file. |
| Sensitive-data exposure | Patient, observations, alerts, handovers, uploaded-signal metadata, and audit data are served through API routes. `/export` returns a broad JSON export. | No user/ward scope limits data visibility. If access control is unset, these routes are not gated by the optional token. |
| Offline authentication and storage | PWA caches and IndexedDB outbox/cache are used for offline workflows; operator/token/device preferences use `localStorage`. No offline staff-auth state, encrypted application vault, per-user queue boundary, or credential-expiry policy was found. | Anyone with access to an unlocked shared browser profile may access cached information and queued work. Browser persistence is not an authentication boundary and should not be claimed as app-encrypted. |
| Security headers / abuse controls | Backend middleware sets `X-Content-Type-Options`, `X-Frame-Options`, and `Referrer-Policy`; request body size is bounded when `Content-Length` is present. | No HSTS, CSP, application rate limiter, or chunked-body limit was found in the inspected backend configuration. These should be addressed in the approved deployment design. |
| Startup/configuration | The Dockerfile command runs `seed.py` before Uvicorn. Compose contains a commented optional shared token and publishes the application port. | Startup seeding and deployment exposure require an explicit safe deployment policy before any non-disposable use. This assessment did not run either. |

### Authentication and API-route boundary

`backend/app/api/routers.py` and `system_routes.py` each create a router with `Depends(require_access)`. The guard returns normally if `API_ACCESS_TOKEN` is empty; if configured, it compares one bearer value against the configured token. The public `/health` route is intentionally unauthenticated. This means the application has a conditional shared-secret check, not default-deny authenticated access.

The access token is sent by the browser from `localStorage`; `X-Actor` is also sent by the browser and accepted as an attribution string. `system_info` reports whether the optional gate is on, but that status does not establish a trusted deployment boundary.

### Audit and synchronization boundary

The audit service minimizes selected values and participates in the mutation transaction. Those are useful integrity and data-minimization properties. They do not prove who performed an operation and do not make the log tamper-evident.

Stage39 semantics must be retained: pending work is not discarded on network errors or unconfirmed responses; successful acknowledgement requires a correlated valid receipt; and operation IDs/payloads remain stable through retry. Future authentication must not silently rewrite the queued payloads or IDs. Legacy queued work has no reliable authenticated user/device provenance and therefore needs an explicitly approved compatibility/review path rather than invented attribution.

## Phase 2 — Threat model

Likelihood is a qualitative prototype-context estimate, not a measured incident probability. Impact is assessed for a hypothetical clinical environment; current release evidence uses synthetic data and does not establish clinical deployment.

| Threat | Likelihood | Impact | Existing mitigation | Remaining gap | Proposed mitigation |
|---|---|---|---|---|---|
| Unauthorized access to an unattended hospital tablet | High | High | Browser profile persistence supports offline use; no verified lock/auth control in the application. | Anyone using an unlocked tablet/profile may see cached records and pending work. | Operator-approved kiosk/MDM, short idle lock, OS full-disk encryption, staff re-authentication, privacy-screen/physical controls as required. |
| Unauthorized access to the local edge server | High on an exposed/shared LAN | Critical | Optional shared bearer token; limited CORS origins; request-size checks. | Token is off by default, shared when enabled, and there is no verified network segmentation or TLS in the provided deployment. | Default-deny authentication; restrict listener/firewall/VLAN; trusted HTTPS; no public exposure; rate limiting and monitored access. |
| Stolen or shared tablet / staff hand-off | High | High | Client outbox retains local work. | No user session, per-user access boundary, logout, device revoke, or attribution. | MDM enrollment, screen lock, user-specific sessions, explicit user switch/lock, device revoke and replacement procedure. |
| Reuse of expired or abandoned access | High | High | No session abstraction is present. | There is no expiry or per-credential revocation; a copied shared token can remain valid. | Short-lived revocable sessions; rotate/revoke credentials; re-check authorization on each request; define refresh and offline behavior. |
| Unauthorized API writes | High when token unset; medium with a shared token | Critical | Router-level dependency checks a configured bearer token; input validation and transaction boundaries exist. | Default token is unset; enabled token grants undifferentiated access and cannot identify a user or role. | Fail closed outside isolated synthetic mode; authenticated principal/device; server-enforced least privilege on every read/write route. |
| Device impersonation | High | High | Client generates a random ID; receipts record the submitted ID. | A client can choose/copy an ID; there is no enrollment, proof-of-possession, or server revocation. | Approved enrollment ceremony; server-issued identity bound to a protected key/certificate; active/revoked status checked for each request. |
| Replayed synchronization request | Medium | High | Same operation ID + same payload is idempotent; payload/type mismatch returns conflict; operation/receipt writes are transactional. | No authenticated user/device binding; an attacker with network/API access can submit new operations or replay accessible requests. A valid duplicate receipt does not verify human identity. | Authenticated user and enrolled-device binding, TLS, anti-replay/session checks, retained receipt/hash semantics, authorization per operation, monitoring for mismatch. |
| Compromised or observed local network | Medium | Critical | CORS constrains browser cross-origin access; no TLS control in app configuration. | CORS does not protect API calls from native clients or prevent traffic observation/modification. | Hospital-approved LAN segmentation and firewall; HTTPS with trusted edge certificate; consider device proof/mTLS where feasible; minimize egress. |
| Browser storage exposure or profile copying | Medium | High | IndexedDB transactions and queue states support persistence; OS/platform controls may exist outside the app. | No application-level encryption, user partitioning, or protection from an unlocked/copied browser profile is present. | Decide whether local clinical caching is permitted; require managed encrypted devices; minimize cache/retention; lock access; assess platform-backed encryption and deletion policy without clearing pending queue. |
| Shared-token compromise | Medium | Critical | Token comparison uses constant-time comparison; token can be configured outside source code. | Token stored in browser `localStorage`; shared secret offers no individual identity or least privilege; no rotation/revoke workflow found. | Replace with identity-based short-lived credentials; do not persist a long-lived shared token in web storage; define credential rotation and incident response. |
| Malicious or corrupted queued operation | Medium | High | Pydantic schema validation, operation allowlist, server-side payload fingerprinting, and per-operation transactions. | Client storage and submitted `device_id`/actor are untrusted; no authenticated ownership, authorization scope, or queue signing. | Treat every payload as untrusted; authenticate/authorize operation and patient scope server-side; validate versions and limits; quarantine malformed/mismatched operations; retain review state. |
| Audit-log manipulation or false attribution | Medium | High | Minimized audit fields, operation correlation, transaction coupling, and explicit `self_declared` identity marker. | Audit rows are in the same mutable database; no chain/signature/immutable sink; actor/device values are unverified. | Bind actor/device/session from server-validated claims; append-only access controls; protected export/checkpoints or external immutable sink as approved; audit integrity and restore tests. |
| Broad data export or read disclosure | High if access gate is unset or shared token exposed | Critical | API routers share the optional token dependency. | No staff/ward scoping; `/export` aggregates broad records; the gate may be disabled or shared. | Per-route read authorization and minimum scope; separately authorize/record exports; data minimization, approval, and retention controls. |
| Credential compromise / phishing / malware | Medium | Critical | No user credential implementation exists to assess beyond the shared token. | No MFA/IdP, individual revocation, session anomaly detection, or protected credential flow is implemented. | Hospital-selected identity provider and MFA policy; secure session lifecycle; device controls; credential recovery and incident response. |

## Phase 3 — Identity architecture options

No identity provider, staff roles, MDM, PKI, or hospital policy is assumed to exist. Selection requires the owners listed under **External decisions**.

| Identity concern | Feasible options | Assessment / decision boundary |
|---|---|---|
| Staff identity | Hospital/intranet OIDC or equivalent; locally managed edge accounts; shared/kiosk identity | Prefer an organization-managed identity source if the hospital provides one. A local account service is a fallback only with an approved owner, credential lifecycle, MFA/recovery policy, and protected storage. A shared account is not an acceptable substitute for staff identity or audit attribution. |
| Device identity | Server-enrolled device plus key/certificate; MDM/platform identity; client-generated browser ID | Current random `device_id` is not proof. Enrollment must bind server-issued device identity to a key the client can protect. PWA key storage, exportability, and recovery need a platform-specific feasibility review; do not assume a browser certificate is hardware-backed. |
| Tablet enrollment | Authorized admin bootstrap; managed MDM enrollment; one-time pairing code delivered through an approved channel | Enrollment must be auditable, scoped, rate-limited, and revocable. The hospital must approve who can enroll, whether the device is shared, and how lost devices are removed. |
| Edge-server identity | Hospital PKI/internal CA; managed local CA; per-host certificate | Trusted HTTPS is required for credentials and clinical data on LAN. Issuance, trust distribution, name/IP stability, renewal, expiry response, and emergency replacement require infrastructure ownership. mTLS is an additional option only after device enrollment and browser support are established. |
| Session lifecycle | Short-lived server-side session; short-lived signed token with revocation strategy | Use a short-lived, individually attributable session with server-side authorization. Prefer secure, same-origin transport and storage semantics approved for the PWA; avoid long-lived secrets in `localStorage`. If cookies are chosen, define `Secure`, `HttpOnly`, `SameSite`, and CSRF controls. |
| Offline authentication | Deny new writes once local authorization expires; bounded offline lease with previously validated identity; paper fallback for expired credentials | Must be an explicit clinical/operator decision. If a bounded lease is considered, define maximum age, offline actions, shared-device user switching, clock trust, revocation-on-reconnect, and audit attribution. Never delete or rewrite queued observations when credentials expire. |
| Credential/device revocation | Online server revocation list; short lease plus revalidation; certificate revocation | A lost device must be revocable without deleting its queued data. On reconnect, preserve the original operation and ID; hold operations for an explicit authorized reconciliation decision where the original actor/session cannot be validated. |
| Local browser data | Managed encrypted device/profile; reduced offline cache; platform-backed encryption | IndexedDB is a persistence mechanism, not an app identity vault. The hospital must decide whether sensitive records may be cached and for how long. Technical review must prove any selected browser/platform protection on supported tablets. |

## Phase 4 — Proposed authorization design

The following is a **discussion matrix only**. Roles and assignments are not approved, and must not be implemented as assumed clinical policy. All permissions should be server-enforced and scoped by an approved ward/patient boundary. “Review” means a policy decision is required before granting.

| Proposed role | View patient records | Create observations | Acknowledge alerts | Resolve alerts | Edit/correct records | Export reports | Manage users | Register/revoke devices | Change configuration |
|---|---|---|---|---|---|---|---|---|
| Nurse | Scoped — review | Review | Review | Review | No direct overwrite; correction workflow review | No by default | No | No | No |
| Midwife | Scoped — review | Review | Review | Review | No direct overwrite; correction workflow review | No by default | No | No | No |
| Obstetrician | Scoped — review | Review | Review | Review | Correction workflow review | Review | No | No | No |
| Head nurse / supervisor | Scoped — review | Review | Review | Review; conflict/rejection review | Supervised correction workflow review | Review | No by default | No by default | No by default |
| Administrator | Operational access only by default; clinical read is separate | No by default | No by default | No by default | No by default | Restricted operational/export workflow review | Review | Review | Review |

Required design rules for approval:

- No permission may be inferred from a job title without clinical/operator sign-off.
- Read, create, acknowledge, resolve, correct, export, user administration, device administration, and configuration are separate permissions.
- Clinical-record access should be least-privilege and scoped; administrative privileges should not automatically include clinical-data access.
- Audit must record the server-authenticated actor, session, enrolled device, action, outcome, and reason where applicable.
- Define break-glass behavior separately, including justification, alerting, duration, and retrospective review.
- Preserve append-only observation semantics; corrections should be explicit and auditable, not silent edits.

## Phase 5 — Offline security

1. **Local authentication:** The current PWA has no user login/session state. An offline shell or cached page must not be mistaken for an authenticated session. Decide whether previously authenticated users may continue limited work using a bounded offline lease or must switch to an approved paper fallback.
2. **Session expiry:** Expiration must stop new protected actions according to the approved policy, but must not clear, re-key, rewrite, or discard the IndexedDB outbox. Surface the expired/restricted state separately from network/backend connectivity.
3. **Tablet restart:** On restart, re-check device enrollment, browser profile availability, and session/offline lease. Preserve pending operation IDs and payloads exactly. An unverified or expired identity must not be silently substituted with the next user.
4. **Queue ownership:** Stage37–39 operations predate authenticated user/device binding. Their original operator/device claims are not cryptographically verified. Future migration must preserve bytes/IDs and receipt behavior and route ambiguous records through a documented, authorized reconciliation path; do not invent an authenticated author.
5. **Credential expiry while offline:** Keep queued work durably pending. Do not delete it. Decide whether it can be submitted after reconnection under a new authenticated session, whether supervisor review is required, and how the original capture context is represented.
6. **Multiple staff on one tablet:** Require explicit lock/user switch and prevent a later staff member from inheriting the prior staff member’s authenticated session. Attribution of already queued operations requires a policy decision.
7. **Unattended device:** Hospital MDM/kiosk and OS lock policy must define auto-lock, re-authentication, remote wipe, storage retention, and recovery. Wiping or profile reset must not be proposed as a queue-management action without a separately approved data-recovery procedure.
8. **Offline scope:** Internet loss is distinct from LAN/backend loss. Any offline permission should be limited to specifically approved operations and fresh-enough cached data. No clinical safety claim follows from browser persistence tests.

## Phase 6 — Transport and deployment security

- **LAN-only access:** Bind the edge to an approved internal interface and enforce network segmentation/firewall rules. The current Compose port mapping and `0.0.0.0` listener do not themselves establish LAN isolation.
- **HTTPS/TLS:** Require a trusted internal certificate for browser-to-edge traffic. Define CA, hostname/DNS, trust distribution, renewal, expiry, revocation, and recovery. Do not deploy credentials or patient-related traffic over plaintext HTTP on a shared LAN.
- **Edge authentication:** Require individual staff authentication and a verified active device for protected API actions. Authentication and authorization remain server-side even if controls also exist in the UI.
- **CORS:** Keep exact origin allowlists for the deployed UI, but treat CORS only as browser policy. It does not replace API auth, host firewalling, TLS, or rate limiting.
- **Secure configuration:** Inject secrets from an approved protected configuration mechanism; do not commit secrets or place long-lived shared credentials in browser storage. Ensure startup does not seed/reset real data and that demo defaults cannot silently become deployment defaults.
- **Abuse and browser protections:** Add approved reverse-proxy/body limits including chunked requests, rate limiting, content-security policy, and HSTS where HTTPS deployment warrants it. Retain the existing security headers and test them.
- **Network segmentation and egress:** The hospital network owner must define allowed tablet-to-edge paths, administrative access, update channels, DNS, time source, and outbound connectivity. External synchronization should remain disabled unless separately approved.
- **Operational security:** Define backups, encryption, privileged database/file access, logging/monitoring, certificate rotation, patching, and incident response before any real-data pilot. No deployment configuration was changed in this assessment.

## Phase 7 — Implementation dependency plan

All changes below are future work, not performed here. Database changes should be additive and backup-first; do not migrate or reseed existing/protected data as part of this assessment.

| # / item | Dependencies | Likely affected modules | Database implications | Tests | Acceptance criteria |
|---|---|---|---|---|---|
| 1. Identity model | Hospital identity-source decision; approved staff identifiers and lifecycle | New identity adapter/service; `backend/app/core/security.py`; `backend/app/core/config.py` | If local identities are approved: additive user/role/permission mapping and credential metadata; never store plaintext passwords. Otherwise map external subject IDs. | Identity mapping, unknown/disabled user, provider timeout, credential handling, migration on disposable DB. | Every authenticated principal has a stable, server-validated identity; no self-declared name is treated as identity. |
| 2. Device enrollment | Identity model; MDM/PKI/platform feasibility and enrollment owner | New device enrollment service; security/config; settings UI; browser device bootstrap | Add device registry, key/certificate fingerprint, status, enrollment/revocation timestamps, owner/scope. | Enrollment authorization, duplicate/invalid proof, key mismatch, expired/revoked device, replacement. | Only explicitly enrolled active devices obtain device-bound sessions; enrollment and revocation are audited. |
| 3. Authentication | Identity model and enrollment bootstrap; IdP/local-account choice | Auth endpoints/dependencies, frontend login/logout/session client, `api.ts`, `appSettings.ts` | Session/token references and identity links as needed; credential hashes only if local accounts approved. | Valid/invalid credentials, MFA/IdP result as selected, locked/disabled account, transport failure. | Protected endpoints deny anonymous access; individual actor comes from validated claims, not request headers/body. |
| 4. Session management | Authentication; offline session-policy decision | Backend session service, `main.py`, API dependencies; frontend session state and lock/expiry UX | Session ID, issue/expiry/revocation metadata; avoid storing bearer secrets in audit. | Expiry, idle timeout, logout, server restart, replay, refresh, concurrent user switch, clock skew. | Sessions expire and revoke according to approved policy; each request checks active status and device binding. |
| 5. Role-based authorization | Identity model; approved role-permission matrix and scope | Central permission dependencies/decorators across `routers.py` and `system_routes.py`; UI affordances are secondary | Role/permission associations and optional ward/patient scope; auditable changes. | Per-route allow/deny matrix; horizontal scope tests; no role escalation; default-deny unknown permission. | Every read/write/export/admin action is explicitly authorized server-side and scope-checked. |
| 6. API protection | Authentication, device enrollment, sessions, RBAC; edge/TLS decision | `security.py`, both routers, `system_routes.py`, CORS/config, deployment proxy and health routes | No new clinical schema required beyond prior identity/session entities; access events may be audited. | Anonymous, wrong-role, revoked-device, wrong-scope, oversized/chunked request, rate-limit, CORS, error leakage, public health only. | All protected APIs fail closed; only explicitly approved liveness/health endpoints are public; secrets/data are not returned in errors. |
| 7. Audit integrity | Trusted identity/device/session; action taxonomy and retention decision | `audit_service.py`, mutation services, sync service, export and administrative flows | Add trusted user/role/device/session references and integrity metadata; optional signed/hash-linked checkpoints or protected sink based on approved need. | Actor spoof attempt, missing audit rollback, tamper detection, export verification, retention/restore, clock-source tests. | Audit records bind to server-validated identities, remain transactionally complete, and meet the approved tamper-evidence/retention policy. |
| 8. Offline credential handling | Session model; approved offline grace, shared-device, and queue-attribution policy | `frontend/src/services/db.ts`, `outbox.ts`, `sync.ts`, `api.ts`, `appSettings.ts`, offline UI; backend sync authorization | Additive metadata only for new work; any migration metadata must not change existing operation IDs/payloads. | Expiry offline, reconnection, two users on one device, browser restart, old unauthenticated queue, rejected/conflict/pending retention, sync receipt replay. | Expired credentials never delete queued work; actor attribution is not fabricated; all existing receipt/retry/acknowledgement semantics remain intact. |
| 9. Revocation and recovery | Identity, device enrollment, sessions, offline policy, support ownership | Auth/device admin service; security dependencies; settings/operations UI; runbooks | Revocation/recovery events and reason; retain receipts and audit history. | Lost/stolen device, staff departure, compromised credential, offline revocation then reconnect, device replacement, queued work review. | Revocation blocks future protected requests; queued operations remain preserved and enter the approved reconciliation path without ID/payload rewrite. |
| 10. Security testing | Approved identity, permissions, transport, offline policies; isolated synthetic fixtures | Backend API tests, frontend/browser tests, disposable SQLite/test DB, deployment/TLS test harness | Disposable test schema only; no protected DB or user queue. | Full route matrix, auth/session/device tests, CORS/TLS/header checks, IDOR, replay/idempotency, queue preservation, audit tamper, dependency/security scans. | Automated negative and positive tests pass; test evidence proves default-deny, correct scope, preservation of Stage39 sync behavior, and no protected-data access. |

## Decisions requiring hospital/operator input

These are external governance or infrastructure decisions; the engineering team must not invent answers:

1. Which staff identity provider is approved (hospital/intranet SSO, or an explicitly governed local account service)?
2. Which staff roles and exact permissions, ward/patient scopes, correction authority, export rules, and break-glass process are approved?
3. Are tablets shared or individually assigned? Which MDM/kiosk/browser profile, OS lock, remote wipe, and replacement policies apply?
4. Is offline work allowed after session expiry? If so, which operations, maximum offline lease, user-switch rules, data freshness limits, and supervisor review are required?
5. What is the approved edge certificate authority, trusted hostname, certificate lifecycle, and policy for certificate expiry/revocation?
6. What LAN/VLAN/firewall/DNS topology is approved, and which systems may reach the edge? Is internet egress denied?
7. May patient-related content persist in browser storage? What local data minimization, retention, device encryption, export, and incident-response policies apply?
8. What audit retention, tamper-evidence, monitoring, and access-review level is required?
9. Who owns device enrollment, account recovery, lost-device handling, emergency access, and security incident response?
10. Is any external synchronization or cross-system identity integration permitted? No such integration is assumed.

## Technical decisions to resolve after external approval

1. Choose a provider adapter and principal/claim mapping without treating display names as identity.
2. Select server-side session or short-lived token mechanics, revocation checks, refresh behavior, and safe browser storage. Avoid long-lived shared secrets in `localStorage`.
3. Select a device proof mechanism compatible with the supported PWA/browser/OS and verify key protection empirically; do not assume mTLS is available to browser JavaScript.
4. Implement a centralized default-deny authorization policy and route/action inventory, including read/export/admin routes and scoped data access.
5. Define sync claim binding and a compatibility policy for unauthenticated pre-existing queue entries while preserving their identifiers, payloads, and receipt semantics.
6. Determine audit integrity mechanism (database controls, signed/hash-linked checkpoints, or an approved protected sink) and make export/restore verifiable.
7. Configure TLS termination, host binding, CORS, HSTS/CSP, request limits, rate limits, secret injection, and safe startup behavior for the selected deployment.
8. Define credential expiration/revocation handling that preserves queued records and supports transparent, auditable recovery.
9. Keep migrations additive and test only on disposable synthetic databases until an independently approved migration plan exists.

## Preservation and verification record

- No application source, dependency, schema, migration, seed, deployment, or authentication behavior was changed.
- No database, protected incident evidence, browser profile, IndexedDB store, or pending operation was opened or modified.
- The two uncertain-provenance Stage39 operation IDs listed above remain unresolved and untouched.
- No tests, servers, migrations, seeds, or Git commands were run.
- This deliverable is the only file created by this assessment.

## Final status

**`NOT READY — SECURITY ARCHITECTURE GAPS`**

The prototype lacks individual authentication, authorization, verified device identity, session lifecycle, trusted LAN transport configuration, offline credential policy, and tamper-evident audit. Hospital/operator approvals are also outstanding. The next safe step is decision closure and a separately scoped synthetic-only security implementation plan—not exposure to real patient data or a clinical network.
