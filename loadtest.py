"""Submit N jobs, wait for all to finish, report time and per-worker distribution.
Run on your host:  python loadtest.py 50
"""
import io
import sys
import time
from collections import Counter

import requests
from PIL import Image

API = "http://localhost:8000"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 50

buf = io.BytesIO()
Image.new("RGB", (800, 600), (200, 80, 40)).save(buf, format="PNG")
png = buf.getvalue()

start = time.time()
ids = []
for _ in range(N):
    r = requests.post(f"{API}/jobs", files={"file": ("t.png", png, "image/png")},
                    data={"operation": "grayscale"})
    ids.append(r.json()["job_id"])
print(f"Submitted {N} jobs in {time.time() - start:.2f}s (API returned 202 instantly)")

workers, pending = Counter(), set(ids)
while pending:
    for jid in list(pending):
        s = requests.get(f"{API}/jobs/{jid}").json()
        if s["status"] == "SUCCESS":
            workers[s["worker"]] += 1
            pending.discard(jid)
        elif s["status"] == "FAILURE":
            print("FAILED:", jid, s.get("error"))
            pending.discard(jid)
    time.sleep(0.3)

total = time.time() - start
print(f"All done in {total:.2f}s -> {N / total:.2f} jobs/sec")
print("Jobs per worker:", dict(workers))
