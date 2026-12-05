"""Locate and run the external photogrammetry tools (COLMAP, OpenMVS)."""
from __future__ import annotations

import os
import shutil
import subprocess
import time
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"

OPENMVS_EXES = ["InterfaceCOLMAP", "DensifyPointCloud", "ReconstructMesh", "RefineMesh",
                "TextureMesh"]


def _search(names: list[str], subdir: str) -> Path | None:
    base = TOOLS_DIR / subdir
    if base.exists():
        for name in names:
            hits = sorted(base.rglob(name))
            if hits:
                return hits[0]
    for name in names:
        w = shutil.which(name)
        if w:
            return Path(w)
    return None


@lru_cache(maxsize=None)
def colmap() -> Path:
    # Call colmap.exe directly: COLMAP.bat breaks on paths containing spaces.
    p = _search(["colmap.exe", "colmap", "COLMAP.bat"], "colmap")
    if not p:
        raise RuntimeError(f"COLMAP not found. Extract it into {TOOLS_DIR / 'colmap'}")
    return p


def _tool_env() -> dict:
    """Same environment COLMAP.bat sets up: bin on PATH, Qt plugins path."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        root = colmap().parent.parent if colmap().parent.name == "bin" else colmap().parent
        env["PATH"] = str(root / "bin") + os.pathsep + env.get("PATH", "")
        env["QT_PLUGIN_PATH"] = str(root / "plugins")
    except RuntimeError:
        pass
    return env


@lru_cache(maxsize=None)
def openmvs(exe: str) -> Path:
    p = _search([f"{exe}.exe", exe], "openmvs")
    if not p:
        raise RuntimeError(f"OpenMVS '{exe}' not found. Extract OpenMVS into {TOOLS_DIR / 'openmvs'}")
    return p


@lru_cache(maxsize=None)
def help_text(exe: Path, sub: str | None = None) -> str:
    cmd = [str(exe)] + ([sub, "-h"] if sub else ["--help"])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, errors="replace",
                           env=_tool_env())
        return r.stdout + r.stderr
    except Exception:
        return ""


def pick_flag(exe: Path, candidates: list[str], sub: str | None = None) -> str | None:
    """Return the first option name the installed tool version understands."""
    txt = help_text(exe, sub)
    for c in candidates:
        if c in txt:
            return c
    return None


def run(cmd: list, log: Path, cwd: Path | None = None) -> float:
    """Run a command, append output to log, raise with the log tail on failure. Returns seconds."""
    cmd = [str(c) for c in cmd]
    log.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with log.open("a", encoding="utf-8", errors="replace") as f:
        f.write(f"\n$ {' '.join(cmd)}\n")
        f.flush()
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=cwd, env=_tool_env())
    if r.returncode != 0:
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        raise RuntimeError(f"Command failed ({r.returncode}): {cmd[0]}\n" + "\n".join(tail))
    return time.time() - t0
