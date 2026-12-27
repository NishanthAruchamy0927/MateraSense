# Limitations and non-claims (consolidated)

**Not claimed**: clinical validation, diagnostic accuracy, outcome improvement, predictive AI, automated CTG interpretation, WHO Labour Care Guide compliance, medical-device status, regulatory compliance, clinical safety, authenticated identity, tamper-evident audit, encryption, security certification.

**Software**: no users/roles/authentication (one optional shared token, off by default); actor names are self-declared; audit log is mutable and not tamper-evident; no rate limiting; no TLS or encryption at rest; demonstration thresholds only; SQLite single-database transactions only (not distributed); conflict policy is server-arbitrated and documented; `GET /patients/{id}/observations` is unpaginated; the browser outbox is read whole (595 ms at 10,000 operations); `compareTimestampInstants` throws on malformed timestamps; frontend tests include a few weak source-text checks; threshold `reason` is optional; the startup migration alters existing databases additively on first run (back up first).

**Evaluation**: synthetic data and faults; one 1-vCPU Linux sandbox; Python 3.12/Node 22/Chromium only; no Windows or Python 3.11 runs; no multi-tab, multi-device, power-loss or real quota-exhaustion tests; relaxed IndexedDB durability; 3 repeats for performance; comparator is the same product before the change; literature search incomplete (no IEEE/ACM database queries).

**Ward assistant**: optional and experimental; answers come from a general-purpose Gemini model and can be wrong or incomplete; not evaluated for accuracy; gives no clinical advice; needs internet access; chat history is lost on page reload.
