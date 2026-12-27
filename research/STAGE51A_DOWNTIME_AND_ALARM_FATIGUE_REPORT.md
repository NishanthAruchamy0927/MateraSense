# Stage51A — Downtime and Alarm-Fatigue Report

## Downtime/paper fallback

The application exposes offline state, pending queue state, cached copy status and Print/PDF handover tooling. Stage51A retained a printable downtime record in the synthetic Settings handover area.

No institutional SOP or approved paper chart is claimed. Records completed offline remain pending until server reconciliation.

## Alarm-fatigue metrics

The backend `/api/v1/alerts/fatigue` endpoint reports:

- total, active, acknowledged, resolved and escalated alert counts;
- counted acknowledgement records and average acknowledgement delay;
- unacknowledged active count;
- duplicate-like rows by patient/category/triggering-observation key.

The Settings UI displays these metrics as descriptive synthetic-research measurements.

This is not a clinical alarm-fatigue measure. No false-alert target or clinical reduction claim is made.

## Test evidence

- Added backend fatigue endpoint test.
- Existing offline tests: 40 passed in isolated offline test file.
- Existing backend lifecycle tests confirm ack, resolve, escalation and stale-conflict behavior.

## Remaining gaps

- No approved paper fallback SOP.
- No real storage/quota/power-loss benchmark.
- No clinician acknowledgment-time baseline.
- No alarm response or workload target.
