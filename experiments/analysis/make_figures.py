"""Figures generated from raw experiment files (no hand-typed values)."""
import json, statistics, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from common import ROOT, wilson
R = ROOT / "experiments/raw_results"; F = ROOT / "research/figures"; F.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 9, "figure.dpi": 150})
load = lambda n: json.load(open(R / n))
C_BASE, C_PATCH = "#c0392b", "#2471a3"

# Fig 5: audit integrity
fig, ax = plt.subplots(figsize=(3.5, 2.6))
vals = []
for cfg in ("baseline", "patched_olddeps"):
    t = load(f"expCD_{cfg}_audit_n300_p0.2.json")["trials"]
    com = sum(x["db"]["patients"] - 10 + x["db"]["observations"] for x in t); un = sum(x["db"]["patients_without_audit"] + x["db"]["observations_without_audit"] for x in t)
    ci = wilson(un, com); vals.append((un / com * 100, ci[0] * 100, ci[1] * 100, un, com))
for i, (v, lo, hi, un, com) in enumerate(vals):
    ax.bar(i, v, color=[C_BASE, C_PATCH][i], yerr=[[v - lo], [hi - v]], capsize=4)
    ax.text(i, hi + 0.8, f"{un}/{com}", ha="center", fontsize=8)
ax.set_xticks([0, 1]); ax.set_xticklabels(["Original", "Patched"]); ax.set_ylabel("Committed rows without audit (%)"); ax.set_ylim(0, 28)
ax.set_title("Audit completeness (p=0.2 injected\naudit-write failures; Wilson 95% CI)", fontsize=8); fig.tight_layout(); fig.savefig(F / "fig_audit_integrity.png"); plt.close(fig)

# Fig 6: duplicates by scenario
fig, ax = plt.subplots(figsize=(3.5, 2.8))
sc = []
for label, cfgfile in (("receipt-crash\ninjection", "sync_n150_p0.2"), ("6 concurrent\nreplays", "sync-concurrent_n40_p0.0")):
    row = []
    for cfg in ("baseline", "patched_olddeps"):
        t = load(f"expCD_{cfg}_{cfgfile}.json")["trials"]; row.append((sum(x["db"]["observations"] for x in t) - sum(x["unique_ops"] for x in t)) / sum(x["unique_ops"] for x in t) * 100)
    sc.append((label, row))
row = []
for cfg in ("baseline", "patched_olddeps"):
    d = load(f"expBI_{cfg}.json")["trials"]; row.append(sum(t["extra_rows"] for t in d) / sum(t["unique_ops"] for t in d) * 100)
sc.append(("real SIGKILLs", row))
w = 0.36
for i, (lab, (b, p)) in enumerate(sc):
    ax.bar(i - w / 2, b, w, color=C_BASE, label="Original" if i == 0 else None); ax.bar(i + w / 2, p, w, color=C_PATCH, label="Patched" if i == 0 else None)
ax.set_xticks(range(len(sc))); ax.set_xticklabels([s[0] for s in sc], fontsize=7); ax.set_yscale("symlog", linthresh=0.1); ax.set_ylabel("Extra clinical rows (% of unique ops)")
ax.legend(fontsize=7); ax.set_title("Duplicate clinical rows", fontsize=9); fig.tight_layout(); fig.savefig(F / "fig_sync_duplicates.png"); plt.close(fig)

# Fig 7: performance
S = json.load(open(ROOT / "experiments/analysis/expG_summary.json"))
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=False)
ops = ["read_list", "read_detail", "write_observation", "sync_op"]; cfgs = [("baseline", C_BASE, "Original"), ("patched_olddeps", C_PATCH, "Patched"), ("patched_newdeps", "#27ae60", "Patched + new deps")]
for ax, lvl in zip(axs, (1, 4)):
    for j, (c, col, lab) in enumerate(cfgs):
        ys = [S[f"{o}|{lvl}|{c}"]["median_ms"] for o in ops]; lo = [S[f"{o}|{lvl}|{c}"]["median_range"][0] for o in ops]; hi = [S[f"{o}|{lvl}|{c}"]["median_range"][1] for o in ops]
        ax.bar([i + (j - 1) * 0.27 for i in range(4)], ys, 0.27, color=col, label=lab, yerr=[[y - l for y, l in zip(ys, lo)], [h - y for y, h in zip(ys, hi)]], capsize=2)
    ax.set_xticks(range(4)); ax.set_xticklabels(["list", "detail", "write obs", "sync op"]); ax.set_title(f"Median latency, concurrency {lvl}", fontsize=8); ax.set_ylabel("ms")
axs[0].legend(fontsize=6); fig.tight_layout(); fig.savefig(F / "fig_performance.png"); plt.close(fig)

# Fig 8: outbox volume
h = load("expH_storage.json"); vols = h["volumes"]
fig, ax = plt.subplots(figsize=(3.5, 2.6)); ax2 = ax.twinx()
ls = [statistics.median(r["list_ms"] for r in h["browser_runs"] if r["n"] == n) for n in vols]; mb = [statistics.median(r["json_bytes"] for r in h["browser_runs"] if r["n"] == n) / 1e6 for n in vols]
ax.plot(vols, ls, "o-", color=C_PATCH, label="getAll (ms)"); ax2.plot(vols, mb, "s--", color="#7f8c8d", label="serialized MB"); ax.set_xscale("log"); ax.set_xlabel("Queued operations"); ax.set_ylabel("getAll latency (ms)"); ax2.set_ylabel("Serialized size (MB)")
ax.set_title("Outbox growth in Chromium (median of 3)", fontsize=8); fig.tight_layout(); fig.savefig(F / "fig_outbox_volume.png"); plt.close(fig)

# --- diagrams
def boxes(name, items, arrows, size=(7.2, 3.0), title=None):
    fig, ax = plt.subplots(figsize=size); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 4)
    pos = {}
    for k, (x, y, w, hh, text, col) in items.items():
        ax.add_patch(FancyBboxPatch((x, y), w, hh, boxstyle="round,pad=0.05", fc=col, ec="#333", lw=0.8)); ax.text(x + w / 2, y + hh / 2, text, ha="center", va="center", fontsize=7); pos[k] = (x, y, w, hh)
    for a, b, lab in arrows:
        xa, ya, wa, ha = pos[a]; xb, yb, wb, hb = pos[b]
        pa = (xa + wa, ya + ha / 2) if xb > xa + wa - 0.01 else (xa + wa / 2, ya) if yb < ya else (xa + wa / 2, ya + ha)
        pb = (xb, yb + hb / 2) if xb > xa + wa - 0.01 else (xb + wb / 2, yb + hb) if yb < ya else (xb + wb / 2, yb)
        ax.add_patch(FancyArrowPatch(pa, pb, arrowstyle="->", mutation_scale=9, lw=0.9)); 
        if lab: ax.text((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 0.12, lab, fontsize=6, ha="center")
    if title: ax.set_title(title, fontsize=8)
    fig.tight_layout(); fig.savefig(F / f"{name}.png"); plt.close(fig)
g, b, y = "#d5f5e3", "#d6eaf8", "#fcf3cf"
boxes("fig_architecture", {
 "ui": (0.2, 1.6, 2.0, 1.2, "React/TS PWA\npages, forms,\ntimestamp utils", b), "idb": (0.2, 0.1, 2.0, 1.0, "IndexedDB\ncache | outbox | meta\n(fail-closed)", y),
 "api": (3.4, 1.6, 2.2, 1.2, "FastAPI\nroutes + atomic()\nconfig/alert/research\nservices", g), "db": (6.8, 1.6, 2.2, 1.2, "SQLite (WAL)\nclinical tables,\naudit_log v2,\nsync_receipts,\nconfig_versions", y),
 "sync": (3.4, 0.1, 2.2, 1.0, "sync client\n(outbox -> /sync/batch)", b)},
 [("ui", "api", "REST + X-Operation-Id"), ("api", "db", "one txn per mutation"), ("ui", "idb", "offline writes"), ("idb", "sync", ""), ("sync", "api", "client_op_id")], title="System architecture")
boxes("fig_workflow", {
 "a": (0.1, 1.5, 1.6, 1.0, "Register /\nadmit patient", b), "b": (2.0, 1.5, 1.6, 1.0, "Record observation\n(validate)", b), "c": (3.9, 1.5, 1.6, 1.0, "Rule alerts\n(demonstration)", g), "d": (5.8, 1.5, 1.6, 1.0, "Acknowledge /\nresolve / escalate", g), "e": (7.7, 1.5, 1.9, 1.0, "Handover summary;\nresearch view (descriptive)", y),
 "f": (2.0, 0.1, 1.6, 0.9, "Correction row\n(original kept)", b), "h": (5.8, 0.1, 3.8, 0.9, "every step: audit row + operation id (same transaction)", y)},
 [("a", "b", ""), ("b", "c", ""), ("c", "d", ""), ("d", "e", ""), ("b", "f", "")], size=(7.2, 2.4), title="Clinical workflow (research prototype; not a clinical protocol)")
boxes("fig_sync", {
 "q": (0.1, 1.6, 1.8, 1.2, "Browser outbox\n(IndexedDB)\nop kept until\napplied/duplicate", y), "s": (2.9, 1.6, 2.0, 1.2, "POST /sync/batch\nclient_op_id", b), "t": (5.9, 1.6, 3.5, 1.2, "ONE SQLite transaction:\nmutation + alerts/events\n+ receipt + audit row", g),
 "r": (2.9, 0.1, 2.0, 0.9, "answer lost ->\nretry -> 'duplicate'", b)},
 [("q", "s", "send"), ("s", "t", ""), ("s", "r", "")], size=(7.2, 2.6), title="Offline synchronisation and recovery")
boxes("fig_audit_txn", {
 "m": (0.1, 1.6, 2.0, 1.2, "clinical mutation\n(patient / obs / alert /\nhandover / config)", b), "a": (3.0, 1.6, 2.0, 1.2, "audit row\n(operation_id, source,\nminimised before/after)", y), "c": (6.0, 1.6, 1.8, 1.2, "COMMIT\n(all or nothing)", g), "x": (6.0, 0.1, 3.4, 0.9, "any exception -> ROLLBACK:\nno unaudited change, no orphan audit", "#fadbd8")},
 [("m", "a", "flush"), ("a", "c", ""), ("c", "x", "on failure")], size=(7.2, 2.6), title="Audit transaction (atomic())")
boxes("fig_experiment_flow", {
 "g": (0.1, 1.6, 1.9, 1.2, "seeded synthetic\nworkload +\nfault injection", b), "o": (2.5, 1.6, 2.0, 1.2, "original backend\nvs patched backend\n(same workload)", g), "d": (5.0, 1.6, 2.0, 1.2, "disposable DB\n+ real browser / real\nSIGKILL", y), "r": (7.5, 1.6, 2.1, 1.2, "raw JSON ->\nanalysis scripts ->\ntables/figures", b)},
 [("g", "o", ""), ("o", "d", ""), ("d", "r", "")], size=(7.2, 1.9), title="Experimental workflow")
print(sorted(p.name for p in F.glob("*.png")))
