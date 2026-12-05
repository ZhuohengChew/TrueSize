# Colab worker

Everything in this folder runs on Google Colab (free T4 GPU), never on the laptop.

| File | What |
|---|---|
| `spike_two_stage.ipynb` | **Run this first.** Tests that shape and texture can run back to back in one session with no manual restart (risk R2). About 45 minutes the first time |
| `truesize_worker.ipynb` | The worker. Asks the site for jobs and runs them until stopped |
| `worker_loop.py` | Claims a job, runs the stages, sends a heartbeat every 30 s, posts the result or the error |
| `stage_cutout.py` | Photos -> cut-out views (rembg) |
| `stage_shape.py` | Four side views -> shape (Hunyuan3D-2mv) |
| `stage_texture.py` | Shape -> textured model (Hunyuan3D-Paint) |
| `stage_render.py` | Renders the model from each photo's direction and scores the outline match. CPU only |
| `build_notebooks.py` | Rebuilds both notebooks after a script changes |

Each stage is its own process, so the shape and texture models never share memory.

## Running the spike

1. Open https://colab.research.google.com, File -> Upload notebook -> `spike_two_stage.ipynb`.
2. Runtime -> Change runtime type -> T4 GPU.
3. Run the cells in order. Cell 1 restarts the session by itself; that is expected.
4. In cell 3, upload `mouseB_views.zip` (in `TrueSize_3D_Generation/input_views/`).
5. Report the last lines of cell 5: `SPIKE PASSED` or `SPIKE FAILED`, and the memory numbers.

If it passes, phase 2 wraps these two stages in the job loop. If it fails, phase 2 uses the fallback in the plan (all shapes, one restart, then all textures).

## Running the worker

1. On the laptop, run `start.bat` and note the public address it prints. With `NGROK_DOMAIN` set in `api/.env` it is your fixed ngrok address and never changes; without it, a Cloudflare address that changes on every start.
2. Open `truesize_worker.ipynb` in Colab with a T4 GPU and run cells 1 to 3. Allow Google Drive access when asked.
3. Cell 4: the first time, paste the address and the `WORKER_TOKEN` value from `api/.env`, then run it. Both are saved to your Drive, so later sessions leave the fields empty. Leave the tab open.
4. The Seller Centre shows "3D generator: online". Jobs start within 10 seconds of being queued.

If the address changes (Cloudflare only), stop cell 4, paste the new address, and run it again.

### Drive cache

Everything slow to make is kept in `MyDrive/TrueSize_cache/`:

| Folder | What | Saves |
|---|---|---|
| `build/<python-torch-repo>/` | The two compiled texture add-ons (`custom_rasterizer` wheel, `mesh_processor` .so) | 3-8 min of building |
| `models/` | Shape and texture models, 18 GB. `COMPLETE` is written last; without it the cache is ignored | 10-15 min of downloads |
| `u2net/` | The cut-out model | a small download |
| `worker.json` | Site address and worker token | pasting them |

The first session fills it (cells 1 and 2 take about 25 minutes); later sessions take about 5. When Colab updates Python or torch, the add-ons are built once more into a new `build/` folder. Delete the whole folder to start clean.
