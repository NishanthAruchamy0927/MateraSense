"""Experiment G analysis from raw runs: pooled-repeat medians, spread across repeats, and ratio vs baseline."""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from common import ROOT
R = ROOT / "experiments/raw_results"; cfgs = ["baseline", "patched_olddeps", "patched_newdeps"]
data = {c: json.load(open(R / f"expG_{c}.json"))["runs"] for c in cfgs}
rows, md, out = [], [], {}
md.append("| Operation | Conc. | Config | Median latency ms (range of per-repeat medians) | Median p95 ms | Throughput req/s (range) | Server CPU fraction | Max RSS MB | Errors |\n|---|---|---|---|---|---|---|---|---|")
for op in ("read_list", "read_detail", "write_observation", "sync_op"):
    for lvl in (1, 4):
        for c in cfgs:
            rs = [r for r in data[c] if r["op"] == op and r["concurrency"] == lvl]
            med = [r["latency_ms"]["median"] for r in rs]; p95 = [r["latency_ms"]["p95"] for r in rs]; thr = [r["throughput_rps"] for r in rs]
            out[f"{op}|{lvl}|{c}"] = dict(median_ms=statistics.median(med), median_range=[min(med), max(med)], p95_ms=statistics.median(p95), throughput=statistics.median(thr), thr_range=[min(thr), max(thr)],
                                          cpu=statistics.median(r["server_cpu_fraction_of_wall"] for r in rs), rss=max(r["server_rss_mb_max"] for r in rs), errors=sum(r["errors"] for r in rs), repeats=len(rs))
            o = out[f"{op}|{lvl}|{c}"]
            md.append(f"| {op} | {lvl} | {c} | {o['median_ms']:.1f} ({o['median_range'][0]:.1f}-{o['median_range'][1]:.1f}) | {o['p95_ms']:.1f} | {o['throughput']:.1f} ({o['thr_range'][0]:.1f}-{o['thr_range'][1]:.1f}) | {o['cpu']:.2f} | {o['rss']:.0f} | {o['errors']} |")
md.append("\nMedian-latency ratio patched_olddeps / baseline (code effect) and patched_newdeps / patched_olddeps (dependency effect):\n")
md.append("| Operation | Conc. | code effect | dependency effect |\n|---|---|---|---|")
for op in ("read_list", "read_detail", "write_observation", "sync_op"):
    for lvl in (1, 4):
        g = lambda c: out[f"{op}|{lvl}|{c}"]["median_ms"]
        md.append(f"| {op} | {lvl} | {g('patched_olddeps')/g('baseline'):.2f}x | {g('patched_newdeps')/g('patched_olddeps'):.2f}x |")
(ROOT / "experiments/analysis/expG_summary.md").write_text("\n".join(md) + "\n"); (ROOT / "experiments/analysis/expG_summary.json").write_text(json.dumps(out, indent=2))
print("\n".join(md))
