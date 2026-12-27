# Stage61A — Presentation Claims Register

## Safe to claim

| Claim | Supporting evidence |
|---|---|
| The prototype has a functioning synthetic dashboard with search and overdue/missing-observation filters. | Stage60A implementation/test reports; Stage61A 82/82 Chromium log and screenshots. |
| Dashboard ranking is deterministic in the exercised synthetic reload data. | Stage60A browser evidence and Stage61A Chromium log. |
| The dashboard has tested English, Hindi and Gujarati label switching for the scoped dashboard controls. | Stage60A i18n tests and Stage61A browser log. This is not application-wide professional translation certification. |
| Synthetic observations, correction, task and handover workflows are implemented and exercised. | Stage60A/61A browser evidence and existing synthetic test evidence. |
| A disposable SQLite demo can be created and started locally. | Stage61A manual preview health result, seed result and DB integrity evidence. |
| The backend health endpoint reports the configured synthetic demo state. | Stage61A manual preview health JSON. |
| CTG upload/engineering features are explicitly separated from clinical interpretation. | Stage59A and Stage61A browser evidence. |
| A fresh rehearsal used no protected incident database and no real patient or CTG dataset. | Stage61A incident-fingerprint 0/0 and synthetic-only DB checks. |
| API responses apply the documented privacy/security headers in scoped tests. | Stage60A security tests and Stage61A browser response checks. |

## Claim only with qualification

| Qualified claim | Required qualification and evidence |
|---|---|
| Offline capture, queue persistence and synchronization work. | Qualify as isolated browser/synthetic-workflow behavior only; evidence is `82/82` Stage61A Chromium. No real devices or networks were studied. |
| Synthetic alerts explain why an alert is shown. | Qualify as deterministic demo-rule explanations, not clinical alerts or recommendations; evidence is Stage60A/61A browser journeys. |
| CTG engineering features exist. | Qualify as narrow synthetic parsing/image-quality/feature engineering; no clinical or predictive interpretation. Evidence: Stage59A reports and CTG route screenshots. |
| Security foundations are implemented. | Qualify as headers and synthetic guardrails only. Not authentication, authorization, encryption, tamper evidence or production security. Evidence: Stage60A security/test reports. |
| The prototype is AI-assisted. | Qualify that current alert behavior is rule-based/demonstration; no trained clinical model is exposed. Evidence: implementation architecture and Stage59A protocol. |
| Research readiness exists. | Qualify as early/synthetic engineering and protocol readiness only. No approved real dataset or trained model. Evidence: Stage59A reports. |
| The challenge register has 19/60 implemented-and-tested items. | Qualify that this is the preserved reconciled register, not an external official certification. It is unchanged by Stage61A. Evidence: Stage57A register and Stage61A audit. |

## Do not claim

- Validated fetal-distress prediction.
- 30–45-minute predictive accuracy or other future-performance estimates.
- Automated CTG diagnosis or automated CTG waveform interpretation.
- Clinical effectiveness or patient-safety benefit.
- Reduced maternal or newborn mortality.
- Real-time monitor/vital-sign connectivity.
- Hospital, NHS, ABDM or other institutional integration.
- Production-grade authentication or security.
- Cryptographically accountable staff identity or tamper-evident audit records.
- Clinical or regulatory approval.
- Medical-device conformity or approval.
- Production-ready offline synchronization across real devices.
- Clinically validated AI or a completed clinical model.

## Evidence hierarchy

- [Stage61A browser rehearsal evidence](./STAGE61A_BROWSER_REHEARSAL_EVIDENCE.md)
- [Stage61A submission-readiness audit](./STAGE61A_FINAL_SUBMISSION_READINESS_AUDIT.md)
- [Stage61A runbook](./STAGE61A_SYNTHETIC_DEMONSTRATION_RUNBOOK.md)
- [Stage60A reports](./STAGE60A_CONTINUATION_CHECKPOINT.md)
- [Stage59A research and CTG reports](./STAGE59A_CONTINUATION_CHECKPOINT.md)
- [Stage57A challenge register](./STAGE57A_CHALLENGE_REQUIREMENTS_REGISTER.md)
