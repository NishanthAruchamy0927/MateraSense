# Experiment Reproduction

Run from `labour_monitoring/`. Required environment variables (all optional if defaults suffice):
```
export MS_PY_NEW=$PWD/.venv/bin/python           # backend/requirements.txt installed (+ requests psutil numpy playwright matplotlib)
export MS_PY_OLD=$PWD/.venv-old/bin/python       # experiments/requirements.baseline.txt installed (comparator dependencies)
export MS_BASELINE_ROOT=$PWD/experiments/baseline_root   # original backend source (bundled)
export CHROMIUM_PATH=/path/to/chrome-or-chromium         # experiments A and H and e2e only
cd frontend && npm ci && npm run build && cd ..          # needed by experiments A and H
```
Each command writes raw JSON to `experiments/raw_results/` (overwriting the shipped files); disposable databases live in temporary directories.

| Experiment | Command (approximate runtime on 1 vCPU) |
|---|---|
| D (audit) | `python experiments/scripts/run_cd.py --config baseline --mode audit --n 300 --p 0.2 --trials 10` (and `--config patched_olddeps`; also `--p 0.0 --trials 3`) (30 s each) |
| C (sync crash injection) | `--mode sync --n 150 --p 0.2 --trials 10` (25 s) |
| C (replay / concurrent) | `--mode sync-replay --n 100 --trials 5`; `--mode sync-concurrent --n 40 --trials 5` |
| B/I (SIGKILL) | `python experiments/scripts/exp_bi_crash_recovery.py --config <baseline|patched_olddeps|patched_newdeps> --trials 8 --ops 400 --batch 2 --cap 30` (about 1-4 min) |
| E (timestamps) | `cd backend && python ../experiments/scripts/exp_e_backend.py` (35 s) then `cd ../frontend && npx vitest run --config vitest.experiment.config.ts` (8 s) |
| F (integrity) | `python experiments/scripts/run_f.py` |
| G (performance) | `python experiments/scripts/exp_g_perf.py --config <cfg> --repeats 3 --duration 5` (about 4 min each) |
| A (browser) | `python experiments/scripts/exp_a_offline_restart.py --trials 7 --seed0 1` and `--trials 3 --seed0 8` |
| H (storage) | `python experiments/scripts/exp_h_storage.py` (about 2 min) |
| Security probe | `python experiments/scripts/probe_rate_limit.py` |
| Analysis | `python experiments/analysis/analyze_cd.py; analyze_rest.py; analyze_g.py; make_figures.py` |

Expected outcomes (not identical numbers): original backend shows unaudited rows under injected audit failures, duplicates under receipt-phase injection, concurrent replays and real kills; the patched backend shows none. See `EXPERIMENT_RESULTS.md` for the numbers obtained in this work.
