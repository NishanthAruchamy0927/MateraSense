# Stage 27 — Documentation and Reproducibility Corrections Report

**Date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Status:** **DOCUMENTATION VERIFIED WITH OPEN REQUIREMENTS**

## 1. Executive summary

Four current documentation files were corrected: the root README, clean-environment installation guide, experiment reproduction instructions, and research reproducibility guide. The updates:

- Replace the unsafe instruction to run experiments over preserved files with a unique, copy-isolated workflow that retains a separate input snapshot and run-specific outputs.
- Document clean Linux setup, exact tested-environment scope, disposable demo paths, and isolated E2E paths.
- Correct the current Stage 24 E2E count to the reported 54/54 and distinguish it from historical 47/47 records.
- Replace the README’s inaccurate “no measured median-latency cost” summary with the supported characterization: mixed descriptive results, three repeats, and no significance test.
- State the synthetic-only, non-clinical scope and avoid unsupported claims about safety, clinical outcomes, medical-device readiness, ethics approval, WHO conformance, authenticated identity, tamper-evident audit, or multi-device synchronization.
- Add artifact provenance and SHA-256 traceability steps without modifying the existing release manifest or creating a new one.

No experiment or test was run. No manuscript, source, test script, raw result, figure, database, previous evidence, verified ZIP, release manifest, dependency file, or Git state was changed. The verified ZIP still describes its earlier snapshot; these documentation corrections are current working-tree changes and were not packaged.

## 2. Files inspected

The project root was resolved and confirmed at the path above. The checklist named as a root-level file in the request was not present there; the actual checklist is [`FINAL_SUBMISSION_CHECKLIST.md`](FINAL_SUBMISSION_CHECKLIST.md) under `research/`.

Read and inspected:

- [`STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md`](STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md) and [`STAGE25_INDEPENDENT_SUBMISSION_READINESS_AUDIT.md`](STAGE25_INDEPENDENT_SUBMISSION_READINESS_AUDIT.md).
- [`FINAL_SUBMISSION_CHECKLIST.md`](FINAL_SUBMISSION_CHECKLIST.md), [`IEEE_MANUSCRIPT_FINAL_REVIEWED.md`](IEEE_MANUSCRIPT_FINAL_REVIEWED.md), [`REFERENCE_VERIFICATION.md`](REFERENCE_VERIFICATION.md), [`MANUSCRIPT_EVIDENCE_AUDIT.md`](MANUSCRIPT_EVIDENCE_AUDIT.md), and [`STAGE15_DISCREPANCY_AND_REFERENCE_REPORT.md`](STAGE15_DISCREPANCY_AND_REFERENCE_REPORT.md).
- Existing instructions: [`README.md`](../README.md), [`INSTALLATION.md`](../INSTALLATION.md), [`EXPERIMENT_REPRODUCTION.md`](../EXPERIMENT_REPRODUCTION.md), and [`REPRODUCIBILITY_GUIDE.md`](REPRODUCIBILITY_GUIDE.md).
- [`EXPERIMENT_PROTOCOL.md`](../experiments/EXPERIMENT_PROTOCOL.md), [`EXPERIMENT_RESULTS.md`](../experiments/EXPERIMENT_RESULTS.md), all experiment driver/worker scripts in `experiments/scripts/`, and all analysis scripts in `experiments/analysis/`.
- [`Stage 24 E2E report`](STAGE24_FINAL_E2E_COMPLETION_REPORT.md), [`e2e_workflow.py`](../e2e/e2e_workflow.py), [`backend/requirements.txt`](../backend/requirements.txt), [`experiments/requirements.baseline.txt`](../experiments/requirements.baseline.txt), [`frontend/package.json`](../frontend/package.json), [`frontend/package-lock.json`](../frontend/package-lock.json), and [`RELEASE_MANIFEST.md`](../RELEASE_MANIFEST.md).

The sources inspected include `common.py`, `run_cd.py`, `exp_cd_worker.py`, `exp_bi_crash_recovery.py`, `exp_a_offline_restart.py`, `exp_e_backend.py`, `expE_frontend.experiment.ts`, `run_f.py`, `exp_f_worker.py`, `exp_g_perf.py`, `exp_h_storage.py`, `probe_rate_limit.py`, `analyze_cd.py`, `analyze_rest.py`, `analyze_g.py`, and `make_figures.py`.

## 3. Files modified and reasons

| File | Change |
|---|---|
| [`README.md`](../README.md) | Clarifies the immutable ZIP versus current working-tree snapshot, identifies the current manuscript as an unapproved working candidate, corrects the performance summary and configuration-specific SIGKILL description, updates the bibliography count, and states research/ethical limitations. |
| [`INSTALLATION.md`](../INSTALLATION.md) | Adds clean Linux setup steps, makes demo/E2E data and screenshot paths unique and external, reports 54/54 as historical Stage 24 evidence, and distinguishes setup instructions from checks rerun during Stage 27. |
| [`EXPERIMENT_REPRODUCTION.md`](../EXPERIMENT_REPRODUCTION.md) | Replaces unsafe in-place reproduction guidance with unique run creation, protected input snapshot plus disposable workspace, dependency/environment recording, command/output logs and hashes, output separation, full command shapes, and limitations. |
| [`REPRODUCIBILITY_GUIDE.md`](REPRODUCIBILITY_GUIDE.md) | Adds source/artifact traceability, original-versus-regenerated output rules, correct Stage 24 context, and explicit synthetic/ethics/technical scope. |
| [`STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md`](STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md) | This requested audit record; newly created. |

No experiment protocol, results file, reference verification record, checklist, manuscript version, experiment or analysis script, application source, test script, package manifest, or dependency lock was edited.

## 4. Reproducibility safety findings

The write behavior was confirmed in the inspected scripts:

- `experiments/scripts/common.py::save()` writes via `Path.write_text()` to fixed names under `experiments/raw_results/`, replacing an existing file.
- Experiment E writes `expE_backend.json`, `expE_vectors.json`, and `expE_frontend.json` directly to the same fixed raw-results directory.
- Other drivers write fixed experiment-specific names such as `expCD_*`, `expBI_*`, `expA_*`, `expF_data_integrity.json`, `expG_*`, `expH_storage.json`, and `security_rate_limit_probe.json`.
- `analyze_cd.py`, `analyze_rest.py`, and `analyze_g.py` overwrite summary JSON/Markdown. `make_figures.py` overwrites PNG files in `research/figures/`.
- Several experiments create disposable SQLite databases and browser profiles using temporary directories. The scripts use Linux `/proc` files for environment capture and are not documented as native-Windows portable.

### Smallest safe correction

The Stage 27 boundary prohibits changing scripts or data. The smallest safe correction is therefore to isolate their hard-coded root: use a unique new run directory, preserve one untouched input snapshot, execute only in a second copied workspace, and copy/hash regenerated outputs under the run ID. The instructions refuse existing run paths and use copy operations that fail on existing destinations. The original source/results/figures are not used as the execution workspace.

This is a documented safety workflow, **not an output-directory feature or guard added to the experiment code**. Running scripts from the original project root remains unsafe. Experiment-only tooling also lacks a dedicated pinned lockfile; the instructions require actual `pip freeze` records and explicitly retain that limitation rather than inventing package versions.

No experiment was rerun, no analysis script was executed, and no new raw result, summary table, or figure was generated.

## 5. Documentation corrections

- The README now distinguishes the old verified ZIP from the current working tree and the later manuscript candidate. It also notes the bibliography has eleven entries and that author/venue approval remains open.
- The README no longer implies no median-latency cost. It now reports mixed descriptive measurements, three repeats per cell, and no significance test.
- The README lists `patched_olddeps` and `patched_newdeps` SIGKILL outcomes separately rather than presenting the 92 kills as one homogeneous configuration.
- Installation guidance specifies the recorded Linux/Python/Node/npm/Chromium environment, a new external synthetic-demo path, and new external E2E data/screenshot paths. The old 47/47 count is identified as historical; Stage 24’s report recorded 54/54 for its exact script/version.
- Reproduction guidance now inventories the actual script output classes and gives a two-copy preservation workflow. It records seeds/configurations and software/dependency versions, logs/exit codes, output hashes, and the difference between original and regenerated artifacts.
- Artifact traceability instructions identify the manuscript, source/tests, protocol, raw inputs, tables, figures, supplementary materials, and release snapshot separately. The existing manifest is described as applying only to the immutable ZIP snapshot.
- Documentation explicitly states synthetic-only data, no human-subject evaluation or ethics approval, no clinical validation, no medical-device claim, no diagnosis/prediction/safety/outcome claim, no real CTG interpretation, no WHO Labour Care Guide conformance, no verified multi-device synchronization, no authenticated actor guarantee, and no cryptographically tamper-evident audit guarantee.

Historical reports that recorded earlier test counts were not rewritten; their results remain historical records. Current onboarding documentation now distinguishes those results from Stage 24.

## 6. Artifact traceability procedure

The new procedure requires a run/release record to:

1. Identify exact manuscript path, version/status, size, hash, and author/venue state.
2. Record source and test snapshot identifiers and hashes, without inventing a Git commit.
3. Hash the protocol, raw inputs, comparator source, scripts, dependency files, generated results, and figures.
4. Record analysis commands, exit codes, raw-input hashes, and output hashes for each table/figure.
5. Separate measured plots from schematic figures and identify whether a supplementary artifact exists.
6. Verify the existing release ZIP and manifest against their recorded hashes and entries, while recognizing that those hashes do not describe later working-tree files.
7. Preserve an untouched input snapshot and run-specific generated files/logs, never replacing original outputs.

The instructions show sorted SHA-256 inventory commands for the isolated copies. They do not generate or update a release manifest. No new manifest or ZIP was created.

## 7. Reference and publication metadata status

### Facts documented in existing evidence

- The current manuscript has eleven bibliography entries; `REFERENCE_VERIFICATION.md` records publisher/DOI or official-source evidence for the cited works.
- The reference record classifies [11] as Google/Open Health Stack technical documentation, gives its official URL, and records an access date of Dec. 13, 2026. It is not a peer-reviewed paper.
- Existing records support portions of the metadata for the cited DOI-backed papers and official conference/web sources. The checklist and reference report differ in certainty for [1], [8], and [10]; Stage 25 also calls for reconciliation of [5] and final access-date review for [11].
- The two review records labelled “independent” disclose same-agent self-review. The external reviewer brief is not evidence that an external review took place.

### Author-provided details still required

Author names/order, affiliations, corresponding-author identity/contact, funding, conflicts, contributions/acknowledgments if applicable, and any factual ethics/data-governance wording require author confirmation. No details were supplied or inferred in Stage 27.

### Venue-dependent requirements

Target journal/conference, category, template, title/abstract and page limits, reference/author-list style, anonymization, figure/table placement, deadline (if one exists), and final access-date treatment require venue selection and confirmation. No venue or deadline was invented.

### Independent-review requirements

Genuine independent technical/literature review and any required domain review remain incomplete. Independent replication of the transaction, concurrency, and crash experiments remains open. None is marked complete.

No external publisher lookup or new bibliographic verification was performed in Stage 27. The existing records remain evidence to reconcile, not a claim that final submission verification has been completed.

## 8. Before/after hashes for modified documentation

The “before” values were captured before editing. All hashes are SHA-256; byte counts are included to identify exact versions.

| File | Before bytes | Before SHA-256 | After bytes | After SHA-256 |
|---|---:|---|---:|---|
| `README.md` | 2,688 | `3ce27dc1c8f22eb69fe3990b465283c7c5d5e21ba6d8541d2da2f78a10d3c6df` | 4,779 | `be0c0e7b7ba3647b951984d25a2b0b75df6889b567cda7e0775a7657dd4b971f` |
| `INSTALLATION.md` | 1,591 | `469d73bf2e8ad5a53d86bc868aa406b9fb52e61cc1461cf300860709d7b6bf2a` | 4,786 | `5cdf095dd37590134f425cdba267d0d980cfaa0bc8753eb7c9dd7e787d5aab5d` |
| `EXPERIMENT_REPRODUCTION.md` | 2,460 | `09db7e0e01dbb6059c9296b6105ce2dde41a9ce1b17f307d61a174343bfbdcdd` | 16,594 | `b97e33c627c7d726733473e9f08d2c663ea771f8d4810d90a5d759e67e1731cf` |
| `research/REPRODUCIBILITY_GUIDE.md` | 2,316 | `231cce32a696de21718e9ad93bafdac1c9ea371d34a99d3b0944ae65dcdb1cdf` | 7,834 | `c9dc94b690aeba72f550d26df5366e2bdfd701209cf2be64b3268c0b1f57c172` |
| `research/STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md` | — | Not applicable | Newly created | Reported in the completion message; not embedded here to avoid a self-referential hash |

## 9. Verification performed

### Harmless checks

- Project root and each modified document were present.
- Relative Markdown links and referenced script/dependency paths were checked. The Stage 27 report link in README and the reproducibility guide is expected to resolve to this report once saved; all other referenced paths resolved.
- All documented shell blocks in `INSTALLATION.md` and `EXPERIMENT_REPRODUCTION.md` passed `bash -n` syntax parsing after normalizing Windows line endings. `bash -n` parses without executing the commands.
- The Python copy-isolation snippet passed a Python 3.12 syntax check. It was not executed.
- Experiment command flags and modes were checked against the inspected driver/worker argument definitions. No experiment, analysis, test, install, or build command was run.
- Current `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md` remains 28,938 bytes with SHA-256 `f563bf6f24890b800d1ca1b72aa1110beaa0d98bfa9aef1f915ecfe5093b80be`.
- The 24 raw result JSON files and nine figure files still match their existing release-manifest entries by size and SHA-256.

### Preservation hashes

| Protected item | Expected/recorded SHA-256 | Observed SHA-256 | Result |
|---|---|---|---|
| Verified release ZIP | `f4a541351b423b9a77f1aea19346a268c48bd67e6664a0c6c022dd3bd7fde01a` | `f4a541351b423b9a77f1aea19346a268c48bd67e6664a0c6c022dd3bd7fde01a` | Match |
| Existing `RELEASE_MANIFEST.md` | `be317e23a0bd00973a482b8d383b0e90cbcd12ee34c12d710dd4916edd2bdb6e` | `be317e23a0bd00973a482b8d383b0e90cbcd12ee34c12d710dd4916edd2bdb6e` | Match |
| Stage 20 database | `e3ba06536f7dbba337dee3c1c5f01b43660ce276abb54c5cee2d5defc5b970aa` | `e3ba06536f7dbba337dee3c1c5f01b43660ce276abb54c5cee2d5defc5b970aa` | Match |
| Stage 22 backup | `e3ba06536f7dbba337dee3c1c5f01b43660ce276abb54c5cee2d5defc5b970aa` | `e3ba06536f7dbba337dee3c1c5f01b43660ce276abb54c5cee2d5defc5b970aa` | Match |
| Protected incident database | Not accessed | Not accessed | Preserved by non-access |

Stage 21, Stage 23, and Stage 24 evidence folders were not written or used as output destinations. No Git operation was performed. The current working tree has updated documentation hashes relative to the old manifest by design; the ZIP and original manifest remain unchanged and mutually valid.

## 10. Remaining blockers

- Experiment-only Python tools do not have a dedicated pinned lockfile; actual versions must be recorded, and exact environment reconstruction remains limited.
- The documented experiment programs remain capable of overwriting files if run from the original tree; safety depends on following the isolated-copy process because experiment code changes were outside scope.
- The exact current source and candidate manuscript are not in the immutable ZIP. The Stage 27 documentation is also a post-release working-tree update; no new candidate manifest or package was created.
- Author identity/order, affiliations, corresponding author, funding/conflicts, target venue and formatting, and license/reuse terms remain unconfirmed.
- Reference verification conflicts and final venue-specific checks remain open, particularly the existing [1], [8], and [10] record discrepancies, [5] venue author-list convention, and [11] access-date refresh.
- Independent technical/domain review and independent replication have not been performed.

## 11. Next recommended action

Obtain author confirmation of authorship, factual disclosures, venue, and reuse terms. Then reconcile the existing reference records against the selected venue’s authoritative sources and request a genuine independent review. Any future reproduction or release assembly should be separately authorized and use the exact source snapshot, input hashes, and isolated output procedure documented here.

## 12. Final status and stop condition

**DOCUMENTATION VERIFIED WITH OPEN REQUIREMENTS**

The documentation changes and their harmless static checks are verified. This is not a claim that experiments were reproduced, references were freshly verified, or author/venue/independent-review requirements are complete. No candidate ZIP was created, and Stage 28 was not started.
