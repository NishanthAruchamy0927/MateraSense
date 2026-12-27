# Stage62A — Judge Questions and Answers

All answers are bounded by repository evidence. Do not add invented models, data, metrics, approvals or partnerships.

## Problem understanding

1. **What problem does MaternaSense address?**  
MaternaSense demonstrates how labour-observation information, technical validation, action tracking and shift handover can be organized in one workflow. It does not claim to solve clinical outcomes without validation.

2. **Why not just use an ordinary spreadsheet or dashboard?**  
The prototype links observations, explanations, tasks, handovers and offline queue state in one append-only workflow. The differentiation is continuity and evidence of software behavior, not a proven clinical benefit.

3. **Who is it intended for?**  
Researchers and a future staff-facing workflow. It is not currently approved for autonomous clinical use.

4. **Why is a local-first architecture relevant?**  
It allows a browser to retain app-shell data and queue supported operations during temporary network loss, but real hospital reliability remains unverified.

5. **What is the main current limitation?**  
There is no approved real dataset, trained clinical model, clinical validation, production identity, hardware integration or hospital deployment evidence.

## Innovation and differentiation

6. **What is genuinely innovative in the current prototype?**  
A demonstrably linked local-first workflow covering observations, technical review, explanation, task tracking, handovers, offline queueing and conflict visibility in a single synthetic system.

7. **How is the work differentiated from a dashboard?**  
The prototype preserves relationships among records and action state, captures offline work and exposes conflicts and history; a dashboard-only UI would not demonstrate those behaviors.

8. **What features are already implemented?**  
Synthetic patient/dashboard workflows, filters/search/ranking, dashboard languages, validation, correction history, deterministic alerts, tasks, handovers, offline sync and research-only CTG separation.

9. **What is future innovation rather than implemented innovation?**  
Real monitor ingestion, approved AI models, clinically governed escalation, hospital identity, hardware integration and external validation.

10. **What does “AI-assisted” mean here?**  
It is a project name and future research direction. Current alert behavior is deterministic and rule-based; no trained model is exposed.

## AI/ML architecture

11. **Where is the actual AI model?**  
There is no trained clinical AI model in the current prototype. The CTG portion is an engineering/research foundation.

12. **Does the system predict fetal distress 30–45 minutes ahead?**  
No. It has no clinical model, outcome labels, training or validation supporting such a claim.

13. **What ML/AI architecture is planned?**  
No model architecture or performance result should be invented. A future protocol must first define an outcome, index time, observation window, horizon, governance and leakage-safe evaluation.

14. **How would data be prepared for future research?**  
Only after written data permission, a governed de-identification plan and approved derived-artifact restrictions. The current benchmark is synthetic only.

15. **How would false alarms be evaluated?**  
Future work would prespecify sensitivity, specificity, AUROC, AUPRC, calibration, confidence intervals, subgroup analysis and external validation; no false-alarm result exists now.

## CTG interpretation

16. **Has the system been tested on real CTG data?**  
No. No real clinical CTG dataset was downloaded or processed.

17. **Can MaternaSense diagnose from CTG?**  
No. It does not automate CTG diagnosis or digitization and exposes no fetal-distress classification or prediction score.

18. **What CTG work exists?**  
Synthetic benchmark/parser/feature engineering, metadata validation and a research-only interface separated from application alerts.

19. **Are the synthetic CTG features clinical indicators?**  
No. They are engineering features and are not interpreted as fetal health indicators.

## Clinical safety

20. **How do you know the alerts are clinically correct?**  
We do not make that claim. Current alerts use unapproved demonstration thresholds and are not clinically validated.

21. **How does the system prevent false alarms?**  
No clinical false-alarm prevention result exists. Technical validation, review and explainable state may prevent malformed data entry, but that is not clinical alarm control.

22. **Can it make a clinical recommendation?**  
No. It exposes demonstration explanations and action tracking only. Approved recommendation workflows would require clinical governance.

23. **What safety boundaries are in place now?**  
Synthetic-only labeling, research-only CTG separation, database protection guards, disposable demo environments and explicit disclaimers.

24. **What must happen before a real clinical pilot?**  
An intended-use review, clinical and legal approvals, data governance, approved rules, staff identity, safety testing, human-factors review, prospective/independent evaluation and deployment authorization.

## Dataset and governance

25. **Is public CTG data usable automatically?**  
No. Public availability does not grant permission. Every candidate needs verified license terms, consent/ethics status, de-identification requirements and access decisions.

26. **What real datasets are approved?**  
None. Existing candidates remain research candidates with no approved access.

27. **How is synthetic data identified?**  
Seed records and synthetic marker fields identify demo records; browser and database evidence is stored separately from prior-stage evidence.

## Privacy and security

28. **How are patient records protected?**  
The prototype has isolated demo databases, protected-database guards and response privacy/security headers. This is not production security certification or encrypted hospital-grade storage.

29. **Is identity secure and authenticated?**  
No. Staff names are self-declared demo identity values. Production authentication and authorization require later design and approval.

30. **Does the system encrypt patient records?**  
Do not claim it does. Encryption, key custody, TLS and production controls remain future governance/deployment work.

31. **Are audit records tamper-evident?**  
No. The README explicitly excludes cryptographic tamper evidence.

32. **Can the demonstration touch the protected incident database?**  
No. The database guard refuses the protected database and the Stage61A run used a fresh isolated database with a zero incident fingerprint.

## Offline and hardware

33. **What happens during a network outage?**  
In the isolated browser workflow, supported local operations can remain queued and sync after reconnection. Real hospital outage behavior is not established.

34. **Is the prototype integrated with fetal or vital-sign monitors?**  
No. Direct fetal-monitor and vital-sign integration are unimplemented challenge gaps.

35. **How reliable is offline synchronization across multiple devices?**  
The single-browser synthetic evidence is not proof of real multi-device reliability. Server receipts and conflict checks are implemented, but a real distributed study is required.

36. **What happens when two devices update the same record?**  
The prototype exposes conflict-related behavior and preserves server state in the synthetic conflict journey. General distributed conflict correctness is not clinically validated.

## Hospital integration

37. **Is it integrated with a hospital or ABDM?**  
No. There is no hospital, monitor vendor or ABDM integration.

38. **Can it scale to a real hospital?**  
The software architecture can be studied for future scaling, but production scalability, availability, staffing, security and operational support have not been verified.

39. **What deployment model is proposed?**  
No clinical production deployment is proposed now. A future pilot would require explicit architecture and institutional approval.

## Evaluation and testing

40. **What testing has been performed?**  
A fresh Stage61A real-Chromium rehearsal passed 82/82 checks; Stage60A also recorded 288 top-level backend, 27 security, 25 audit-integrity, 122 frontend tests and successful build checks. Archived evidence-writing suites were excluded.

41. **Does 82/82 prove clinical safety?**  
No. It proves the exercised synthetic browser/API workflow passed on an isolated environment.

42. **What test counts should be reported together?**  
Keep the fresh 82/82 Chromium result distinct from the prior recorded 288/27/25 backend and 122 frontend results. Do not merge them into one overall suite count.

43. **Is the application accessible?**  
Some usability and mobile checks exist, but formal accessibility/usability validation has not been completed.

## Challenge coverage

44. **What is the published challenge coverage?**  
19/60 implemented-and-tested, or 31.7%, is the preserved reconciled count. Stage62A does not promote any row.

45. **Why is that not a clinical-readiness percentage?**  
The matrix count measures implemented-and-tested challenge rows, not clinical validity, model performance or production readiness.

46. **Which challenge areas remain blocked?**  
Clinical prediction and CTG/AI rows remain externally gated, along with monitor integration, approved clinical thresholds, real-device interoperability and hospital deployment.

## Business and sustainability

47. **What is the scaling roadmap?**  
Prototype → governance and approved protocol → controlled validation → hardware/institutional pilot. No date or institution is promised.

48. **What would distinguish a successful pilot?**  
A controlled, approved pilot with prospective protocol-defined outcomes, operator workflow evaluation, safety monitoring and independent technical/clinical review.

49. **What is the expected impact?**  
Potential future benefits are improved continuity, visibility and traceability. No mortality or clinical-effectiveness impact has been demonstrated.

## Evidence and reproducibility

50. **Can judges reproduce the demo?**  
Yes with the Stage61A runbook and isolated synthetic environment, subject to the project’s documented Windows/Python/Node/Chromium prerequisites.

51. **Can the demo reset safely?**  
Yes by using a new disposable database and upload directory. The seed is non-destructive when records exist; reset requires an exact confirmed database path and refuses protected evidence.

52. **Why was Docker not used?**  
Docker was unavailable on the verification host, while the SQLite fallback and Playwright browser tier were available. The browser tier and database tier are independent.

## Submission boundaries

53. **Are you ready for submission?**  
The presentation package is ready for a controlled synthetic challenge presentation. Clinical, regulatory, real-data and production release readiness remain incomplete.

54. **What should be verified against official competition instructions?**  
Slide limit, slide format, submission file format, deadline, rubric, team-author details and venue-specific restrictions. These were not assumed.
