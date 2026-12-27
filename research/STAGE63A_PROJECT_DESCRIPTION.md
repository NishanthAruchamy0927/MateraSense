# Stage63A — Project Description

## MaternaSense AI

MaternaSense AI is a controlled synthetic research prototype for AI-assisted labour-monitoring workflow software. It explores how a labour-room application could organize patient observations, overdue/missing work, explainable action context, follow-up ownership and shift handover in a local-first environment.

## Problem addressed

A labour room can contain many active records, changing observations and handover transitions. The prototype is intended to make related information visible and traceable while preserving clear boundaries between technical validation and clinical interpretation.

## Implemented approach

The frontend is built with React 18, TypeScript and Vite, and uses a PWA/service worker for application-shell continuity and IndexedDB for cached responses and unsent operations. The backend uses FastAPI, Pydantic and SQLAlchemy with SQLite. API routes cover patients, observations, alerts, tasks, handovers, signals, settings, sync receipts and export/audit functions.

The application demonstrates:

- Synthetic dashboard prioritization and search
- Overdue and missing-observation filters
- English, Hindi and Gujarati dashboard labels
- Timestamped observation entry and review
- Technical unit/range/data-quality validation
- Append-only corrections with original-record linkage
- Deterministic demonstration-alert explanations
- Alert acknowledgement and follow-up task ownership
- Structured handover snapshots and incoming receipt
- Offline queue, reconnect synchronization and conflict visibility
- A separate research-only CTG interface

## Technical evidence

A fresh Stage61A Chromium rehearsal passed 82/82 checks using a new SQLite database, isolated uploads and a fresh browser context. It used 27 screenshots and reported no browser console errors. Database integrity checks passed SQLite `quick_check` and foreign-key verification. Recorded Stage60A work also includes 288 top-level backend tests, 27 security tests, 25 audit-integrity tests and 122 frontend tests, as distinct prior results rather than a combined suite count.

## Innovation

The genuine innovation is the integration of local-first software behavior with traceable observation, alert, task and handover state. It also creates a reproducible synthetic engineering and verification baseline, including explicit protection against the protected incident database and use of isolated evidence directories.

## Responsible boundaries

MaternaSense does not contain a trained clinical model and has not been trained or tested on real CTG or patient data. It does not diagnose fetal distress, predict outcomes, issue clinical recommendations or claim clinical effectiveness. Demonstration thresholds are unapproved and are not clinical safety rules.

The prototype does not integrate with real monitors, hospital information systems or ABDM/HMIS. It does not provide authenticated hospital identity, production encryption, hospital-grade authorization or production deployment assurance.

## Development roadmap

The next steps require written real-data and clinical governance approval. They include a prespecified research outcome, leakage-safe evaluation, approved clinical thresholds and staff roles, monitor and hospital integration design, human-factors evaluation, prospective and external validation, production security review and deployment authorization.
