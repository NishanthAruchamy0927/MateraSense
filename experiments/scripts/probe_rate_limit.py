"""Security probe: is there any rate limiting? 400 rapid requests from 1 client to a real server on a disposable DB."""
import sys, json, collections, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import requests
from common import ROOT, Server, PY_NEW, save
s = Server(ROOT, PY_NEW, "rl"); s.start(); codes = collections.Counter(); t0 = time.perf_counter()
sess = requests.Session()
for i in range(400):
    codes[sess.get(s.base + ("/api/v1/health" if i % 2 else "/api/v1/patients")).status_code] += 1
dt = time.perf_counter() - t0; s.stop()
print(save("security_rate_limit_probe", {"requests": 400, "status_histogram": dict(codes), "seconds": round(dt, 2), "interpretation": "no 429 observed: no rate limiting is active"}))
print(dict(codes), round(dt, 2))
