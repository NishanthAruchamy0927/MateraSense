# Stage48B — Synthetic Security Contracts

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Scope:** Synthetic-only provider-neutral security contract strengthening; no production authentication implementation.  
**Final status:** `SYNTHETIC SECURITY CONTRACTS VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage48B added a separate test-only security contract layer and focused pytest suite. The suite passed **80 tests, 0 failed, 0 skipped**, exit code **0**, in **0.57 seconds** on the final run. It validates synthetic principals, authorization and patient/resource scope, device lifecycle transitions, fake-clock session/offline policy, audit identity binding, provider-failure separation and 15 explicit security invariants.

This stage does not create a real user, device, session, certificate or credential. It does not modify FastAPI routes, middleware, configuration, application models, database schema, offline queue, synchronization behavior or deployment settings.

## 2. Stage48A blockers carried forward

Stage48A external decisions remain unresolved:

- identity provider and protocol;
- approved staff roles and resource scope;
- MFA and account lifecycle;
- device identity/credential standard and enrollment authority;
- lost/stolen/reassignment and revocation policy;
- session and offline lease durations;
- HTTPS/TLS/PKI, internal DNS and LAN segmentation;
- audit retention and tamper requirements;
- secret, signing, backup and recovery key custody;
- legacy queue restore reconciliation and revocation SLA.

The Stage48B contracts retain these values as synthetic policy inputs or unavailable states. They do not encode the hospital-specific choices as approved policy.

## 3. Stage44A reuse assessment

Stage44A remains useful and was reused for attribution semantics and provider-neutral audit ideas:

- `backend/tests/security_contracts.py` remains the identity, device, authorization and audit contract module.
- `backend/tests/synthetic_security_providers.py` remains the fake identity, authorization, device and audit provider implementation.
- Stage48B reuses or aligns with `ActorAttribution`, `DeviceAttribution`, synthetic-only markers, fail-closed behavior and provider-unavailability concepts where directly appropriate.

Stage48B does not duplicate or replace those modules. It adds a distinct test-only module, `backend/tests/stage48b/stage48b_contracts.py`, for lifecycle states and policy values not fully represented by Stage44A:

- patient/resource scope in authorization;
- explicit device enrollment lifecycle and transitions;
- fake-clock session/offline lifecycle;
- synthetic audit identity binding fields;
- explicit synthetic provider-failure test scaffolding.

## 4. Principal contract

`SyntheticPrincipal` requires:

- synthetic subject and issuer;
- synthetic authentication method;
- timezone-aware authentication timestamp;
- synthetic session ID;
- at least one synthetic role;
- unique roles and permissions;
- explicit synthetic designation;
- normalized resource scope entries.

Missing subject, issuer or session fields fail Pydantic validation. Malformed timestamps and duplicate/empty identifiers fail closed. Client-supplied actor text is represented separately and is never a principal subject.

## 5. Authorization and patient scope

The Stage48B evaluator returns:

- `ALLOW`;
- `DENY`;
- `APPROVAL_REQUIRED`;
- `SCOPE_DENIED`;
- `UNAUTHENTICATED`.

A policy is explicit and cannot be absent. Empty scopes deny resource access. Wildcards do not grant implicit access. A principal outside the requested resource scope receives `SCOPE_DENIED`; the permission grant cannot override resource scope. Missing principals and missing policies deny safely.

The included action matrix is synthetic only: nurse, doctor, supervisor, administrator, device administrator and auditor candidate policies remain configurable fixtures and are not hospital approval.

## 6. Device lifecycle

Device lifecycle states include:

- `UNREGISTERED`;
- `PENDING_APPROVAL`;
- `ACTIVE`;
- `SUSPENDED`;
- `REVOKED`;
- `REPLACED`.

The contract prevents arbitrary transitions and requires a replacement identifier for replacement. Revoked devices cannot transition back to active. Reassignment and pending/unapproved transitions are denied. Client-supplied device IDs alone never establish verified device identity.

The fake registry is not enrollment infrastructure and generates no credentials or certificates.

## 7. Session and offline policy

The fake-clock session contract provides explicit:

- `ACTIVE`;
- `EXPIRED`;
- `REVOKED`;
- `INVALID`;
- `OFFLINE_POLICY_UNCONFIGURED`;
- `REAUTHENTICATION_REQUIRED`.

Session timestamps must be timezone-aware and expiry must follow issuance. Clock movement backward is rejected. Offline access fails closed when no lease is configured and reauthentication is required after the explicit synthetic lease expires. Revocation discovered after reconnection remains revoked.

No real session duration or offline lease was selected.

## 8. Audit identity binding

Synthetic audit events require timezone-aware timestamps and explicit synthetic designation. They can carry verified synthetic subject, issuer, session and device identity references. Missing actor/session fields are represented as missing rather than backfilled. Client actor/device attribution remains separate and cannot populate verified fields.

Audit events do not contain credentials or secret keys, and the module does not claim tamper-proof persistence.

## 9. Fake providers and failure behavior

Synthetic provider doubles separate:

- provider unavailable/timeout;
- malformed response;
- missing identity/issuer/subject;
- unknown or revoked device;
- invalid session;
- revocation lookup unavailable;
- clock drift and timezone loss.

Provider outages are recorded as unavailable/failures; they are not converted to successful authentication or authorization.

## 10. Security invariants

All 15 Stage48B invariants passed in the final run:

1. Missing principal denies protected access.
2. Client actor is not proof.
3. Role alone does not grant patient access.
4. Resource scope is enforced.
5. Missing policy grants no permission.
6. Revoked sessions cannot be accepted.
7. Revoked devices cannot be active.
8. Device ID alone is not authenticity.
9. Provider errors cannot become allow.
10. Malformed provider responses fail closed.
11. Audit cannot claim an unauthenticated actor.
12. Credentials/secrets are absent.
13. Session expiry cannot be bypassed.
14. Offline lease must be configured.
15. Hospital policy remains external.

## 11. Failure-injection matrix

The suite records provider timeout, malformed provider response and timezone/clock drift. It also tests uncertain cleanup ownership and cleanup of auxiliary synthetic roots.

The following were not safely simulated:

- real disk exhaustion or write failure;
- real provider network timeout/certificate behavior;
- process termination or power loss;
- real KMS/HSM or certificate failure;
- real browser IndexedDB and queue state.

These remain `NOT TESTED` rather than being treated as successful coverage.

## 12. Validation and evidence

Final focused command:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage48b backend\tests\stage48b
```

Working directory: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`

Final result:

- exit code `0`;
- passed `80`;
- failed `0`;
- skipped `0`;
- duration `0.57s`;
- run ID `67a40465-aba5-4038-8acc-b105d0d0d0d6`.

Evidence: `research/stage48b_synthetic_security_evidence/run-67a40465-aba5-4038-8acc-b105d0d0d0d6/`

An initial run (`8c3c6168-ff81-4182-8a41-963ef0048d0b`) had 77 passed and 3 failed. The failures identified test-construction, wildcard-order and offline-expiry issues; these were corrected and the correction history is preserved in the initial run evidence. A second passing run produced metadata evidence, and the final rerun produced the authoritative 80-pass evidence after evidence-status normalization.

## 13. Files added

- `backend/tests/stage48b/conftest.py`
- `backend/tests/stage48b/stage48b_contracts.py`
- `backend/tests/stage48b/test_stage48b_principal.py`
- `backend/tests/stage48b/test_stage48b_authorization.py`
- `backend/tests/stage48b/test_stage48b_device_contracts.py`
- `backend/tests/stage48b/test_stage48b_session_policy.py`
- `backend/tests/stage48b/test_stage48b_audit_identity.py`
- `research/STAGE48B_SYNTHETIC_SECURITY_CONTRACTS_REPORT.md`
- `research/stage48b_synthetic_security_evidence/`

No existing production file was intentionally modified.

## 14. Preservation verification

No application server, application database, browser profile, IndexedDB, existing upload directory or protected artifact was used. No migration or seed ran. No API route, middleware, data model, dependency manifest, deployment setting or synchronization behavior changed. No real credential or certificate was generated. No Git command was run.

Temporary Stage48B roots were allocated directly beneath system temp and removed after ownership/marker checks. Evidence was written only inside a new Stage48B evidence directory.

## 15. Limitations and external decisions

Synthetic contract passing does not prove a real identity provider, PKI, MDM, hospital network, authorization policy or offline security mechanism. The 15 invariants validate contract behavior only. Hospital decisions remain external, including staff roles, IdP/protocol, MFA, device enrollment, revocation, offline policy, TLS/PKI and key custody.

## 16. Final status

**`SYNTHETIC SECURITY CONTRACTS VERIFIED WITH LIMITATIONS`**
