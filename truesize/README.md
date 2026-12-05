# TrueSize: Pro-mode photogrammetry pipeline

Photos or an orbit video of a product on a printed ChArUco board → a **true-size, textured 3D model (GLB)** plus measured **L × W × H in mm**, viewable in AR at 100% scale.

```
photos/video → sharp-frame selection (OpenCV, FFmpeg)
→ COLMAP: features, matching, camera poses (SfM), undistortion   [GPU]
→ ChArUco corners triangulated → exact mm scale + floor plane (board = z 0)
→ OpenMVS: dense point cloud → mesh → texture
→ crop to product (above board, main component) → measure → GLB (metres, y-up, origin on floor)
→ viewer/ (<model-viewer>, ar-scale="fixed")
```

## 1. One-time setup

Python environment (already created in `.venv`):
```powershell
cd "D:\sea openai\truesize"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

External tools (download manually from the official GitHub releases):

| Tool | File | Extract to |
|---|---|---|
| COLMAP 4.2.1 (CUDA) | [colmap-x64-windows-cuda.zip](https://github.com/colmap/colmap/releases/download/4.2.1/colmap-x64-windows-cuda.zip) (395 MB) | `tools\colmap\` |
| OpenMVS 2.4.0 | [OpenMVS_Windows_x64.zip](https://github.com/cdcseacave/openMVS/releases/download/v2.4.0/OpenMVS_Windows_x64.zip) (21 MB) | `tools\openmvs\` |

The finder searches subfolders, so it doesn't matter if the zip creates its own folder inside. If OpenMVS reports a missing `VCRUNTIME140.dll` / `MSVCP140.dll`, install the [Microsoft Visual C++ Redistributable x64](https://aka.ms/vs/17/release/vc_redist.x64.exe).

Verify:
```powershell
.\.venv\Scripts\python.exe run.py check
```

## 2. Print the board
Run `.\.venv\Scripts\python.exe run.py make-board` to create `board\truesize_board_A4.pdf` (not in git), then print it on A4 at **100% / Actual size**. Measure the full board width (7 squares) with a ruler: it should be **252 mm**. If it isn't, pass the measured value with `--board-width-mm`. Glue or tape it flat on cardboard; a curled board ruins the scale.

## 3. Capture rules (most of the accuracy comes from here)
- Product in the **centre of the board**. Plenty of board must stay visible around it.
- **Soft, even light.** No direct flash and no harsh shadows. Matte objects work best.
- **No zoom.** Use the 1× lens and keep the same camera for all shots.
- **Two orbits**: ~24 photos at a low angle (about 30°) and ~24 at a high angle (about 60°), plus ~6 close-ups. Each step moves about 15°.
- The board should appear in almost every photo.
- Or a **slow 30–40 s video** orbiting twice (low, then high). The pipeline picks the ~70 sharpest frames.
- Avoid: shiny, transparent or black objects; a busy, moving background; people walking behind.

Put photos in `captures\<name>\` (any of jpg/png/heic), or use a video file.

## 4. Run
```powershell
.\.venv\Scripts\python.exe run.py scan captures\mug1 --name mug1
.\.venv\Scripts\python.exe run.py scan captures\box1.mp4 --name box1 --board-width-mm 251.5
```
Options: `--refine` (finer mesh, slower), `--resolution-level 0` (full-res densify, needs more GPU memory), `--max-side 1600` (faster).

Output in `outputs\<name>\`: `model.glb`, `report.json` (dimensions, scale-fit error, timings), `logs\pipeline.log`.

## 5. Check accuracy
Fill `testcases.csv` with ruler measurements (L ≥ W = footprint, H = height), then:
```powershell
.\.venv\Scripts\python.exe run.py evaluate     # writes outputs\accuracy.md
.\.venv\Scripts\python.exe run.py serve        # 3D viewer at http://localhost:8000/viewer/
```
Phone AR needs HTTPS (e.g. a tunnel); desktop 3D viewing works on localhost.

## Quality signals in report.json
- `scale.board_fit_rms_mm`: how well the triangulated board matches the printed board. Under ~1 mm is good; above ~3 mm, distrust the scale.
- `sfm.registered_images / total_images`: below ~80% means weak overlap or blurry photos.

## Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
```
Synthetic checks cover similarity fitting, ChArUco detection, metric scale recovery, product isolation, measurement and GLB export.
