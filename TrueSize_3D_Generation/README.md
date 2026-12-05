# TrueSize 3D Generation

Turns **4 product photos** (front, left, back, right) into a **textured 3D model at real-world size**, viewable in the browser and in AR.

**Pipeline:** photos → background cut-out (`tools/make_views.py`) → Tencent **Hunyuan3D-2mv** shape + **Hunyuan3D-Paint** texture on a free Google Colab T4 GPU (`colab/hunyuan3d_mv_colab.ipynb`) → proportion check and true-size scaling (`tools/true_size.py`) → TrueSize Viewer / AR (`viewer/`).

## Folder contents

| Folder / file | What it is |
|---|---|
| `results/mouseB/` | Razer Basilisk V3 X HyperSpeed: `model_truesize.glb` (final, 130.1 × 75.1 × 42.5 mm), `raw_hunyuan_output.glb` (straight from Colab), `compare_photos_vs_model.jpg` |
| `results/mouseA/` | Second mouse: same files. Shown at a relative 10 cm length until its real size is measured |
| `results/index.json` | List of models shown in the viewer |
| `colab/hunyuan3d_mv_colab.ipynb` | Colab notebook that generates the 3D model (shape + texture) |
| `input_photos/` | Original phone photos of both mice |
| `input_views/` | Cut-out 4-view images and the `.zip` files uploaded to Colab |
| `tools/make_views.py` | Photos → cut-out `front/left/back/right.png` + zip |
| `tools/true_size.py` | Proportion check against stated size, fit to true size, fix material, export AR-ready `.glb` |
| `tools/render_preview.py` | Offline multi-angle preview image of `.glb` files |
| `viewer/index.html` | TrueSize Viewer: rotate/zoom, brightness and lighting controls, measured size, drag-and-drop any `.glb`, AR button |
| `start_viewer.bat` | Double-click to open the viewer |

## View the results

1. Double-click **`start_viewer.bat`** (needs Python installed). Your browser opens `http://127.0.0.1:8000/viewer/`.
2. Pick a model on the left. Drag to rotate, scroll to zoom, and use **Brightness** and **Lighting** if needed.
3. To check any other `.glb` file, drag it onto the viewer or click **Open .glb…**.

No Python? Open a `.glb` in Windows 3D Viewer, or drag it into https://modelviewer.dev/editor/.

## Generate a new model

### 1. Take 4 photos
- Plain background, bright even light, no strong glare.
- Phone at **object height** (level), **40 cm or more away** or at 2× zoom. Close-ups distort the shape.
- Front, left, back and right, **90° apart**, at the same height and distance. Walk around the object; don't flip it.
- Note the real **length × width × height** in mm (from the listing or a ruler).

### 2. Cut out the backgrounds (on your PC, a few seconds)
```
pip install -r requirements.txt
python tools/make_views.py input_views/myproduct front=photos/front.jpg left=photos/left.jpg back=photos/back.jpg right=photos/right.jpg
```
This creates `input_views/myproduct/*.png` and `input_views/myproduct.zip`.

### 3. Generate the 3D model on Google Colab (free T4 GPU, about 30–45 min the first time)
1. Go to https://colab.research.google.com → **File → Upload notebook** → `colab/hunyuan3d_mv_colab.ipynb`.
2. **Runtime → Change runtime type → T4 GPU.**
3. Run the cells in this order:

| Step | Cell | Time | Done when |
|---|---|---|---|
| 1 | **1. INSTALL** | ~10 min | Session restarts by itself ("session crashed" is expected) |
| 2 | **2. SETUP** | ~3 min | `setup ok` |
| 3 | **3. UPLOAD** your `.zip` | 1 min | lists `back.png front.png left.png right.png` |
| 4 | **4. SHAPE** | ~6 min | `shape.glb` downloads |
| 5 | **4b. DOWNLOAD texture models** | ~5 min (seconds if already there) | `texture models downloaded` |
| 6 | **Runtime → Restart session** (Yes) | – | frees RAM; files stay |
| 7 | **2. SETUP** again | seconds | `setup ok` |
| 8 | **5. TEXTURE** | ~3 min + ~1–15 min | `textured.glb` downloads |

For another product in the same session: Restart session → 2 → 3 → 4 → 4b → Restart session → 2 → 5.
If Colab disconnects (free sessions last about 3 h), start again from cell 1.

### 4. Make it true size
```
python tools/true_size.py textured.glb results/myproduct/model_truesize.glb LENGTH_MM WIDTH_MM HEIGHT_MM
```
It prints the proportion check (PASS if within 10%, otherwise CORRECTED to the stated size) and writes an AR-ready `.glb` in metres with a non-metal material.
Add an entry to `results/index.json` to list it in the viewer.

## Results so far

| Model | Width/length error | Height/length error | Final size |
|---|---|---|---|
| Mouse B (Razer Basilisk V3 X HyperSpeed) | +1.7% | +19.8%, corrected | 130.1 × 75.1 × 42.5 mm |
| Mouse A (vs photogrammetry proportions) | −7% | +8% | relative only (needs real size) |

Known limits: fine texture detail (logos, embossed grip patterns) is repainted by the AI and comes out blurred, and the shape relies on each photo's outline, so close-up or tilted photos distort proportions.

## Notebook fixes included (Colab T4, 12.7 GB RAM)
- Library versions pinned: `transformers==4.48.3`, `diffusers==0.32.2`, `huggingface_hub<1.0`.
- Downloads retry on dropped connections; the Hugging Face xet downloader is disabled.
- Paint UNet loaded memory-mapped in fp16 (the 7.3 GB fp32 file would need ~15 GB RAM).
- Unused image-prompt weights in Tencent's checkpoint are skipped, with checks that no needed weight is missing.
- No CPU offload (it moved all models into RAM and crashed Colab); all models fit on the T4's 15 GB.
- Glb material set to non-metal (Hunyuan leaves it unset, so viewers render it as dark metal).

## Licence note
Hunyuan3D-2 is under the Tencent Hunyuan Community Licence (not available in the EU, UK or South Korea).
