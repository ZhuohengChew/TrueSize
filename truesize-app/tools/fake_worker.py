"""Stand-in for the Colab worker, for testing the seller flow on the laptop with no GPU.

It speaks the real worker protocol over HTTP, but it does NOT generate anything: whatever the photos are,
it returns a stored sample model (Mouse B by default). The result is marked "simulated" and the Seller
Centre says so on the review page.

Run from truesize-app/:
    api\\.venv\\Scripts\\python tools\\fake_worker.py                 one job, then exit
    api\\.venv\\Scripts\\python tools\\fake_worker.py --loop          keep serving jobs
Options: --base http://localhost:8000  --token <WORKER_TOKEN>  --delay 3  --sample mouseB  --iou 0.9
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent


def env_token():
    env = ROOT / "api" / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("WORKER_TOKEN="):
                return line.split("=", 1)[1].strip()
    return os.getenv("WORKER_TOKEN", "")


def run_job(c: httpx.Client, job: dict, sample: Path, delay: float, iou: float):
    jid = job["job_id"]
    kind = job.get("kind", "generate")
    print(f"job {jid} ({kind}): product {job['product_id']}, views {[p['view'] for p in job['photos']]}")
    for p in job["photos"]:  # prove the photos are reachable, as the real worker must
        r = c.get(p["url"])
        r.raise_for_status()
    stages = (("cutout", 10), ("shape", 35), ("texture", 70))
    if kind in ("retexture", "codex_edit"):  # these keep the shape
        stages = (("cutout", 10), ("texture", 70))
    for state, pct in stages:
        r = c.post(f"/api/worker/jobs/{jid}/progress", json={"state": state, "percent": pct})
        if r.status_code == 409:
            print(f"job {jid}: taken away from this worker, dropped")
            return
        r.raise_for_status()
        print(f"job {jid}: {state}")
        time.sleep(delay)
    views = [p["view"] for p in job["photos"]]
    metrics = {"simulated": True, "sample": sample.name, "iou": {v: iou for v in views if v in ("front", "left", "back", "right")},
               "seconds": {"shape": delay, "texture": delay}}
    raw = (sample / "raw.glb").read_bytes()
    if job.get("source_url"):  # start from the kept version and hand it back unchanged: nothing is painted here
        r = c.get(job["source_url"])
        r.raise_for_status()
        raw = r.content
        metrics["sample"] = "kept version"
    files = [("raw", ("raw.glb", raw, "model/gltf-binary"))]
    for cut in sorted((sample / "cutouts").glob("*.png")):
        files.append(("cutouts", (cut.name, cut.read_bytes(), "image/png")))
    r = c.post(f"/api/worker/jobs/{jid}/result", data={"metrics": json.dumps(metrics)}, files=files)
    r.raise_for_status()
    print(f"job {jid}: result posted -> {r.json()['state']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--token", default=env_token())
    ap.add_argument("--delay", type=float, default=3)
    ap.add_argument("--sample", default="mouseB")
    ap.add_argument("--iou", type=float, default=0.9)
    ap.add_argument("--loop", action="store_true")
    a = ap.parse_args()
    sample = ROOT / "api" / "seed" / a.sample
    if not (sample / "raw.glb").exists():
        sys.exit(f"No sample model at {sample}")
    if not a.token:
        sys.exit("No worker token. Set WORKER_TOKEN in api/.env or pass --token.")
    with httpx.Client(base_url=a.base, headers={"Authorization": f"Bearer {a.token}"}, timeout=120) as c:
        print(f"fake worker -> {a.base} (sample: {a.sample}). This does not generate real models.")
        while True:
            r = c.post("/api/worker/claim")
            if r.status_code == 401:
                sys.exit("The backend rejected the worker token.")
            if r.status_code == 200:
                run_job(c, r.json(), sample, a.delay, a.iou)
                if not a.loop:
                    return
            elif not a.loop:
                print("No job waiting.")
                return
            else:
                c.post("/api/worker/hello")
                time.sleep(3)


if __name__ == "__main__":
    main()
