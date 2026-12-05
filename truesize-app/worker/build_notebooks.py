"""Builds spike_two_stage.ipynb and truesize_worker.ipynb from the worker scripts, so the notebooks never drift from them.
Run from truesize-app/:  api\\.venv\\Scripts\\python worker\\build_notebooks.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


INTRO = """
# TrueSize worker spike: shape then texture with no manual restart

**Question this answers (risk R2):** can one Colab session run the shape stage and then the texture stage back to back, with no "Restart session" in between, without running out of RAM?

Each stage runs as its own Python process. When a process exits, all of its memory is returned.

**Before you start:** Runtime -> Change runtime type -> **T4 GPU**.

**Run the cells in order:** 1 (install, about 10 min, the session restarts by itself) -> 2 -> 3 (upload `mouseB_views.zip`) -> 4 -> 5.

**Tell the team the last lines of cell 5.** It prints `SPIKE PASSED` or `SPIKE FAILED` with the memory numbers.
"""

INSTALL = r"""
# 1. INSTALL (once per session; restarts the session automatically at the end)
import os
os.environ['TORCH_CUDA_ARCH_LIST'] = '7.5'   # compile only for the T4 (much faster)
os.environ['MAX_JOBS'] = '4'
%cd /content
!test -d Hunyuan3D-2 || git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2
%cd /content/Hunyuan3D-2
# versions Hunyuan3D-2 was built for (newer transformers renamed DINOv2 layers -> load error)
!pip install -q "transformers==4.48.3" "diffusers==0.32.2" "huggingface_hub>=0.26,<1.0" \
    einops omegaconf trimesh pymeshlab pygltflib xatlas accelerate rembg onnxruntime ninja pybind11 psutil requests opencv-python-headless
!pip install -q -e . --no-deps
print('building texture rasterizer (3-8 min, no progress shown)...')
!pip install --no-build-isolation ./hy3dgen/texgen/custom_rasterizer 2>&1 | tail -2
!cd hy3dgen/texgen/differentiable_renderer && python setup.py build_ext --inplace 2>&1 | tail -2
print('install done - restarting session now. After restart, run cell 2.')
os.kill(os.getpid(), 9)   # restart so the pinned library versions are loaded
"""

SETUP = r"""
# 2. SETUP after the restart: check versions, download the shape model (4.9 GB)
import os, pathlib
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ['HY3DGEN_MODELS'] = '/content/models'
%cd /content/Hunyuan3D-2
import torch, transformers, diffusers
print('GPU:', torch.cuda.get_device_name(0))
assert transformers.__version__ == '4.48.3', 'Wrong transformers version: run cell 1 again'
from huggingface_hub import hf_hub_download
for f in ('config.yaml', 'model.fp16.safetensors'):
    hf_hub_download('tencent/Hunyuan3D-2mv', f'hunyuan3d-dit-v2-mv/{f}', local_dir='/content/models/tencent/Hunyuan3D-2mv')
import custom_rasterizer  # fails here if the cell-1 build failed
print('setup ok')
"""

UPLOAD = r"""
# 3. UPLOAD the cut-out views: mouseB_views.zip (or front.png, left.png, back.png, right.png)
import zipfile, shutil, pathlib
from google.colab import files
views = pathlib.Path('/content/views'); shutil.rmtree(views, ignore_errors=True); views.mkdir()
for name, data in files.upload().items():
    p = views / name; p.write_bytes(data)
    if name.lower().endswith('.zip'):
        zipfile.ZipFile(p).extractall(views); p.unlink()
for p in list(views.rglob('*.png')):
    if p.parent != views: shutil.move(str(p), views / p.name)
print(sorted(x.name for x in views.glob('*.png')))
"""

RUN = r"""
# 5. RUN both stages back to back, each in its own process. No restart in between.
import subprocess, sys, time, os, psutil
os.environ['HF_HUB_DISABLE_XET'] = '1'; os.environ['HY3DGEN_MODELS'] = '/content/models'
gb = lambda: psutil.virtual_memory().used / 1e9
def gpu_gb():
    out = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout
    return float(out.split()[0]) / 1024
def stage(name, args):
    print(f'\n===== {name}: RAM before {gb():.1f} GB, GPU before {gpu_gb():.1f} GB =====', flush=True)
    t = time.time()
    code = subprocess.run([sys.executable, '-u', *args], cwd='/content/Hunyuan3D-2').returncode
    print(f'===== {name}: exit code {code}, {time.time()-t:.0f}s, RAM after {gb():.1f} GB, GPU after {gpu_gb():.1f} GB =====', flush=True)
    return code
ram0 = gb()
c1 = stage('SHAPE', ['/content/stage_shape.py', '/content/views', '/content/shape.glb', '12345'])
ram1 = gb()
c2 = stage('TEXTURE', ['/content/stage_texture.py', '/content/views', '/content/shape.glb', '/content/textured.glb']) if c1 == 0 else None
ok = c1 == 0 and c2 == 0 and os.path.exists('/content/textured.glb')
print('\n' + ('SPIKE PASSED' if ok else 'SPIKE FAILED'))
print(f'shape exit {c1}, texture exit {c2} (-9 or 137 means the process was killed for using too much RAM)')
print(f'RAM at start {ram0:.1f} GB, after shape stage exited {ram1:.1f} GB, at end {gb():.1f} GB')
if ok:
    from google.colab import files
    files.download('/content/textured.glb')
"""


# --------------------------------------------------------------------------------- worker notebook
# The worker keeps what is slow to make on Google Drive (TrueSize_cache/): the two compiled texture add-ons
# and the 18 GB of models. The first session fills it (about 25 min); later sessions copy it back (about 5).

WORKER_INSTALL = r"""
# 1. INSTALL (once per session). Restarts the session by itself at the end.
#    With the Drive cache: about 3 min. The first time ever: about 10 min (it builds and saves the add-ons).
import os, sys, glob, shutil, subprocess
from google.colab import drive
drive.mount('/content/drive')
CACHE = '/content/drive/MyDrive/TrueSize_cache'
os.makedirs(CACHE, exist_ok=True)
os.environ['TORCH_CUDA_ARCH_LIST'] = '7.5'   # compile only for the T4 (much faster)
os.environ['MAX_JOBS'] = '4'
%cd /content
!test -d Hunyuan3D-2 || git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2
%cd /content/Hunyuan3D-2
# versions Hunyuan3D-2 was built for (newer transformers renamed DINOv2 layers -> load error)
!pip install -q "transformers==4.48.3" "diffusers==0.32.2" "huggingface_hub>=0.26,<1.0" \
    einops omegaconf trimesh pymeshlab pygltflib xatlas accelerate rembg onnxruntime ninja pybind11 psutil requests opencv-python-headless
!pip install -q -e . --no-deps

# The compiled add-ons only fit the exact Python, torch and Hunyuan3D-2 versions they were built with,
# so the cache folder is named after them. When Colab updates torch, they are built once more.
import torch
rev = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
key = f"py{sys.version_info.major}{sys.version_info.minor}-torch{torch.__version__.replace('+', '_')}-hy{rev}"
built = f'{CACHE}/build/{key}'
dr = 'hy3dgen/texgen/differentiable_renderer'
wheels = glob.glob(f'{built}/custom_rasterizer-*.whl')
sos = glob.glob(f'{built}/*.so')
if wheels and sos:
    print('add-ons: from the Drive cache', key)
    !pip install -q --no-deps {wheels[0]}
    for so in sos:
        shutil.copy(so, dr)
else:
    print('add-ons: building and saving to Drive (3-8 min, no progress shown)...', key)
    os.makedirs(built, exist_ok=True)
    !pip wheel --no-build-isolation --no-deps ./hy3dgen/texgen/custom_rasterizer -w {built} 2>&1 | tail -2
    !pip install -q --no-deps {built}/custom_rasterizer-*.whl
    !cd {dr} && python setup.py build_ext --inplace 2>&1 | tail -2
    for so in glob.glob(f'{dr}/*.so'):
        shutil.copy(so, built)
print('install done - restarting session now. After restart, run cell 2.')
os.kill(os.getpid(), 9)   # restart so the pinned library versions are loaded
"""

WORKER_SETUP = r"""
# 2. SETUP after the restart: models from the Drive cache (about 3 min), or downloaded and saved once (about 15 min)
import os, time, pathlib, subprocess
os.environ['HF_HUB_DISABLE_XET'] = '1'
os.environ['HY3DGEN_MODELS'] = '/content/models'
from google.colab import drive
drive.mount('/content/drive')
CACHE = '/content/drive/MyDrive/TrueSize_cache'
%cd /content/Hunyuan3D-2
import torch, transformers
print('GPU:', torch.cuda.get_device_name(0))
assert transformers.__version__ == '4.48.3', 'Wrong transformers version: run cell 1 again'
import custom_rasterizer  # fails here if cell 1 could not build or install it

MODELS, SAVED = pathlib.Path('/content/models'), pathlib.Path(f'{CACHE}/models')
DONE = SAVED / 'COMPLETE'   # written last, so a half-saved cache is never used
t = time.time()
if DONE.exists():
    print('models: copying from the Drive cache...', flush=True)
    subprocess.run(['rsync', '-a', '--exclude', 'COMPLETE', f'{SAVED}/', f'{MODELS}/'], check=True)
else:
    from huggingface_hub import hf_hub_download, snapshot_download
    def retry(fn):  # Colab connections sometimes drop mid-file; a retry resumes it
        for attempt in range(4):
            try:
                return fn()
            except Exception as e:
                print(f'  attempt {attempt + 1} failed ({type(e).__name__}), retrying in 10 s', flush=True); time.sleep(10)
        raise RuntimeError('download kept failing: run this cell again, it continues where it stopped')
    print('models: downloading (about 18 GB, 10-15 min)...', flush=True)
    for f in ('config.yaml', 'model.fp16.safetensors'):
        retry(lambda: hf_hub_download('tencent/Hunyuan3D-2mv', f'hunyuan3d-dit-v2-mv/{f}', local_dir=f'{MODELS}/tencent/Hunyuan3D-2mv'))
    tex = f'{MODELS}/tencent/Hunyuan3D-2'
    retry(lambda: snapshot_download('tencent/Hunyuan3D-2', allow_patterns=['hunyuan3d-delight-v2-0/*', 'hunyuan3d-paint-v2-0-turbo/*'],
                                    ignore_patterns=['*/unet/diffusion_pytorch_model.bin'], local_dir=tex, max_workers=2))
    print('  texture UNet (7.3 GB)...', flush=True)
    retry(lambda: hf_hub_download('tencent/Hunyuan3D-2', 'hunyuan3d-paint-v2-0-turbo/unet/diffusion_pytorch_model.bin', local_dir=tex))
    print(f'downloaded in {time.time() - t:.0f}s; saving to Drive for next time...', flush=True)
    SAVED.mkdir(parents=True, exist_ok=True)
    subprocess.run(['rsync', '-a', f'{MODELS}/', f'{SAVED}/'], check=True)
    DONE.write_text('ok')
gb = sum(p.stat().st_size for p in MODELS.rglob('*') if p.is_file()) / 1e9
print(f'models ready: {gb:.1f} GB in {time.time() - t:.0f}s')
print('setup ok')
"""

WORKER_INTRO = """
# TrueSize worker

Turns the photos sellers upload into 3D models. It asks the TrueSize site for jobs, runs them on this GPU and sends the results back. Nothing connects into Colab.

**Before you start:** Runtime -> Change runtime type -> **T4 GPU**.

1. Cell **1** (install). Allow Google Drive access when asked. The session restarts by itself; "session crashed" is expected.
2. Cell **2** (setup). Allow Drive access again if asked.
3. Cells under **3** (they write the worker scripts).
4. Cell **4**: the first time, fill in the site address (printed by `start.bat`) and the worker token (`WORKER_TOKEN` in `api/.env`). They are saved on your Drive, so next time leave both empty. It keeps running: leave this tab open.

**Drive cache:** the compiled add-ons and the 18 GB of models are kept in `MyDrive/TrueSize_cache`. The first session fills it (cells 1 and 2 take about 25 minutes); after that they take about 5. Delete the folder to start clean.
Jobs take about 10 to 25 minutes each.
If Colab disconnects, run the cells again from 1. A job that was running goes back to the queue by itself.
"""

WORKER_RUN = r"""
# 4. RUN THE WORKER (keeps running; stop it with the square stop button)
#    Leave both empty to use the ones saved on Drive last time. Fill them in when the address changes.
BASE = ""   #@param {type:"string"}
TOKEN = ""  #@param {type:"string"}
import os, json, subprocess, sys
SAVED = '/content/drive/MyDrive/TrueSize_cache/worker.json'   # only on your own Drive
saved = json.load(open(SAVED)) if os.path.exists(SAVED) else {}
BASE, TOKEN = (BASE.strip() or saved.get('base', '')).rstrip('/'), TOKEN.strip() or saved.get('token', '')
assert BASE.startswith("https://"), "Paste the site address, for example https://name.ngrok-free.app"
assert TOKEN, "Paste the worker token (WORKER_TOKEN in api/.env)"
if saved != {'base': BASE, 'token': TOKEN}:
    json.dump({'base': BASE, 'token': TOKEN}, open(SAVED, 'w'))
print('site:', BASE)
os.environ['HF_HUB_DISABLE_XET'] = '1'; os.environ['HY3DGEN_MODELS'] = '/content/models'
os.environ['U2NET_HOME'] = '/content/drive/MyDrive/TrueSize_cache/u2net'   # cut-out model, kept on Drive too
subprocess.run([sys.executable, '-u', '/content/worker_loop.py', BASE, TOKEN], cwd='/content/Hunyuan3D-2')
"""


EDIT_OPS = HERE.parent / "api" / "app" / "geometry" / "edit_ops.py"  # route A library, also used by Codex jobs

CODEX_INTRO = """
**3b. Codex (only for the refine chat's free-form edits).** Skip this cell if you have no OpenAI key: every other
job works without it, and a Codex edit job then fails with a clear message. Put the key in Colab's Secrets panel
(the key icon on the left) as `OPENAI_API_KEY` and allow this notebook to read it. Never paste the key into a cell.
"""

CODEX_SETUP = r'''
# 3b. CODEX CLI (optional): route B of the refine chat
import subprocess
from google.colab import userdata
!npm install -g @openai/codex > /dev/null 2>&1
key = None
try:
    key = userdata.get('OPENAI_API_KEY')
except Exception as e:
    print('No OPENAI_API_KEY secret:', type(e).__name__)
if key:
    r = subprocess.run(['codex', 'login', '--with-api-key'], input=key, text=True, capture_output=True)
    print('codex login:', 'ok' if r.returncode == 0 else r.stderr[-300:])
    subprocess.run(['codex', '--version'])
else:
    print('Codex is not set up; Codex edit jobs will fail, everything else works.')
'''


def notebook(cells):
    return {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
            "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                         "kernelspec": {"display_name": "Python 3", "name": "python3"},
                         "language_info": {"name": "python"}}}


def main():
    writefile = lambda name: code(f"%%writefile /content/{name}\n" + (HERE / name).read_text(encoding="utf-8"))
    spike = [md(INTRO), code(INSTALL), code(SETUP), code(UPLOAD),
             md("**4. Write the two stage scripts** (run both cells below)"),
             writefile("stage_shape.py"), writefile("stage_texture.py"), code(RUN)]
    worker = [md(WORKER_INTRO), code(WORKER_INSTALL), code(WORKER_SETUP),
              md("**3. Write the worker scripts** (run all eight cells below)"),
              *[writefile(n) for n in ("stage_cutout.py", "stage_shape.py", "stage_texture.py", "stage_render.py",
                                       "stage_prepare.py", "stage_codex.py", "worker_loop.py")],
              code("%%writefile /content/edit_ops.py\n" + EDIT_OPS.read_text(encoding="utf-8")),
              md(CODEX_INTRO), code(CODEX_SETUP),
              code(WORKER_RUN)]
    for name, cells in (("spike_two_stage.ipynb", spike), ("truesize_worker.ipynb", worker)):
        (HERE / name).write_text(json.dumps(notebook(cells), indent=1), encoding="utf-8")
        print("wrote", HERE / name, f"({len(cells)} cells)")


if __name__ == "__main__":
    main()
