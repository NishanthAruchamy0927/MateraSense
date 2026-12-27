"""Driver for Experiments C/D: runs exp_cd_worker.py for several seeds against one configuration and stores RAW per-trial JSON.
configs: baseline (original Stage-0 backend, original pinned deps) | patched_olddeps | patched_newdeps
"""
import argparse, json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, env_info, save, PY_NEW, PY_OLD, BASELINE_ROOT

CFG = {
    "baseline": (PY_OLD, str(BASELINE_ROOT / "backend")),
    "patched_olddeps": (PY_OLD, str(ROOT / "backend")),
    "patched_newdeps": (PY_NEW, str(ROOT / "backend")),
}
ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True, choices=CFG)
ap.add_argument("--mode", required=True)
ap.add_argument("--n", type=int, required=True)
ap.add_argument("--p", type=float, default=0.0)
ap.add_argument("--trials", type=int, default=10)
ap.add_argument("--seed0", type=int, default=1)
a = ap.parse_args()
py, cwd = CFG[a.config]
trials, t0 = [], time.time()
for i in range(a.trials):
    seed = a.seed0 + i
    r = subprocess.run([py, str(ROOT / "experiments/scripts/exp_cd_worker.py"), "--mode", a.mode, "--n", str(a.n), "--p", str(a.p), "--seed", str(seed)],
                       cwd=cwd, capture_output=True, text=True, timeout=280)
    line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    try:
        trials.append(json.loads(line))
    except Exception:
        trials.append({"seed": seed, "worker_failed": True, "stderr_tail": r.stderr[-400:]})
name = f"expCD_{a.config}_{a.mode}_n{a.n}_p{a.p}"
print(save(name, {"config": a.config, "mode": a.mode, "n": a.n, "p": a.p, "seeds": [a.seed0 + i for i in range(a.trials)],
                  "wall_seconds": round(time.time() - t0, 1), "env": env_info(), "trials": trials}))
