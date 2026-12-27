# Stage62A — Live Demonstration Script

## Authoritative source

Use the [Stage61A runbook](./STAGE61A_SYNTHETIC_DEMONSTRATION_RUNBOOK.md) and [browser rehearsal evidence](./STAGE61A_BROWSER_REHEARSAL_EVIDENCE.md). Never substitute prior evidence for a live result.

## Opening standard

“MaternaSense is a local-first labour-observation research prototype using synthetic data. It is not a medical device, is not clinically validated, and does not predict or diagnose fetal distress. The following is a software-workflow demonstration.”

## Five-minute script

| Time | Exact browser action | Expected behavior | What to say | Recovery |
|---|---|---|---|---|
| 0:00–0:30 | Open `http://127.0.0.1:18000/`; wait for dashboard. | Synthetic patient table and online/health status appear. | Introduce the problem and the synthetic boundary. | If backend unavailable, verify uvicorn and `/api/v1/health`; do not proceed until reachable. |
| 0:30–1:00 | Use the missing-observation button, then overdue. | Visible filtered rows or a clear empty state. | Explain that filters make overdue/missing work discoverable. | Screenshot failure: return to All, state a reset, and continue by search. |
| 1:00–1:20 | Select All; search `MS-SYN-001`; reset. | Search shows only matching synthetic patient; reset restores ranking. | Explain deterministic search/ranking and tie-breaking. | If one row is not found, use patient records and continue. |
| 1:20–1:40 | Change language English → Hindi → Gujarati. | Dashboard button/labels change; no key text remains. | Explain scoped dashboard multilingual support. | If labels do not refresh, switch English and disclose scoped translation limitation. |
| 1:40–2:20 | Open synthetic patient MS-SYN-001. Enter or inspect a representative observation using the current form. | Fields show units; review-before-save validation appears. | Explain technical validation and append-only history. | If form is unfamiliar, inspect an existing observation and state live entry is not required for that step. |
| 2:20–3:00 | Save only if the synthetic values are valid and time permits; open the alert explanation. | Linked supporting observation and explanation are visible. | Explain that the alert is a deterministic demo rule, not clinical intelligence. | If save is blocked, show technical validation and explain it. |
| 3:00–3:35 | Acknowledge the alert and open follow-up tasks. | Alert state changes; task or task link remains visible. | Explain action tracking and owner/due-time state. | If no task exists, inspect existing task UI; do not create a clinical policy. |
| 3:35–4:10 | Open handover and show generated/saved handover. | Handover snapshot and included patient/task context appear. | Explain structured shift continuity and historical snapshot. | If handover generation fails, open historical handover evidence. |
| 4:10–4:40 | Browser offline demonstration: set offline, enter a queued supported action or show pending queue. | Pending queue and offline status appear. | Explain that unsent work remains local and is reconciled later. | If offline controls are unstable, show the offline screenshot evidence and state the limitation. |
| 4:40–5:00 | Reconnect and show pending queue return to 0 or reconciled state. | Queue drains, dashboard/latest observation updates. | Close on verified boundaries and unresolved roadmap. | If sync stalls, stop the live demo and use reconciled screenshot evidence. |

## Ten-minute script

| Time | Exact browser action | Expected behavior | What to say | Recovery |
|---|---|---|---|---|
| 0:00–0:30 | Open dashboard and show prototype label. | Synthetic research notice visible. | Read opening standard and name the controlled scope. | Health failure: run health/startup recovery. |
| 0:30–1:15 | Show dashboard prioritization and overdue/missing controls. | Ranked rows update; filtered or empty state appears. | Explain why prioritization is not clinical triage. | Reset All/filter search. |
| 1:15–2:00 | Search, reset, deterministic reload. | Stable matching and ordering after reload. | Explain stable tie-breaking and explainable ranking. | Use Patient Records as fallback. |
| 2:00–2:30 | Switch English/Hindi/Gujarati. | Dashboard labels switch and persist in local settings. | Say application-wide translation is not claimed. | Switch English and disclose scope. |
| 2:30–3:15 | Open synthetic patient; enter or inspect observation. | Units, form fields and patient linkage visible. | Describe manual capture and technical validation. | Inspect existing observation if entry UI fails. |
| 3:15–3:45 | Trigger or display review-before-save warnings. | Invalid values or warning state shown. | State that technical warnings do not equal clinical validation. | Show existing warning/history instead. |
| 3:45–4:25 | Save or correct an observation. | Correction remains linked to original record. | Explain append-only history and avoid overwriting. | Demonstrate history view only. |
| 4:25–5:10 | Open alert detail and explanation. | Supporting observation and action status visible. | Explain deterministic rule and linked evidence. | Use seeded alert rather than creating new clinical thresholds. |
| 5:10–5:45 | Acknowledge and open task. | Alert state and task ownership/due state update. | Explain action tracking. | Inspect existing task if creation is unavailable. |
| 5:45–6:30 | Open handover and incoming/receipt or historical view. | Snapshot, receipt state or historical record visible. | Explain structured handover and snapshot preservation. | Historical handover screenshot is acceptable fallback. |
| 6:30–7:20 | Set browser offline and queue a supported action. | Offline indicator, pending count and queued item appear. | Explain local-first behavior and queued state. | Use existing offline screenshots if browser offline mode fails. |
| 7:20–8:00 | Reconnect and show sync. | Pending queue drains and reconciled dashboard appears. | Explain sync receipts and server-authoritative reconciliation. | If sync stalls, stop and show retained reconciliation evidence. |
| 8:00–8:35 | If available, show conflict/history. | Conflict is visible or historical snapshot remains unchanged. | Explain that silent overwrite is not the demo behavior. | Show historical handover/snapshot. |
| 8:35–9:15 | Open `/ctg-research`; show research-only banner. | Research-only CTG interface and synthetic label visible. | Explain that no digitization, diagnosis or prediction is implemented. | Return to dashboard if route is unavailable. |
| 9:15–9:45 | Show architecture or evidence slide. | 82/82 result, 27 screenshots, integrity evidence. | Separate fresh Chromium evidence from prior suite counts. | Use evidence document rather than rerunning tests. |
| 9:45–10:00 | Conclude. | Prototype notice remains visible. | State readiness for synthetic demonstration only and name external gates. | Do not improvise clinical or impact claims. |

## Browser recovery checklist

1. Confirm uvicorn is running and `/api/v1/health` returns `status=ok`.
2. Confirm `FRONTEND_DIST` points to `frontend/dist`.
3. Confirm a fresh isolated database and browser context are used.
4. Return to `/` and reset local view state rather than clearing preserved evidence.
5. Use the Stage61A screenshots if a live workflow is blocked.
6. Disclose the failure briefly and continue only with supported behavior.

## Required closing statements

- “The 82/82 number is a fresh synthetic Chromium result.”
- “The challenge count remains 19/60.”
- “No real CTG data or real patient data was used.”
- “No trained clinical prediction model is active.”
- “The next stage requires governance and clinical validation.”
