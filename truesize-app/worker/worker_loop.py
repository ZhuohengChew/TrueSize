"""The Colab worker: asks the TrueSize backend for jobs and runs them. Nothing connects into Colab.

usage (in Colab):  python worker_loop.py BASE_URL WORKER_TOKEN
Each heavy step is its own process, so the shape and texture models never share memory (risk R2).
Stopping Colab mid-job is safe: the backend returns the job to the queue after 3 minutes of silence.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import threading
import time

import requests

BASE, TOKEN = sys.argv[1].rstrip("/"), sys.argv[2]
HERE = pathlib.Path(__file__).resolve().parent
REPO = "/content/Hunyuan3D-2"  # stage scripts import hy3dgen from here
WORK = pathlib.Path("/content/jobs")
S = requests.Session()
S.headers["Authorization"] = f"Bearer {TOKEN}"
S.headers["ngrok-skip-browser-warning"] = "1"  # free ngrok addresses show a warning page otherwise


def api(method, path, **kw):
    for attempt in range(5):  # the tunnel drops now and then
        try:
            return S.request(method, BASE + path, timeout=kw.pop("timeout", 60), **kw)
        except requests.RequestException as e:
            print(f"  network: {type(e).__name__}, retry {attempt + 1}", flush=True)
            time.sleep(5)
    raise RuntimeError(f"The backend at {BASE} did not answer")


class Lost(Exception):
    """The backend gave the job to someone else (or it was cancelled)."""


class Heartbeat:
    """Tells the backend the job is alive every 30 s, and notices when the job is taken away."""

    def __init__(self, job_id):
        self.job_id, self.state, self.percent = job_id, "claimed", 0
        self.lost = threading.Event(); self.stop = threading.Event(); self.proc = None
        threading.Thread(target=self.run, daemon=True).start()

    def send(self):
        r = api("POST", f"/api/worker/jobs/{self.job_id}/progress", json={"state": self.state, "percent": self.percent})
        if r.status_code in (404, 409):
            self.lost.set()
            if self.proc and self.proc.poll() is None:
                self.proc.kill()

    def set(self, state, percent):
        self.state, self.percent = state, percent
        self.send()
        if self.lost.is_set():
            raise Lost()

    def run(self):
        while not self.stop.wait(30):
            try:
                self.send()
            except Exception as e:
                print("  heartbeat failed:", e, flush=True)


def stage(hb, script, *args):
    t = time.time()
    log = WORK / f"{hb.job_id}" / f"{script}.log"
    with open(log, "w") as f:
        hb.proc = subprocess.Popen([sys.executable, "-u", str(HERE / script), *map(str, args)], cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
        code = hb.proc.wait()
    if hb.lost.is_set():
        raise Lost()
    tail = "\n".join(log.read_text(errors="replace").splitlines()[-12:])
    print(f"  {script}: exit {code}, {time.time() - t:.0f}s", flush=True)
    if code != 0:
        why = "ran out of memory (killed)" if code in (-9, 137) else f"exit code {code}"
        raise RuntimeError(f"{script} failed: {why}\n{tail}")
    return round(time.time() - t)


def run_job(job):
    jid = job["job_id"]
    d = WORK / str(jid)
    shutil.rmtree(d, ignore_errors=True)
    (d / "photos").mkdir(parents=True)
    print(f"job {jid}: product {job['product_id']}, seed {job['seed']}, views {[p['view'] for p in job['photos']]}", flush=True)
    hb = Heartbeat(jid)
    try:
        for p in job["photos"]:
            r = api("GET", p["url"])
            r.raise_for_status()
            (d / "photos" / f"{p['view']}.jpg").write_bytes(r.content)
        kind = job.get("kind", "generate")
        if job.get("source_url"):  # retexture and codex_edit start from a kept version
            r = api("GET", job["source_url"], timeout=300)
            r.raise_for_status()
            (d / "source.glb").write_bytes(r.content)
        seconds = {}
        hb.set("cutout", 5)
        seconds["cutout"] = stage(hb, "stage_cutout.py", d / "photos", d / "views")
        if kind == "rerun_prepared":  # route C: sharpen the part the seller marked, then generate again
            p = job.get("prepare") or {}
            stage(hb, "stage_prepare.py", d / "views", p.get("view", "front"), *(p.get("box") or [0, 0, 1, 1]))
        if kind == "retexture":  # paint the kept shape again; the shape step is skipped
            hb.set("texture", 30)
            seconds["texture"] = stage(hb, "stage_texture.py", d / "views", d / "source.glb", d / "textured.glb")
        elif kind == "codex_edit":  # route B: Codex writes and checks an edit script on the kept version
            hb.set("texture", 20)  # the seller sees "Changing the model"
            (d / "task.json").write_text(json.dumps({k: job.get(k) for k in ("seller_words", "spec", "history", "library", "stated_mm")}))
            seconds["codex"] = stage(hb, "stage_codex.py", d, job.get("timeout_s") or 1800)
            shutil.copy(d / "out.glb", d / "textured.glb")
        else:
            hb.set("shape", 15)
            # settings: the tested defaults, or what the QA agent chose for a regeneration
            seconds["shape"] = stage(hb, "stage_shape.py", d / "views", d / "shape.glb", job["seed"],
                                     json.dumps(job.get("settings") or {}))
            hb.set("texture", 45)
            seconds["texture"] = stage(hb, "stage_texture.py", d / "views", d / "shape.glb", d / "textured.glb")
        hb.set("texture", 85)
        seconds["render"] = stage(hb, "stage_render.py", d / "textured.glb", d / "views", d / "renders", *(job.get("stated_mm") or []))
        metrics = json.loads((d / "renders" / "metrics.json").read_text())
        metrics["seconds"] = seconds
        swap = d / "textured.glb.swap.json"  # how the top and bottom photos went into the texture
        if swap.exists():
            metrics["photo_swap"] = json.loads(swap.read_text())
        metrics["settings"] = {"seed": job["seed"], **(job.get("settings") or {})}
        files = [("raw", ("raw.glb", (d / "textured.glb").read_bytes(), "model/gltf-binary"))]
        files += [("renders", (f.name, f.read_bytes(), "image/jpeg")) for f in sorted((d / "renders").glob("*.jpg"))]
        files += [("cutouts", (f.name, f.read_bytes(), "image/png")) for f in sorted((d / "views").glob("*.png"))]
        if (d / "edit.py").exists():  # a Codex edit sends the script it wrote and its log with the result
            files.append(("script", ("script.py", (d / "edit.py").read_bytes(), "text/x-python")))
        if (d / "codex.log").exists():
            files.append(("log", ("codex.log", (d / "codex.log").read_bytes()[-2_000_000:], "text/plain")))
        r = api("POST", f"/api/worker/jobs/{jid}/result", data={"metrics": json.dumps(metrics)}, files=files, timeout=300)
        if r.status_code == 409:
            raise Lost()
        r.raise_for_status()
        print(f"job {jid}: done -> {r.json().get('state')}  {metrics.get('iou')}", flush=True)
    except Lost:
        print(f"job {jid}: taken away from this worker (timeout or cancelled); dropped", flush=True)
    except Exception as e:
        print(f"job {jid}: FAILED: {e}", flush=True)
        api("POST", f"/api/worker/jobs/{jid}/fail", json={"error": str(e)[-1500:]})
    finally:
        hb.stop.set()
        shutil.rmtree(d / "photos", ignore_errors=True)


def main():
    # refuse to start without the stage scripts: otherwise every queued job fails in a second (
    # a fresh session ran cell 4 without the cells under 3, and three jobs failed this way)
    lack = [n for n in ("stage_cutout.py", "stage_shape.py", "stage_texture.py", "stage_render.py", "stage_prepare.py",
                        "stage_codex.py", "edit_ops.py") if not (HERE / n).exists()]
    if lack:
        sys.exit(f"Missing {', '.join(lack)} in {HERE}. Run the cells under 3 first, then this cell again.")
    WORK.mkdir(exist_ok=True)
    r = api("POST", "/api/worker/hello")
    if r.status_code == 401:
        sys.exit("The backend rejected the worker token. Check WORKER_TOKEN in api/.env.")
    r.raise_for_status()
    print(f"worker connected to {BASE}. Waiting for jobs. Keep this tab open.", flush=True)
    while True:
        r = api("POST", "/api/worker/claim")
        if r.status_code == 200:
            run_job(r.json())
        else:
            time.sleep(10)


if __name__ == "__main__":
    main()
