# Stage49B — Clinical Rule Traceability Register

**Approval principle:** No rule threshold in this repository has a verified clinical guideline citation. Every threshold remains `UNVERIFIED — DEMONSTRATION RULE ONLY` or `UNVERIFIED — MANUAL ALERT`.

| Rule ID | Parameter | Unit | Current trigger/threshold | Severity | Explanation | Source guideline | Exact section/page | Publication/version/date | Population/context | Evidence quality | Approval status | Automated tests |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DQ-001 | validation warnings | code | any warning codes from validation | medium | Prototype data-quality warning | None verified | N/A | N/A | prototype | none / software-only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert lifecycle/API tests |
| FHR-CRITICAL-LOW-HIGH | fetal_heart_rate | bpm | `<100` or `>175` | critical | recorded outside demonstration critical thresholds | None verified | N/A | N/A | no approved pregnancy context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert lifecycle test; config stamp test |
| FHR-URGENT-LOW-HIGH | fetal_heart_rate | bpm | `<110` or `>160` | high | recorded outside demonstration baseline window | None verified | N/A | N/A | no approved pregnancy context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| BP-SEVERE-HIGH | systolic/diastolic BP | mmHg | `SBP>=160` or `DBP>=110` | critical | severe hypertension demonstration threshold | None verified | N/A | N/A | no pregnancy-specific context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| BP-CRITICAL-LOW | systolic BP | mmHg | `SBP<=85` | critical | hypotension demonstration threshold | None verified | N/A | N/A | no pregnancy-specific context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| BP-URGENT-HIGH | systolic/diastolic BP | mmHg | `SBP>=140` or `DBP>=90` | high | elevated BP demonstration threshold | None verified | N/A | N/A | no pregnancy-specific context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| PULSE-CRITICAL-HIGH | maternal_pulse | bpm | `>=130` | critical | maternal pulse exceeds critical demonstration threshold | None verified | N/A | N/A | no approved context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| PULSE-URGENT-HIGH | maternal_pulse | bpm | `>=115` | high | maternal pulse exceeds urgent demonstration threshold | None verified | N/A | N/A | no approved context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| TEMP-URGENT-HIGH | temperature_c | °C | `>=38.0` | high | maternal temperature meets pyrexia demonstration threshold | None verified | N/A | N/A | no approved pregnancy-specific context | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| CONTRACTIONS-HIGH-FREQUENCY | contractions_per_10min | contractions/10 min | `>=6` | high | contraction frequency demonstration threshold | None verified | N/A | N/A | labour stage context not approved | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| AMNIOTIC-FLUID-NONCLEAR | amniotic_fluid | category | meconium_stained or blood_stained | medium/high | non-clear fluid demonstration observation | None verified | N/A | N/A | category interpretation not clinically approved | demonstration only | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/API tests |
| DILATION-STATIC | cervical_dilation_cm | cm/hours | active first stage; elapsed >= configured 4h; current <= previous; current <10 | medium | cervical dilation has not increased over window | None verified | N/A | N/A | active first stage in code only | software logic; no clinical evidence | UNVERIFIED — DEMONSTRATION RULE ONLY | alert/lifecycle tests |
| OBS-OVERDUE | elapsed observation interval | minutes | active/second stage 30; latent/postpartum 60 | medium/high | observation interval exceeded demonstration limit | None verified | N/A | N/A | stage-dependent prototype | operational reminder only | UNVERIFIED — DEMONSTRATION RULE ONLY | overdue lifecycle tests |
| MANUAL-API | caller supplied alert | no automated unit | manually created category/severity/trigger/explanation | caller supplied | manual/API alert text | No automated rule | N/A | N/A | caller-defined | manual only | UNVERIFIED — MANUAL ALERT | manual alert test |

## Rule metadata behavior

The backend stores `rule_metadata` on generated and manual alerts. Metadata includes:

- rule ID;
- parameter/unit;
- approval status;
- source status;
- source guideline/version placeholder;
- population context;
- observed and threshold parameters;
- `clinical_recommendation: null`;
- `diagnosis_established: false`.

The alert explanation and drawer additionally display that the rule is unverified and no diagnosis or clinical recommendation is established.

## Clinical approval still required

Clinical approval must establish:

- source guideline and exact section/page;
- publication/version/date;
- population and context;
- threshold applicability;
- expected clinician response;
- escalation ownership;
- alarm-fatigue and override policy.
