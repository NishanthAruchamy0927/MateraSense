# Stage 26 — Controlled Submission Artifact Reconciliation

**Date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Status:** **RECONCILIATION REQUIRES CORRECTIONS**  
**Scope:** Read-only inventory and release-candidate plan. No candidate directory or ZIP was created.

## 1. Executive summary

The verified release ZIP remains intact and its manifest matches it. It is an authentic, internally consistent **Stage 12 release snapshot**, not the latest submission candidate. The current working tree contains deliberate later work that should not be discarded or silently folded into the old ZIP:

- The current final-reviewed manuscript is the latest manuscript candidate, but it is absent from the ZIP. It is internally reviewed and still has author/venue placeholders; it is **not externally reviewed or submission-ready**.
- Seven frontend files differ from the ZIP (the six Stage 25 listed files plus `frontend/tailwind.config.js`). Stage 18 documents the UI/accessibility transformation. No package or dependency manifest changed.
- The current E2E script is a documented Stage 23/24 test-only update required for the 54/54 Stage 24 demonstration. It is not the older E2E script in the ZIP.
- The current experiment protocol and result summary contain the Stage 13 evidence clarifications; the raw results remain unchanged and manifest-identical.
- Fourteen working copies under `e2e/screenshots/` differ from their archive versions. Stage 21/22 already documents the overwrite history. They are **not suitable replacements for original release screenshots**; the original versions remain available in the verified ZIP.
- Existing reproduction scripts write to fixed paths and overwrite results, summaries, and figures. A safe procedure is defined below that confines runs to a new disposable copy.

The exact manifest comparison found 24 differing current files: seven UI files, one E2E script, two corrected experiment documents, and fourteen overwritten working screenshot copies. There are no manifest-listed working files missing. The proposed candidate must use the current intentional source/evidence versions where identified, retain the original ZIP unchanged, exclude the overwritten screenshot copies, and remain unbuilt until documentation, author/venue metadata, and independent-review requirements are resolved.

## 2. Scope and authoritative-version inventory

The reviewed materials include the Stage 25 audit, Stage 24 E2E report, the checklist at `research/FINAL_SUBMISSION_CHECKLIST.md` (there is no root-level `FINAL_SUBMISSION_CHECKLIST.md`), all located manuscript versions, manuscript evidence/final reviews, same-agent technical and research reviews, the external-review handoff, the release audit/manifest, README, installation and reproduction instructions, experiment protocol/results/raw data/scripts/analysis, Stage 18 UI report, and Stage 21–24 reports/evidence.

### Manuscripts and review status

| Version | Current path | Current bytes / SHA-256 | In verified ZIP? | Authority and disposition |
|---|---|---|---|---|
| Original draft | `research/IEEE_MANUSCRIPT_DRAFT.md` | 17,587 / `3a50389e3f8bb6b218d87f1f0b898d3e857875db6d2ae413c363d3df4c1b6ce6` | Yes; exact manifest match | Preserve as historical original. Do not use as the new candidate manuscript when the later version is selected. |
| Revised | `research/IEEE_MANUSCRIPT_REVISED.md` | 25,837 / `80045c97895cb2236f8b18e0a73f455229e30ad9bef2db8ba5c3c02739db8008` | No | Preserve unchanged as an intermediate version; do not package alongside the selected manuscript as a competing “final.” |
| Final reviewed | `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` | 28,938 / `f563bf6f24890b800d1ca1b72aa1110beaa0d98bfa9aef1f915ecfe5093b80be` | No | Latest candidate. The submission checklist says it incorporates the revised manuscript’s evidence/reference/caption corrections. “Final reviewed” means internally reviewed; it is still a working manuscript with placeholders and no external review. |

Review records inspected:

- `research/MANUSCRIPT_FINAL_REVIEW.md` reviews the revised version and records technical/evidence and venue-formatting actions.
- `research/MANUSCRIPT_EVIDENCE_AUDIT.md` traces manuscript numbers to raw results; it is an evidence audit, not an external peer review.
- `reports/INDEPENDENT_TECHNICAL_REVIEW.md` and `reports/INDEPENDENT_RESEARCH_REVIEW.md` expressly disclose same-agent self-review.
- `research/INDEPENDENT_TECHNICAL_REVIEW.md` is also an internally authored technical review; it does not represent an independent reviewer.
- `research/INDEPENDENT_REVIEWER_BRIEF.md` and `research/STAGE16_EXTERNAL_REVIEW_HANDOFF.md` are invitations/instructions for a future reviewer, not completed review evidence.
- The Stage 25 audit confirms that no genuine external technical review or independent replication is recorded.

Therefore the candidate manuscript selection is clear, but external review and author approval are not.

### Research evidence, figures, and tables

| Artifact set | Current authoritative location | Archive relationship | Release disposition |
|---|---|---|---|
| Protocol and experimental tables | `experiments/EXPERIMENT_PROTOCOL.md`, `experiments/EXPERIMENT_RESULTS.md` | Both differ from ZIP; Stage 13 log explains the corrections. | Include the current corrected copies in a future candidate, not the older ZIP copies. |
| Raw experiment results | `experiments/raw_results/` (24 files) | All current files match their manifest hashes. | Include byte-identical copies; never rerun into this directory. |
| Experiment drivers and analysis | `experiments/scripts/`, `experiments/analysis/` | Current script and analysis files match manifest hashes. | Include in the candidate with the output-isolation procedure below. |
| Dependency comparator | `experiments/baseline_root/`, `experiments/requirements.baseline.txt` | The comparator source and requirements are included in the release baseline. | Include if the candidate claims reproducibility of baseline comparisons; preserve exact hashes. |
| Manuscript summary table | Table I in `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` | The manuscript containing it is not in the ZIP. | Include only with the selected manuscript and verify its values against the included current results. |
| Experiment summary tables | Inline in `experiments/EXPERIMENT_RESULTS.md`; analysis outputs are in `experiments/analysis/` | The current results document was corrected after the ZIP. | Include current versions. They are not separate spreadsheet/table files. |
| Nine figures | `research/figures/fig_architecture.png`, `fig_workflow.png`, `fig_sync.png`, `fig_audit_txn.png`, `fig_experiment_flow.png`, `fig_audit_integrity.png`, `fig_sync_duplicates.png`, `fig_performance.png`, `fig_outbox_volume.png` | All nine current PNGs match the release-manifest hashes. | Include all nine unchanged, along with their manuscript captions/callouts. |

No separate supplementary manuscript dataset was found beyond the included raw JSON, protocol, scripts, summaries, and figures. The current manuscript’s synthetic-data and non-clinical scope statements are present. No ethics approval, human-subject evaluation, real-patient data, or clinical validation should be claimed.

## 3. ZIP versus working-tree discrepancy table

The ZIP entry path is relative to the project root (archive root folder `MaternaSense_AI_Research_Release/`). SHA-256 values are lowercase hexadecimal. `Byte delta` is **working-tree bytes minus ZIP-entry bytes**. The ZIP file, ZIP manifest, and ZIP entries were not changed.

| Current path / ZIP entry | Current bytes / SHA-256 | ZIP bytes / SHA-256 | Byte delta | Classification and candidate decision |
|---|---:|---:|---:|---|
| `frontend/src/index.css` | 2,498 / `9971fc5dfbdc802787081b263bb6bc7dd79774ffed8559583e554bc362857d25` | 1,244 / `8cd01b617c86eca857f93b357c667631e2c487c08cf8d2c2577a77afd08b6583` | +1,254 | Intentional Stage 18 styling, focus, surface, and layout tokens; presentation/accessibility, not experiment logic. Include current version with Stage 18 provenance. |
| `frontend/src/layouts/AppLayout.tsx` | 12,071 / `7ee214cf7a4dc994d4487ff286cdea37d2b4f98a6a40fec04f1c79acee4110b4` | 11,786 / `8d511e129cb1a9538a425bf277e88618fdbe8677668402d904809fd388152076` | +285 | Intentional Stage 18 shared-shell/mobile navigation work. Route-change sidebar closure is behavior/UI state; no backend/data semantics changed. Include current version. |
| `frontend/src/pages/LabourCareGuide.tsx` | 34,328 / `dba6ed9d7937a223ffc9df6c7f91a6353fd282530e59bd5b1fdbba723c3ce1f6` | 34,285 / `b4928034ac9b6cfbfd90c5b23598159774ebf8cde91eec58c842b0f28fb9077d` | +43 | Intentional Stage 18 title narrowed to “Labour Observation — Prototype Entry Form” and feedback accessibility semantics. Retains non-clinical prototype framing. Include current version. |
| `frontend/src/pages/OverviewDashboard.tsx` | 23,007 / `fd48864dcdef1d7d237b4e83ef841b0e6ef6883557af1d0d78f32cae63d1c2e0` | 22,909 / `a7fd6cd61691cc85ae1e898d710f2f4c493fda76bba54adc683a587318a733a5` | +98 | Intentional Stage 18 filter accessibility semantics and UI formatting. No experiment or research-result effect identified. Include current version. |
| `frontend/src/pages/PatientDetails.tsx` | 21,945 / `55f30f40833f55bf54532d178b81bfad1c584af0fe4a7baeb5ce927d1c62ce4b` | 21,773 / `e4703d55efa7ea360189ffa427471710ea6d739d18c8859c6d5b2ad6b5c7c17a` | +172 | Intentional Stage 18 accessible tab/refresh semantics and responsive styling. Tab semantics also support reliable E2E role-based interaction; no data contract change identified. Include current version. |
| `frontend/src/pages/PatientRegistry.tsx` | 19,485 / `a3c60ba5390eef73dea92e147892c043dc43c7531ba2ab89cb8d52502328bd2f` | 19,343 / `aacef60b4aee82d6e3159fb7c9b86a79db8a3b41a09a5bd13c9c28cc451737a7` | +142 | Intentional Stage 18 accessible search and status-filter semantics. Search/filter behavior is still asserted by Stage 24; include current version. |
| `frontend/tailwind.config.js` | 1,166 / `17461c690367c7d06779e54f34acf62eaa9decc87f337bed6bf5537ebcaa4427` | 1,103 / `bbfa12d9dd353d6bef8232aa70908838ecfe645012a88489c82d84cff6037159` | +63 | Intentional Stage 18 “midnight/ink” palette tokens. Include current version with the frontend sources. |
| `e2e/e2e_workflow.py` | 35,719 / `53a6933b9fa067f5538c19f36a143a4ed1e20ebb1589639821afa9ed02d83bca` | 22,699 / `a9b151d8b4606775c99031160cb08f32a057d0f59c5abdc4d4bdf5f216306e87` | +13,020 | Intentional Stage 23/24 test-only changes. Adds isolated DB/screenshot paths, path/fingerprint guards, health/HTTP/DB assertions, diagnostics, and evidence capture; Stage 24 reports 54/54. No production source or dependency manifest changed. Include current script with Stage 24 report, but do not claim the ZIP’s older script was tested at 54/54. |
| `experiments/EXPERIMENT_PROTOCOL.md` | 6,337 / `860e0a138a37e6aea0416538d532551fe0dd835c8d908e17bc4fde71b489bd48` | 5,702 / `f7252f393b22c93a256086f95472ecd5d1a9202ce7f27a0e17db605c63a303d6` | +635 | Intentional Stage 13 clarification: 1,560 actual Experiment E vectors, 1,800 as upper bound, comparison-count independence, and unresolved backend dependency attribution. Raw JSON was not changed. Include current version. |
| `experiments/EXPERIMENT_RESULTS.md` | 10,422 / `a56bfa5ecd06ccab9357fad5f8fa228a0426250391df606e3e5d381e11f6c355` | 9,705 / `135542ab38b3022f611891232066a9a401bef08dbeb67cba767adf8552651617` | +717 | Intentional Stage 13 clarifications to Experiment A trial framing, conditional clustered kill bounds, Experiment E sample/comparison counts, and repeated H readbacks. Include current version; it is better aligned to the retained data. |
| `e2e/screenshots/01_overview_online.png` | 201,822 / `0b5ab933316fc1eee9d77bef55efbf8b04f4d425d3666f4fba639cfcd92a6926` | 190,246 / `e19e42bef08e003e0dbc7861327dba82434cb23451e6375d19bc017e621e1ede` | +11,576 | Known overwritten working copy; Stage 21/22 documents this history. Not a current release-original. Exclude this working copy; if a baseline screenshot is required, use a separate copy sourced explicitly from the immutable ZIP. |
| `e2e/screenshots/02_labour_care_guide.png` | 123,933 / `43532167efb916c734a7e947e95b53eef1535438ba1b9685fc9680396be6be59` | 126,102 / `21743bc8452e160b8642dbae056663a02e577ee56d269ca093b1473773d8d8cc` | −2,169 | Known overwritten working copy; Stage 21/22 documents this history. Exclude; preserve the ZIP original separately if needed. |
| `e2e/screenshots/03_research_panel.png` | 132,833 / `f5c554decb7831f1dbbd74fc83af92e5ef1bf1d5af868cfd48f1e057fc58e36e` | 136,517 / `fb6217bf8cb4ae250b9d096604758c59145da1aa76de3ce8806c3869b2c52b20` | −3,684 | Working screenshot differs; Stage 21 says other screenshots already differed before that run. Provenance is not reliable as an original. Exclude; keep only distinct, stage-labeled evidence. |
| `e2e/screenshots/04_alert_detail.png` | 191,602 / `344513c91cabef7afe8de582f3e0b2aded0da42758c90bbf6d9936cc03a3cea5` | 181,876 / `7b54438ac9a936ff12bed13f9e46d172e3ad156caa1138fd6cb18ad00f2251a0` | +9,726 | Working screenshot differs; original-baseline provenance is not established. Exclude from candidate’s original screenshots. |
| `e2e/screenshots/05_handover.png` | 140,658 / `2294184942410df00ca58b2ae9c8ef4514ad01147e98a10108f5c4c03232e7c1` | 146,811 / `8797e5019a49aada1234a66fed9eb907ce7b0e23bded6494eeb48b6fe4881d51` | −6,153 | Working screenshot differs; original-baseline provenance is not established. Exclude; do not replace the ZIP entry. |
| `e2e/screenshots/06_signal.png` | 114,407 / `02eba81d149c3721bf4e021ff115a6ddbb0c205b8d74867bb192452afb07080a` | 120,240 / `f2e123c220a47b90a3bb568958e5aa1716d9c433654742c90e619b2a6a07c9cf` | −5,833 | Working screenshot differs; original-baseline provenance is not established. Exclude; use separately captured Stage 24 evidence if needed. |
| `e2e/screenshots/07_offline_overview.png` | 188,959 / `7d542b65953ee336dec6e1620ce7d06158d28d05ede54e2f18b20689cdeb5667` | 194,802 / `5367bd6c40d383c2662c51b556d996e1cae42f274c1f932f8b19059ba5084472` | −5,843 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/08_offline_queued.png` | 142,405 / `cea16beb67ff1020a1595aea85d3af713090cb109c493e7a400f377dc90ad848` | 146,898 / `72e880640c7527799392b01df664bc2ae312f1c62df1a52ad194553535396dbc` | −4,493 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/09_offline_handover.png` | 152,587 / `2aaaf1665d294b2a325cfcd4d9076bdb0fb7244d8e3f2916a00208d9a1f50997` | 156,700 / `37b764efa7ffada0e65e45a2420493ee833678a737ae5a5103631e956e4ffaed` | −4,113 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/10_offline_queue.png` | 163,516 / `b80ef1483bc28e437975417926ac65e9bb62bf1390e9e3d5361b44b4bc197d70` | 166,270 / `5227ad9142759f14b8dbdeff8406d815ab17189c08a45e92fd2a9b2c9f524c3d` | −2,754 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/11_synced.png` | 164,104 / `d4fd0edd2d67d8395846cec82f19a65e38a1c3720f2040b77b80d28e8dff4fb7` | 168,946 / `ea0576ff52854b63f7dc45b1885a33f509c244c49f62473fb038b56adb6d2169` | −4,842 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/11a_review_warning.png` | 171,411 / `b626738e15b19a415e2d874a0dadc29f4d0f4946e344de685b37911ce11f8de0` | 175,986 / `edd4705754fb070d4af0b2317df80e64e885f279f1d1042d6aa590060da439e9` | −4,575 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/12_conflict.png` | 168,647 / `f5d235a4531413ee96fafad23b44755d393bc814b319eadc3c32299252b6a58f` | 173,670 / `f9c22f2b6c1a51009ec40c680d3f65040688c108a0a4422489e79f06728635e7` | −5,023 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |
| `e2e/screenshots/13_settings.png` | 166,221 / `d53fcbad29d2c5d33c8b2e7d82f6548ebfde467d6d23fcd170ea1b190caa1c43` | 170,136 / `b3ebb8619305ee79482e4e641caae8d5b3e99e86d873f0afe7106dd99d0dc946` | −3,915 | Working screenshot differs; original-baseline provenance is not established. Exclude from the original screenshot set. |

The manuscript and checklist are **absent ZIP entries**, not content mismatches:

| Current-only path | Current bytes / SHA-256 | ZIP entry | Intent / future candidate decision |
|---|---:|---|---|
| `research/IEEE_MANUSCRIPT_REVISED.md` | 25,837 / `80045c97895cb2236f8b18e0a73f455229e30ad9bef2db8ba5c3c02739db8008` | Absent | Intermediate preserved version; exclude from external candidate to avoid competing manuscript versions. |
| `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` | 28,938 / `f563bf6f24890b800d1ca1b72aa1110beaa0d98bfa9aef1f915ecfe5093b80be` | Absent | Latest candidate; include after author confirmation and completion of review/venue requirements. |
| `research/FINAL_SUBMISSION_CHECKLIST.md` | 7,342 / `c08200561988e376293d276788f207463520ea592ac60edc65a857acaa5b41d0` | Absent | Internal checklist; retain in submission administration, not necessarily in a public release. |

## 4. Manuscript selection and submission alignment

### Selected manuscript

`research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` is the latest candidate based on the checklist and its later file timestamp. It incorporates the evidence corrections described in `STAGE13_CORRECTION_LOG.md`: actual Experiment E count/attribution limits, clustered kill-count caveats, revised reference metadata, and explicit figure/table callouts. Its main quantitative evidence was reconciled in Stage 25 with the current raw data. It retains synthetic-only, non-clinical, no-medical-device, no-diagnostic/predictive/outcome/safety, no-WHO-conformance, and audit/authentication limitations.

It remains a **working candidate**, not an accepted or externally reviewed manuscript. The verified ZIP’s draft remains unchanged and is not to be represented as this latest candidate.

### Candidate research content

A future candidate should include:

- Exactly one designated manuscript file: the author-approved `IEEE_MANUSCRIPT_FINAL_REVIEWED.md`.
- The nine current `research/figures/*.png` files unchanged.
- The current experiment protocol/results documents, raw JSON, scripts, analysis code and generated summary files, plus pinned baseline comparator source/requirements needed for stated comparisons.
- The protocol’s synthetic-data and ethical-scope statements, and a clear statement that no human-subject, clinical, or medical-device validation was conducted.
- A safe reproduction guide that explains how to rerun only in an isolated copy and how regenerated outputs differ from the preserved original evidence.
- Stage 24 demonstration report and clearly stage-labeled screenshots/logs if software-demonstration evidence is included. The report is local synthetic E2E evidence, not clinical evidence.

Do not include the current `e2e/screenshots/` working copies as “original release” screenshots. The separate Stage 21/23/24 evidence folders remain labeled evidence, with their own provenance.

### Author-confirmation metadata — do not fill by inference

The checklist still requires explicit author confirmation of:

- Full author names and order.
- Institutional affiliations and addresses.
- Corresponding author and contact email.
- Funding and conflicts-of-interest statements.
- Author contributions and acknowledgements, if applicable.
- Any ethics or data-governance statement. No approval or approval identifier may be invented; the existing evidence describes synthetic data only.
- The exact target journal/conference, submission category, deadline if any, template, word/page limits, reference/figure rules, and anonymization requirements.
- Final title/abstract changes required by that venue and whether an access date for reference [11] should be refreshed at submission.
- Any license or public-reuse terms. No project license file was identified; do not call the project open-source or imply a license.
- Whether a genuinely independent technical/domain reviewer has reviewed the exact candidate. Existing “independent” review files are self-reviews; the external-review handoff remains an invitation, not reviewer approval.

Reference [1], [8], and [10] metadata verification records disagree in completeness; [5] and [11] have venue/access-date actions pending. Reconcile against authoritative publisher/proceedings sources after the venue is selected. Do not add missing metadata from assumption.

## 5. Experiment reproducibility safety assessment

### Existing overwrite behavior

The scripts use fixed paths derived from `experiments/scripts/common.py::ROOT`. `common.save()` calls `Path.write_text()` on `experiments/raw_results/<name>.json`; it has no “fail if destination exists” guard. Experiment E and its frontend half write directly to fixed JSON paths. Analysis scripts overwrite summary Markdown/JSON. `make_figures.py` creates the existing figures directory with `exist_ok=True` and overwrites PNG files with `savefig()`.

| Command group | Fixed outputs that can be overwritten |
|---|---|
| C/D (`run_cd.py`) | `experiments/raw_results/expCD_<config>_<mode>_n<n>_p<p>.json` |
| B/I crash recovery | `experiments/raw_results/expBI_<config>.json` |
| A offline/restart | `experiments/raw_results/expA_offline_restart_seed<seed0>.json` |
| E backend | `experiments/raw_results/expE_backend.json`, `expE_vectors.json` |
| E frontend | `experiments/raw_results/expE_frontend.json` |
| F integrity | `experiments/raw_results/expF_data_integrity.json` |
| G performance | `experiments/raw_results/expG_<config>.json` |
| H storage | `experiments/raw_results/expH_storage.json` |
| Security probe | `experiments/raw_results/security_rate_limit_probe.json` |
| Analysis | `experiments/analysis/expCD_summary.{json,md}`, `expRest_summary.{json,md}`, `expG_summary.{json,md}` |
| Figure generation | Nine files in `research/figures/`, including the four numeric plots and five diagrams |

The run helpers create disposable temporary database/profile directories using `tempfile.mkdtemp()`; the inspected scripts do not recursively delete those temporary directories. This is separate from overwriting the checked-in fixed-path outputs. Do not run even a “smoke test” in the preserved source checkout.

`EXPERIMENT_REPRODUCTION.md` explicitly warns that raw JSON is overwritten. `research/REPRODUCIBILITY_GUIDE.md` is byte-identical to the ZIP and is stale: it says E2E expects 47/47, while Stage 24 reports 54/54. The README is also byte-identical to the ZIP and retains “no measured median-latency cost,” which conflicts with the mixed Experiment G medians noted in Stage 25. These current documents require reconciliation before a public candidate is released.

### Safe reproduction procedure — proposed, not executed

1. **Select and identify the exact candidate inputs first.** Record the candidate/source SHA-256 manifest, including frontend files, current E2E script, protocol, results, raw inputs, experiment scripts, analysis scripts, dependency manifests, and pinned baseline comparator.
2. **Create a unique run ID** such as `UTC-20261214T193837Z-<UUID>`. Resolve a new directory under `MaternaSense_AI_Submission_Candidate_Stage26\reproduction_runs\<run-id>\`. If it already exists, stop and choose another ID; never reuse, empty, or delete it.
3. **Copy the selected candidate inputs into a new isolated run workspace.** Preserve the candidate distribution as read-only. Do not execute scripts from the original project checkout or directly from the candidate distribution. Existing scripts have hard-coded output paths, so the isolated workspace itself is the output boundary: writes to `experiments/raw_results/`, `experiments/analysis/`, or `research/figures/` affect only this unique run copy.
4. **Install/use dependencies only in the run workspace.** Use the documented pinned frontend lockfile, backend requirements, baseline requirements, and recorded comparator source. Do not upgrade dependencies. Run on the documented compatible Linux/Python 3.12/Node 22/Chromium environment unless a distinct environment is intentionally recorded as a separate replication.
5. **Before execution, confirm outputs are isolated.** Compare source and input hashes to the candidate manifest, confirm the run ID is new, and capture a run-start file inventory. No Stage 20, Stage 22, protected incident, or other existing database may be opened. Existing experiments create disposable SQLite databases/temp profiles; record their generated locations and do not point them at protected paths.
6. **Record each exact command and its working directory, start/end UTC time, exit code, stdout/stderr log, configuration, seed(s), and software versions.** Capture OS/kernel, CPU/RAM, Python and `pip freeze`, Node/npm, browser version/path, and relevant environment-variable values with secrets omitted. `common.env_info()` assumes Linux `/proc` files, so do not claim Windows compatibility from the current scripts.
7. **Keep original evidence and regenerated evidence separate.** Outputs inside the run workspace are regenerated results, even if filenames match the original. Copy them, without replacing anything, into `reproduction_runs/<run-id>/outputs/` only after confirming destinations do not exist; label them with run ID and source manifest hash. Record SHA-256 for every output, input, and log. A repeated run uses a new run ID.
8. **Run analyses and figure generation only against that isolated run copy.** They overwrite fixed summary and PNG paths there. Do not replace original results, generated tables, figures, or the release manifest. Report differences as comparison results; never promote new values silently.
9. **Preserve the complete run workspace and logs.** No recursive cleanup is part of this procedure. The initial candidate and existing release remain unchanged whether the run passes, fails, or is interrupted.

This procedure makes the existing fixed-output scripts safe to execute only by isolating their working root; it does not modify or retrofit output-directory support into the scripts.

## 6. Frontend and E2E change assessment

### Frontend

The seven frontend differences are documented by Stage 18 as a deliberate visual/accessibility pass. The changed CSS, Tailwind palette, shared shell, Labour Observation entry title, dashboard filters, patient detail tabs, and patient registry search/filter semantics are presentation, responsive layout, labeling, or accessibility changes. Stage 18 records frontend tests, TypeScript, build, and viewport checks; Stage 24 records the later synthetic workflow assertions against the current application.

No change to an experiment implementation, raw experiment output, scientific calculation, dependency declaration, package lock, or backend source was identified in these files. The Stage 18 title change reduces the risk of implying WHO Labour Care Guide conformance. The tab/search/filter semantics make UI automation more robust. These intentional current frontend versions belong in a future candidate because they are part of the application represented by the later Stage 24 demo, but any final candidate must use exactly the versions whose hashes are recorded in its new manifest.

Current `frontend/package.json` and `frontend/package-lock.json` match the verified ZIP byte-for-byte; current backend and baseline requirement files also match. No undocumented dependency was introduced by the seven changes.

### E2E script and evidence

The current E2E script is intentionally larger because Stage 23/24 added controlled data/screenshot paths, refusal to reuse a database or non-empty screenshot output, incident fingerprint checks, response and database comparisons, upload response/feedback/persistence checks, browser error reporting, and screenshot evidence. Stage 24 reports the final current workflow at 54/54, exit code 0, with 15 final-run screenshot hashes. This workflow is evidence for a synthetic local demonstration; it does not alter manuscript experiment results or support clinical/production claims.

The current script has an environment-variable path for screenshots but defaults to `e2e/screenshots/`; the safe future run must explicitly set a new empty directory. Stage 24 evidence is stored separately under `research/stage24_final_demo_evidence/` and its final successful-run screenshots match all 15 recorded hashes. The six Stage 23 evidence images also match their report hashes. Stage 21/22 explicitly documents that the working `e2e/screenshots` files were overwritten. The ZIP’s screenshot entries themselves still match the immutable manifest; future packaging must not replace them with the current working copies.

## 7. Proposed candidate release directory structure

**Proposed path only:** `C:\Users\samik\Downloads\MaternaSense_AI_Submission_Candidate_Stage26`  
This directory does not currently exist and was **not created**. It is outside both the current project root and the immutable ZIP.

```text
MaternaSense_AI_Submission_Candidate_Stage26/
├── distribution/                         # only this subtree may be considered for later packaging
│   ├── README.md                         # corrected only after authorized documentation pass
│   ├── INSTALLATION.md
│   ├── software/
│   │   ├── backend/                      # application source, seed/guard, tests, pinned requirements
│   │   ├── frontend/                     # current source/tests/config/package files; no node_modules/dist
│   │   └── e2e/e2e_workflow.py            # current Stage 24 test-only version
│   ├── manuscript/
│   │   ├── IEEE_MANUSCRIPT_FINAL_REVIEWED.md  # one author-approved manuscript only
│   │   └── figures/                      # nine current PNGs, unchanged
│   ├── experiments/
│   │   ├── EXPERIMENT_PROTOCOL.md         # Stage 13 corrected version
│   │   ├── EXPERIMENT_RESULTS.md          # Stage 13 corrected version
│   │   ├── raw_results/                   # all 24 preserved inputs, never regenerated in place
│   │   ├── scripts/
│   │   ├── analysis/                      # existing scripts and stored summaries
│   │   ├── baseline_root/
│   │   └── requirements.baseline.txt
│   ├── reproducibility/
│   │   └── SAFE_REPRODUCTION.md           # new safe guide, authored only in a later authorized task
│   ├── demonstration_evidence/
│   │   ├── stage21/                       # separately labeled reports/evidence if retained
│   │   ├── stage23/                       # includes blocked-run history and recovery report
│   │   └── stage24/                       # report and existing Stage 24 evidence, unchanged
│   └── provenance/
│       ├── verified_release_baseline.txt  # original ZIP/manifest hashes and source of baseline screenshots
│       ├── CANDIDATE_MANIFEST.tsv         # deterministic path, size, SHA-256 for distribution files
│       └── CANDIDATE_MANIFEST.tsv.sha256  # detached hash; not a self-referential manifest entry
├── submission_admin/                      # internal only; never included in public archive
│   ├── FINAL_SUBMISSION_CHECKLIST.md
│   ├── STAGE25_INDEPENDENT_SUBMISSION_READINESS_AUDIT.md
│   └── STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md
└── reproduction_runs/<unique-run-id>/     # future run copies/logs/outputs; never part of distribution
```

### Include rules

- Copy—not move—the selected current source, protocol/results, raw results, analysis artifacts, and the nine current figure files after verifying each source SHA-256.
- Include all required frontend/backend dependency lock/manifests and the pinned comparator artifacts; do not install or upgrade packages while assembling.
- Include the Stage 24 report and its separately labeled evidence if the release presents a software demonstration. Retain the earlier Stage 23 blocked/recovery story if Stage 23 evidence is shown; do not present only successful screenshots without the report’s limitations.
- For any release-baseline screenshots, source the exact entries from the immutable ZIP into a **new, distinct** candidate path after explicit selection; do not copy the altered working screenshot files under the original filenames.
- The final manuscript and its figures are the research submission; source code and experiment material are supporting artifacts. Identify this distinction in the later release README.
- Generate the new manifest only inside the candidate distribution, in case-insensitive sorted relative-path order with exact byte size and SHA-256. Do not include the manifest’s own hash in itself; store its detached SHA-256 separately. Verify every file against the manifest after assembly and after any later archive is created. Keep the existing `RELEASE_MANIFEST.md` and original ZIP unchanged.

### Exclude rules

- Exclude the current `e2e/screenshots/` working copies from the “original screenshot” set.
- Exclude virtual environments, `node_modules`, build output (`dist/`), Python bytecode/cache directories, temp files, runtime databases/database journals, upload directories, and any secrets or local configuration.
- Exclude `IEEE_MANUSCRIPT_DRAFT.md` and `IEEE_MANUSCRIPT_REVISED.md` from the external candidate to avoid competing manuscripts; retain both originals in the existing project/archive.
- Exclude same-agent “independent” reviews from any listing that could imply independent approval. Keep internal reviews and this checklist under the non-distribution `submission_admin/` area if retained.
- Do not create a license or claim open-source terms. Include a license only after an authorized owner supplies the exact terms.
- Do not include the Stage 20/22 databases, incident database, Stage 24 disposable database, or any database backup.
- Do not include newly regenerated results, summary tables, or figures unless a separately approved reproduction task creates and labels them as new-run outputs.

No part of this structure was created or populated during Stage 26.

## 8. Preservation verification

| Protected item | Observed value / check | Result |
|---|---|---|
| Verified release ZIP | SHA-256 `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | Matches recorded hash. No write/copy/overwrite occurred. |
| Existing `RELEASE_MANIFEST.md` | SHA-256 `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | Matches recorded hash; unchanged. |
| Stage 20 database | SHA-256 `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Matches recorded hash; only hashed, not opened. |
| Stage 22 database backup | Same SHA-256 as Stage 20: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Matches recorded hash; only hashed, not opened. |
| Protected incident database | Not accessed | Preserved by non-access; no hash recalculated. |
| ZIP manifest entries | 273 listed entries; all present in current worktree. 249 match size/hash; the remaining 24 are individually documented above. | ZIP manifest and archive contents themselves remain intact. |
| Stage 21 evidence | 44 PNGs in `research/stage21_populated_demo_evidence/` | Inventory present; no per-file hash inventory in the Stage 21 report was used here for comparison. No changes were made. |
| Stage 23 evidence | Six PNGs in `research/stage23_final_demo_evidence/`; all six hashes match the Stage 23 report. | MATCH |
| Stage 24 final successful run | 15 PNGs in the final run folder; all 15 hashes match the Stage 24 report. | MATCH |
| Stage 24 evidence directory | 47 PNGs / 50 files total, including diagnostic and final-run folders | Preserved; no files changed. |
| Experiment inputs and figures | 24 raw JSON files, 12 experiment script files, 10 analysis files, and nine figures match their release-manifest hashes. | MATCH |
| Dependency files | `frontend/package.json`, `frontend/package-lock.json`, `backend/requirements.txt`, and `experiments/requirements.baseline.txt` match ZIP hashes. | No dependency or package-manifest change. |

The Git repository resolves to `C:\Users\samik` rather than the project directory and has no commits on its reported branch, so it is not a project-scoped provenance baseline. No Git add, commit, reset, checkout, clean, or stash was performed. No files outside this new report were created or changed by Stage 26.

## 9. Prioritized remediation checklist

### Required before a candidate can be called release-ready

- [ ] Obtain author-confirmed names/order, affiliations, corresponding author, funding/conflicts, contributions/acknowledgements, and any factual ethics/data-governance wording.
- [ ] Select the target venue and apply its template, title/abstract limits, anonymization rules, reference style, and figure/table placement. Do not invent a deadline.
- [ ] Obtain genuine independent technical review and any required domain review; distinguish completed review from the existing self-reviews.
- [ ] Reconcile reference verification records [1], [8], and [10], and complete the venue/access-date check for [5] and [11] against authoritative sources.
- [ ] Update stale reproducibility and release documentation in a later explicitly authorized documentation task: align expected E2E checks with Stage 24’s 54/54, state the current script/source versions, remove or qualify the README’s “no measured median-latency cost” sentence, and publish the safe isolated-copy procedure.
- [ ] Decide licensing/reuse terms with the project owner. Do not imply open-source status without a license.
- [ ] Create the candidate in the new external directory only after a separate approval to assemble it. Copy current intentional source and Stage 13 experiment docs; do not modify or replace the verified ZIP.
- [ ] Preserve the altered `e2e/screenshots/` files as historical working copies if desired, but use only separately sourced archive originals for any “release baseline” screenshot path.
- [ ] Generate a new candidate-specific SHA-256 manifest and detached manifest hash, verify all files, and record the source hashes and candidate identifier. Any future ZIP must be a new file and separately verified.
- [ ] Before release, ensure candidate tests/evidence refer to exactly the included source hashes. Stage 24 is a recorded pass for the current working source at that time, not proof for the old ZIP or for an as-yet-unassembled candidate.

### Final release-candidate readiness

**RECONCILIATION REQUIRES CORRECTIONS**

The authoritative versions can be selected and the principal working-tree/ZIP differences are now classified. The plan is not yet a releasable candidate: safe reproduction documentation has not been installed in the candidate, supporting docs remain stale, the external review and author/venue facts are unresolved, and the proposed directory/manifest are intentionally uncreated. The verified release remains immutable and valid as its original Stage 12 snapshot.

## 10. Stop condition

This report is the only Stage 26 deliverable created. No candidate directory, ZIP, new manifest, reproduction run, source change, manuscript edit, experiment output, screenshot, database, or Git state change was made. Do not generate the final ZIP or start Stage 27 as part of this task.
