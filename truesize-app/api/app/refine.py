"""The refine chat (docs/04, phase 3b): one seller message -> the refine agent's tool -> a new, checked version.

Route A edits and texture tools run here in seconds. Worker routes (retexture, codex_edit, rerun_prepared) queue a
Colab job; its result comes back through jobs.finish_result and is checked against the version it started from.
Every change sends the listing back to review: a changed model needs the seller's publish click.
"""
import json
import re

from sqlmodel import Session, col, select

from . import config, jobs, scan, storage, versions
from .agents import refine_agent
from .geometry import edit_ops as E, scoring, texture_ops as X
from .models import Job, ModelAsset, Product, QAReport, RefineTurn, Variant

AGENT = "refine_agent"
OP_TEXT = {
    "generate": "Generated from your photos", "retexture": "Surface painted again", "codex_edit": "Changed by Codex",
    "rerun_prepared": "Rebuilt from a sharpened photo", "scale_region": "Part resized", "move_region": "Part moved",
    "flatten": "Flattened", "smooth_region": "Smoothed", "delete_region": "Part deleted", "fill_holes": "Holes closed",
    "remove_floaters": "Loose pieces removed", "add_primitive": "Part added", "tint_region": "Colour changed",
    "project_photos": "Detail copied from your photos", "scan": "From your 3D scan",
}


# A 3D scan is the real product: repainting it from the photos or rebuilding it from them would throw that away.
SCAN_BLOCKED = {"retexture", "rerun_prepared"}
SCAN_REPLY = ("This model is a scan of the real product, so I won't repaint it or rebuild it from the photos. "
              "I can turn it or fix one part.")


def target_of(s: Session, p: Product, variant_id: int | None):
    return s.get(Variant, variant_id) if variant_id else p


def current_job(s: Session, p: Product, variant_id: int | None) -> Job | None:
    m = jobs.model_of(s, p.id, variant_id)
    return s.get(Job, m.job_id) if m and m.job_id else None


def say(s: Session, p: Product, variant_id, role: str, text: str, point=None, job_id=None, images=None) -> RefineTurn:
    t = RefineTurn(product_id=p.id, variant_id=variant_id, role=role, text=text[:1200],
                   point_json=json.dumps(point) if point else None, job_id=job_id,
                   images_json=json.dumps(images) if images else None)
    s.add(t); s.commit(); s.refresh(t)
    return t


def history(s: Session, p: Product, variant_id) -> list[RefineTurn]:
    return s.exec(select(RefineTurn).where(RefineTurn.product_id == p.id, jobs.same_variant(RefineTurn.variant_id, variant_id))
                  .order_by(col(RefineTurn.id))).all()


_STATUS_TEXT = [  # said by the status line under the bubble (working, ready, on your listing), not in the words
    re.compile(r"\s*I will tell you when the new version is ready[^.]*\.(\s*Your listing stays as it is\.)?"),
    re.compile(r"\s*Nothing on your listing changes until you open Before and after and click Keep this change\."),
    re.compile(r"\n\nReady[^\n]*"),
]


def _plain(text: str) -> str:
    for rx in _STATUS_TEXT:
        text = rx.sub("", text)
    return text.replace(": the new version is ready.", ".").strip()


def shown_turns(turns: list[RefineTurn]) -> list[dict]:
    """The chat as the seller sees it (for the demo): one bubble per change, in the seller's order.
    - A change's later bubbles (older chats stored "the new version is ready" apart) fold into the first one.
    - "Showing the version ... again" notes are left out: the version's own bubble says it is on the listing.
    - Sentences about the version's state are left out: the page shows that state under the bubble."""
    out, first = [], {}
    for t in turns:
        if t.role == "agent" and t.text.startswith("Showing the version"):
            continue
        d = {"id": t.id, "role": t.role, "text": _plain(t.text) if t.role == "agent" else t.text, "job_id": t.job_id,
             "point_json": t.point_json, "images_json": t.images_json, "at": t.at}
        f = first.get(t.job_id) if t.role == "agent" and t.job_id else None
        if f is not None:
            if d["text"] and d["text"] not in f["text"] and "the new version is ready" not in t.text:
                f["text"] = f"{f['text']}\n\n{d['text']}".strip()
            continue
        if t.role == "agent" and t.job_id:
            first[t.job_id] = d
        if d["text"]:
            out.append(d)
    return out


def tried_for_request(s: Session, turns: list[RefineTurn], current: Job | None = None) -> list[str]:
    """Tools tried for the seller's current request: the last three agent turns that made a version since the
    seller last kept one. A kept version (the current one or one it was built from) ends the earlier request
    (a kept Codex leg recolour blocked a new Codex request about the leg angle)."""
    kept = set()
    j = current
    while j is not None:
        kept.add(j.id)
        j = s.get(Job, j.parent_job_id) if j.parent_job_id else None
    out = []
    for t in [x for x in turns if x.role == "agent" and x.job_id]:
        if t.job_id in kept:
            out = []
            continue
        j = s.get(Job, t.job_id)
        if j and j.state != "failed":  # a job that crashed (a Colab or upload error) tried nothing: it may run again
            out.append(j.kind if j.kind != "edit" else json.loads(j.edit_json or "{}").get("op", "edit"))
    return out[-3:]


def label(job: Job) -> str:
    info = json.loads(job.edit_json or "{}")
    if job.kind == "generate" and job.auto_attempt:
        return f"Quality check retry {job.auto_attempt}"
    return OP_TEXT.get(info.get("op") or job.kind, job.kind)


def keep_version(s: Session, p: Product, job: Job, why: str):
    """Show this version to the seller: build it, record the check, send the listing back to review."""
    target = target_of(s, p, job.variant_id)
    if not job.variant_id and scan.scan_of(job, s):  # an edit of a 3D scan: the scan's size check, not the QA score
        job.state, job.progress = "ready", 100
        if p.status == "live":
            p.status = "review"  # a changed model needs the seller's publish click
        s.add(job); s.add(p); s.commit()
        scan.settle(s, p, job, f"New version shown: {label(job)}")
        return
    rep = jobs.build_model(s, p, job)
    iou = jobs.mean_iou(versions.metrics(job))
    ev = jobs.gather_evidence(s, p, job, rep)
    s.add(QAReport(job_id=job.id, product_id=p.id, variant_id=job.variant_id, wl_error=rep.wl_error,
                   hl_error=rep.hl_error, mean_iou=iou, decision="review", source="rules", score=jobs.qa_agent.score(ev),
                   reason=why, summary=jobs.qa_summary(rep, iou, target.badge)))
    job.state, job.progress = "ready", 100
    target.status = "review"  # a changed model goes back to review and needs the seller's publish
    s.add(job); s.add(target)
    jobs.log(s, "pipeline", f"{jobs.who(s, job)}New version shown: {label(job)}", p.id, job.id, badge=target.badge)
    s.commit()


PROPOSED = " Nothing on your listing changes until you open Before and after and click Keep this change."
WAITING = " I will tell you when the new version is ready to compare. Your listing stays as it is."


def settle_turn(s: Session, job: Job, outcome: str):
    """A Colab job from the chat ended: finish the bubble that started it instead of adding a new one ( two
    bubbles per change, both with a button, read as two changes)."""
    t = s.exec(select(RefineTurn).where(RefineTurn.job_id == job.id, RefineTurn.role == "agent")
               .order_by(col(RefineTurn.id))).first()
    if t is None:
        p = s.get(Product, job.product_id)
        say(s, p, job.variant_id, "agent", outcome, job_id=job.id)
        return
    t.text = (t.text.replace(WAITING, "").rstrip() + "\n\n" + outcome)[:1200]
    s.add(t); s.commit()


def restore_status(s: Session, p: Product, job: Job):
    """A Colab job from the chat set the listing to "generating" while it ran; give it back its earlier status.
    A proposal never changes the listing by itself (the seller decides, not the agent)."""
    target = target_of(s, p, job.variant_id)
    before = json.loads(job.edit_json or "{}").get("status_before")
    if target.status == "generating":
        target.status = before or ("review" if jobs.model_of(s, p.id, job.variant_id) else "needs_action")
        s.add(target)


def finish_seller_job(s: Session, job: Job):
    """A worker job the seller asked for in the chat. Its result is a proposal: offered only if it matches the
    photos at least as well as the version it started from (outline match per view, at most 1 point lower)."""
    p = s.get(Product, job.product_id)
    parent = s.get(Job, job.parent_job_id) if job.parent_job_id else None
    before = (versions.metrics(parent).get("iou") or {}) if parent else {}
    after = versions.metrics(job).get("iou") or {}
    drops = {v: before[v] - after.get(v, 0) for v in before if v in config.SIDE_VIEWS}
    worst = max(drops, key=drops.get) if drops else None
    job.state, job.progress = "ready", 100
    s.add(job)
    restore_status(s, p, job)
    if worst and drops[worst] > 0.01:
        why = (f"The new version matches your {worst} photo {drops[worst] * 100:.1f} points worse, so I am not "
               f"offering it. Your listing is unchanged.")
        job.edit_json = json.dumps({**json.loads(job.edit_json or "{}"), "offered": False})
        s.add(job)
        jobs.log(s, "pipeline", f"{jobs.who(s, job)}{label(job)}: not offered. {why}", p.id, job.id, drops=drops)
        s.commit()
        settle_turn(s, job, f"Not offered: {why}")
        return
    jobs.log(s, "pipeline", f"{jobs.who(s, job)}{label(job)}: ready to compare", p.id, job.id)
    s.commit()
    settle_turn(s, job, f"Ready ({label(job)}).{PROPOSED}")


def _region(mesh, frame: E.Frame, point, radius_mm):
    return E.region_at(mesh, frame.point(point), frame.mm_to_raw(radius_mm))


def local_edit(s: Session, p: Product, job: Job, plan: refine_agent.Plan, point, scale=1.0):
    """Run a route A operation or a texture tool on the current version. Returns (edit, info)."""
    mesh = versions.load_raw(job)
    F = versions.frame(s, p, job, mesh)
    a = plan.params
    reg = _region(mesh, F, point, a.get("radius_mm", refine_agent.DEFAULT_RADIUS_MM)) if point else None
    t = plan.tool
    if t == "move_region":
        e = E.move_region(mesh, reg, reg.normal * F.mm_to_raw(a["mm"] * scale, reg.normal))
    elif t == "scale_region":
        e = E.scale_region(mesh, reg, "normal", F.mm_to_raw(a["mm"] * scale, reg.normal))
    elif t == "flatten":
        if a.get("plane") == "fit" and reg is not None:
            e = E.flatten(mesh, reg, "fit")
        else:
            e = E.flatten(mesh, E.bottom_region(mesh, F.mm_to_raw(3.0, [0, 1, 0])), "bottom")
    elif t == "smooth_region":
        e = E.smooth_region(mesh, reg)
    elif t == "delete_region":
        e = E.delete_region(mesh, reg)
    elif t == "fill_holes":
        e = E.fill_holes(mesh)
    elif t == "remove_floaters":
        e = E.remove_floaters(mesh)
    elif t == "add_primitive":
        e = E.add_primitive(mesh, reg, a["kind"], F.mm_to_raw(a["size_mm"]), F.mm_to_raw(a["depth_mm"], reg.normal))
    elif t == "tint_region":
        colour = a.get("colour")
        if a.get("from_photo"):
            m = versions.metrics(job)
            colour = X.photo_colour_of_faces(mesh, reg.faces(mesh), versions.cutouts(job), m.get("pose") or {},
                                             versions.stated_of(s, p, job))
            if colour is None:
                return None, "Your photos do not show that spot clearly enough to take its colour from them."
        e = E.tint_region(mesh, reg, colour=colour, factor=a.get("factor") if colour is None else None)
    elif t == "project_photos":
        m = versions.metrics(job)
        cut = versions.cutouts(job)
        poses, ious = m.get("pose") or {}, m.get("iou") or {}
        if not poses:
            sc = scoring.score_points(scoring.sample(mesh), cut, versions.stated_of(s, p, job))
            poses, ious = sc.pose, sc.iou
        e = X.project_photos(mesh, cut, poses, ious, versions.stated_of(s, p, job), views=a.get("views"),
                             region_faces=reg.faces(mesh) if reg is not None else None)
    else:
        return None, f"Unknown operation {t}"
    return (e, mesh), None


LIBRARY_SIZE = 8


def codex_library(s: Session, p: Product) -> list[dict]:
    """Codex scripts that worked on other products: the job ended ready, its result was offered to the seller (it did
    not score worse than the version it started from), and the script is on disk. Newest first. A new Codex job gets
    them with their cases, so the same kind of fix on another product starts from a script that already worked."""
    out = []
    for j in s.exec(select(Job).where(Job.kind == "codex_edit", Job.state == "ready", Job.product_id != p.id)
                    .order_by(col(Job.id).desc())):
        info = json.loads(j.edit_json or "{}")
        script = storage.abs_path(f"{versions.job_dir(j)}/script.py")
        if info.get("offered") is False or not script.exists():
            continue
        r = s.exec(select(QAReport).where(QAReport.job_id == j.id).order_by(col(QAReport.id).desc())).first()
        other = s.get(Product, j.product_id)
        out.append({"product": other.title if other else "", "seller_words": info.get("seller_words") or "",
                    "spec": info.get("spec") or {}, "score": r.score if r else None,
                    "script": script.read_text(errors="replace")[:8000]})
        if len(out) == LIBRARY_SIZE:
            break
    return out


def worker_job(s: Session, p: Product, job: Job, plan: refine_agent.Plan, message: str, point, turns) -> Job | None:
    v = s.get(Variant, job.variant_id) if job.variant_id else None
    info = {"op": plan.tool, "by": "seller", "seller_words": message,
            "status_before": target_of(s, p, job.variant_id).status}
    settings = None
    if plan.tool == "rerun_prepared":
        mesh = versions.load_raw(job)
        F = versions.frame(s, p, job, mesh)
        reg = _region(mesh, F, point, plan.params.get("radius_mm", 15.0))
        m = versions.metrics(job)
        cut = versions.cutouts(job)
        faces = reg.faces(mesh)
        view = X.best_view_of(mesh, faces, m.get("pose") or {}, cut)
        box = X.photo_box_of(mesh, faces, cut, m.get("pose") or {}, view, versions.stated_of(s, p, job)) if view else None
        if not box:
            return None
        info["prepare"] = {"view": view, "box": box}
        res = config.SHAPE_SETTINGS["octree_resolution"]
        settings = {**jobs.job_settings(job), "octree_resolution": min(res[2], jobs.job_settings(job)["octree_resolution"] + 40)}
    if plan.tool == "codex_edit":
        info["spec"] = plan.params.get("spec") or {}
        earlier = []
        for t in [x for x in turns if x.role == "agent" and x.job_id][-3:]:
            j = s.get(Job, t.job_id)
            if j and j.kind == "codex_edit":
                r = s.exec(select(QAReport).where(QAReport.job_id == j.id)).first()
                script = storage.abs_path(f"{versions.job_dir(j)}/script.py")
                earlier.append({"summary": t.text[:200], "score": r.score if r else None,
                                "script": script.read_text()[:4000] if script.exists() else None})
        info["history"] = earlier
        info["library"] = codex_library(s, p)
        info["chat"] = [{"role": t.role, "text": t.text[:300]} for t in turns[-6:]]
    if plan.tool == "codex_edit" and scan.scan_of(job, s):  # a scan needs no GPU: Codex runs on this computer
        from . import codex_local
        return codex_local.start(s, p, job, info)
    return jobs.create_job(s, p, settings=settings, variant=v, kind=plan.tool, parent=job, edit_info=info)


def run(s: Session, p: Product, variant_id: int | None, message: str, point=None, normal=None,
        radius_mm: float = refine_agent.DEFAULT_RADIUS_MM, has_detail_photo=False, images=None) -> dict:
    """images: storage paths of close-up photos sent with this message (GPT sees them in live mode)."""
    turns = history(s, p, variant_id)
    where = {"point": point, "normal": normal, "radius_mm": radius_mm} if point else None
    say(s, p, variant_id, "seller", message, where, images=images)
    job = current_job(s, p, variant_id)
    target = target_of(s, p, variant_id)

    def reply(text: str, tool="answer", ok=False, new_job: Job | None = None, check=None, source="rules", tokens=0):
        say(s, p, variant_id, "agent", text, job_id=new_job.id if new_job else None)
        jobs.log(s, AGENT, f"{jobs.who(s, new_job or job) if (new_job or job) else ''}{text}", p.id,
                 (new_job or job).id if (new_job or job) else None, tokens=tokens, tool=tool, decided_by=source,
                 seller_words=message[:300])
        s.commit()
        return {"reply": text, "tool": tool, "ok": ok, "job_id": new_job.id if new_job else None, "check": check}

    if job is None or not job.raw_path:
        return reply("There is no 3D model to change yet. Generate it first.")
    if target.status == "generating":
        return reply("A change is still running. Wait for it to finish, then tell me what else to fix.")

    m = versions.metrics(job)
    req = refine_agent.Request(
        message=message, point=point, normal=normal, radius_mm=radius_mm, has_detail_photo=has_detail_photo,
        title=p.title or "", description=p.description or "", stated_mm=list(versions.stated_of(s, p, job) or []) or None,
        finish=p.finish, views=[x.view for x in jobs.own_photos(s, p.id, variant_id)], iou=m.get("iou") or {},
        history=[{"role": t.role, "text": t.text} for t in turns[-6:]], tried=tried_for_request(s, turns, job),
        scan=bool(scan.scan_of(job, s)))
    final = None
    if point:
        raw = scoring.load_mesh(storage.abs_path(job.raw_path))
        final = raw.copy()
        final.apply_transform(versions.frame(s, p, job, raw).to_final)
        req.tapped_where = versions.tap_where(final.bounds, point, normal)
    images, images_in = [], images
    if refine_agent.base.live():
        images = [(f"{v} view: seller photo (left), current model (right)", im) for v, im in jobs.photo_render_pairs(job).items()]
        if final is not None:
            images.append((f"Where the seller tapped: the red circle ({req.tapped_where})",
                           versions.tap_picture(final, point, normal, radius_mm)))
        from PIL import Image
        for i, rel in enumerate(images_in or []):
            try:
                images.append((f"Close-up photo {i + 1} the seller sent with this message", Image.open(storage.abs_path(rel))))
            except OSError:
                pass
    plan = refine_agent.decide(req, images)
    if plan.note:
        jobs.log(s, AGENT, f"GPT was not used for this message: {plan.note}", p.id, job.id)

    if plan.tool in SCAN_BLOCKED and scan.scan_of(job, s):
        return reply(SCAN_REPLY, plan.tool)

    if plan.tool in ("ask", "answer", "request_photo"):
        return reply(plan.reply, plan.tool, source=plan.source, tokens=plan.tokens)

    if plan.tool in ("set_finish", "rotate"):
        from .routes.seller import rebuild
        if plan.tool == "set_finish":
            p.finish = plan.params["finish"]
        else:
            p.rotate_steps = (p.rotate_steps + plan.params["steps"]) % 4
        s.add(p); s.commit()
        rebuild(s, p, "Finish changed in the chat" if plan.tool == "set_finish" else "Turned in the chat")
        if p.status == "live":
            p.status = "review"
            s.add(p); s.commit()
        return reply(plan.reply, plan.tool, ok=True, source=plan.source, tokens=plan.tokens)

    if plan.tool in refine_agent.WORKER:
        new = worker_job(s, p, job, plan, message, point, turns)
        if new is None:
            return reply("I could not find that spot in your photos. Tap the part again, nearer its middle.", plan.tool)
        return reply(plan.reply + WAITING, plan.tool, ok=True, new_job=new,
                     source=plan.source, tokens=plan.tokens)

    # route A and the texture tools, in the backend; a move or resize that fails the check is tried once more at half
    for scale in ((1.0, 0.5) if plan.tool in ("move_region", "scale_region") else (1.0,)):
        made, err = local_edit(s, p, job, plan, point, scale)
        if err:
            return reply(err, plan.tool, source=plan.source, tokens=plan.tokens)
        edit, before = made
        ch = versions.change_between(before, edit.mesh, versions.frame(s, p, job, before).to_final)
        if not ch.visible():
            # a tap just off a recliner leg tinted 0.03% of the texture and was offered as a new version
            return reply("That change would not show on the model, so I did not make a new version. Tap the part "
                         "again, right on its surface, nearer its middle.", plan.tool, source=plan.source,
                         tokens=plan.tokens)
        info = {"op": plan.tool, "by": "seller", "seller_words": message, "params": plan.params, "scale": scale}
        res = versions.check_and_store(s, p, job, before, edit, info, auto_attempt=0)
        check = res.verdict.measured if res.verdict else None
        if res.ok:
            # a proposal: stored as a version, the listing keeps its model until the seller clicks Keep this change
            res.job.state, res.job.progress = "ready", 100
            s.add(res.job); s.commit()
            half = " I made it half as much: the full change no longer matched your photos." if scale < 1 else ""
            seen = (" That is small on a product this size, so look for the orange area." if ch.small() else "") + PROPOSED
            return reply(f"{plan.reply}{half} {ch.summary()}{seen}", plan.tool, ok=True, new_job=res.job,
                         check={**(check or {}), "change": ch.dict()}, source=plan.source, tokens=plan.tokens)
    return reply(f"I did not keep that change. {res.note}", plan.tool, check=check, source=plan.source, tokens=plan.tokens)


def versions_of(s: Session, p: Product, variant_id: int | None) -> list[dict]:
    current = jobs.model_of(s, p.id, variant_id)
    rows = s.exec(select(Job).where(Job.product_id == p.id, jobs.same_variant(Job.variant_id, variant_id),
                                    col(Job.raw_path).is_not(None)).order_by(col(Job.id))).all()
    out = []
    for j in rows:
        if j.state not in jobs.DONE or json.loads(j.edit_json or "{}").get("offered") is False:
            continue  # still running, or worse than its start: never something to compare or use
        r = s.exec(select(QAReport).where(QAReport.job_id == j.id).order_by(col(QAReport.id).desc())).first()
        info = json.loads(j.edit_json or "{}")
        out.append({"job_id": j.id, "kind": j.kind, "label": label(j), "by": info.get("by"),
                    "seller_words": info.get("seller_words"), "parent_job_id": j.parent_job_id,
                    "mean_iou": jobs.mean_iou(versions.metrics(j)), "score": r.score if r else None,
                    "current": bool(current and current.job_id == j.id), "created_at": j.created_at,
                    "renders": {v: storage.url(f"{versions.job_dir(j)}/renders/{v}.jpg") for v in config.SIDE_VIEWS
                                if storage.abs_path(f"{versions.job_dir(j)}/renders/{v}.jpg").exists()},
                    "script_url": storage.url(f"{versions.job_dir(j)}/script.py")
                    if storage.abs_path(f"{versions.job_dir(j)}/script.py").exists() else None})
    return out


def compare_json(s: Session, p: Product, job: Job) -> dict:
    out = versions.compare(s, p, job)
    for side in ("before", "after"):
        j = s.get(Job, out[side]["job_id"])
        out[side]["label"] = label(j)
        out[side]["mean_iou"] = jobs.mean_iou(versions.metrics(j))
    info = json.loads(job.edit_json or "{}")
    out["seller_words"] = info.get("seller_words")
    out["current_job_id"] = (current_job(s, p, job.variant_id) or job).id
    return out


def use_version(s: Session, p: Product, job: Job):
    keep_version(s, p, job, "Chosen by the seller.")
    say(s, p, job.variant_id, "agent", f"Showing the version \"{label(job)}\" again.", job_id=job.id)


def edits_in(s: Session, p: Product, variant_id: int | None = None) -> list[str]:
    """What the seller changed on the version buyers see, oldest first, for the badge sheet."""
    m = jobs.model_of(s, p.id, variant_id)
    job = s.get(Job, m.job_id) if m and m.job_id else None
    out = []
    while job is not None:
        info = json.loads(job.edit_json or "{}")
        if info.get("by") == "seller":
            out.append(label(job))
        job = s.get(Job, job.parent_job_id) if job.parent_job_id else None
    return out[::-1]
