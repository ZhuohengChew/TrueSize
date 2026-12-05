"""End-to-end Pro pipeline: images -> COLMAP -> OpenMVS -> true-size GLB + report."""
from __future__ import annotations

import json
import re
import shutil
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from . import tools
from .board import BoardSpec
from .colmap_io import count_registered_images, read_text_model
from .frames import prepare_images
from .mesh_post import isolate_object, load_mesh, measure, smooth_seam_safe, to_ar_glb
from .scale import detect_in_views, solve_scale

OUTPUTS = tools.ROOT / "outputs"


class Scan:
    """spec=None -> no-board mode (floor plane + optional reference length)."""

    def __init__(self, name: str, src: Path, spec: BoardSpec | None, max_side: int = 2000,
                 resolution_level: int = 1, refine: bool = False, keep_work: bool = True,
                 start: float | None = None, end: float | None = None,
                 ref_mm: float | None = None, ref_dim: str = "length",
                 mvs_views: int = 5, mesh_smooth: int = 2, post_smooth: int = 0,
                 target_frames: int = 70):
        self.name, self.src, self.spec = name, src, spec
        self.max_side, self.resolution_level, self.refine = max_side, resolution_level, refine
        self.keep_work, self.start, self.end = keep_work, start, end
        self.ref_mm, self.ref_dim = ref_mm, ref_dim
        self.mvs_views, self.mesh_smooth, self.post_smooth = mvs_views, mesh_smooth, post_smooth
        self.target_frames = target_frames
        self.out = OUTPUTS / name
        self.work = self.out / "work"
        self.log = self.out / "logs" / "pipeline.log"
        self.timings: dict[str, float] = {}
        self.report: dict = {"name": name, "input": str(src),
                             "mode": "board" if spec else "no_board",
                             "board": asdict(spec) if spec else None,
                             "video_trim_s": [start, end] if (start or end) else None}

    # ---------- helpers ----------
    def _step(self, key: str, fn):
        print(f"[{self.name}] {key} ...", flush=True)
        t0 = time.time()
        res = fn()
        self.timings[key] = round(time.time() - t0, 1)
        print(f"[{self.name}] {key} done in {self.timings[key]}s", flush=True)
        return res

    def _colmap(self, sub: str, *args):
        return tools.run([tools.colmap(), sub, *args], self.log)

    def _gpu_flags(self, sub: str, kind: str) -> list[str]:
        names = {"extract": ["FeatureExtraction.use_gpu", "SiftExtraction.use_gpu"],
                 "match": ["FeatureMatching.use_gpu", "SiftMatching.use_gpu"]}[kind]
        f = tools.pick_flag(tools.colmap(), names, sub)
        return [f"--{f}", "1"] if f else []

    # ---------- steps ----------
    def prepare(self):
        img_dir = self.work / "images"
        if img_dir.exists():
            shutil.rmtree(img_dir)
        stats = prepare_images(self.src, img_dir, max_side=self.max_side,
                               target_frames=self.target_frames, start=self.start, end=self.end)
        self.report["frames"] = stats
        return stats

    def sfm(self):
        db, img, sparse = self.work / "database.db", self.work / "images", self.work / "sparse"
        db.unlink(missing_ok=True)
        if sparse.exists():
            shutil.rmtree(sparse)
        sparse.mkdir(parents=True)
        single = "1" if self.report["frames"]["single_size"] else "0"
        maxsz = tools.pick_flag(tools.colmap(), ["FeatureExtraction.max_image_size",
                                                 "SiftExtraction.max_image_size"], "feature_extractor")
        extra = [f"--{maxsz}", str(self.max_side)] if maxsz else []
        self._colmap("feature_extractor", "--database_path", db, "--image_path", img,
                     "--ImageReader.camera_model", "SIMPLE_RADIAL",
                     "--ImageReader.single_camera", single,
                     *self._gpu_flags("feature_extractor", "extract"), *extra)
        n = self.report["frames"]["used_count"]
        if self.report["frames"]["input_kind"] == "video" and n > 120:
            self._colmap("sequential_matcher", "--database_path", db,
                         *self._gpu_flags("sequential_matcher", "match"))
        else:
            self._colmap("exhaustive_matcher", "--database_path", db,
                         *self._gpu_flags("exhaustive_matcher", "match"))
        self._colmap("mapper", "--database_path", db, "--image_path", img,
                     "--output_path", sparse)
        models = [p for p in sparse.iterdir() if p.is_dir()]
        if not models:
            raise RuntimeError("COLMAP could not reconstruct the cameras. Photos need more "
                               "overlap / texture; keep the board visible in every shot.")
        best = max(models, key=count_registered_images)
        reg = count_registered_images(best)
        self.report["sfm"] = {"registered_images": reg, "total_images": n,
                              "models_found": len(models)}
        if reg < 0.5 * n:
            print(f"  WARNING: only {reg}/{n} images registered", flush=True)
        return best

    def undistort(self, model: Path):
        dense = self.work / "dense"
        if dense.exists():
            shutil.rmtree(dense)
        self._colmap("image_undistorter", "--image_path", self.work / "images",
                     "--input_path", model, "--output_path", dense, "--output_type", "COLMAP",
                     "--max_image_size", str(self.max_side))
        # text copy next to the binary model: read by us and by OpenMVS InterfaceCOLMAP
        self._colmap("model_converter", "--input_path", dense / "sparse",
                     "--output_path", dense / "sparse", "--output_type", "TXT")
        return dense

    def scale(self, dense: Path):
        views = read_text_model(dense / "sparse")
        obs = detect_in_views(views, dense / "images", self.spec)
        res = solve_scale(views, obs, self.spec)
        self.report["scale"] = {
            "mm_per_unit": round(res.scale_mm_per_unit, 4),
            "board_fit_rms_mm": round(res.rms_mm, 3),
            "board_corners_used": res.corners_used,
            "images_with_board": res.images_with_board,
            "flipped": res.flipped,
        }
        np.savetxt(self.out / "to_board_mm.txt", res.matrix)
        return res

    def mvs(self, dense: Path) -> Path:
        # Flags verified against OpenMVS v2.4.0 (its --help goes to a log file, not stdout).
        om = tools.openmvs
        run = lambda exe, *a: tools.run([om(exe), *a], self.log, cwd=dense)
        run("InterfaceCOLMAP", "-i", ".", "-o", "scene.mvs", "--image-folder", "images")
        run("DensifyPointCloud", "-i", "scene.mvs", "-o", "scene_dense.mvs",
            "--resolution-level", str(self.resolution_level),
            "--max-resolution", str(max(self.max_side, 640)),
            "--number-views", str(self.mvs_views))
        pc = ["-p", "scene_dense.ply"] if (dense / "scene_dense.ply").exists() else []
        run("ReconstructMesh", "-i", "scene_dense.mvs", *pc, "-o", "scene_mesh.mvs",
            "--smooth", str(self.mesh_smooth))
        mesh_file = "scene_mesh.ply"
        if self.refine:
            # photometric refinement pulls guessed (texture-poor) areas onto the photos;
            # a higher regularity weight keeps plain plastic surfaces smooth
            run("RefineMesh", "-i", "scene_dense.mvs", "-m", mesh_file, "-o", "scene_refine.mvs",
                "--resolution-level", str(max(self.resolution_level, 1)),
                "--regularity-weight", "0.35", "--max-views", "8")
            mesh_file = "scene_refine.ply"
        faces = ply_face_count(dense / mesh_file)
        decimate = min(1.0, 600_000 / faces) if faces else 1.0  # keep GLB light for phones
        self.report["mesh_raw_faces"] = faces
        # Seam leveling is OFF: on dark products it creates saturated red/green/cyan blotches
        # (seen on a black mouse) and it also crashed OpenMVS 2.4.0 on Windows. Off = colours
        # stay exactly as photographed, at the cost of faint seams between photo patches.
        run("TextureMesh", "-i", "scene_dense.mvs", "-m", mesh_file, "-o", "scene_textured.mvs",
            "--export-type", "obj", "--decimate", f"{decimate:.4f}", "--max-texture-size", "4096",
            "--global-seam-leveling", "0", "--local-seam-leveling", "0")
        self.report["texture_seam_leveling"] = False
        objs = sorted(dense.glob("scene_textured*.obj"), key=lambda p: p.stat().st_mtime)
        if not objs:
            raise RuntimeError("OpenMVS TextureMesh produced no OBJ; see logs/pipeline.log")
        return objs[-1]

    def finish(self, mesh_path: Path, scale_res) -> dict:
        raw = load_mesh(mesh_path)
        raw.apply_transform(scale_res.matrix)
        bx, by = scale_res.board_extent(self.spec)
        obj = smooth_seam_safe(isolate_object(raw, bx, by), self.post_smooth)
        dims = measure(obj, len(raw.faces))
        glb = to_ar_glb(obj, self.out / "model.glb")
        self.report["dimensions_mm"] = {k: round(v, 1) for k, v in asdict(dims).items()
                                        if k.endswith("_mm")}
        self.report["mesh"] = {"faces_total": dims.faces_total, "faces_kept": dims.faces_kept,
                               "glb": glb.name, "glb_mb": round(glb.stat().st_size / 1e6, 2)}
        return self.report["dimensions_mm"]

    def finish_noboard(self, mesh_path: Path, dense: Path) -> dict:
        """Floor plane + camera-target isolation; mm scale from a reference length if given."""
        from .floor import estimate_floor
        views = read_text_model(dense / "sparse")
        raw = load_mesh(mesh_path)
        # fit the floor on the mesh itself (OpenMVS dense PLY has per-point view lists that
        # trimesh cannot parse); the table surface dominates the mesh around the product
        ff = estimate_floor(views, np.asarray(raw.vertices, dtype=np.float64))
        raw.apply_transform(ff.matrix)
        d = ff.camera_distance
        r = 0.45 * d  # search region around the orbit target
        tx, ty = ff.target[:2]
        obj = isolate_object(raw, (tx - r, tx + r), (ty - r, ty + r),
                             floor_cut_mm=0.006 * d, region_margin=0.0, merge_tol=0.03 * d)
        obj = smooth_seam_safe(obj, self.post_smooth)
        du = measure(obj, len(raw.faces))  # reconstruction units
        units = {"length": du.length_mm, "width": du.width_mm, "height": du.height_mm}
        self.report["floor"] = {"inlier_ratio": round(ff.inlier_ratio, 3),
                                "camera_distance_units": round(d, 4)}
        self.report["proportions"] = {"width_over_length": round(du.width_mm / du.length_mm, 4),
                                      "height_over_length": round(du.height_mm / du.length_mm, 4)}
        if self.ref_mm:
            k = self.ref_mm / units[self.ref_dim]
            self.report["scale"] = {"source": f"reference {self.ref_dim} = {self.ref_mm} mm",
                                    "mm_per_unit": round(k, 4)}
        else:  # no scale source: export with length = 100 mm so the model is viewable
            k = 100.0 / du.length_mm
            self.report["scale"] = {"source": "none (relative only; length shown as 100 mm)",
                                    "mm_per_unit": None}
        obj.apply_scale(k)
        dims = measure(obj, len(raw.faces))
        glb = to_ar_glb(obj, self.out / "model.glb")
        self.report["dimensions_mm"] = {k2: round(v, 1) for k2, v in asdict(dims).items()
                                        if k2.endswith("_mm")}
        self.report["scaled"] = bool(self.ref_mm)
        self.report["mesh"] = {"faces_total": dims.faces_total, "faces_kept": dims.faces_kept,
                               "glb": glb.name, "glb_mb": round(glb.stat().st_size / 1e6, 2)}
        np.savetxt(self.out / "to_floor_units.txt", ff.matrix)
        return self.report["dimensions_mm"]

    def rerun_finish(self) -> dict:
        """Redo only crop/measure/export from a previous run's saved mesh and scale."""
        from .scale import ScaleResult
        prev = json.loads((self.out / "report.json").read_text())
        keep = {k: v for k, v in self.report.items() if k in ("mode", "board")}
        self.report.update(prev)
        self.report.update(keep)
        objs = sorted((self.work / "dense").glob("scene_textured*.obj"))
        if self.spec is None:
            dims = self._step("6_isolate_measure_export",
                              lambda: self.finish_noboard(objs[-1], self.work / "dense"))
        else:
            sres = ScaleResult(np.loadtxt(self.out / "to_board_mm.txt"), 0, 0, 0, 0,
                               flipped=bool(self.report["scale"].get("flipped", False)))
            dims = self._step("6_isolate_measure_export", lambda: self.finish(objs[-1], sres))
        self.report["status"] = "ok"
        self.report.pop("error", None)
        (self.out / "report.json").write_text(json.dumps(self.report, indent=2))
        update_index()
        return dims

    # ---------- run ----------
    def run(self) -> dict:
        self.out.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        try:
            self._step("1_prepare_images", self.prepare)
            model = self._step("2_colmap_sfm", self.sfm)
            dense = self._step("3_undistort", lambda: self.undistort(model))
            if self.spec is not None:
                sres = self._step("4_true_scale", lambda: self.scale(dense))
            mesh = self._step("5_openmvs_mesh_texture", lambda: self.mvs(dense))
            if self.spec is not None:
                dims = self._step("6_isolate_measure_export", lambda: self.finish(mesh, sres))
            else:
                dims = self._step("6_isolate_measure_export",
                                  lambda: self.finish_noboard(mesh, dense))
            self.report["status"] = "ok"
            print(f"[{self.name}] DIMENSIONS (mm): L {dims['length_mm']}  W {dims['width_mm']}"
                  f"  H {dims['height_mm']}", flush=True)
        except Exception as e:
            self.report["status"] = "failed"
            self.report["error"] = str(e)
            print(f"[{self.name}] FAILED: {e}", flush=True)
        finally:
            self.timings["total"] = round(time.time() - t0, 1)
            self.report["timings_s"] = self.timings
            (self.out / "report.json").write_text(json.dumps(self.report, indent=2))
            update_index()
            if not self.keep_work and self.report.get("status") == "ok":
                shutil.rmtree(self.work, ignore_errors=True)
        return self.report


def update_index() -> None:
    """outputs/index.json lists every scan for the web viewer."""
    items = []
    for rep in sorted(OUTPUTS.glob("*/report.json")):
        try:
            r = json.loads(rep.read_text())
        except Exception:
            continue
        items.append({"name": r.get("name"), "status": r.get("status"),
                      "dimensions_mm": r.get("dimensions_mm"),
                      "glb": f"{rep.parent.name}/model.glb" if r.get("status") == "ok" else None,
                      "scale": r.get("scale"), "timings_s": r.get("timings_s")})
    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / "index.json").write_text(json.dumps(items, indent=2))


def ply_face_count(path: Path) -> int:
    """Read 'element face N' from a PLY header (ASCII or binary)."""
    try:
        with path.open("rb") as f:
            for _ in range(50):
                ln = f.readline().decode("ascii", "ignore").strip()
                if ln.startswith("element face"):
                    return int(ln.split()[-1])
                if ln == "end_header":
                    break
    except OSError:
        pass
    return 0


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", s).strip("_") or "scan"
