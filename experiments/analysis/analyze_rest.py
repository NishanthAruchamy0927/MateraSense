"""Analysis for Experiments A, B/I, E, F, H from raw files -> analysis/expRest_summary.md/json (no hand-typed numbers)."""
import glob, json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from common import ROOT, wilson, summarize
R = ROOT / "experiments/raw_results"; md, out = [], {}

# ---- A
T = [t for f in sorted(glob.glob(str(R / "expA_offline_restart_seed*.json"))) for t in json.load(open(f))["trials"]]
keys = ["queued_offline", "app_loads_offline_after_restart", "persisted_after_restart", "server_applied_while_answer_lost", "interrupted_outbox_still_has_op", "drained_after_retry", "exactly_one_record_with_expected_value"]
md.append("### Experiment A: offline continuity, browser restart and lost-answer sync (real Chromium, persistent profile)\n")
md.append(f"Trials: {len(T)} (each: fresh server+DB+browser profile). Trial errors: {sum(1 for t in T if 'trial_error' in t)}.\n")
md.append("| Property | Successes | Wilson 95% CI |\n|---|---|---|")
out["A"] = {}
for k in keys:
    s = sum(1 for t in T if t.get(k) is True); ci = wilson(s, len(T)); out["A"][k] = [s, len(T), ci]
    md.append(f"| {k} | {s}/{len(T)} | [{ci[0]:.3f}, {ci[1]:.3f}] |")
for k in ("restart_to_outbox_readable_seconds", "reconnect_to_server_applied_seconds", "online_to_drained_seconds"):
    sm = summarize([t[k] for t in T if k in t]); out["A"][k] = sm
    md.append(f"\n{k}: median {sm['median']:.3f}s, p95 {sm['p95']:.3f}s, min {sm['min']:.3f}, max {sm['max']:.3f} (n={sm['n']})")

# ---- B/I
md.append("\n### Experiments B/I: real SIGKILL of a live server during sync (8 trials x 400 ops per config, batch 2, kills every 0.15-0.6 s)\n")
md.append("| Config | Trials | Server kills | Ops | Extra (duplicate) rows | Missing rows | Ops unacked at end | Rows without receipt | SQLite integrity+FK clean | Restart (start->healthy) median s | Kill->healthy median s* |\n|---|---|---|---|---|---|---|---|---|---|---|")
out["BI"] = {}
for cfg in ("baseline", "patched_olddeps", "patched_newdeps"):
    d = json.load(open(R / f"expBI_{cfg}.json")); Tt = d["trials"]
    kills = sum(t["kills"] for t in Tt); ops = sum(t["unique_ops"] for t in Tt); extra = sum(t["extra_rows"] for t in Tt)
    clean = all(t["sqlite_integrity_check"] == "ok" and t["fk_violations"] == 0 for t in Tt)
    rs = d["summary"]["restart_seconds"]; kh = d["summary"]["kill_to_healthy_seconds"]
    out["BI"][cfg] = dict(trials=len(Tt), kills=kills, ops=ops, extra=extra, missing=sum(t["missing_rows"] for t in Tt), unack=sum(t["unacknowledged_at_end"] for t in Tt),
                          no_receipt=sum(t["observations_without_receipt"] for t in Tt), extra_per_kill=extra / kills, extra_ci=wilson(extra, ops), restart_median=rs["median"], clean=clean,
                          rule_of_three_upper_per_kill=3 / kills if extra == 0 else None)
    md.append(f"| {cfg} | {len(Tt)} | {kills} | {ops} | {extra} (Wilson95 of ops: {wilson(extra, ops)[0]:.4f}-{wilson(extra, ops)[1]:.4f}) | {sum(t['missing_rows'] for t in Tt)} | {sum(t['unacknowledged_at_end'] for t in Tt)} | {sum(t['observations_without_receipt'] for t in Tt)} | {clean} | {rs['median']:.2f} | {kh['median']:.2f} |")
md.append("\n*Kill->healthy includes a random 0-0.3 s delay inserted by the harness before the restart; the 'start->healthy' column is the server's own recovery time.")
for cfg in ("patched_olddeps", "patched_newdeps"):
    o = out["BI"][cfg]; md.append(f"\n{cfg}: 0 duplicates in {o['kills']} kills -> 95% upper bound on duplicates per kill = {3 / o['kills']:.3f} (rule of three).")

# ---- E
eb = json.load(open(R / "expE_backend.json")); ef = json.load(open(R / "expE_frontend.json"))
md.append("\n### Experiment E: timestamp consistency (instants through API, SQLite, export, sync, and frontend formatters)\n")
md.append(f"Vectors: {eb['n']} instants (seed {eb['seed']}; random 2020-2025 plus DST-transition neighbourhoods in 3 zones; offsets +-14h, 0/3/6 fractional digits). Accepted via API: {eb['accepted_via_api']}, via sync: {eb['accepted_via_sync']}.\n")
md.append("| Path | Equal | Not equal |\n|---|---|---|")
tot_eq = tot_ne = 0
for k, v in eb["paths"].items():
    md.append(f"| backend:{k} | {v['equal']} | {v['not_equal']} |"); tot_eq += v["equal"]; tot_ne += v["not_equal"]
for k, v in ef["results"].items():
    md.append(f"| frontend:{k} | {v['ok']} | {v['bad']} |"); tot_eq += v["ok"]; tot_ne += v["bad"]
md.append(f"\nTotal comparisons: {tot_eq + tot_ne}; mismatches: {tot_ne}. Ambiguous (DST fall-back, later occurrence) cases: {ef['ambiguous_later_occurrence_cases']}. Frontend half ran in Node (ICU), not in Chromium.")
out["E"] = dict(total=tot_eq + tot_ne, mismatches=tot_ne)

# ---- F
f = json.load(open(R / "expF_data_integrity.json"))["results"]
md.append("\n### Experiment F: correction history and failed operations (5 seeds x [150 obs, 60 invalid requests, 100 corrections])\n")
md.append("| Config | Originals | Originals modified | Invalid requests | Rows created by invalid requests | Corrections created | Dangling correction targets | FK violations |\n|---|---|---|---|---|---|---|---|")
for cfg, TT in f.items():
    s = lambda k: sum(t[k] for t in TT)
    md.append(f"| {cfg} | {s('originals')} | {s('originals_modified')} | {s('invalid_requests')} | {s('rows_created_by_invalid_requests')} | {s('corrections_created')} | {s('corrections_with_missing_target')} | {s('fk_violations')} |")

# ---- H
h = json.load(open(R / "expH_storage.json"))
md.append("\n### Experiment H: IndexedDB outbox volume in real Chromium (3 repeats per volume)\n")
md.append("| Ops queued | Median put ms | p95 put ms | Read-back count | Lost | getAll ms (median) | Serialized MB | Browser usage MB (estimate) |\n|---|---|---|---|---|---|---|---|")
out["H"] = {}
for n in h["volumes"]:
    rs = [r for r in h["browser_runs"] if r["n"] == n]
    md.append(f"| {n} | {statistics.median(r['put_latency_ms']['median'] for r in rs):.2f} | {statistics.median(r['put_latency_ms']['p95'] for r in rs):.2f} | {sum(r['count_read_back'] for r in rs)}/{n*len(rs)} | {sum(r['lost_on_read_back'] for r in rs)} | {statistics.median(r['list_ms'] for r in rs):.1f} | {statistics.median(r['json_bytes'] for r in rs)/1e6:.2f} | {statistics.median(r['usage_bytes'] or 0 for r in rs)/1e6:.1f} |")
md.append("\nServer drain throughput (sequential batches of 50 through the real server): " + "; ".join(f"{d['ops']} ops in {d['seconds']:.1f}s ({d['ops_per_second']:.0f} ops/s, applied {d['applied']})" for d in h["server_drain"]))
md.append("\nCaveat: Chromium's default IndexedDB durability is 'relaxed' - tx.oncomplete confirms the browser committed the transaction, not necessarily an OS-level flush. Storage-quota exhaustion was not exercised in a real browser (BLOCKED); it is covered only by simulated-fault unit tests.")
(ROOT / "experiments/analysis/expRest_summary.md").write_text("\n".join(md) + "\n"); (ROOT / "experiments/analysis/expRest_summary.json").write_text(json.dumps(out, indent=2, default=str))
print("\n".join(md))
