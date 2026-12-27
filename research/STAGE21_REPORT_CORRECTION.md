# Stage 21 Report Correction — Diastolic Blood Pressure

Date: 2026-12-14

## Original Stage 21 statement

The Stage 21 report stated that a browser-submitted synthetic observation with FHR 139, maternal pulse 88, systolic BP 118, and diastolic BP 76 persisted with diastolic BP 74.

## Stage 22 correction

Read-only Stage 22 database verification identified the retained observation row:

- Observation ID: `47acd986-b1f8-4337-8dff-24fbb2e86209`
- Patient ID: `5f094d5c-84aa-4a9c-9063-554ec60aafd0`
- FHR: 139
- Maternal pulse: 88
- Systolic BP: 118
- Diastolic BP: 76

## Evidence grounding

The original browser Network request payload was not preserved in the Stage 21 evidence, so it cannot independently prove which value was present in the browser request. However, direct frontend binding in `LabourCareGuide.tsx` passes `dbp` to `diastolic_bp`, the API schema declares `diastolic_bp` as an optional integer, the observation service assigns it directly to the model, and the retained database row stores 76.

This correction does not establish clinical validity or independently validate the original browser request. It corrects only the inaccurate persisted-value statement in the Stage 21 report.
