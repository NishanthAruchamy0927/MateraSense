# Stage49B — Alert Explainability Audit

## 1. Traceability model

Every automated alert produced by `alert_engine.py` now carries `rule_metadata` in the Alert row and API output. The trigger is linked through `observation_id` and `triggering_observation`. Automated trigger ClinicalEvents include `rule_id` and rule metadata. Acknowledge, resolve and escalation events preserve the alert's rule metadata.

Manual/API alerts carry `MANUAL-API` metadata and are not represented as automated rules.

## 2. Alert explanations

Automated explanations identify:

- observed value;
- configured threshold or category;
- rule ID;
- `UNVERIFIED — DEMONSTRATION RULE ONLY` approval status;
- explicit statement that no diagnosis or clinical recommendation is established.

The UI alert drawer displays the rule ID and approval status beside the existing explanation and supporting observation.

## 3. Acknowledgement and action history

Alert lifecycle tests confirm:

- active alerts can be acknowledged;
- a second acknowledgement is rejected;
- resolved alerts cannot be acknowledged, resolved or escalated;
- acknowledgement, resolution and escalation history are represented by ClinicalEvents;
- offline acknowledgement retains its offline-sync provenance;
- stale offline acknowledgement conflicts when another device resolves the alert.

The action actor remains self-declared until authenticated identity and role policies are implemented.

## 4. Alert rule categories

| Category | Traceability status | Clinical claim |
|---|---|---|
| FHR critical/urgent | rule ID and parameters attached | no diagnosis or validated alarm |
| BP critical/urgent | rule ID and parameters attached | no pregnancy-specific clinical approval |
| Pulse critical/urgent | rule ID and parameters attached | no clinical guideline provenance |
| Temperature | rule ID and parameters attached | no guideline-backed pyrexia interpretation |
| Contractions | rule ID and parameters attached | no clinical tachysystole interpretation |
| Amniotic fluid | rule ID and category attached | no diagnosis or action protocol |
| Static dilation | rule ID and timing/parameters attached | no WHO or national guideline confirmation |
| Overdue observation | rule ID and elapsed/limit attached | operational reminder, not clinical urgency |
| Data-quality warning | DQ-001 and warning codes attached | software warning only |
| Manual/API | MANUAL-API metadata attached | manually created, unverified |

## 5. Deduplication

Deduplication is based on patient, category, trigger text and active/acknowledged status. It prevents repeated identical active alerts but does not establish clinically correct alarm-fatigue suppression or patient-context equivalence.

## 6. Remaining gaps

- No authoritative clinical response or escalation recipient is stored.
- No alarm-fatigue counters, override reasons or false-alert tracking exist.
- No rule source citation or exact guideline section/page is available.
- No clinically approved role is able to acknowledge or resolve.
- Severity escalation is a simulated numeric increment and does not route to a real authority.

## 7. Safe UI wording

The UI now shows a rule ID and unverified status. It continues to state that thresholds are editable demonstration values and that the alert is not a validated clinical alarm.
