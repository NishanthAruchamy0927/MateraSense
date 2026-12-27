# Stage48A — Candidate Permission Matrix

**Status:** `PROPOSED — HOSPITAL DECISION REQUIRED`  
No row in this matrix is approved hospital policy. Values are candidate controls for design review.

Legend:

- **Allow** — candidate permitted action for least-privilege design.
- **Deny** — candidate prohibited action.
- **Approval required** — candidate requires explicit clinical/security approval or step-up action.
- **Hospital decision required** — no safe universal assumption; hospital governance must choose.

| Action | Nurse | Doctor/Obstetrician | Labour ward supervisor | Administrator | Device administrator | Auditor | High-risk explanation |
|---|---|---|---|---|---|---|---|
| View patient records within assigned scope | Allow | Allow | Allow | Hospital decision required | Deny | Approval required | Broad administrator/auditor access may be inconsistent with least privilege; scope and read purpose require approval. |
| View patient records outside ward/facility scope | Deny | Approval required | Approval required | Hospital decision required | Deny | Approval required | Cross-ward access may expose PHI and needs policy. |
| Create labour observations | Allow | Allow | Allow | Hospital decision required | Deny | Deny | Clinical entry needs authenticated operator and device context. |
| Correct clinical observation | Approval required | Approval required | Approval required | Hospital decision required | Deny | Deny | Corrections change clinical record history and require reason/step-up. |
| Delete or purge clinical observations | Deny | Approval required | Approval required | Hospital decision required | Deny | Deny | Deletion may conflict with audit and recovery requirements. |
| Acknowledge alert | Allow | Allow | Allow | Hospital decision required | Deny | Deny | Acknowledgement is clinically consequential and attributable. |
| Escalate alert | Allow | Allow | Allow | Hospital decision required | Deny | Deny | Escalation initiates a clinical response and requires actor/device binding. |
| Resolve alert | Approval required | Allow | Allow | Hospital decision required | Deny | Deny | Resolution authority varies between ward and clinical governance models. |
| Create/update patient record | Approval required | Approval required | Approval required | Hospital decision required | Deny | Deny | Identity and scope of patient-admin rights require approval. |
| Shift handover | Allow | Allow | Allow | Hospital decision required | Deny | Approval required | Handover data crosses staff/shift boundaries and may require read/approve scope. |
| Export clinical reports | Approval required | Approval required | Approval required | Hospital decision required | Deny | Approval required | Export creates an offline copy with separate confidentiality and retention risk. |
| Export broad data/system bundle | Deny | Approval required | Approval required | Hospital decision required | Deny | Approval required | Broad export can include audit and unrelated records. |
| View audit log | Approval required | Deny | Approval required | Approval required | Hospital decision required | Allow | Auditing should be separate from clinical workflow. |
| Manage staff users | Deny | Deny | Approval required | Allow | Hospital decision required | Deny | User lifecycle is a privileged administrative function. |
| Deactivate staff account | Deny | Deny | Approval required | Allow | Hospital decision required | Deny | Account revocation affects availability and must be audited. |
| Assign roles/permissions | Deny | Deny | Deny | Allow | Hospital decision required | Deny | Role assignment can create privilege escalation. |
| Register/enroll device | Deny | Deny | Approval required | Approval required | Allow | Deny | Enrollment authority must be separate or tightly controlled. |
| Revoke device | Deny | Deny | Approval required | Approval required | Allow | Deny | Revocation can disconnect care work and requires emergency response. |
| Reassign lost/replaced device | Deny | Deny | Approval required | Approval required | Allow | Deny | Reassignment must preserve decommission and replacement evidence. |
| Change system configuration | Deny | Deny | Approval required | Approval required | Approval required | Deny | Configuration may affect clinical thresholds and network behavior. |
| Manage TLS/certificates | Deny | Deny | Deny | Hospital decision required | Approval required | Deny | PKI changes require separate network/security authority. |
| Manage backup/retention | Deny | Deny | Deny | Hospital decision required | Deny | Approval required | Backup and retention decisions affect protected copies and recovery. |
| Initiate restore | Deny | Deny | Approval required | Approval required | Approval required | Deny | Restore can overwrite clinical state and requires authorization plus testing. |
| Approve restore | Deny | Deny | Approval required | Approval required | Approval required | Approval required | Restoration authority and clinical/IT responsibility require an approved two-party process. |
| Offline cached-read access | Allow | Allow | Allow | Hospital decision required | Deny | Approval required | Availability/patient privacy policy must cover no-network and edge-unavailable states. |
| Offline clinical observation entry | Allow | Allow | Allow | Hospital decision required | Deny | Deny | Offline entry requires approved lease and queue ownership; no false acknowledgement. |
| Offline sensitive correction/export | Deny | Approval required | Approval required | Hospital decision required | Deny | Deny | Offline step-up or paper fallback may be required. |
| Emergency/break-glass access | Deny | Approval required | Approval required | Hospital decision required | Hospital decision required | Deny | Break-glass is high risk and requires named authority, limited scope, expiry and review. |
| View queue/reconciliation state | Allow | Allow | Allow | Hospital decision required | Approval required | Approval required | Pending/acknowledged/rejected/conflict state must be visible without operator guessing. |
| Clear pending queue | Deny | Deny | Deny | Hospital decision required | Hospital decision required | Deny | Clearing queue is unsafe and must never be a recovery shortcut. |

## High-risk permissions requiring explicit approval

1. Clinical correction and deletion.
2. Export of broad records or audit data.
3. Cross-ward or facility-wide patient access.
4. Device enrollment/revocation/reassignment.
5. User role assignment and deactivation.
6. Restore initiation and approval.
7. Offline access beyond a short lease or for sensitive actions.
8. Emergency/break-glass access.
9. Configuration and TLS changes.

No final role model is inferred from this candidate matrix.
