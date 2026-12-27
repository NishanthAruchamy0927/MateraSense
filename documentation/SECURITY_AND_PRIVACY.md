See `../reports/SECURITY_AND_PRIVACY_ASSESSMENT.md` (threat model, 16 findings, evidence, residual risk). Deployment minimum if this prototype is ever exposed beyond a trusted local network: set `API_ACCESS_TOKEN`, serve over HTTPS via a reverse proxy with rate and body-size limits, use disk encryption, restrict `/export`, never use real patient data without ethics approval and a data-governance review.

## Ward assistant (Google Gemini)

Off unless `GEMINI_API_KEY` is set on the backend. When on, each question sends Google the recent chat text, the current page path and the records the assistant looks up: patient identifiers, beds, obstetric summary, observation values, alerts and task titles. Display labels, staff names, risk notes and clinician notes are not looked up, and rows not marked synthetic are skipped. Whatever a user types is sent as written. Google may use free-tier content to improve its products, so never enter real patient data.

The assistant cannot change records; a drafted task is saved only when a person presses **Create task**. Each use adds an `agent.chat` audit row with the model and tools used, not the conversation. There is no per-user usage limit, so set `API_ACCESS_TOKEN` before exposing the app on a network.
