"""Driver for Experiment F (data integrity) over baseline and patched code, 5 seeds each."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, save, env_info, PY_OLD, BASELINE_ROOT
CFG = {"baseline": (PY_OLD, str(BASELINE_ROOT / "backend")), "patched_olddeps": (PY_OLD, str(ROOT / "backend"))}
res = {}
for cfg, (py, cwd) in CFG.items():
    res[cfg] = [json.loads(subprocess.run([py, str(ROOT / "experiments/scripts/exp_f_worker.py"), str(s)], cwd=cwd, capture_output=True, text=True, timeout=120).stdout.strip().splitlines()[-1]) for s in range(1, 6)]
print(save("expF_data_integrity", {"env": env_info(), "results": res}))
