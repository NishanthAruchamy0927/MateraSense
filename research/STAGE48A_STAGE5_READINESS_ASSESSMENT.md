# Stage48A — Stage5 Readiness Assessment

**Overall decision:** `STAGE5 IMPLEMENTATION BLOCKED — EXTERNAL SECURITY DECISIONS REQUIRED`

No production authentication implementation is authorized by this document. It separates contract work from external and production decisions.

| Area | Classification | Prerequisites | Safe next step | Blocker or approval | Acceptance evidence |
|---|---|---|---|---|---|
| Provider-neutral authentication interfaces | **Safe for synthetic-only implementation** | Stage44A provider-neutral contracts | Expand interfaces for provider adapter and fail-closed result without runtime wiring | Final provider remains external | 62+ synthetic contract tests or equivalent; no production route import |
| Synthetic authenticated-principal fixtures | **Safe for synthetic-only implementation** | Provider-neutral principal contract | Add synthetic active/inactive/principal/device/session combinations | None | Fixture validation and no real credentials |
| Role and permission evaluator contracts | **Safe for synthetic-only implementation** | Approved candidate matrix only, not approval | Implement a test-only evaluator consuming a supplied policy fixture | Final role matrix is required for production | Allow/deny/insufficient-context tests |
| Device identity contracts | **Safe for synthetic-only implementation** | Stage44A device contract | Extend synthetic registry, key/certificate adapter interface and mismatch tests | No real device credential standard | Unknown/revoked/mismatched synthetic tests |
| Device enrollment contracts | **Requires hospital approval** | D-08, D-09 and owner policy | Document interfaces and synthetic enrollment workflow | Enrollment authority, ownership and credential format | Synthetic duplicate/replacement/revoke tests; hospital approval |
| Revocation contracts | **Safe for synthetic-only implementation**; production blocked | Revocation interface contract | Implement in-memory/test-only status propagation | D-10, D-23 | Online/offline revoked identity tests |
| Session lifecycle contracts | **Safe for synthetic-only implementation**; production blocked | Policy placeholders only | Implement synthetic issue/expiry/refresh/revoke model | D-12, D-13 | Expiry, logout, replay, edge restart tests |
| Audit identity binding | **Safe for synthetic-only implementation** | Stage44A audit contract | Extend synthetic events with verified principal/device/session fields | D-18, D-19 | Header spoof, rollback and audit sink tests |
| TLS deployment | **Requires infrastructure** | Approved CA/DNS/network | No real certificate or deployment change; synthetic trust contract only | D-15, D-16, D-17 | Valid/expired/wrong-host/CA outage contract evidence |
| Offline authentication | **Requires hospital approval** | Identity and lease architecture | Document/test synthetic offline lease only | D-11, D-13, D-14 | Offline expiry, restart and reauthentication tests |
| Offline revocation | **Requires security review and infrastructure** | Revocation propagation design | Synthetic stale/active revocation matrix | D-10, D-11, D-23 | Revocation before/after reconnect tests |
| Sync identity binding | **Safe for contract design**; production blocked | Preserve operation IDs/payload/receipt semantics | Extend provider-neutral request context and synthetic sync tests | D-24 and approved role/device policy | Duplicate/conflict/mismatch/restore synthetic tests |
| Secret and key custody | **Blocked pending multiple decisions** | Security owner, KMS/HSM/vault and separation policy | No implementation or key generation | D-20, D-21, D-22 | Rotation, recovery and redaction tests; custody approval |
| Production deployment | **Blocked** | All critical external decisions and security review | None | D-25 and infrastructure/clinical approvals | Approved pilot plan, build, tests and rollback |

## Independently implementable now

The following can proceed without choosing the production identity provider:

1. Provider-neutral interfaces and error types.
2. Synthetic authenticated-principal fixtures.
3. Test-only role/permission evaluator consuming an injected candidate policy.
4. Synthetic device record/enrollment/revocation contracts.
5. Synthetic session lifecycle and offline lease contracts.
6. Audit event schemas that reject self-declared identity as verified identity.
7. Synthetic sync identity mismatch and restore reconciliation tests.
8. Documentation and hospital workshop.

These components must remain outside `backend/app/` and must not be imported into runtime unless a later approved stage explicitly implements that integration.

## Must wait

- Real staff account/provider integration.
- Real roles or resource scopes.
- Real device credentials/enrollment.
- Revocation of real devices/users.
- Server-issued real sessions.
- TLS certificates and deployment network changes.
- Offline access policy and credential lease.
- Secret/vault/KMS/HSM integration.
- Production sync identity binding.
- Production deployment or clinical use.

## Dependency graph

Identity decisions → authenticated principal → role policy → server authorization.

Device approval → enrollment registry → verified device identity → revocation.

Authentication + session + device → audit binding.

Identity/device/session + approved offline policy → offline lease handling.

TLS/PKI/network decision → trusted edge transport.

Approved restore epoch + identity binding + revocation → sync reconciliation.

Approved secret/key custody → production credential and audit/tls/backup deployment.

## Final gate

Stage5 implementation is blocked for real clinical use because the hospital has not provided the required IdP, role, device, network/TLS, offline, audit, key-custody and revocation decisions. Synthetic-only provider-neutral contract work may proceed after the separate implementation-stage approval but was not started here.
