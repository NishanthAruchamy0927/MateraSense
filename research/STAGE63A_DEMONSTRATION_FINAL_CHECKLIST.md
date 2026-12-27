# Stage63A — Final Demonstration Checklist

## Safety boundary

- [ ] Opening: synthetic data only
- [ ] State: not a medical device
- [ ] State: not clinically validated
- [ ] State: no trained predictive model
- [ ] State: no real CTG/patient data
- [ ] State: no clinical recommendation or diagnostic claim

## Before startup

- [ ] Use a new disposable SQLite database and upload directory
- [ ] Do not use a preserved Stage60A/61A database
- [ ] Do not use an existing browser profile or IndexedDB
- [ ] Confirm Python `.venv` 3.11.9
- [ ] Confirm frontend `dist` exists or rebuild in disposable workspace
- [ ] Confirm Playwright Chromium executable
- [ ] Confirm uvicorn port and environment variables
- [ ] Confirm no real patient or protected database path is configured

## Startup

```powershell
Set-Location C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release
$env:DATABASE_URL="sqlite:///C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/stage63a_output/runtime/demo.db"
$env:UPLOAD_DIR="C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\stage63a_output\runtime\uploads"
$env:FRONTEND_DIST="C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend\dist"
$env:APP_ENV="test"
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 18000 --log-level warning
```

If the database does not exist, seed it separately with `seed.py --db-path` as documented in Stage61A.

## Health verification

- [ ] `curl.exe -s http://127.0.0.1:18000/api/v1/health`
- [ ] Status `ok`
- [ ] `database_connected=true`
- [ ] Initial synthetic patient count confirmed
- [ ] Frontend `/` returns HTTP 200
- [ ] Browser health indicator is reachable

## 5-minute demo

- [ ] 0:00–0:30: project introduction and disclaimer
- [ ] 0:30–1:00: missing/overdue filters
- [ ] 1:00–1:20: search/reset/deterministic ordering
- [ ] 1:20–1:40: English/Hindi/Gujarati
- [ ] 1:40–2:20: synthetic patient and observation
- [ ] 2:20–3:00: validation and alert explanation
- [ ] 3:00–3:35: acknowledge alert and task
- [ ] 3:35–4:10: handover
- [ ] 4:10–4:40: offline queue
- [ ] 4:40–5:00: reconnect/sync and conclusion

## 10-minute demo

- [ ] 0:00–0:30 opening and boundary
- [ ] 0:30–2:30 dashboard/filter/search/language
- [ ] 2:30–4:25 observation and correction/history
- [ ] 4:25–5:45 alert/task
- [ ] 5:45–6:30 handover
- [ ] 6:30–8:00 offline/sync
- [ ] 8:00–8:35 conflict/history
- [ ] 8:35–9:15 CTG research-only route
- [ ] 9:15–9:45 evidence and architecture
- [ ] 9:45–10:00 limitations and closing

## Screenshot references

- [ ] Dashboard: `01_overview_online.png`
- [ ] Missing filter: `stage60_missing_filter.png`
- [ ] Overdue filter: `stage60_overdue_filter.png`
- [ ] Observation correction: `08a_correction_review.png`
- [ ] Alert: `04_alert_detail.png`
- [ ] Task: `04b_follow_up_tasks.png`
- [ ] Handover: `05_handover.png`
- [ ] Offline queue: `10_offline_queue.png`
- [ ] Reconciled dashboard: `11b_dashboard_reconciled.png`
- [ ] CTG research: `01_ctg_research_desktop.png`

Primary evidence directory: `research/stage61a_evidence/run-61a-rehearsal-1/`.

## Recovery

- [ ] Backend unavailable: verify health/port/database
- [ ] Frontend unavailable: verify `FRONTEND_DIST` and build
- [ ] Browser offline failure: use screenshots
- [ ] Sync failure: stop and show reconciliation evidence
- [ ] Language failure: switch English and disclose scoped translation
- [ ] Route failure: return to dashboard
- [ ] Do not create fake data or narrate unsupported success

## Shutdown

- [ ] Press Ctrl+C in uvicorn terminal
- [ ] Confirm port 18000 no longer responds
- [ ] Preserve isolated evidence
- [ ] Do not delete, overwrite or reseed prior evidence

## Video — conditional

- [ ] Official video requirement checked
- [ ] Exact length confirmed
- [ ] Format, size and upload method confirmed
- [ ] Shot-by-shot script prepared
- [ ] Narration recorded only after user approval
- [ ] No real patient or clinical event footage
- [ ] No clinical claim or invented result
- [ ] No upload or public publication without explicit authorization
