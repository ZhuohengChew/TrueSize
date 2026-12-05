"""Generation jobs: the queue, its state machine and what happens when a result arrives (docs/02, section 4)."""
import json
import random
import time
from datetime import timedelta

from sqlmodel import Session, col, select

from PIL import Image

from . import config, storage, versions
from .agents import qa_agent
from .geometry.true_size import TrueSizeReport, badge_for, true_size
from .models import AgentEvent, Job, ModelAsset, Photo, Product, QAReport, Variant, WorkerSeen, now

WORKER_STATES = ["claimed", "cutout", "shape", "texture"]  # the worker owns the job in these states
ACTIVE = ["queued", *WORKER_STATES, "uploaded", "scaling", "qa", "codex"]  # codex: a Codex edit on this computer
DONE = ["ready", "needs_retake", "failed"]

# what the seller sees for each state
STAGES = [
    ("queued", "Waiting for the 3D generator"),
    ("cutout", "Removing the background"),
    ("shape", "Building the 3D shape"),
    ("texture", "Painting the surface"),
    ("scaling", "Checking and setting the real size"),
    ("qa", "Quality check"),
]


def aware(dt):
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=now().tzinfo)


def log(s: Session, agent: str, decision: str, product_id=None, job_id=None, tokens=0, **detail):
    s.add(AgentEvent(agent=agent, decision=decision, product_id=product_id, job_id=job_id,
                     tokens=tokens, detail_json=json.dumps(detail, default=str)))


def worker_online(s: Session) -> bool:
    seen = s.get(WorkerSeen, 1)
    return bool(seen and now() - aware(seen.at) < timedelta(seconds=config.WORKER_ONLINE_SECONDS))


def touch_worker(s: Session):
    seen = s.get(WorkerSeen, 1) or WorkerSeen(id=1)
    seen.at = now()
    s.add(seen)


def same_variant(column, variant_id: int | None):
    """A filter for rows of the product itself (None) or of one colour variant."""
    return col(column).is_(None) if variant_id is None else column == variant_id


def own_photos(s: Session, product_id: int, variant_id: int | None = None) -> list[Photo]:
    """The product's own photos, or one colour variant's. Variant photos never mix into the product's."""
    return s.exec(select(Photo).where(Photo.product_id == product_id, same_variant(Photo.variant_id, variant_id))).all()


def latest_job(s: Session, product_id: int, variant_id: int | None = None) -> Job | None:
    return s.exec(select(Job).where(Job.product_id == product_id, same_variant(Job.variant_id, variant_id))
                  .order_by(col(Job.id).desc())).first()


def latest_report(s: Session, product_id: int, variant_id: int | None = None) -> QAReport | None:
    return s.exec(select(QAReport).where(QAReport.product_id == product_id, same_variant(QAReport.variant_id, variant_id))
                  .order_by(col(QAReport.id).desc())).first()


def model_of(s: Session, product_id: int, variant_id: int | None = None) -> ModelAsset | None:
    return s.exec(select(ModelAsset).where(ModelAsset.product_id == product_id,
                                           same_variant(ModelAsset.variant_id, variant_id))
                  .order_by(col(ModelAsset.id).desc())).first()


def who(s: Session, job: Job) -> str:
    """'Grey: ' for a colour variant's job, '' for the product's own, so the timeline says which one."""
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    return f"{v.name}: " if v else ""


def requeue_stale(s: Session):
    """A claimed job whose worker went silent goes back to the queue. Nothing is lost when Colab disconnects."""
    limit = now() - timedelta(seconds=config.HEARTBEAT_TIMEOUT_SECONDS)
    for job in s.exec(select(Job).where(col(Job.state).in_(WORKER_STATES))).all():
        if job.heartbeat_at is None or aware(job.heartbeat_at) < limit:
            job.state, job.progress, job.heartbeat_at = "queued", 0, None
            s.add(job)
            log(s, "pipeline", "Generator went silent; job returned to the queue", job.product_id, job.id)
    s.commit()
    # a Codex edit on this computer that stopped beating (the server restarted mid-edit) cannot resume
    for job in s.exec(select(Job).where(Job.state == "codex")).all():
        if job.heartbeat_at is None or aware(job.heartbeat_at) < limit:
            fail(s, job, "Codex stopped before it finished (the server restarted).")


def queue_position(s: Session, job: Job) -> int | None:
    if job.state != "queued":
        return None
    return len(s.exec(select(Job.id).where(Job.state == "queued", col(Job.id) < job.id)).all()) + 1


def missing_for_generate(s: Session, p: Product) -> list[str]:
    """Plain-language list of what stops generation. Empty = ready."""
    out = []
    if not (p.length_mm and p.width_mm and p.height_mm):
        out.append("Enter the product's length, width and height")
    have = {x.view for x in own_photos(s, p.id)}
    lack = [v for v in config.SIDE_VIEWS if v not in have]
    if lack:
        out.append(f"Add the {', '.join(lack)} photo{'s' if len(lack) > 1 else ''}")
    return out


QUEUED_TEXT = {"generate": "3D generation queued", "retexture": "Repainting the kept shape queued",
               "codex_edit": "Codex edit queued", "rerun_prepared": "New attempt from a prepared photo queued"}


def create_job(s: Session, p: Product, seed: int | None = None, settings: dict | None = None,
               auto_attempt: int = 0, variant: Variant | None = None, kind: str = "generate",
               parent: Job | None = None, edit_info: dict | None = None, state: str = "queued") -> Job:
    """settings: generator settings chosen by the QA agent (already clamped). None = the tested defaults.
    variant: build that colour from its own photos; the product's own status and model are left alone.
    kind/parent: a worker job that starts from an earlier version (retexture, codex_edit, rerun_prepared)."""
    vid = variant.id if variant else None
    prev = latest_job(s, p.id, vid)
    if settings and seed is None:
        seed = settings.get("seed")
    if parent is not None and seed is None:
        seed = parent.seed
    job = Job(product_id=p.id, variant_id=vid, attempt=(prev.attempt + 1) if prev else 1, auto_attempt=auto_attempt,
              seed=seed if seed is not None else (12345 if not prev else random.randint(1, 2**31 - 1)),
              settings_json=json.dumps({k: v for k, v in settings.items() if k != "seed"}) if settings else
              (parent.settings_json if parent is not None else None),
              kind=kind, parent_job_id=parent.id if parent is not None else None,
              edit_json=json.dumps(edit_info, default=str) if edit_info else None, state=state,
              heartbeat_at=now() if state != "queued" else None)
    target = variant or p
    target.status = "generating"
    s.add(job); s.add(target); s.commit(); s.refresh(job)
    log(s, "pipeline", f"{who(s, job)}{QUEUED_TEXT.get(kind, kind)}", p.id, job.id, attempt=job.attempt, seed=job.seed,
        settings=job_settings(job), kind=kind)
    s.commit()
    return job


def job_settings(job: Job) -> dict:
    """Generator settings for a job: the agent's choices over the tested defaults."""
    out = {k: d for k, (d, _, _) in config.SHAPE_SETTINGS.items()}
    out.update(json.loads(job.settings_json or "{}"))
    return out


def claim(s: Session) -> Job | None:
    requeue_stale(s)
    job = s.exec(select(Job).where(Job.state == "queued").order_by(col(Job.id))).first()
    if not job:
        return None
    job.state, job.heartbeat_at, job.progress = "claimed", now(), 0
    s.add(job)
    log(s, "pipeline", "Generator picked up the job", job.product_id, job.id)
    s.commit(); s.refresh(job)
    return job


def progress(s: Session, job: Job, state: str | None, percent: int | None):
    if job.state not in WORKER_STATES:
        return False  # requeued or finished meanwhile: the worker should drop it
    if state in WORKER_STATES and state != job.state:
        job.state = state
        log(s, "pipeline", dict(STAGES).get(state, state), job.product_id, job.id)
    if percent is not None:
        job.progress = max(0, min(100, int(percent)))
    job.heartbeat_at = now()
    s.add(job); s.commit()
    return True


def fail(s: Session, job: Job, error: str, seller_text: str | None = None):
    job.state, job.error = "failed", (error or "Unknown error")[:2000]
    p = s.get(Product, job.product_id)
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    if v and v.status == "generating":
        v.status = "review" if model_of(s, p.id, v.id) else "needs_action"  # an earlier model waits for the seller
        s.add(v)
    elif not v and p and p.status == "generating":
        p.status = "review" if model_of(s, p.id) else "needs_action"  # an earlier model, if any, is still usable
        s.add(p)
    info = json.loads(job.edit_json or "{}")
    if info.get("by") == "seller" and info.get("status_before"):  # a chat job: the listing goes back as it was
        target = v or p
        target.status = info["status_before"]
        s.add(target)
    s.add(job)
    log(s, "pipeline", f"{who(s, job)}Generation failed", job.product_id, job.id, error=job.error[:300])
    s.commit()
    if info.get("by") == "seller" and job.kind in ("retexture", "codex_edit", "rerun_prepared"):
        from . import refine
        refine.settle_turn(s, job, seller_text or "This change did not finish: the 3D generator stopped with an error. "
                                   "Your listing is unchanged. Send your message again to try once more.")


def mean_iou(metrics: dict | None) -> float | None:
    """Average silhouette overlap over the four side views the generator used."""
    iou = (metrics or {}).get("iou") or {}
    vals = [float(iou[v]) for v in config.SIDE_VIEWS if isinstance(iou.get(v), (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def build_model(s: Session, p: Product, job: Job) -> TrueSizeReport:
    """Raw generator output -> the model buyers see. CPU only, about a second. Reused when the seller
    rotates the model or corrects the size, so neither needs the GPU again."""
    d = storage.product_dir(p.id)
    version = time.time_ns() // 1000
    glb_rel = f"{d}/model_{job.id}_{version}.glb"  # new name each build so phones never show a cached old model
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    stated = fit_size(s, p, job)
    rep = true_size(storage.abs_path(job.raw_path), storage.abs_path(glb_rel), stated,
                    tol=config.RATIO_TOLERANCE, rotate_steps=p.rotate_steps, finish=p.finish,
                    max_texture=config.MAX_TEXTURE, photo_rgb=photo_colour(job))
    for old in s.exec(select(ModelAsset).where(ModelAsset.product_id == p.id,
                                               same_variant(ModelAsset.variant_id, job.variant_id))).all():
        if old.glb_path != glb_rel:
            storage.abs_path(old.glb_path).unlink(missing_ok=True)
        s.delete(old)
    L, W, H = rep.final_mm
    s.add(ModelAsset(product_id=p.id, job_id=job.id, variant_id=job.variant_id, glb_path=glb_rel,
                     length_mm=L, width_mm=W, height_mm=H))
    metrics = json.loads(job.metrics_json or "{}")
    target = v or p
    from . import scan  # scan.py builds on this module
    if scan.scan_of(job, s):  # a 3D scan, or a refine edit of one
        target.badge = scan.badge(p, job, s)
    else:
        target.badge = badge_for(rep, mean_iou(metrics), config.VERIFIED_MIN_IOU)
    s.add(target)
    return rep


def fit_size(s: Session, p: Product, job: Job) -> tuple | None:
    """The size a version is built at. A 3D scan keeps the size it measured (fitting it to itself changes
    nothing), so turning, rebuilds and refine edits never stretch it; every other version takes the stated size."""
    from . import scan  # scan.py builds on this module
    mm = scan.scan_of(job, s)  # a 3D scan, or a refine edit of one: its own measured size
    if mm:
        return tuple(float(x) for x in mm)
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    return stated_mm(p, v)


def photo_colour(job: Job) -> list[float] | None:
    """The product's median colour over the worker's cut-outs of the four side photos (background removed)."""
    import numpy as np
    d = f"{storage.product_dir(job.product_id)}/jobs/{job.id}/cutouts"
    px = []
    for v in config.SIDE_VIEWS:
        f = storage.abs_path(f"{d}/{v}.png")
        if f.exists():
            im = Image.open(f).convert("RGBA")
            im.thumbnail((256, 256))
            a = np.asarray(im).reshape(-1, 4)
            px.append(a[a[:, 3] > 200][:, :3])
    px = np.concatenate(px) if px else np.zeros((0, 3))
    return [float(x) for x in np.median(px, axis=0)] if len(px) >= 200 else None


def stated_mm(p: Product, v: Variant | None = None) -> tuple | None:
    """The size to check against: a variant's own size if it has one (a size variant), else the product's."""
    for x in (v, p):
        if x and x.length_mm and x.width_mm and x.height_mm:
            return (x.length_mm, x.width_mm, x.height_mm)
    return None


def pct(x):
    return f"{x * 100:+.1f}%"


def qa_summary(rep: TrueSizeReport, iou: float | None, badge: str) -> str:
    parts = []
    if rep.stated_mm is None:
        parts.append("No stated size to check against.")
    else:
        parts.append(f"Width-to-length was {pct(rep.wl_error)} and height-to-length was {pct(rep.hl_error)} off the "
                     f"stated size (limit {int(config.RATIO_TOLERANCE * 100)}%).")
    if iou is None:
        parts.append("The match with the photos was not scored.")
    else:
        parts.append(f"The model's outline overlaps the photos by {round(iou * 100)}% "
                     f"(needs {round(config.VERIFIED_MIN_IOU * 100)}%).")
    parts.append({
        "verified": "Shape and size are confirmed.",
        "corrected": "The model was fitted to the stated size on each axis.",
        "stated": "The size could not be checked.",
    }[badge])
    return " ".join(parts)


def chain(s: Session, job: Job) -> list[Job]:
    """The seller's run this job belongs to: their job plus the automatic regenerations after it."""
    all_jobs = s.exec(select(Job).where(Job.product_id == job.product_id, col(Job.id) <= job.id,
                                        same_variant(Job.variant_id, job.variant_id))
                      .order_by(col(Job.id).desc())).all()
    out = []
    for j in all_jobs:
        out.append(j)
        if j.auto_attempt == 0:
            break
    return out[::-1]


def report_score(s: Session, job: Job) -> float | None:
    r = s.exec(select(QAReport).where(QAReport.job_id == job.id).order_by(col(QAReport.id).desc())).first()
    return r.score if r else None


def attempts_left(s: Session, job: Job, score_now: float) -> int:
    """Automatic attempts left in this run. No fixed count (DECISIONS.md): the run goes on while the best
    score improves and stops after NO_GAIN_STOP attempts in a row with no gain, or at the safety cap."""
    run = chain(s, job)
    scores = [report_score(s, j) for j in run[:-1]] + [score_now]
    best, streak = None, 0
    for x in scores:
        if x is None:
            continue
        if best is None or x > best + config.MIN_SCORE_GAIN:
            best, streak = x, 0
        else:
            streak += 1
    if streak >= config.NO_GAIN_STOP or len(run) >= config.MAX_AUTO_ATTEMPTS:
        return 0
    return config.MAX_AUTO_ATTEMPTS - len(run)


def fixes_tried(s: Session, job: Job) -> list[str]:
    """Texture tools already used in this run, so the QA agent does not repeat one."""
    out = []
    for j in chain(s, job):
        if j.kind == "retexture":
            out.append("retexture")
        elif j.kind == "edit" and j.edit_json:
            op = json.loads(j.edit_json).get("op")
            if op:
                out.append(op)
    return out


def gather_evidence(s: Session, p: Product, job: Job, rep: TrueSizeReport) -> qa_agent.Evidence:
    metrics = json.loads(job.metrics_json or "{}")
    views = [x.view for x in own_photos(s, p.id, job.variant_id) if x.view in config.SIDE_VIEWS + config.EXTRA_VIEWS]
    ratio = None
    if rep.stated_mm and rep.wl_error is not None:
        L, W, H = rep.stated_mm
        ratio = {"width_to_length": round(W / L * (1 + rep.wl_error), 3),
                 "height_to_length": round(H / L * (1 + rep.hl_error), 3),
                 "stated_width_to_length": round(W / L, 3), "stated_height_to_length": round(H / L, 3)}
    return qa_agent.Evidence(
        stated_mm=rep.stated_mm, generated_ratio=ratio, wl_error=rep.wl_error, hl_error=rep.hl_error,
        tolerance=config.RATIO_TOLERANCE, iou=metrics.get("iou") or {},
        iou_before_size_fit=metrics.get("iou_before_size_fit") or {}, iou_mirrored=metrics.get("iou_mirrored") or {},
        pose=metrics.get("pose") or {}, mean_iou=mean_iou(metrics), min_iou=config.VERIFIED_MIN_IOU, views=views,
        attempt=job.auto_attempt + 1, regenerations_left=0,
        settings=job_settings(job), mesh=metrics.get("mesh") or {}, colour=metrics.get("colour") or {},
        fixes_tried=fixes_tried(s, job), simulated=bool(metrics.get("simulated")),
        title=p.title or "", description=p.description or "")


def photo_render_pairs(job: Job) -> dict:
    """Each seller photo (cut-out) beside the render from the same viewpoint, for GPT to look at."""
    d = f"{storage.product_dir(job.product_id)}/jobs/{job.id}"
    out = {}
    for v in config.SIDE_VIEWS + config.EXTRA_VIEWS:
        cut, ren = storage.abs_path(f"{d}/cutouts/{v}.png"), storage.abs_path(f"{d}/renders/{v}.jpg")
        if not cut.exists():
            continue
        try:
            pair = qa_agent.pair_image(Image.open(cut), Image.open(ren) if ren.exists() else None)
        except Exception:
            pair = None  # an unreadable image only means GPT sees one view fewer
        if pair is not None:
            out[v] = pair
    return out


WHO = {"gpt": "GPT", "mock": "Mock agent", "rules": "Code rule"}


def finish_result(s: Session, job: Job):
    """Called once the worker's files are stored: true size, then the QA agent chooses the next step
    (docs/02, section 5.2). Publishing to buyers always stays the seller's click."""
    if job.kind in ("retexture", "codex_edit", "rerun_prepared") and json.loads(job.edit_json or "{}").get("by") == "seller":
        from . import refine  # a change the seller asked for in the chat: checked against its starting version
        refine.finish_seller_job(s, job)
        return
    p = s.get(Product, job.product_id)
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    tag = f"{v.name}: " if v else ""
    target = v or p  # whose status and badge this job decides
    job.state = "scaling"; s.add(job); s.commit()
    try:
        rep = build_model(s, p, job)
    except Exception as e:  # a broken file from the generator must not leave the job stuck
        s.rollback()
        fail(s, job, f"The generated model could not be processed: {e}")
        return
    metrics = json.loads(job.metrics_json or "{}")
    iou = mean_iou(metrics)
    log(s, "pipeline", f"{tag}True-size check", p.id, job.id, wl_error=rep.wl_error, hl_error=rep.hl_error,
        within_tolerance=rep.within_tolerance, final_mm=rep.final_mm, mean_iou=iou,
        colour_gain=rep.colour_gain)
    job.state = "qa"; s.add(job); s.commit()

    if "colour" not in metrics:  # the worker measures outlines; the backend measures colours
        colour = versions.colour_scores(s, p, job)
        if colour:
            metrics["colour"] = colour
            job.metrics_json = json.dumps(metrics)
            s.add(job); s.commit()
    ev = gather_evidence(s, p, job, rep)
    ev.regenerations_left = attempts_left(s, job, qa_agent.score(ev))
    d = qa_agent.decide(ev, photo_render_pairs(job) if config.AGENT_MODE == "live" else None)
    if d.note:
        log(s, "qa_agent", f"{tag}GPT was not used for this check: {d.note}", p.id, job.id)
    report = QAReport(job_id=job.id, product_id=p.id, variant_id=job.variant_id, wl_error=rep.wl_error, hl_error=rep.hl_error, mean_iou=iou,
                      reason=d.reason, source=d.source, score=qa_agent.score(ev), summary=qa_summary(rep, iou, target.badge))
    detail = {"tool": d.tool, "reason": d.reason, "decided_by": WHO[d.source], "attempt": ev.attempt,
              "mean_iou": iou, "wl_error": rep.wl_error, "hl_error": rep.hl_error}
    if d.missing_parts:
        detail["missing_parts"] = d.missing_parts
        report.action_json = json.dumps({"missing_parts": d.missing_parts})

    if d.tool == "regenerate":
        report.decision = "regenerate"
        job.state, job.progress = "ready", 100
        s.add(report); s.add(job)
        log(s, "qa_agent", f"{tag}Regenerate: {d.reason}", p.id, job.id, tokens=d.tokens, settings=d.settings, **detail)
        s.commit()
        create_job(s, p, settings=d.settings, auto_attempt=job.auto_attempt + 1, variant=v)
        return

    if d.tool == "retexture":
        report.decision = "retexture"
        job.state, job.progress = "ready", 100
        s.add(report); s.add(job)
        log(s, "qa_agent", f"{tag}Repaint the surface: {d.reason}", p.id, job.id, tokens=d.tokens, **detail)
        s.commit()
        create_job(s, p, auto_attempt=job.auto_attempt + 1, variant=v, kind="retexture", parent=job,
                   edit_info={"op": "retexture", "by": "qa_agent"})
        return

    if d.tool in ("project_photos", "tint_region"):
        report.decision = d.tool
        s.add(report); s.commit()
        log(s, "qa_agent", f"{tag}{'Copy detail from the photos' if d.tool == 'project_photos' else 'Fix one colour'}: "
            f"{d.reason}", p.id, job.id, tokens=d.tokens, views=d.views, view=d.view, region=d.region, **detail)
        s.commit()
        res = versions.qa_texture_fix(s, p, job, d.tool, views=d.views, view=d.view, region=d.region, colour=d.colour)
        if res.ok:
            job.state, job.progress = "ready", 100
            s.add(job)
            log(s, "pipeline", f"{tag}Texture fixed, shape kept: {res.note}", p.id, res.job.id,
                check=res.verdict.measured if res.verdict else None)
            s.commit()
            finish_result(s, res.job)  # the new version is checked like any result; the best one is kept
            return
        log(s, "pipeline", f"{tag}Texture fix not kept: {res.note}", p.id, job.id,
            check=res.verdict.measured if res.verdict else None)
        s.commit()
        d = qa_agent.Decision("publish", "The texture fix did not match the photos better, so the model is kept as it was.",
                              source="rules")
        detail.update(tool="publish", reason=d.reason)

    if d.tool == "request_retake":
        report.decision = "retake"
        report.action_json = json.dumps({"view": d.view, "instruction": d.instruction})
        job.state, job.progress = "needs_retake", 100
        target.status = "needs_action"
        s.add(report); s.add(job); s.add(target)
        log(s, "qa_agent", f"{tag}Retake the {d.view} photo: {d.reason}", p.id, job.id, tokens=d.tokens,
            view=d.view, instruction=d.instruction, **detail)
        s.commit()
        return

    if d.tool == "flag_listing":
        report.decision = "flag"
        report.action_json = json.dumps({"reason": d.reason})
        job.state, job.progress = "ready", 100
        target.status = "needs_action"
        s.add(report); s.add(job); s.add(target)
        log(s, "qa_agent", f"{tag}Check the stated size: {d.reason}", p.id, job.id, tokens=d.tokens, **detail)
        s.commit()
        return

    # publish: keep the best attempt of this run, then hand over to the seller for review
    report.decision = "publish"
    job.state, job.progress = "ready", 100
    s.add(report); s.add(job)
    log(s, "qa_agent", f"{tag}Ready for review: {d.reason}", p.id, job.id, tokens=d.tokens, **detail)
    s.commit()
    keep_best_attempt(s, p, job)
    # the product's own model and each colour wait for the seller's publish click (docs/02, section 5.2)
    target.status = "review"
    s.add(target)
    log(s, "pipeline", f"{tag}Badge set by rule: {target.badge}", p.id, job.id)
    s.commit()


def keep_best_attempt(s: Session, p: Product, job: Job):
    """After automatic regenerations, show the attempt that scored best, not simply the last one."""
    run = chain(s, job)
    if len(run) < 2:
        return
    scores = {}
    for j in run:
        r = s.exec(select(QAReport).where(QAReport.job_id == j.id).order_by(col(QAReport.id).desc())).first()
        if r and r.score is not None and j.raw_path and storage.abs_path(j.raw_path).exists():
            scores[j.id] = r.score
    if not scores:
        return
    best_id = max(scores, key=lambda k: (scores[k], k))
    which = [j.id for j in run].index(best_id) + 1
    if best_id != job.id:
        best = s.get(Job, best_id)
        rep = build_model(s, p, best)
        iou = mean_iou(json.loads(best.metrics_json or "{}"))
        v = s.get(Variant, best.variant_id) if best.variant_id else None
        s.add(QAReport(job_id=best.id, product_id=p.id, variant_id=best.variant_id, wl_error=rep.wl_error, hl_error=rep.hl_error, mean_iou=iou,
                       decision="publish", score=scores[best_id], source="rules",
                       reason="An earlier attempt scored better and was kept.", summary=qa_summary(rep, iou, (v or p).badge)))
    log(s, "pipeline", f"Kept attempt {which} of {len(run)}: it scored best", p.id, best_id, scores=scores)
