# Stage63A — Project Abstract

## Short abstract (draft)

MaternaSense AI is a local-first, synthetic-data labour-monitoring prototype for structured observation capture, technical validation, explainable demonstration-alert context, follow-up tasks and shift handover. It combines a React PWA, IndexedDB, FastAPI and SQLite, and supports offline capture, reconciliation and conflict visibility. A separate research-only CTG engineering interface uses synthetic fixtures and does not perform clinical diagnosis or prediction. The project has passed a fresh 82/82 isolated Chromium rehearsal and is not clinically validated or production-ready.

## Long abstract (draft)

MaternaSense AI addresses the operational challenge of maintaining linked, time-aware labour-room information across changing observations, action tracking and shift handovers. The prototype provides a synthetic patient dashboard with deterministic prioritization, overdue/missing filters and search; review-before-save observation entry with units and technical validation; append-only correction history; linked demonstration-alert explanations; assigned tasks; structured handover snapshots; and an offline queue with synchronization receipts and conflict visibility. The architecture uses React 18, TypeScript and Vite, a PWA service worker, IndexedDB, FastAPI, Pydantic, SQLAlchemy and SQLite.

The challenge programme separately describes future ambitions such as monitor feeds and 30–45-minute fetal-distress alerts, but MaternaSense's current implementation does not include a trained model or real CTG data. Stage59A provides only a narrow synthetic CTG engineering foundation and a governed research protocol. No real patient dataset, clinical model, human-factors study, prospective study or external validation is claimed.

Fresh Stage61A Chromium evidence passed 82/82 checks in a disposable synthetic database and isolated browser context. The rehearsal recorded no browser console errors and zero incident-fingerprint or foreign-key integrity findings. The published reconciled challenge coverage remains 19/60 implemented-and-tested; no Stage63A result promotes a row.

## Problem statement

Labour-care teams must see changing observations, incomplete monitoring windows, associated actions and shift continuity. Disconnected manual entry or static dashboards can make it harder to locate overdue work, preserve record history or carry open actions into the next shift.

## Proposed solution

MaternaSense provides a bounded software workflow for synthetic patient observation, validation, explanation, task ownership and handover. It also demonstrates local-first operation and technical safeguards, while preserving an explicit research/clinical boundary.

## Technical approach

- React, TypeScript, Vite and PWA/service-worker shell
- IndexedDB for cached responses and queued operations
- FastAPI/Pydantic/SQLAlchemy backend
- SQLite database with synthetic seed and protected-database guard
- Append-only observation corrections and server-authoritative transitions
- Offline queue, sync receipts and conflict visibility
- Separate synthetic CTG engineering pipeline

## Demonstrated capabilities

- 82/82 isolated real-Chromium workflow checks
- Overdue/missing filters, search and deterministic ranking
- Dashboard English/Hindi/Gujarati switching
- Observation review and append-only correction
- Alert explanation and acknowledgement
- Task and structured handover workflow
- Offline queue and reconnect reconciliation
- CTG research-only route

## Innovation

The prototype's genuine innovation is the integrated, reproducible local-first workflow and the separation of research features from clinical interpretation. It shows how observation, action and handover state can remain linked and can survive temporary network interruption. It does not demonstrate clinical efficacy or a trained model.

## Current limitations

No real clinical data or CTG dataset was used. No prediction model was trained. No real monitor or hospital integration exists. No clinical threshold, patient-safety, human-factors or external validation claim is made. Production authentication, authorization, encryption and deployment readiness require future work.

## Future roadmap

Subject to written approval and governance: data governance, a prespecified research protocol, leakage-safe validation, approved clinical rules, qualified review, real monitor integration, human-factors and prospective studies, and production security/deployment assessment.
