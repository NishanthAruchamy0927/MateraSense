# Reproducibility and Artifact Traceability Guide

## Status and scope

This project is research software using synthetic data. The recorded experiment environment is Linux, Python 3.12.3, Node 22.x, npm 10.9.9, and Chromium 158, on a shared one-logical-CPU environment with approximately 4 GB RAM. Native Windows and other versions are not validated by the reported experiments. See [`EXPERIMENT_PROTOCOL.md`](../experiments/EXPERIMENT_PROTOCOL.md) for experiment-specific assumptions and limitations.

The current working tree is not byte-identical to the immutable verified release ZIP. The ZIP’s `RELEASE_MANIFEST.md` applies only to its original snapshot; it does not identify later working-tree changes or the current manuscript candidate. The selected manuscript path is [`IEEE_MANUSCRIPT_FINAL_REVIEWED.md`](IEEE_MANUSCRIPT_FINAL_REVIEWED.md), but it remains an internally reviewed working manuscript pending author and venue confirmation.

## Safe setup and reproduction

Read [`INSTALLATION.md`](../INSTALLATION.md) for a clean Linux environment and synthetic demo setup. Before running any experiment or analysis, read [`EXPERIMENT_REPRODUCTION.md`](../EXPERIMENT_REPRODUCTION.md) and follow its new-run isolation procedure:

1. Make a unique run directory outside the project. Refuse an existing run ID.
2. Make two copies of the exact selected source snapshot: a preserved input snapshot that is never executed, and a disposable workspace where scripts run.
3. Keep the preserved raw JSON, result summaries, and figures separate. Experiment drivers overwrite fixed paths in their workspace; analysis scripts overwrite their workspace summaries and figures.
4. Record the command, working directory, start/end UTC time, exit code, configuration, seed(s), actual software/dependency versions, logs, and hashes.
5. Compare regenerated outputs with the preserved snapshot and save regenerated artifacts under a new run-ID-labeled output path. Do not replace the original experiment outputs or figures.

The scripts create disposable temporary databases for their workloads. Do not supply existing database paths and never use the Stage 20 database, Stage 22 backup, protected incident database, or any other preserved database. No experiments were run for the Stage 27 documentation update.

The package and baseline dependency manifests are pinned. The experiment-only tools listed in the reproduction guide are not covered by a dedicated lockfile; record their resolved versions using `pip freeze`. A run with a different environment is a separately described reproduction, not an exact environment replication.

## Software verification evidence

The Stage 24 report records 54/54 E2E checks passed with exit code 0, plus frontend/backend regression checks and build/type validation. This is historical evidence for the source/script combination used in that run, not a result of Stage 27 and not proof that the immutable ZIP’s older E2E or UI files passed the same checks. Earlier `47/47` counts refer to an older workflow and must not be used as the current Stage 24 expectation. Any new run must state its exact source and script hashes and actual exit code.

## Artifact traceability checklist

For each reproduction or release review, keep a separate run record and inventory:

| Artifact | Record and verify |
|---|---|
| Manuscript | Exact path, version/status, byte size, SHA-256, figure/table references, and author/venue approval status. Do not treat “final reviewed” as external peer review. |
| Source and tests | Snapshot identifier plus SHA-256 for backend/frontend source, test suite, E2E script, and relevant dependency manifests/lockfiles. Do not invent a Git commit; the recorded Git root is not project-scoped. |
| Experiment protocol | Path, hash, configuration labels, seeds, trial counts, environment, commands, and deviations. |
| Raw inputs | Sorted relative paths, byte sizes, and SHA-256 values captured before execution. Preserve the exact input copy. |
| Result tables | Analysis script hash, raw inputs/hashes, command/exit code, output path/size/hash, and a separate comparison against the manuscript’s Table I. |
| Figures | Figure path/hash, generator script, source raw/summary hashes, and classification as measured plot or schematic. |
| Supplementary artifacts | Inventory logs, environment capture, stage evidence, reports, and any separate supplement. State when no separate supplement was located. |
| Release snapshot | Verify ZIP file hash, manifest hash, and each listed entry against the existing manifest. The existing manifest does not describe later working-tree changes. Do not modify or regenerate it under this guide. |
| New run | Unique run ID, preserved-input snapshot, isolated workspace, exact commands and exit codes, dependency freezes, regenerated artifact inventory, and hashes. |

Use SHA-256 and relative paths from the relevant snapshot root. Keep checksum records outside the snapshot being hashed, or explicitly exclude the checksum file to avoid a self-reference. Never overwrite an existing checksum record: create a new run-specific record. A manifest for a future candidate/release requires a separate authorized release task; this guide does not create one.

## Original evidence versus regenerated outputs

The files in `experiments/raw_results/`, `experiments/analysis/`, and `research/figures/` are the preserved original evidence for the reported study. A reproduction run’s files with the same names are regenerated outputs, not replacements. Keep them under the run ID, compare hashes and values, and document differences or missing inputs. Do not edit the manuscript, protocol, reported tables, source data, or immutable release based on a reproduction run without a separately approved review and update process.

## Synthetic-data, ethics, and clinical scope

All experimental patients, observations, faults, and timestamps are synthetic. No human-subject evaluation or clinical validation was conducted, and no ethics approval is claimed. This prototype is not a medical device and does not provide validated diagnosis, prediction, patient-safety, clinical-outcome, or treatment guidance. It does not interpret real CTG data and is not represented as conforming to the WHO Labour Care Guide. The evidence does not establish authenticated actor identity, cryptographically tamper-evident audit, real hospital deployment, real power-loss durability, storage-quota resilience, or verified multi-device synchronization.

## References and publication metadata

See [`REFERENCE_VERIFICATION.md`](REFERENCE_VERIFICATION.md) for the retained project verification record. That record documents source-specific checks; it is not proof of a new final publisher verification or target-venue compliance. Author names/order, affiliations, corresponding author, funding/conflicts, any applicable factual ethics wording, target venue/template, and genuine independent review remain open in [`FINAL_SUBMISSION_CHECKLIST.md`](FINAL_SUBMISSION_CHECKLIST.md). Do not fill these from inference.

## Related documentation

- [`EXPERIMENT_REPRODUCTION.md`](../EXPERIMENT_REPRODUCTION.md) — isolated experiment commands and output controls.
- [`INSTALLATION.md`](../INSTALLATION.md) — environment and synthetic application setup.
- [`EXPERIMENT_RESULTS.md`](../experiments/EXPERIMENT_RESULTS.md) — retained reported results and statistical caveats.
- [`STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md`](STAGE26_SUBMISSION_RECONCILIATION_AND_RELEASE_PLAN.md) — immutable-asset reconciliation.
- [`STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md`](STAGE27_DOCUMENTATION_AND_REPRODUCIBILITY_CORRECTIONS_REPORT.md) — documentation changes and verification record.
