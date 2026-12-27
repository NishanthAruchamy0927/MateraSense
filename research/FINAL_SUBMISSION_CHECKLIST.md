# Final Submission Checklist — MaternaSense AI Manuscript

## Completed items

- [x] Preserved the original manuscript `research/IEEE_MANUSCRIPT_DRAFT.md` unchanged.
- [x] Preserved `research/IEEE_MANUSCRIPT_REVISED.md` unchanged.
- [x] Created the formatted candidate at `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`.
- [x] Replaced “uploaded implementation” with “original implementation” in the final reviewed manuscript.
- [x] Preserved 627/3000 audit-failure counts and the distinction from 2373 committed rows.
- [x] Preserved receipt-injection, concurrent-replay, timestamp, offline, correction-history, performance, and outbox evidence.
- [x] Reported `patched_olddeps` and `patched_newdeps` SIGKILL configurations separately.
- [x] Added explicit statements that SIGKILL counts occurred within eight trials per configuration and may not be independent.
- [x] Added independence-qualified rule-of-three bounds of 3/41 and 3/51.
- [x] Preserved the three-repeat performance limitation and declined statistical significance claims.
- [x] Preserved the 49,920-comparison total and its 10,920 backend + 39,000 frontend decomposition.
- [x] Avoided calling 49,920 comparisons independent observations.
- [x] Corrected reference [2] to Dereje Bayissa Demissie, Doreen Kainyu Kaura, and Kristiaan Schreve.
- [x] Added the verified complete author list for reference [4] because it is appropriate to the draft's IEEE-style bibliography.
- [x] Added article number 31 to reference [1] in the manuscript.
- [x] Formatted reference [5] as `J. P. Vogel et al.` in the IEEE-style bibliography.
- [x] Added pages 132–141 to reference [8] in the manuscript.
- [x] Added SSS 2011, Grenoble, France, and LNCS volume 6976 to reference [9] in the manuscript.
- [x] Added reference [11] to the offline-first related-work paragraph in the manuscript.
- [x] Added the official USENIX URL and existing conference metadata for reference [10]; final official-proceedings verification remains pending.
- [x] Added the official Google Developers URL and access date for reference [11], and retained its technical-documentation status.
- [x] Added formal numbered figure captions for Figs. 1–7 and subfigures 6(a), 6(b), 7(a), and 7(b).
- [x] Completed Stage 12 evidence reconciliation, including the Experiment E 1800/1560 result clarification.
- [x] Identified the 80-concurrency-repetition claim as unsupported by any retained command, script, log, or raw result; it must not be relabelled as independent repetitions.
- [x] Added in-text callouts to the architecture and result figures.
- [x] Added direct reference to Table I in Section VI.
- [x] Clarified that Fig. 7(a) repeat bars/segments are repeat ranges, not confidence intervals.
- [x] Preserved “committed rows without audit” in Fig. 6(a) terminology.
- [x] Verified that all nine image paths exist and are correctly formatted in Markdown.
- [x] Added the final references section with verified metadata; no grey or unverified references were introduced.

## Configuration attribution results

- **Experiment A:** independently established from the protocol as `patched_newdeps`; raw A metadata contains environment and Chromium details but no separate configuration field.
- **Experiment E:** raw backend metadata establishes only “patched backend” and a disposable SQLite database; it does **not** independently establish `patched_olddeps` versus `patched_newdeps`. The manuscript therefore leaves this attribution unresolved rather than inferring it.
- **Experiment F:** raw metadata establishes both `baseline` and `patched_olddeps`.
- **Experiment G:** raw metadata independently establishes `baseline`, `patched_olddeps`, and `patched_newdeps`.
- **Experiment H:** raw metadata establishes a real-Chromium browser outbox test but no backend configuration; the manuscript does not attribute it to any backend configuration.

## Author-dependent blockers

- [ ] Complete author names.
- [ ] Complete author order.
- [ ] Complete institutional affiliations and addresses.
- [ ] Identify the corresponding author and correspondence email.
- [ ] Add funding information.
- [ ] Add conflicts-of-interest statement.
- [ ] Add author-contribution statement if required by the venue.
- [ ] Add acknowledgements if required or approved.
- [ ] Confirm or remove the provisional submission-status banner for the target venue.

## Venue-dependent blockers

- [ ] Select target IEEE journal or conference.
- [ ] Apply venue word limits and abstract limits.
- [ ] Apply venue author-list and reference formatting rules.
- [ ] Apply venue section numbering and citation style.
- [ ] Apply venue table and figure placement rules.
- [ ] Apply venue double-column or template formatting.
- [ ] Confirm whether initialisms such as PWA, API, SIGKILL, and SQLite require first-use expansion.
- [ ] Confirm final title style and whether the title should remain the working title.

## Bibliography status

- [x] Reference [1]: Springer record verified with article 31, volume 17, issue 1, year 2017, DOI, and official URL.
- [x] Reference [8]: CIDR 2007 title, Pat Helland author, pages 132–141, and official CIDR PDF verified.
- [x] Reference [9]: SSS 2011, Grenoble, LNCS 6976, pages 386–400, and Springer DOI/record verified.
- [x] Reference [10]: USENIX record, official conference/paper URL, title, author, 18th USENIX Security Symposium, 2009, Montreal, Quebec, and pages 317–334 verified. No DOI is asserted.

## Bibliography blockers

- [ ] Reference [11]: confirm the access date and stable URL at final submission time.
- [ ] Complete a final publisher/DOI verification pass immediately before submission, especially for references [2], [4], [5], and [6].

## Ethics and clinical blockers

- [ ] Complete any real institutional ethics or approval statement only if one actually exists; do not fabricate an approval.
- [ ] Add exact data-governance details only if real governed data or a formal approval is involved.
- [ ] Confirm that no human-subject or clinical-evaluation claim is implied by future-work language.
- [ ] Retain the not-clinically-validated, no-medical-device, no-diagnostic/predictive/safety/outcome, and no-automated-CTG interpretations.

## Independent-review and replication blockers

- [x] Evidence reconciliation for the Stage 12 audit is complete from retained project evidence.
- [ ] Obtain independent technical review before submission.
- [ ] Obtain independent replication of the transaction, concurrency, and process-crash evidence before formal submission.
- [ ] Obtain independent literature and clinical-scope review if the venue expects domain review.
- [ ] Verify all cited experimental claims against final, version-controlled evidence files.
- [ ] Confirm the final manuscript and evidence report agree on every denominator and unit.

## Files changed

- `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` — final manuscript candidate.
- `research/FINAL_SUBMISSION_CHECKLIST.md` — completed work and author/venue blockers.

## Files intentionally unchanged

- `research/IEEE_MANUSCRIPT_DRAFT.md`
- `research/IEEE_MANUSCRIPT_REVISED.md`
- Application source, tests, experiment scripts, raw results, dependencies, figures, and the release ZIP.