# Experiment Reproduction (Non-Destructive Workflow)

**Do not run an experiment or analysis command from the preserved project root.** The current drivers calculate `ROOT` from their script locations and write fixed filenames under `experiments/raw_results/`. The analysis scripts overwrite files under `experiments/analysis/` and `research/figures/`. A command run against the preserved tree can replace original evidence.

This guide provides a copy-isolated workflow; it does not change the scripts. No experiments were run while preparing this documentation.

## 1. Supported environment and inputs

The reported experiment environment was Linux, Python 3.12.3, Node 22.x, npm 10.9.9, and Chromium 158, on one shared logical CPU and approximately 4 GB RAM. `common.env_info()` reads `/proc/cpuinfo` and `/proc/meminfo`; the experiment suite has not been validated on native Windows. Use Linux or a compatible WSL/Linux environment and record the actual values.

The app and comparator requirements are pinned in `backend/requirements.txt` and `experiments/requirements.baseline.txt`. The frontend uses `frontend/package-lock.json`. The additional experiment tools (`requests`, `psutil`, `numpy`, `playwright`, and `matplotlib`) have no dedicated project lockfile in this release. Record their resolved versions (`pip freeze`) and do not claim a bit-for-bit environment reproduction solely from the application requirements.

Inputs include `experiments/raw_results/*.json`, the current experiment scripts, `experiments/baseline_root/`, the analysis scripts and summaries, and `research/figures/`. Keep these inputs in the preserved snapshot described below. The baseline comparator source is included under `experiments/baseline_root/`; if it is absent from the source snapshot, stop and document that missing input rather than substituting another version.

All records are synthetic. No real patient data, protected database, Stage 20 database, Stage 22 backup, or incident database is needed or permitted for these experiments. Experiment scripts create disposable temporary SQLite databases, browser profiles, and upload directories. Retain generated run data; do not point any script to an existing database.

## 2. Create a unique isolated run

Run only from a new copy of the exact source snapshot you intend to reproduce. The following Bash/Python-standard-library procedure creates a unique run directory outside the project. `mkdir "$RUN_DIR"` and `shutil.copytree(..., dirs_exist_ok=False)` intentionally fail if a destination already exists. Do not retry into or empty an existing run. Review the exclusion list for local databases or secrets before copying; add specific exclusions if the local tree contains additional private/runtime material.

```sh
SOURCE_ROOT="$(pwd -P)"
test -f "$SOURCE_ROOT/experiments/EXPERIMENT_PROTOCOL.md"
RUNS_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/maternasense/reproduction_runs"
mkdir -p "$RUNS_ROOT"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
RUN_DIR="$RUNS_ROOT/$RUN_ID"
mkdir "$RUN_DIR"
mkdir "$RUN_DIR/logs" "$RUN_DIR/regenerated"
python3 - "$SOURCE_ROOT" "$RUN_DIR/preserved_inputs" "$RUN_DIR/workspace" <<'PY'
import shutil
import sys
from pathlib import Path

source = Path(sys.argv[1]).resolve()
destinations = [Path(arg).resolve() for arg in sys.argv[2:]]
excluded_dirs = {
    ".git", ".venv", ".venv-old", "venv", "venv-old", "node_modules", "dist", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
}

def ignore(directory, names):
    ignored = set()
    for name in names:
        path = Path(directory) / name
        if name in excluded_dirs or name == ".env":
            ignored.add(name)
        elif name.startswith(".env.") and name != ".env.example":
            ignored.add(name)
        elif path.is_file() and name.lower().endswith(
            (".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm",
             ".db-journal", ".sqlite-wal", ".sqlite-shm", ".pyc")
        ):
            ignored.add(name)
    return ignored

for destination in destinations:
    if destination.exists():
        raise SystemExit(f"Refusing to overwrite existing destination: {destination}")
    shutil.copytree(source, destination, ignore=ignore, dirs_exist_ok=False)
PY
```

`preserved_inputs/` is the comparison snapshot: do not run commands in it. All scripts and installs run only in `workspace/`. Check that every required source/input exists in both copies and that the preserved copy includes the raw results, summaries, figures, scripts, and baseline comparator. The workspace writes can overwrite only that workspace’s copies. If a required input was excluded or is not present, stop rather than reaching back to the original tree during the run.

Before any experiment, record:

- The source snapshot identifier and SHA-256 of every input, including manuscript version, protocol, raw JSON, scripts, analysis files, figures, dependency manifests, and existing release manifest (if applicable).
- UTC start time, unique run ID, OS/kernel, CPU/RAM, Python, pip, Node, npm, Chromium/Playwright versions and executable path.
- `./.venv/bin/python -m pip freeze` and, if used, `./.venv-old/bin/python -m pip freeze`.
- Exact command, working directory, configuration, seed(s), stdout/stderr log, and process exit code for every command.

The Stage 20 and Stage 22 databases must not be opened or copied into a reproduction run. The scripts use new `tempfile` SQLite paths; capture each generated DB/profile/upload path from run logs where available. Do not use any existing protected database path.

## 3. Install dependencies inside the run workspace only

From `"$RUN_DIR/workspace"`:

```sh
cd "$RUN_DIR/workspace"
python3 -m venv .venv
./.venv/bin/python -m pip install -r backend/requirements.txt
./.venv/bin/python -m pip install requests psutil numpy playwright matplotlib
./.venv/bin/python -m pip freeze > "$RUN_DIR/logs/patched-environment-freeze.txt"
python3 -m venv .venv-old
./.venv-old/bin/python -m pip install -r experiments/requirements.baseline.txt
./.venv-old/bin/python -m pip freeze > "$RUN_DIR/logs/baseline-environment-freeze.txt"
cd frontend
npm ci
npm run build
cd ..
```

The extra experiment tools shown above are not version-pinned here. Record their installed versions exactly; for strict environment reconstruction, first establish and approve a separate pinned tool lockfile. Do not change project dependency files as part of reproducing results.

Set the interpreters and baseline path for the drivers:

```sh
export MS_PY_NEW="$RUN_DIR/workspace/.venv/bin/python"
export MS_PY_OLD="$RUN_DIR/workspace/.venv-old/bin/python"
export MS_BASELINE_ROOT="$RUN_DIR/workspace/experiments/baseline_root"
export CHROMIUM_PATH="/absolute/path/to/the/installed/chromium"
```

Use the actual Chromium path and record it; do not copy the example literal. Experiments A/H require a compatible Chromium and Playwright. Experiment E’s frontend half uses Node/ICU via Vitest; it is not a Chromium browser test.

## 4. Record commands and exit codes

Run commands from the isolated workspace root. Capture each command’s output to a new per-run log and record its actual exit code. Stop on a non-zero code, preserve the log, and do not describe that experiment as passed.

```sh
set -e
run_logged() {
  label="$1"
  shift
  if "$@" > "$RUN_DIR/logs/$label.log" 2>&1; then
    rc=0
  else
    rc=$?
  fi
  printf '%s\t%s\n' "$label" "$rc" >> "$RUN_DIR/exit-codes.tsv"
  return "$rc"
}
```

Do not invoke a command until the unique run is created and all run paths have been checked. The calls below show the recorded argument shapes. For multiple configurations, repeat the corresponding call with each listed value and use a distinct log label. `run_logged` must be called with a unique label each time.

### C and D — receipt/audit fault and replay workloads

For **both** `baseline` and `patched_olddeps`:

```sh
run_logged D-baseline-p02 "$MS_PY_NEW" experiments/scripts/run_cd.py --config baseline --mode audit --n 300 --p 0.2 --trials 10
run_logged D-baseline-p00 "$MS_PY_NEW" experiments/scripts/run_cd.py --config baseline --mode audit --n 300 --p 0.0 --trials 3
run_logged C-baseline-receipt "$MS_PY_NEW" experiments/scripts/run_cd.py --config baseline --mode sync --n 150 --p 0.2 --trials 10
run_logged C-baseline-sequential "$MS_PY_NEW" experiments/scripts/run_cd.py --config baseline --mode sync-replay --n 100 --p 0.0 --trials 5
run_logged C-baseline-concurrent "$MS_PY_NEW" experiments/scripts/run_cd.py --config baseline --mode sync-concurrent --n 40 --p 0.0 --trials 5
```

Repeat each command for `patched_olddeps`, changing both the `--config` value and the log label (for example, `D-patched_olddeps-p02`). For D p=0.2 and p=0.0, use those two configurations. The driver accepts `baseline`, `patched_olddeps`, or `patched_newdeps`; the retained C/D comparison protocol uses `baseline` and `patched_olddeps`.

### B/I — live-server SIGKILL recovery

Run once for each of `baseline`, `patched_olddeps`, and `patched_newdeps`, changing both the `--config` value and log label:

```sh
run_logged BI-baseline "$MS_PY_NEW" experiments/scripts/exp_bi_crash_recovery.py --config baseline --trials 8 --ops 400 --batch 2 --seed0 1 --cap 30
```

The harness sends real SIGKILL to its own disposable server processes. It is not a production-system test. Kills and outcomes vary with timing and scheduling.

### E — timestamp consistency

Run backend generation before its frontend consumer:

```sh
run_logged E-backend "$MS_PY_NEW" experiments/scripts/exp_e_backend.py
```

```sh
run_logged E-frontend sh -c 'cd frontend && npx vitest run --config vitest.experiment.config.ts'
```

This overwrites `expE_backend.json`, `expE_vectors.json`, and `expE_frontend.json` in the workspace copy only. Backend dependency attribution remains unresolved in the retained metadata; do not infer it.

### F — correction and invalid-request integrity

```sh
run_logged F-integrity "$MS_PY_NEW" experiments/scripts/run_f.py
```

The driver executes five seeds for `baseline` and `patched_olddeps`.

### G — performance

Run once for each of `baseline`, `patched_olddeps`, and `patched_newdeps`, changing both the `--config` value and log label:

```sh
run_logged G-baseline "$MS_PY_NEW" experiments/scripts/exp_g_perf.py --config baseline --repeats 3 --duration 5 --levels 1,4
```

Three repeats per cell are descriptive only. No significance inference should be drawn.

### A — offline/restart Chromium workflow

```sh
run_logged A-seed1 "$MS_PY_NEW" experiments/scripts/exp_a_offline_restart.py --trials 7 --seed0 1
run_logged A-seed8 "$MS_PY_NEW" experiments/scripts/exp_a_offline_restart.py --trials 3 --seed0 8
```

### H — IndexedDB outbox volume

```sh
run_logged H-storage "$MS_PY_NEW" experiments/scripts/exp_h_storage.py
```

The driver uses its fixed volumes and three repeats; real storage-quota exhaustion and OS-level flush durability are not established by this experiment.

### Security probe and analysis

```sh
run_logged security-rate-limit "$MS_PY_NEW" experiments/scripts/probe_rate_limit.py
run_logged analysis-cd "$MS_PY_NEW" experiments/analysis/analyze_cd.py
run_logged analysis-rest "$MS_PY_NEW" experiments/analysis/analyze_rest.py
run_logged analysis-g "$MS_PY_NEW" experiments/analysis/analyze_g.py
run_logged analysis-figures "$MS_PY_NEW" experiments/analysis/make_figures.py
```

Analysis commands read workspace raw JSON and overwrite workspace analysis summaries and figures. They must never run from `preserved_inputs/` or the original project.

## 5. Separate regenerated outputs from original artifacts

After commands finish, compare the workspace against `preserved_inputs/`. Classify every fixed-output path as unchanged, overwritten, newly created, or missing. Copy regenerated versions into new, run-ID-labeled locations under `"$RUN_DIR/regenerated/"` only after verifying each destination does not exist. Keep raw inputs and original analysis/figure outputs under `preserved_inputs/`; do not replace them with regenerated files.

For every regenerated JSON, table/summary, figure, log, and environment record, preserve:

- Run ID, exact command and configuration.
- Seed(s), or “not seeded” where the script uses dynamic time/scheduling.
- Start/end UTC timestamps and exit code.
- Source/input file hashes and relevant environment/version data.
- Output byte size and SHA-256.

When comparing regenerated outputs with originals, report exact files and differences; do not silently substitute new values into the manuscript, protocol, or preserved result tables. Interrupted or failed runs remain evidence and must not be cleaned up or relabeled as passing.

## 6. Artifact traceability and integrity procedure

Use a run-specific record (outside the preserved source and outside the old release ZIP) with these fields:

| Artifact class | Required record |
|---|---|
| Manuscript | Exact selected manuscript path/version, byte size, SHA-256, and status (working/author-approved/venue-formatted). The current candidate is `research/IEEE_MANUSCRIPT_FINAL_REVIEWED.md`; its existence does not establish author approval. |
| Source | Snapshot identifier and hashes for backend/frontend source, tests, and current E2E script. The project Git root is not a reliable project-scoped revision record; do not substitute a guessed commit ID. |
| Protocol and method | Exact protocol path, version/hash, configuration, seeds, trial counts, environment, and deviations. |
| Raw inputs | Sorted relative-path inventory of all input JSON and comparator artifacts, with size and SHA-256 before any command. |
| Result tables | Analysis script hash, source raw-file hashes, exact command, exit code, generated table/summary paths, size, and SHA-256. Include manuscript Table I as a separately checked artifact. |
| Figures | Figure path/hash, source analysis script hash and raw/summary inputs. Distinguish generated measurement plots from schematic diagrams. |
| Supplementary artifacts | Inventory of logs, environment capture, evidence reports, and any supplied supplementary files. State “none located” where no separate supplement exists; do not manufacture one. |
| Release baseline | Record the verified ZIP path/hash and existing `RELEASE_MANIFEST.md` hash. Verify only the entries the existing manifest lists. That manifest describes its immutable earlier snapshot, not later working-tree files. |
| Reproduction run | Unique run ID, original-input copy, workspace copy, command log, exit-code record, dependency freeze, output inventory, and hashes. |

For a future checksum list, from the isolated run root use a new file path and sorted project-relative paths; do not overwrite an existing record:

```sh
(
  cd "$RUN_DIR/preserved_inputs"
  find . -type d \( -name .git -o -name .venv -o -name .venv-old -o -name venv -o -name venv-old -o -name node_modules -o -name dist -o -name __pycache__ \) -prune -o -type f -print0 | sort -z | xargs -0 sha256sum
) > "$RUN_DIR/preserved-inputs.sha256"
(
  cd "$RUN_DIR/workspace"
  find . -type d \( -name .git -o -name .venv -o -name .venv-old -o -name venv -o -name venv-old -o -name node_modules -o -name dist -o -name __pycache__ \) -prune -o -type f -print0 | sort -z | xargs -0 sha256sum
) > "$RUN_DIR/workspace-final.sha256"
```

The original `RELEASE_MANIFEST.md` and verified ZIP are immutable. Do not edit that manifest to include later files and do not create a replacement release manifest or ZIP as part of this procedure.

## 7. Expected results and limits

Results need not match exactly: timestamps, CPU scheduling, live-kill timing, and browser behavior can vary. Compare invariants and reported denominators, not only aggregate numbers. See [`experiments/EXPERIMENT_PROTOCOL.md`](experiments/EXPERIMENT_PROTOCOL.md) and [`experiments/EXPERIMENT_RESULTS.md`](experiments/EXPERIMENT_RESULTS.md).

The experiments use synthetic data and do not establish clinical validity, diagnosis, prediction, patient safety/outcomes, medical-device readiness, real hospital deployment, WHO Labour Care Guide conformance, authenticated actor identity, cryptographically tamper-evident audit, or verified multi-device synchronization. No human-subject evaluation or ethics approval is claimed.
