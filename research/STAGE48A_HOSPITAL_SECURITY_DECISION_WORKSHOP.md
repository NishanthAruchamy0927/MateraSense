# Stage48A — Hospital Security Decision Workshop

**Purpose:** Capture unresolved hospital/operator decisions for Stage5. Blank fields do not imply approval.

## Identity provider

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| IdP availability | Is an approved hospital identity provider available? | Existing OIDC/OAuth2/SAML IdP; approved local IdP; no integration | Hospital IAM/security | IdP inventory and protocol support | Individual staff identity cannot be implemented safely | |
| Protocol | OIDC/OAuth2, SAML or another approved protocol? | | IAM/vendor/security | Protocol matrix and threat review | Adapter cannot be selected | |
| Account lifecycle | Who provisions/deactivates accounts? | | IAM/HR/operations | Joiner/mover/leaver SOP | Revocation and stale accounts remain unresolved | |
| MFA/emergency | MFA and emergency access requirements? | | Clinical governance/security | Assurance and break-glass policy | Authentication and emergency fallback blocked | |

## Staff roles and authorization

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| Approved roles | Are the candidate roles complete and correctly scoped? | Candidate matrix; merged/split hospital roles | Clinical governance/security | Ward job descriptions and segregation rules | RBAC blocked | |
| Record scope | Facility-wide, ward or assigned-patient access? | | Clinical governance/privacy | Data-flow and ward model | Unauthorized record access risk | |
| High-risk actions | Which corrections, exports and resolutions require approval/step-up? | | Clinical safety/security | Action risk assessment | Sensitive action policy blocked | |

## Device enrollment and ownership

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| Ownership | Who owns hospital tablets and edge devices? | | Hospital IT/biomedical | Asset register and MDM | Enrollment authority ambiguous | |
| Credential | UUID, certificate, hardware attestation or MDM credential? | | IT security/MDM | Device platform capability | Device identity cannot be trusted | |
| Enrollment authority | Who approves enrollment and reassignment? | | IT security/biomedical | Enrollment SOP | Arbitrary device registration risk | |
| Lost/stolen | Revocation, quarantine and replacement procedure? | | IT security/operations | Incident runbook and response SLA | Lost-device risk blocked | |

## Network and TLS

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| LAN topology | Which networks/segments may reach the edge server? | | Network security | VLAN/firewall diagram | API exposure unresolved | |
| TLS | HTTPS/mTLS required? | | PKI/network/security | Internal certificate/hostname plan | Transport confidentiality blocked | |
| Certificate authority | Which approved CA issues certificates? | | PKI/IT | CA inventory and trust distribution | Local server trust unresolved | |
| Internal DNS/renewal | Which DNS names and renewal process apply? | | Network operations/PKI | DNS and expiry ownership | Certificate outage risk | |

## Offline operation

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| Offline use | Is offline authentication/local authorization required? | | Clinical governance/security | Safety and connectivity analysis | Offline access policy blocked | |
| Lease duration | Maximum absolute and idle durations? | | Security/clinical operations | Staff shift and revocation timing | Expired credential behavior blocked | |
| Cached data | What records remain readable after logout/device loss? | | Privacy/clinical governance | Record sensitivity and shared-device policy | Cache/logout risk unresolved | |
| Reauthentication | Which sensitive actions require step-up or LAN reconnection? | | Clinical governance/security | Action risk matrix | Offline privilege abuse risk | |
| Revocation | What happens after reconnection? | | IT security | Revocation propagation SLA | Revoked users/devices may reconcile | |

## Audit and secrets

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| Audit fields | Required actor/device/session/event/old-new/reason fields? | | Clinical governance/security/compliance | Audit standard | Accountability policy blocked | |
| Tamper evidence | Hash chain/signature/WORM/off-host sink required? | | Security/compliance | Threat and retention analysis | Audit integrity blocked | |
| Retention | Audit and clinical export retention period? | | Records/privacy/compliance | Legal/clinical retention policy | Retention/configuration blocked | |
| Secret custody | KMS/HSM/vault and custodians? | | Security/operations | Key purpose and recovery plan | Credentials/keys blocked | |
| Dual control | Who authorizes recovery/rotation? | | Security/CISO/operations | Custody and emergency procedure | Key recovery blocked | |

## Recovery and sync

| Item | Decision required | Recommended options | Responsible stakeholder | Supporting information | Consequence if unanswered | Workshop response |
|---|---|---|---|---|---|---|
| Restore authority | Who can initiate/approve restore? | | Clinical safety/IT/security | Restore runbook | Restore may conflict with clinical state | |
| RPO/RTO | Approved values? | | Clinical operations/IT | Recovery analysis | Backup cadence blocked | |
| Legacy operations | How are old client identities and uncertain receipts handled? | | Security/clinical governance | Stage39 queue/receipt evidence | Identity migration blocked | |
| Reconciliation | Server restore epoch/checkpoint policy? | | IT/security/sync owner | Tablet and server behavior | Stale acknowledgement risk | |

## Approval record

| Approval field | Blank field |
|---|---|
| Workshop date | |
| Participants | |
| Identity provider decision | |
| Role matrix decision | |
| Device enrollment decision | |
| TLS/network decision | |
| Offline authentication decision | |
| Audit policy decision | |
| Secret/key custody decision | |
| Restore/recovery decision | |
| Final approver | |
| Approval reference | |
| Next review date | |

This record is a blank template. No approval is asserted by this document.
