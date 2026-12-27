# Stage62A — Final Challenge Presentation Content

**Competition:** NASSCOM Healthcare AI Innovation Challenge  
**Project:** MaternaSense AI — AI-Assisted Labour Monitoring and Early Warning  
**Presentation status:** 13-slide content outline for a controlled synthetic challenge demonstration  
**Challenge coverage:** 19/60 implemented-and-tested (31.7%), preserved unchanged

> Opening direction: Present MaternaSense as an honest, working research prototype and a software-foundation platform. Do not present it as a clinically validated AI system or a medical device.

## Slide 1 — MaternaSense AI: A local-first labour monitoring prototype

**Main message:** MaternaSense is a bounded software foundation for structured labour observation, explainable demonstration alerts, action tracking and resilient shift workflows.

**Proposed slide text:**
- MaternaSense AI
- AI-Assisted Labour Monitoring and Early Warning
- Controlled synthetic prototype
- Structured observations • explainable demo alerts • tasks • handovers • offline workflow
- “Research software — not a medical device; not clinically validated”

**Recommended visual:** Title image of the synthetic dashboard, with a large “Synthetic data only” badge.

**Evidence:** Stage61A runbook and browser evidence; README scope notice.

**Speaker notes:** Introduce the challenge and clarify the evidence boundary before showing any patient-like record. Explain that names and values are synthetic and that no real clinical result is being demonstrated.

**Qualification:** “AI-assisted” means a future/partial research direction; current deterministic alert behaviour is a demonstration rule engine, not a trained model.

## Slide 2 — The labour-room problem is both clinical and operational

**Main message:** Care teams need timely, coherent, complete information across changing observations and handovers; incomplete or disconnected workflows create operational risk.

**Proposed slide text:**
- Multiple observations across time
- Fast-changing patient state
- Overdue or missing data
- Alerts, tasks and handover must remain linked
- Connectivity and shift changes add workflow risk
- The challenge is to keep information visible, traceable and usable

**Recommended visual:** Simple sequence: observation → alert → task → handover → next shift, with warning icons for missing data and connectivity loss.

**Evidence:** Challenge context and existing patient/timeline, alert, task and handover implementation; Stage57A register and roadmap.

**Speaker notes:** State this as an operational problem description. Avoid claiming that the prototype has measured reduced mortality or fewer clinical errors.

**Qualification:** Intended future benefit only; no prospective clinical or human-factors outcome evidence exists.

## Slide 3 — Why ordinary dashboards are not enough

**Main message:** MaternaSense addresses continuity, traceability and offline resilience, not only information display.

**Proposed slide text:**
- Prioritize by current synthetic ward state
- Filter overdue or missing observations
- Search and explain ranking consistently
- Preserve alert, observation and task links
- Carry open work into structured handovers
- Retain data locally if the network fails

**Recommended visual:** Four-column comparison: record entry, prioritization, action tracking, shift continuity.

**Evidence:** Stage60A implementation report and fresh 82/82 Chromium rehearsal.

**Speaker notes:** Explain the distinction between dashboard presentation and clinical decision support.

**Qualification:** Deterministic demonstration rules are not clinically approved prioritization policies.

## Slide 4 — Proposed solution: a local-first synthetic prototype

**Main message:** The current solution is a working software prototype that demonstrates a connected observation-to-action workflow while preserving research-only boundaries.

**Proposed slide text:**
- React PWA for one continuous user workflow
- FastAPI services and SQLite storage
- Manual observation capture with technical validation
- Linked alerts, task ownership and handovers
- IndexedDB cache and offline queue
- Separate research-only CTG engineering interface

**Recommended visual:** A concise user flow from synthetic patient → observation → review → alert explanation → task/handover.

**Evidence:** Architecture documentation; API overview; Stage60A implementation report.

**Speaker notes:** State that no clinical model or real monitor adapter is active.

**Qualification:** “Early warning” is the project name and intended use, not evidence of validated prediction.

## Slide 5 — Intended users and responsible workflow

**Main message:** The prototype is designed for controlled demonstration of staff-facing software workflows, not autonomous clinical decisions.

**Proposed slide text:**
- Nurse / staff operator enters or reviews a synthetic observation
- Reviewer sees validation status and linked context
- Operator acknowledges a demonstration alert
- Task owner and due time are recorded
- Incoming staff receives the handover and reviews its snapshot
- History remains available for correction and audit review

**Recommended visual:** Persona row or swimlane from entry to handover.

**Evidence:** Existing browser journey and Stage61A browser evidence.

**Speaker notes:** Emphasize that identities are self-declared demo identities, not authenticated hospital staff accounts.

**Qualification:** No clinician usability study, staffing authority model or hospital workflow approval exists.

## Slide 6 — Core software capabilities

**Main message:** The implementation has a connected set of practical software capabilities verified in an isolated synthetic environment.

**Proposed slide text:**
- Dashboard filters, search and deterministic ranking
- English, Hindi and Gujarati dashboard labels
- Observation entry and append-only correction
- Technical validation with warning review
- Linked explainable demonstration alerts
- Assigned tasks and shift handover history
- Offline capture, queued sync and conflict visibility
- Privacy/security response headers

**Recommended visual:** Six capability tiles with screenshot thumbnails.

**Evidence:** Stage60A implementation/test reports; Stage61A 82/82 Chromium evidence.

**Speaker notes:** Attribute browser evidence to the fresh Stage61A run. Keep previously recorded backend/frontend suite counts separate.

**Qualification:** Multilingual scope is the dashboard, not application-wide clinical translation.

## Slide 7 — Architecture: single-origin local-first platform

**Main message:** A PWA can preserve a usable workflow while a FastAPI/SQLite backend maintains authoritative records and synchronization controls.

**Mermaid architecture diagram:**

```mermaid
flowchart LR
    U[Staff browser / PWA] --> SW[Service worker<br/>app-shell cache]
    U --> IDB[IndexedDB<br/>responses · outbox · metadata]
    U -->|same-origin API| API[FastAPI /api/v1]

    API --> DB[(SQLite<br/>disposable demo database)]
    API --> OBS[Observations & validation]
    API --> ALERT[Demonstration alert engine]
    API --> TASK[Follow-up tasks]
    API --> HAND[Structured handovers]
    API --> SYNC[Sync receipts & batch sync]
    API --> CTG[CTG research-only pipeline]

    OBS --> DB
    ALERT --> DB
    TASK --> DB
    HAND --> DB
    SYNC --> DB
    CTG --> DB

    IDB -. queued operations .-> SYNC

    classDef future fill:#fff4cc,stroke:#b7791f,color:#3f3f46;
    class CTG future;
```

**Implemented:** React/TypeScript/Vite frontend, FastAPI, SQLite, PWA shell, IndexedDB outbox/cache, sync receipt path, related API workflows.

**Engineering foundation:** CTG ingestion/features and research API separation.

**Future integration:** Real monitors, authenticated hospital identity, approved clinical services and deployment infrastructure.

**Speaker notes:** Explain single-origin and no-API-cache PWA behavior. Do not imply that SQLite or IndexedDB is a production clinical deployment design.

**Qualification:** Offline and sync evidence is synthetic/browser-level, not real multi-device or real-network validation.

## Slide 8 — Observation entry and technical validation

**Main message:** The prototype validates supported units and observation structure before saving and preserves values for review or correction.

**Proposed slide text:**
- Patient and timestamp association
- FHR and maternal vitals with units
- Contraction and labour-progress fields
- Malformed values rejected clearly
- Warning-bearing records remain reviewable
- Corrections append without silently changing original history

**Recommended visual:** Screenshot of the review-before-save dialog or observation history/correction screen.

**Evidence:** Stage61A browser evidence; API overview; existing observation tests.

**Speaker notes:** Demonstrate that technical validation is not a clinical interpretation. Call every threshold “synthetic demonstration” unless a clinically approved rule is later established.

**Qualification:** The validation is software/data-quality validation, not clinical validation or a diagnosis.

## Slide 9 — Explainable demo alerts and action tracking

**Main message:** Alerts are tied to a supporting observation, explanation and action lifecycle rather than presented as an isolated score.

**Proposed slide text:**
- Alert state: active → acknowledged / resolved
- Supporting observation and rule context visible
- Explanation is non-diagnostic
- Task owner and due time visible
- Handover can carry open task context
- History preserves the original linkage

**Recommended visual:** Alert detail screenshot followed by task card and handover snapshot.

**Evidence:** Stage61A browser rehearsal evidence; challenge matrix rows 20–25 as partial or implemented in the reconciled register.

**Speaker notes:** Explain the synthetic threshold provenance. Do not call a demonstration alert a “patient alarm” or a clinical recommendation.

**Qualification:** No clinical threshold approval, false-alarm evaluation or alarm-fatigue measurement exists.

## Slide 10 — Structured handover and offline continuity

**Main message:** The workflow keeps open work visible across browser interruption, synchronization and shift handover where the software boundary is supported.

**Proposed slide text:**
- Observation and alert actions remain linked
- Offline queue preserves unsent operations
- Sync returns server receipts and conflict status
- Historical handover snapshot remains stable
- Incoming staff confirmation is explicit
- Synthetic conflict visibility prevents silent overwrite

**Recommended visual:** Offline queue → reconnect → receipt → reconciled dashboard; handover snapshot alongside incoming confirmation.

**Evidence:** Stage61A 82/82 browser rehearsal; Stage61A database counts and offline/sync screenshots.

**Speaker notes:** State the exact browser-level scope. If a network outage is discussed, say it is demonstrated with one isolated browser context, not a real clinical network or monitor.

**Qualification:** No real-device synchronization, hospital network outage or multi-site interoperability study exists.

## Slide 11 — CTG engineering remains research-only

**Main message:** The project contains a synthetic CTG engineering foundation that is deliberately separated from clinical interpretation.

**Proposed slide text:**
- Synthetic/controlled image and signal fixtures
- Metadata, format and validation foundations
- Research-only feature visualization
- Explicit prototype and synthetic-data labels
- No automated fetal-distress classification
- No prediction score or clinical recommendation

**Recommended visual:** Screenshot of the CTG research route with the research-only banner and a synthetic trace placeholder.

**Evidence:** Stage59A CTG engineering, protocol and benchmark reports; Stage61A CTG route screenshots.

**Speaker notes:** Describe this as engineering foundation work. A system that uploads an image or exposes feature fields is not a CTG AI system by itself.

**Qualification:** No real CTG dataset, model, outcome label or clinical performance evidence exists.

## Slide 12 — What the evidence proves—and what it does not

**Main message:** Fresh evidence is strong for bounded synthetic software workflows, but it is not clinical validation or production readiness.

**Proposed slide text:**
- Fresh Chromium: 82/82 checks, exit 0
- Browser console: no errors in the successful run
- SQLite quick check: passed; foreign-key violations: 0
- Synthetic-only database verified
- Separate recorded suite results: backend 288, security 27, audit 25; frontend 122
- No real clinical data or existing browser evidence reused
- Archived evidence-writing suites excluded

**Recommended visual:** Evidence ladder divided into: browser evidence, database integrity, existing suites, and unproven clinical/production areas.

**Evidence:** Stage60A test report; Stage61A readiness audit and browser evidence.

**Speaker notes:** Clearly separate the fresh Stage61A run from earlier backend/frontend results. Do not combine them into a single “all tests pass” statement.

**Qualification:** This evidence does not establish clinical validity, model performance or production security.

## Slide 13 — Roadmap, responsible impact and closing ask

**Main message:** The next phase should be governed clinical validation—not a product claim or public deployment.

**Proposed slide text:**
- Now: controlled synthetic challenge demonstration
- Next: approved protocol and real-data governance
- Before pilot: clinical rule review and intended-use approval
- Integrate: authenticated identity, monitor devices and institutional systems
- Validate: human factors, prospective and external evaluation
- Deploy only: after security, operations and regulatory/clinical governance
- Potential impact: better continuity and traceability for future studies

**Recommended visual:** Four-stage roadmap: prototype → governance → controlled study → institutional pilot.

**Evidence:** Stage57A roadmap, Stage59A protocol/governance register, Stage61A audit.

**Speaker notes:** Close with the genuine innovation: a transparent local-first workflow foundation with reproducible synthetic evidence. Invite review and collaboration on governance and next-stage validation.

**Qualification:** “Potential impact” is intentional and non-quantified. No mortality, workload or clinical-effectiveness benefit is claimed.

## Required evidence links

- [Stage60A implementation report](./STAGE60A_IMPLEMENTATION_REPORT.md)
- [Stage60A test report](./STAGE60A_TEST_REPORT.md)
- [Stage60A browser evidence](./STAGE60A_BROWSER_EVIDENCE.md)
- [Stage61A runbook](./STAGE61A_SYNTHETIC_DEMONSTRATION_RUNBOOK.md)
- [Stage61A readiness audit](./STAGE61A_FINAL_SUBMISSION_READINESS_AUDIT.md)
- [Stage61A claims register](./STAGE61A_PRESENTATION_CLAIMS_REGISTER.md)
- [Stage61A browser evidence](./STAGE61A_BROWSER_REHEARSAL_EVIDENCE.md)
- [Stage57A challenge register](./STAGE57A_CHALLENGE_REQUIREMENTS_REGISTER.md)
