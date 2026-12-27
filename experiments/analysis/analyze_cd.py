"""Analysis of Experiments C and D from RAW trial files (no numbers are typed in by hand)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from common import wilson, bootstrap_ci, ROOT
import statistics

R = ROOT / "experiments" / "raw_results"
load = lambda n: json.load(open(R / n))["trials"]
out, md = {}, []

def agg_audit(cfg, p):
    t = load(f"expCD_{cfg}_audit_n300_p{p}.json")
    committed = sum(x["db"]["patients"] - 10 + x["db"]["observations"] for x in t)   # minus the 10 fixture patients (always audited)
    unaud = sum(x["db"]["patients_without_audit"] + x["db"]["observations_without_audit"] for x in t)
    orphan = sum(x["db"]["audit_rows_without_entity"] for x in t)
    reqs = sum(sum(x["http"].values()) for x in t)
    five = sum(x["http"]["5xx"] for x in t)
    inj = sum(x["injected_failures"] for x in t)
    per_trial = [x["db"]["patients_without_audit"] + x["db"]["observations_without_audit"] for x in t]
    return dict(trials=len(t), requests=reqs, http_5xx=five, injected=inj, committed_clinical_rows=committed, unaudited_committed_rows=unaud,
                unaudited_fraction=unaud / committed if committed else None, unaudited_fraction_ci95=wilson(unaud, committed),
                orphan_audit_rows=orphan, per_trial_unaudited=per_trial, per_trial_median=statistics.median(per_trial), per_trial_median_ci95=bootstrap_ci(per_trial))

md.append("### Experiment D: audit integrity under injected audit-write failures (synthetic faults, seeded)\n")
md.append("| Config | p(fail) | Trials | Requests | Injected faults | Committed clinical rows | Committed rows WITHOUT audit | Fraction (Wilson 95% CI) | Orphan audit rows |\n|---|---|---|---|---|---|---|---|---|")
out["D"] = {}
for cfg in ("baseline", "patched_olddeps"):
    for p in ("0.0", "0.2"):
        a = agg_audit(cfg, p); out["D"][f"{cfg}_p{p}"] = a
        ci = a["unaudited_fraction_ci95"]
        md.append(f"| {cfg} | {p} | {a['trials']} | {a['requests']} | {a['injected']} | {a['committed_clinical_rows']} | {a['unaudited_committed_rows']} | "
                  f"{a['unaudited_fraction']:.4f} [{ci[0]:.4f}, {ci[1]:.4f}] | {a['orphan_audit_rows']} |")

def agg_sync(cfg):
    t = load(f"expCD_{cfg}_sync_n150_p0.2.json")
    uniq = sum(x["unique_ops"] for x in t); rows = sum(x["db"]["observations"] - 0 for x in t)
    extra = rows - uniq
    ack = sum(x["acknowledged_ops"] for x in t)
    noreceipt = sum(x["db"]["observations_without_receipt"] for x in t)
    att = sum(x["send_attempts"] for x in t); inj = sum(x["injected_failures"] for x in t)
    ops_dup = sum(1 for x in t if x["db"]["observations"] > x["unique_ops"])
    return dict(trials=len(t), unique_ops=uniq, clinical_rows=rows, extra_rows_beyond_unique_ops=extra, extra_fraction_ci95=wilson(max(extra, 0), uniq),
                acknowledged_ops=ack, unacknowledged_ops=uniq - ack, unack_fraction_ci95=wilson(uniq - ack, uniq), send_attempts=att, injected=inj,
                clinical_rows_without_receipt=noreceipt, trials_with_extra_rows=ops_dup)
md.append("\n### Experiment C/B: idempotent sync under receipt-phase crash injection (p=0.2 per attempt; client retries up to 8 times)\n")
md.append("| Config | Trials | Unique ops | Clinical rows stored | Extra rows (duplicates) | Ops never acknowledged | Rows without receipt | Send attempts |\n|---|---|---|---|---|---|---|---|")
out["C_crash"] = {}
for cfg in ("baseline", "patched_olddeps"):
    a = agg_sync(cfg); out["C_crash"][cfg] = a
    md.append(f"| {cfg} | {a['trials']} | {a['unique_ops']} | {a['clinical_rows']} | {a['extra_rows_beyond_unique_ops']} | {a['unacknowledged_ops']} (Wilson95 {a['unack_fraction_ci95'][0]:.3f}-{a['unack_fraction_ci95'][1]:.3f}) | {a['clinical_rows_without_receipt']} | {a['send_attempts']} |")

md.append("\n### Experiment C: duplicate delivery without faults (each op sent 3x sequentially; and by 6 concurrent connections)\n")
md.append("| Config | Mode | Trials | Unique ops | Clinical rows | Extra rows | Notes |\n|---|---|---|---|---|---|---|")
out["C_replay"] = {}
for cfg in ("baseline", "patched_olddeps"):
    for mode, n in (("sync-replay", 100), ("sync-concurrent", 40)):
        t = load(f"expCD_{cfg}_{mode}_n{n}_p0.0.json")
        uniq = sum(x["unique_ops"] for x in t); rows = sum(x["db"]["observations"] for x in t)
        hist = {}
        for x in t:
            for k, v in x.get("concurrent_status_histogram", {}).items():
                hist[k] = hist.get(k, 0) + v
        out["C_replay"][f"{cfg}_{mode}"] = dict(trials=len(t), unique_ops=uniq, clinical_rows=rows, extra=rows - uniq, status_hist=hist)
        md.append(f"| {cfg} | {mode} | {len(t)} | {uniq} | {rows} | {rows - uniq} | {hist or ''} |")

(ROOT / "experiments/analysis/expCD_summary.json").write_text(json.dumps(out, indent=2))
(ROOT / "experiments/analysis/expCD_summary.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
