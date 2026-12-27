# Stage48A — Provider-Neutral Security Architecture Proposal

**Status:** `PROPOSED — NOT IMPLEMENTED`  
This architecture is a future design only. It does not enable authentication or change application behavior.

## 1. Identity provider adapter

- **Responsibility:** Translate an approved external or local identity provider into a validated identity record.
- **Trust boundary:** No user record is trusted until signature/token validation and issuer/audience checks succeed.
- **Inputs:** Authorization code/token/assertion, issuer configuration, request correlation ID.
- **Outputs:** Verified principal or explicit authentication failure.
- **Failure behavior:** Fail closed; return generic public errors and retain security logs.
- **Required configuration:** IdP issuer, audience/client ID, discovery/cert/clock policy, MFA policy.
- **External approvals:** Identity provider, protocol, claim mapping and account lifecycle.
- **Synthetic tests:** Valid/expired/malformed/mismatched issuer or audience, unavailable provider, inactive identity, replayed assertion.

## 2. Authentication middleware

- **Responsibility:** Establish request context by validating access credentials, session and route requirements.
- **Trust boundary:** HTTP caller is untrusted until middleware produces a verified principal/device/session tuple.
- **Inputs:** TLS connection, bearer/session credential, optional device credential, route metadata.
- **Outputs:** Authenticated principal context or structured deny response.
- **Failure behavior:** Default deny. Public health endpoints remain explicitly allowlisted.
- **Required configuration:** Public-key/session key, cookie/header policy, idle/absolute expiry, clock policy.
- **External approvals:** Session and cookie policy, CORS/trust origins, browser storage policy.
- **Synthetic tests:** Missing/invalid/expired credentials, replay, clock skew, wrong audience, unavailable IdP.

## 3. Authenticated principal

- **Responsibility:** Represent immutable provider-sourced staff subject, issuer, status, roles and facility scope.
- **Trust boundary:** Provider and authorization evaluator are trusted for configured assertions only; request headers are untrusted.
- **Inputs:** Verified IdP claims or local-provider adapter result.
- **Outputs:** Subject, issuer, display name policy, active status, approved role set and scope.
- **Failure behavior:** Insufficient or conflicting claims produce unauthenticated or insufficient-context, never a best-effort identity.
- **Required configuration:** Claim allowlist, role mapping, scope mapping and display-name rules.
- **External approvals:** Staff identity schema and role-to-claim mapping.
- **Synthetic tests:** Missing subject, inactive account, duplicate roles, conflicting role claims, display-name spoof attempts.

## 4. Role and permission evaluator

- **Responsibility:** Make default-deny authorization decisions server-side for every protected operation.
- **Trust boundary:** Only the evaluator decision is used for authorization; frontend visibility is not an enforcement boundary.
- **Inputs:** Principal, device/session state, action, resource scope, operation context.
- **Outputs:** Allow, deny or approval-required decision with reason code.
- **Failure behavior:** Unknown role/permission/resource or evaluator outage denies.
- **Required configuration:** Approved policy document, resource scope rules and break-glass policy.
- **External approvals:** Candidate permission matrix and hospital clinical governance.
- **Synthetic tests:** Matrix allow/deny cases, wrong ward, unknown role, missing scope, evaluator error, approval-required action.

## 5. Device identity provider

- **Responsibility:** Validate a device credential against an enrollment registry and active status.
- **Trust boundary:** Client device ID alone is only an untrusted lookup key, never proof.
- **Inputs:** Device credential/challenge response or certificate identity, registry lookup key.
- **Outputs:** Verified device record, enrollment state, owner class and revocation state.
- **Failure behavior:** Unknown, suspended or malformed device cannot authorize writes.
- **Required configuration:** Registry backend, certificate/attestation policy and re-verification interval.
- **External approvals:** Device identity format, credential standard and MDM capability.
- **Synthetic tests:** Unknown, revoked, mismatched, expired, malformed and unavailable registry results.

## 6. Device enrollment registry

- **Responsibility:** Register a hardware/device credential and bind it to an approved owner and facility.
- **Trust boundary:** Enrollment authority is separate from ordinary staff login; no staff can self-enroll without policy approval.
- **Inputs:** Device credential public key/certificate, owner, facility, type, approval record.
- **Outputs:** Active device record and signed/enrolled credential status.
- **Failure behavior:** Ambiguous or duplicate enrollment fails closed and creates review evidence.
- **Required configuration:** Enrollment authority certificate, duplicate checks, reassignment and replacement workflow.
- **External approvals:** Enrollment authority, ownership and device reassignment policy.
- **Synthetic tests:** Duplicate serial/key, invalid approver, reassignment, lost-device replacement and failed enrollment.

## 7. Revocation service

- **Responsibility:** Immediately mark staff/device credentials or sessions inactive and propagate status.
- **Trust boundary:** Revocation authority is privileged and separately audited.
- **Inputs:** Revoked subject/device/session ID, reason, effective time, authorizer.
- **Outputs:** Revocation status and cache/propagation result.
- **Failure behavior:** On unknown propagation status, fail closed for network-connected writes; preserve queues rather than deleting them.
- **Required configuration:** Revocation list/cache, SLA, signed response, offline check policy.
- **External approvals:** Lost/stolen process and revocation SLA.
- **Synthetic tests:** Device revoked while online/offline, stale cache, reconnection, user deactivation, queue preservation.

## 8. Session manager

- **Responsibility:** Issue, rotate and revoke server-recognized staff sessions bound to principal and optional device.
- **Trust boundary:** Sessions are short-lived server/cryptographically validated records, not localStorage strings by themselves.
- **Inputs:** Authenticated principal, device context, auth strength, policy and client type.
- **Outputs:** Session ID/credential, issued/expiry timestamps and binding state.
- **Failure behavior:** Expired, revoked or mismatched device/session context denies protected actions.
- **Required configuration:** Absolute/idle lifetime, refresh policy, secure browser storage, revocation store.
- **External approvals:** Session duration, shared device and logout policy.
- **Synthetic tests:** Idle expiry, absolute expiry, logout, refresh, theft replay, device mismatch, edge restart.

## 9. Audit identity binding

- **Responsibility:** Persist audit events only against provider-validated principal and verified device context.
- **Trust boundary:** `X-Actor` and client device ID are not binding identity fields.
- **Inputs:** Authenticated principal, verified device, session, action, resource, before/after minimization, operation ID.
- **Outputs:** Append audit event with actor identity class and verification state.
- **Failure behavior:** A protected mutation must not commit without its required audit binding unless policy explicitly defines degraded mode.
- **Required configuration:** Audit sink, retention, schema version, sensitive-field allowlist.
- **External approvals:** Audit fields, actor identity, retention and tamper detection.
- **Synthetic tests:** Missing principal/device, spoofed headers, mutation/audit rollback, duplicate replay and audit sink outage.

## 10. TLS termination and trust configuration

- **Responsibility:** Encrypt edge/tablet traffic and authenticate the local edge server.
- **Trust boundary:** Browser/tablet certificate trust is a separate approval boundary from application authorization.
- **Inputs:** Enterprise/internal certificate, private key, internal DNS name, reverse proxy policy.
- **Outputs:** TLS endpoint and trust-chain metadata.
- **Failure behavior:** Do not downgrade to HTTP; reject unknown, expired or mismatched certificates; fail health/ready state clearly.
- **Required configuration:** Certificate/key path, hostname, renewal, mTLS policy if selected, HSTS policy, proxy trust.
- **External approvals:** CA, certificate owner, renewal, internal DNS and network segmentation.
- **Synthetic tests:** Valid/expired/wrong-host/self-signed certificate, CA unavailable, renewal, proxy trust and online/offline trust behavior.

## 11. Offline authorization policy

- **Responsibility:** Decide which cached reads/actions remain permitted after disconnection and while credentials age.
- **Trust boundary:** Offline decisions are bounded by signed/verified local policy and cannot use live revocation unless LAN reconnection occurs.
- **Inputs:** Principal lease, device lease, offline policy, local time, cached operation state, sensitive-action request.
- **Outputs:** Offline permit/deny/step-up/review result.
- **Failure behavior:** Fail closed for privileged writes beyond approved lease; preserve pending operations for reconciliation.
- **Required configuration:** Maximum lease, absolute expiry, action matrix, shared-device/lock policy.
- **External approvals:** Clinical safety and hospital security policy.
- **Synthetic tests:** Offline expiry, browser restart, shared-device switch, sensitive action, edge restart, revoked-but-offline principal/device.

## 12. Sync identity validation

- **Responsibility:** Bind new synchronization operations to verified principal/device/session context while preserving existing idempotency semantics.
- **Trust boundary:** Receipt and payload hash remain idempotency evidence, not identity proof.
- **Inputs:** Authenticated principal/device/session, operation ID, canonical payload, existing receipt.
- **Outputs:** Applied, duplicate, conflict or rejected result with verified attribution metadata.
- **Failure behavior:** Authorization or identity mismatch denies/holds operation; never rekeys or deletes queued work.
- **Required configuration:** Identity binding policy, legacy operation handling and restore epoch protocol.
- **External approvals:** Legacy operations, queue preservation and identity binding policy.
- **Synthetic tests:** Same ID/payload duplicate, changed payload conflict, stale session, revoked device, mismatched staff/device, restore mismatch.

## 13. Credential and key custody boundaries

- **Responsibility:** Protect application, device, signing, audit and backup secrets with separate lifecycle ownership.
- **Trust boundary:** Application operators must not be able to export or silently replace all recovery keys.
- **Inputs:** Secret/key identifier, purpose, owner, rotation state and recovery authorization.
- **Outputs:** Valid key reference and custody/rotation audit event; secret values remain outside application logs.
- **Failure behavior:** Missing or unknown key denies protected signing/encryption/decryption rather than using fallback secrets.
- **Required configuration:** Vault/KMS/HSM, key purpose separation, dual custody and emergency recovery.
- **External approvals:** Hospital security ownership, key rotation and separation of duties.
- **Synthetic tests:** Missing key, rotation overlap, revoked key, recovery authorization, secret leak/redaction and backup key mismatch.

## Failure-chain summary

If identity provider, device registry or revocation propagation is unavailable:

1. Network-connected protected writes fail closed unless a separate approved exception exists.
2. Existing queue entries and acknowledgements remain unchanged.
3. Offline cache access follows only the approved lease/action policy.
4. Audit records are never backfilled with fabricated actor/device identity.
5. Reconnection requires explicit reconciliation rather than silent replay or queue clearing.
