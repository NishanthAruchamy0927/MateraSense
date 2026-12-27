"""Experiment E (backend half): do equivalent instants stay equivalent through input -> API -> SQLite -> export -> sync?
Independent oracle: Python datetime arithmetic (integer microseconds since the Unix epoch). Writes vectors for the frontend half."""
import json, os, random, sqlite3, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

work = tempfile.mkdtemp(prefix="ms-e-")
db_path = os.path.join(work, "exp.db")
os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"; os.environ["UPLOAD_DIR"] = os.path.join(work, "uploads")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from fastapi.testclient import TestClient  # noqa: E402
import app.main as main  # noqa: E402

N, SEED = 1800, 20260101
rng = random.Random(SEED)
ZONES = ["America/New_York", "Europe/London", "Asia/Kolkata", "Australia/Lord_Howe", "Asia/Kathmandu", "UTC"]
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
us = lambda d: (d - EPOCH) // timedelta(microseconds=1)
from_us = lambda v: EPOCH + timedelta(microseconds=v)
OFFSETS = [0, 330, -420, 345, 630, -210, 60, -720, 840]  # minutes

def offset_form(d, off_min, frac):
    local = d.astimezone(timezone(timedelta(minutes=off_min)))
    base = local.strftime("%Y-%m-%dT%H:%M:%S")
    base += {0: "", 3: f".{local.microsecond // 1000:03d}", 6: f".{local.microsecond:06d}"}[frac]
    sign = "+" if off_min >= 0 else "-"; a = abs(off_min)
    return base + ("Z" if off_min == 0 and rng.random() < .5 else f"{sign}{a//60:02d}:{a%60:02d}")

# DST-targeted instants: random minute within +-3h of each zone's transitions in 2021..2025
def transitions(zone):
    z, out, t = ZoneInfo(zone), [], datetime(2021, 1, 1, tzinfo=timezone.utc)
    prev = t.astimezone(z).utcoffset()
    while t < datetime(2026, 1, 1, tzinfo=timezone.utc):
        t += timedelta(hours=6); cur = t.astimezone(z).utcoffset()
        if cur != prev: out.append(t); prev = cur
    return out
vectors = []
for i in range(1200):
    d = datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=rng.randrange(0, 6 * 365 * 86400 * 10**6))
    vectors.append({"kind": "random", "instant_us": us(d)})
for z in ZONES[:5]:
    tr = transitions(z)
    if not tr:
        continue  # zones without DST (Asia/Kolkata, Asia/Kathmandu) have no transitions
    for _ in range(120):
        d = rng.choice(tr) + timedelta(minutes=rng.randint(-190, 190), seconds=rng.randint(0, 59))
        vectors.append({"kind": f"dst:{z}", "instant_us": us(d.replace(microsecond=0))})
rng.shuffle(vectors); vectors = vectors[:N]
for v in vectors:
    v["frac"] = rng.choice([0, 3, 6]); d = from_us(v["instant_us"])
    if v["frac"] == 0: d = d.replace(microsecond=0)
    elif v["frac"] == 3: d = d.replace(microsecond=(d.microsecond // 1000) * 1000)
    v["instant_us"] = us(d); v["offset_min"] = rng.choice(OFFSETS); v["input"] = offset_form(d, v["offset_min"], v["frac"])

bad = []
now = datetime.now(timezone.utc)
parse = lambda s: us(datetime.fromisoformat(s.replace("Z", "+00:00")))
res = {"n": len(vectors), "seed": SEED, "paths": {}}
with TestClient(main.app) as c:
    pats = []
    for i in range(8):
        r = c.post("/api/v1/patients", json={"patient_identifier": f"MS-E-{i:03d}", "display_label": f"Synthetic {i}", "bed_number": "B1",
                                             "labour_stage": "latent", "admission_time": "2019-01-01T00:00:00Z"})
        assert r.status_code == 201; pats.append(r.json()["id"])
    api_ids, sync_ids, accepted_api, accepted_sync = {}, {}, 0, 0
    def mkvals(i): return {"fetal_heart_rate": 110 + (i % 50), "maternal_pulse": 60 + (i % 40), "allow_warnings": True}
    for i, v in enumerate(vectors):
        pid = pats[i % 4]
        r = c.post(f"/api/v1/patients/{pid}/observations", json={"recorded_at": v["input"], **mkvals(i)})
        if r.status_code == 201:
            accepted_api += 1; api_ids[i] = r.json()["observation"]["id"]; v["api_returned_post"] = r.json()["observation"]["recorded_at"]
        else:
            v["api_rejected"] = r.status_code
            if len(bad) < 3: bad.append({"rejected": r.status_code, "text": r.text[:300], "input": v["input"]})
        # same instant through the sync path onto the second patient
        op = {"client_op_id": f"op-e-{i:06d}", "op_type": "observation.create", "queued_at": (now - timedelta(minutes=1)).isoformat(),
              "payload": {"patient_id": pats[4 + i % 4], "recorded_at": v["input"], **mkvals(i + 7)}}
        r2 = c.post("/api/v1/sync/batch", json={"device_id": "dev-e-0001", "operations": [op]})
        st = r2.json()["results"][0]
        if st["status"] == "applied":
            accepted_sync += 1; sync_ids[i] = st["observation_id"]
    listing = {}
    for pid in pats:  # this endpoint is not paginated: one call returns every observation of the patient
        for o in c.get(f"/api/v1/patients/{pid}/observations").json():
            listing[o["id"]] = o["recorded_at"]
    export = c.get("/api/v1/export").json()
    exp_obs = {o["id"]: o["recorded_at"] for o in export["tables"]["observations"]}
con = sqlite3.connect(db_path)
raw = {rid: s for rid, s in con.execute("SELECT id, recorded_at FROM observations")}
def raw_us(s):  # contract: stored naive values are UTC
    d = datetime.fromisoformat(s.replace(" ", "T")); d = d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d
    return us(d.astimezone(timezone.utc))
bad_chk = []
checks = {"api_post_response": [0, 0], "api_list": [0, 0], "export": [0, 0], "db_raw": [0, 0], "sync_list": [0, 0], "sync_db_raw": [0, 0], "sync_export": [0, 0]}
def chk(name, ok, i):
    checks[name][0 if ok else 1] += 1
    if not ok and len(bad_chk) < 20: bad_chk.append({"path": name, "index": i, "input": vectors[i]["input"]})
for i, v in enumerate(vectors):
    if i in api_ids:
        oid = api_ids[i]
        chk("api_post_response", parse(v["api_returned_post"]) == v["instant_us"], i)
        chk("api_list", parse(listing[oid]) == v["instant_us"], i)
        chk("export", parse(exp_obs[oid]) == v["instant_us"], i)
        chk("db_raw", raw_us(raw[oid]) == v["instant_us"], i)
        v["server_iso"] = listing[oid]
    if i in sync_ids:
        oid = sync_ids[i]
        chk("sync_list", parse(listing[oid]) == v["instant_us"], i)
        chk("sync_db_raw", raw_us(raw[oid]) == v["instant_us"], i)
        chk("sync_export", parse(exp_obs[oid]) == v["instant_us"], i)
res.update({"accepted_via_api": accepted_api, "accepted_via_sync": accepted_sync,
            "rejected_via_api": sum(1 for v in vectors if "api_rejected" in v), "paths": {k: {"equal": a, "not_equal": b} for k, (a, b) in checks.items()}, "first_mismatches": bad_chk, "first_rejections": bad})
# oracle for local wall-clock rendering (used by the frontend half)
for v in vectors:
    d = from_us(v["instant_us"])
    v["oracle_local"] = {z: d.astimezone(ZoneInfo(z)).strftime("%Y-%m-%dT%H:%M") for z in ZONES}
    v["oracle_offset_min"] = {z: int(d.astimezone(ZoneInfo(z)).utcoffset().total_seconds() // 60) for z in ZONES}
    # fold: True if this local wall time occurs twice (DST fall-back) -> second occurrence has fold=1
    v["oracle_ambiguous"] = {z: (ZoneInfo(z) and (d.astimezone(ZoneInfo(z)).replace(fold=0).astimezone(timezone.utc) != d.astimezone(ZoneInfo(z)).replace(fold=1).astimezone(timezone.utc))) for z in ZONES}
    v["oracle_fold"] = {z: d.astimezone(ZoneInfo(z)).fold for z in ZONES}
out = ROOT / "experiments" / "raw_results"
(out / "expE_backend.json").write_text(json.dumps({"env_note": "patched backend, in-process TestClient, disposable SQLite DB", **res}, indent=2))
(out / "expE_vectors.json").write_text(json.dumps({"zones": ZONES, "vectors": [v for v in vectors if "server_iso" in v]}))
print(json.dumps(res, indent=1)[:1500])
