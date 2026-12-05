"""TrueSize command line.

  python run.py check                      verify tools are installed
  python run.py make-board                 create the printable ChArUco board (A4)
  python run.py scan <photos-folder|video> --name mug [--board-width-mm 252.0]
  python run.py evaluate                   compare scans with ruler measurements (testcases.csv)
  python run.py serve                      open the 3D / AR viewer at http://localhost:8000
"""
from __future__ import annotations

import argparse
import csv
import functools
import http.server
import json
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from truesize import tools  # noqa: E402
from truesize.board import BoardSpec, make_printable  # noqa: E402

BOARD_JSON = ROOT / "board" / "board.json"


def load_spec(board_width_mm: float | None) -> BoardSpec:
    spec = BoardSpec.load(BOARD_JSON) if BOARD_JSON.exists() else BoardSpec()
    if board_width_mm:  # user measured the printed board: correct printer scaling
        k = board_width_mm / spec.width_mm
        spec.square_mm *= k
        spec.marker_mm *= k
    return spec


def cmd_check(_):
    ok = True
    for label, fn in [("COLMAP", tools.colmap)] + [
            (f"OpenMVS {e}", functools.partial(tools.openmvs, e)) for e in tools.OPENMVS_EXES]:
        try:
            print(f"  OK   {label:28s} {fn()}")
        except RuntimeError as e:
            ok = False
            print(f"  MISSING {label:25s} {e}")
    import shutil
    print(f"  {'OK  ' if shutil.which('ffmpeg') else 'MISSING'} ffmpeg (only for video input)")
    if ok:
        txt = tools.help_text(tools.colmap(), "feature_extractor")
        print("  COLMAP CUDA:", "available" if "use_gpu" in txt else "unknown")
    print("All required tools found." if ok else "Install the missing tools (see README.md).")


def cmd_make_board(_):
    spec = BoardSpec()
    BOARD_JSON.parent.mkdir(exist_ok=True)
    spec.save(BOARD_JSON)
    pdf = make_printable(spec, ROOT / "board" / "truesize_board_A4.pdf")
    print(f"Board saved: {pdf}\nPrint at 100% (Actual size). Board width should be "
          f"{spec.width_mm:.0f} mm.")


def cmd_scan(a):
    from truesize.pipeline import Scan, safe_name
    spec = None if a.no_board else load_spec(a.board_width_mm)
    name = safe_name(a.name or Path(a.input).stem)
    scan = Scan(name, Path(a.input), spec, max_side=a.max_side,
                resolution_level=a.resolution_level, refine=a.refine, keep_work=not a.clean,
                start=a.start, end=a.end, ref_mm=a.ref_mm, ref_dim=a.ref_dim,
                mvs_views=a.mvs_views, mesh_smooth=a.mesh_smooth, post_smooth=a.post_smooth,
                target_frames=a.frames)
    if a.finish_only:
        scan.rerun_finish()
        rep = scan.report
    else:
        rep = scan.run()
    print(json.dumps({k: rep.get(k) for k in ("status", "dimensions_mm", "scale", "sfm",
                                               "timings_s", "error")}, indent=2))


def _match_dims(meas: dict, true: dict) -> dict:
    """Footprint L/W ordering is arbitrary: sort both before comparing."""
    m = sorted([meas["length_mm"], meas["width_mm"]], reverse=True) + [meas["height_mm"]]
    t = sorted([true["l"], true["w"]], reverse=True) + [true["h"]]
    return {k: (mv, tv, mv - tv, 100 * (mv - tv) / tv) for k, mv, tv in zip("LWH", m, t)}


def cmd_evaluate(_):
    path = ROOT / "testcases.csv"
    rows = list(csv.DictReader(path.open()))
    lines = ["| Object | Dim | True (mm) | Measured (mm) | Error (mm) | Error (%) |",
             "|---|---|---|---|---|---|"]
    abs_err, pct_err = [], []
    for r in rows:
        rep_p = ROOT / "outputs" / r["name"] / "report.json"
        if not rep_p.exists():
            lines.append(f"| {r['name']} | - | - | not scanned | - | - |")
            continue
        rep = json.loads(rep_p.read_text())
        if rep.get("status") != "ok":
            lines.append(f"| {r['name']} | - | - | FAILED: {rep.get('error', '')[:60]} | - | - |")
            continue
        true = {"l": float(r["true_l_mm"]), "w": float(r["true_w_mm"]), "h": float(r["true_h_mm"])}
        if min(true.values()) <= 0:
            lines.append(f"| {r['name']} | - | - | fill ruler values in testcases.csv | - | - |")
            continue
        for k, (mv, tv, e, p) in _match_dims(rep["dimensions_mm"], true).items():
            abs_err.append(abs(e))
            pct_err.append(abs(p))
            lines.append(f"| {r['name']} | {k} | {tv:.1f} | {mv:.1f} | {e:+.1f} | {p:+.1f}% |")
    if abs_err:
        lines.append(f"\n**Mean absolute error: {sum(abs_err)/len(abs_err):.1f} mm "
                     f"({sum(pct_err)/len(pct_err):.1f}%) over {len(abs_err)} dimensions; "
                     f"worst {max(abs_err):.1f} mm**")
    out = "\n".join(lines)
    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "outputs" / "accuracy.md").write_text(out)
    print(out)


def cmd_serve(a):
    from truesize.pipeline import update_index
    update_index()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    url = f"http://localhost:{a.port}/viewer/"
    print(f"Viewer: {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    http.server.ThreadingHTTPServer(("0.0.0.0", a.port), handler).serve_forever()


def main():
    p = argparse.ArgumentParser(description="TrueSize photogrammetry pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    sub.add_parser("make-board").set_defaults(fn=cmd_make_board)
    s = sub.add_parser("scan")
    s.add_argument("input", help="folder of photos or a video file")
    s.add_argument("--name")
    s.add_argument("--board-width-mm", type=float, help="measured width of the printed board")
    s.add_argument("--max-side", type=int, default=2000, help="resize images to this long side")
    s.add_argument("--resolution-level", type=int, default=1,
                   help="OpenMVS densify downscale (0 = full, 1 = half; 1 suits 4 GB GPUs)")
    s.add_argument("--refine", action="store_true", help="run RefineMesh (slower, finer)")
    s.add_argument("--clean", action="store_true", help="delete work files after success")
    s.add_argument("--no-board", action="store_true",
                   help="no printed board: detect floor plane, scale from --ref-mm")
    s.add_argument("--ref-mm", type=float, help="known real size of one dimension (mm)")
    s.add_argument("--ref-dim", choices=["length", "width", "height"], default="length",
                   help="which dimension --ref-mm refers to (length = longest footprint side)")
    s.add_argument("--mvs-views", type=int, default=5,
                   help="views per depth map (8 helps plain/dark surfaces)")
    s.add_argument("--mesh-smooth", type=int, default=2, help="ReconstructMesh smoothing iters")
    s.add_argument("--post-smooth", type=int, default=0,
                   help="Taubin smoothing iterations on the final product mesh (seam-safe)")
    s.add_argument("--frames", type=int, default=70, help="video: number of frames to keep")
    s.add_argument("--start", type=float, help="video: start time in seconds")
    s.add_argument("--end", type=float, help="video: end time in seconds")
    s.add_argument("--finish-only", action="store_true",
                   help="redo only crop/measure/export from the previous run's mesh")
    s.set_defaults(fn=cmd_scan)
    sub.add_parser("evaluate").set_defaults(fn=cmd_evaluate)
    v = sub.add_parser("serve")
    v.add_argument("--port", type=int, default=8000)
    v.set_defaults(fn=cmd_serve)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
