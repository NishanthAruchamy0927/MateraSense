# Stage62A — Final Submission Checklist

> Official competition file formats, slide limits, judging rubric and deadline have not been inspected. Mark these items for verification against the official NASSCOM submission instructions before submission.

## Presentation package

- [ ] 12–14-slide deck prepared from [Stage62A presentation content](./STAGE62A_FINAL_PRESENTATION_CONTENT.md)
- [ ] One clear problem-to-solution narrative
- [ ] Solution architecture included
- [ ] Implemented, research-foundation and future work clearly separated
- [ ] Mermaid architecture converted into a readable slide diagram
- [ ] Concise, non-clinical marketing language reviewed
- [ ] No unsupported statistics or outcomes added
- [ ] Published challenge coverage shown as 19/60 = 31.7%, unchanged
- [ ] AI model, CTG and clinical-validation boundaries stated plainly

## Materials to verify for official submission

- [ ] Official slide format and file extension
- [ ] Official slide limit
- [ ] PDF or other export requirement
- [ ] Video or demo recording requirement
- [ ] Maximum file size
- [ ] Team, author and institution fields
- [ ] Cover page and declared project name
- [ ] Source-code or repository link permission
- [ ] Submission deadline and timezone
- [ ] Judging rubric and mandatory sections

## Demonstration environment

- [ ] Use a new isolated database and upload directory
- [ ] Do not use an existing browser profile or IndexedDB
- [ ] Confirm Python 3.11.9 environment
- [ ] Confirm Node.js and npm versions used by the demo
- [ ] Confirm frontend `dist` exists or rebuild in disposable workspace
- [ ] Confirm cached Playwright Chromium path
- [ ] Confirm uvicorn startup command and port
- [ ] Confirm backend `/api/v1/health` returns `status=ok`
- [ ] Confirm frontend `/` returns HTTP 200
- [ ] Confirm `patient_count` and synthetic marker on the initial dataset
- [ ] Confirm no incident fingerprint patient exists
- [ ] Confirm no prior-stage evidence directory is reused

## Synthetic dataset verification

- [ ] Initial manual dataset count documented
- [ ] Every patient is synthetic
- [ ] Synthetic CTG/signal sample is labelled synthetic
- [ ] No real patient data files are present in the demo directory
- [ ] No real CTG dataset is present or accessible
- [ ] Reset instructions use a new disposable path or exact confirmed path
- [ ] Protected database names and incident-evidence paths are excluded
- [ ] Seed and database integrity checks are recorded

## Live demo

- [ ] 5-minute script rehearsed
- [ ] 10-minute script rehearsed
- [ ] Dashboard filters, search and ranking demonstrated
- [ ] English/Hindi/Gujarati switching demonstrated
- [ ] Observation validation/review demonstrated
- [ ] Alert explanation and acknowledgement demonstrated
- [ ] Task and handover workflow demonstrated
- [ ] Offline queue and reconnect demonstrated
- [ ] Conflict/history fallback demonstrated
- [ ] CTG research-only route demonstrated
- [ ] Recovery screenshots available
- [ ] Opening and closing disclaimers rehearsed

## Evidence organization

- [ ] Stage61A Chromium log available
- [ ] 27 Stage61A screenshots available
- [ ] Stage61A `INCIDENT_FINGERPRINT_BEFORE=0` evidence available
- [ ] Stage61A `INCIDENT_FINGERPRINT_AFTER=0` evidence available
- [ ] Stage60A test report available
- [ ] Stage60A browser evidence available
- [ ] Fresh 82/82 result distinguished from prior suite counts
- [ ] Prior backend/frontend test counts remain unattributed to a single run
- [ ] Database `quick_check` evidence available
- [ ] Foreign-key integrity evidence available
- [ ] Archived suites and excluded test scope clearly noted

## Claims review

- [ ] Safe/qualified/do-not-claim register reviewed
- [ ] No validated fetal-distress prediction claim
- [ ] No 30–45-minute accuracy claim
- [ ] No clinical-effectiveness or mortality-reduction claim
- [ ] No real-time monitor claim
- [ ] No hospital/ABDM integration claim
- [ ] No production authentication/security claim
- [ ] No clinical or regulatory approval claim
- [ ] CTG engineering described only as synthetic foundation
- [ ] Offline/sync described only as isolated synthetic browser evidence

## Architecture and technology review

- [ ] React 18 / TypeScript / Vite / Tailwind stated accurately
- [ ] FastAPI / Pydantic / SQLAlchemy / SQLite stated accurately
- [ ] PWA/service-worker and IndexedDB roles explained
- [ ] Offline queue, sync receipts and conflict behavior explained
- [ ] CTG pipeline marked research-only
- [ ] Real monitor and hospital integration marked future work

## Known limitations

- [ ] No real patient/CTG data used
- [ ] No model trained
- [ ] No clinical thresholds approved
- [ ] No clinician usability or human-factors study
- [ ] No external clinical validation
- [ ] No real monitor or hospital integration
- [ ] No formal accessibility certification
- [ ] No cross-origin CORS browser test
- [ ] No production deployment readiness claim
- [ ] Docker/Node/Chromium prerequisites documented

## Submission file review

- [ ] All Stage62A filenames complete and readable
- [ ] Relative links validated
- [ ] No contradictory 18/60 or 19/60 figures
- [ ] No outdated evidence-run counts mixed with fresh evidence
- [ ] Presentation notes and slide text concise
- [ ] Medical and AI terms free of unsupported certainty
- [ ] Privacy/security language reviewed
- [ ] Screenshot evidence paths valid
- [ ] Runbook startup command tested or recovery documented

## Clinical safety disclaimer

- [ ] “Synthetic data only” appears on presentation and demo
- [ ] “Research prototype” appears prominently
- [ ] “Not a medical device” appears where clinically relevant
- [ ] “Not clinically validated” appears explicitly
- [ ] Demo alerts are described as demonstration rules
- [ ] No fetal-health indicator is inferred from CTG features
- [ ] No clinical recommendations are presented

## Dataset and privacy governance

- [ ] Real dataset candidates remain ACCESS NOT APPROVED unless authoritative evidence says otherwise
- [ ] Public availability is not described as permission
- [ ] License, ethics, consent and de-identification needs remain unresolved until approved
- [ ] Protected incident database remains excluded
- [ ] Existing browser profiles/IndexedDB remain excluded
- [ ] Stage39 uncertain operations remain preserved

## Final rehearsal

- [ ] Run 5-minute presentation end-to-end
- [ ] Run 10-minute presentation end-to-end
- [ ] Practice judge questions 1–54 or selected priority subset
- [ ] Use only the Stage61A evidence directory for screenshots
- [ ] Stop server and preserve evidence after rehearsal
- [ ] Confirm no unintended browser history or database mutation
- [ ] Prepare backup screenshots if live browser fails

## Freeze/release authorization

- [ ] No freeze, archive, tag or release has been authorized
- [ ] Do not stage, commit or push for submission unless explicitly requested and separately approved
- [ ] Do not deploy publicly
- [ ] Do not alter source, dependencies or prior evidence
- [ ] Do not start Stage63A
