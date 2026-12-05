"""TrueSize step: check an AI-generated GLB's proportions against stated dimensions, then export at true size.
usage: python tools/true_size.py IN.glb OUT.glb LENGTH_MM WIDTH_MM HEIGHT_MM [--tol 0.10]
- glTF is y-up; length = longest horizontal axis, width = other horizontal axis, height = y.
- Proportion check: compares W/L and H/L of the model to the stated ones.
- Export: per-axis fit to the stated box (corrects small AI proportion errors), floor at y=0, metres.
"""
import json, sys
import numpy as np, trimesh

def main(src, dst, L, W, H, tol=0.10):
    s = trimesh.load(src)
    m = list(s.geometry.values())[0] if isinstance(s, trimesh.Scene) else s
    # Hunyuan exports no metallicFactor -> glTF default 1.0 (full metal) renders dark textures near-black
    mat = getattr(m.visual, "material", None)
    if mat is not None and hasattr(mat, "metallicFactor"):
        mat.metallicFactor = 0.0
    ext = m.extents
    # horizontal axes: x and z; length = longer one
    li, wi = (2, 0) if ext[2] >= ext[0] else (0, 2)
    ml, mw, mh = ext[li], ext[wi], ext[1]
    model_ratio = np.array([mw / ml, mh / ml]); stated_ratio = np.array([W / L, H / L])
    err = model_ratio / stated_ratio - 1
    ok = bool(np.all(np.abs(err) <= tol))
    m.apply_translation(-m.bounds.mean(0))
    k = np.ones(3); k[li] = L / 1000 / ml; k[wi] = W / 1000 / mw; k[1] = H / 1000 / mh
    m.apply_transform(np.diag([*k, 1.0]))
    m.apply_translation([0, -m.bounds[0][1], 0])
    m.export(dst)
    rep = {"stated_mm": [L, W, H],
           "model_ratio_W/L,H/L": model_ratio.round(3).tolist(),
           "stated_ratio_W/L,H/L": stated_ratio.round(3).tolist(),
           "ratio_error_pct": (err * 100).round(1).tolist(),
           "proportion_check": "PASS" if ok else f"CORRECTED (>{int(tol*100)}% off, fitted to stated size)",
           "final_mm": (m.extents[[li, wi, 1]] * 1000).round(1).tolist()}
    print(json.dumps(rep, indent=1)); return rep

if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], *map(float, a[3:6]))
