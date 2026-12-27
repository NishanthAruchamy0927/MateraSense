# Stage51B Synthetic Demo Runbook

## Prerequisites
Use only disposable temporary paths. Do not point the harness at the project database or an existing browser profile.

## Final browser command
From the repository root:

```powershell
.\.venv\Scripts\python.exe e2e\e2e_workflow.py
```

The harness creates its own temporary SQLite database and upload directory. It should print `INCIDENT_FINGERPRINT_BEFORE=0` and a complete set of `PASS` lines.

## Safe environment controls
- Fresh SQLite database
- Temporary uploads
- Isolated Chromium context/profile
- Synthetic patients and observations
- No protected browser IndexedDB
- No production seed or migration
- CTG route is research-only and non-clinical

## Demonstration sequence
1. Show dashboard and synthetic patients.
2. Select a synthetic patient and enter an observation.
3. Show validation and timeline.
4. Show alert provenance and acknowledge it.
5. Record action and complete handover.
6. Switch to another route or settings page.
7. Disable connectivity and reload; show offline shell and pending queue.
8. Enter another observation and handover while offline.
9. Restore connectivity and show automatic reconciliation.
10. Review conflicts and JSON export.
11. Open CTG research route at desktop and mobile widths.

## Validation commands
```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q tests/test_alert_and_handover_lifecycle.py tests/test_offline_sync.py

cd ..\frontend
npm test
npm run build

cd ..
.\.venv\Scripts\python.exe e2e\e2e_workflow.py
```

Do not connect to protected evidence or perform production migrations/seeds.
