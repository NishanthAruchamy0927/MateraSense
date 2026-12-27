# Final Release Audit (Stage 12)

Checks below were performed on the release directory **before archiving**; post-archive checks (archive test, extraction compare, checksum) are recorded in the external file `RELEASE_VERIFICATION_POST_ARCHIVE.txt` and `SHA256SUMS.txt` shipped next to the ZIP, because an archive cannot contain its own checksum.

| Check | Result |
|---|---|
| Secrets | Pattern scan (private keys, AWS/GitHub/Slack/`sk-` tokens, assigned `API_ACCESS_TOKEN`) over all text files: **no matches**. `.env` files: none. Only `.env.example` (no values) is shipped |
| Protected data | No `*.db`, `*.db-wal`, `*.db-shm`, `*.sqlite*`, no `incident_evidence/`, no `MANIFEST.sha256` of the incident, no virtual environments, no `node_modules`, no `.git`. The owner's incident database and evidence archive were **never present in the upload and are not included**; they must be preserved separately by the owner |
| Inherited prompt files | `MASTER_*.md` excluded (unrelated to the deliverable) |
| Real patient data | None; all data are synthetic (seeded generators) |
| Sandbox paths | Present only in logs/reports as informational text; scripts use environment variables and relative paths |
| Source and tests present | `backend/app`, `backend/tests` (183 tests), `frontend/src`, `frontend/tests` (56 tests), `e2e/`, lockfiles (`frontend/package-lock.json`), pinned `backend/requirements.txt` |
| Reproducibility artifacts | `experiments/` scripts, raw results, analysis outputs, protocol, results, bundled comparator (`experiments/baseline_root`), `experiments/requirements.baseline.txt` |
| Documentation | `README.md`, `INSTALLATION.md`, `EXPERIMENT_REPRODUCTION.md`, `FINAL_VERIFICATION_REPORT.md`, `RELEASE_MANIFEST.md`, `documentation/`, `research/`, `reports/`. **No user guide** was written (not claimed) |
| Clean installation | Performed on a fresh copy with new virtual environments: backend 183 passed; frontend `npm ci`, 56 tests, tsc, build, audit 0; E2E 47/47; experiment and analysis reproduction smoke tests (see `reports/FULL_SYSTEM_VERIFICATION_REPORT.md`). Linux/Python 3.12/Node 22 only |
| Reproduction instructions match packaged project | Commands in `EXPERIMENT_REPRODUCTION.md` were executed from the release copy (Exp. D, B/I smoke; analysis scripts byte-identical output) |
| Placeholder documents | None created to pad the package; absent items (user guide, IEEE-template .docx/.pdf) are stated as absent |

## Known release limitations
Inherited `documentation/historical_original_docs/` partly describe original behaviour; start scripts not verified on Windows; the manuscript is a Markdown draft; the "independent" reviews are self-reviews.
