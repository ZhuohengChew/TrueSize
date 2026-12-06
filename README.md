<p align="center"><img src="docs/images/header.jpg" alt="TrueSize: see it at real size, before you buy. Sellers turn photos or a LiDAR scan into a true-size 3D listing; buyers check the fit and place it in their room."></p>

TrueSize AR is a Shopee-style marketplace prototype for the **Sea × OpenAI Regional Codex Hackathon, Malaysia · 5 December 2026**. Sellers turn product photos and measurements, or a LiDAR scan, into a 3D listing. Buyers can compare colours, check the fit in a floor plan, and place the item at real size through their phone camera.

[Live demo](https://truesize-showcase.pages.dev/) · [Try the demo](#try-the-demo) · [Run locally](#run-locally) · [How it works](#how-it-works) · [Use of Codex](#use-of-codex)

![The buyer app on four phones: find a product with a 3D model, rotate and zoom it, compare two colours at the same scale, and check it fits in a floor plan](docs/images/showcase-buyer.jpg)

## Why it matters

A product photo shows what an ottoman looks like. It leaves the buyer to work out whether it will fit between their bed and wardrobe. Small sellers can measure the item and take photos, but producing a 3D model takes a different set of tools. TrueSize gives sellers a way to make and check that model, and gives buyers the finished dimensions and a space of their own to try it in.

**Build direction · AI-Native Products & Operations.** AI reads listing details, guides photo capture, checks the generated model, and helps the seller repair it. The quality check uses seller-supplied evidence and can retry a weak result or ask for a specific retake. Code measures the model and computes fit. The seller chooses which version to publish.

## Try the demo

**Try it here:** [truesize-showcase.pages.dev](https://truesize-showcase.pages.dev/)

The checked-in catalogue includes the ottoman, a hand-painted pitcher, a desk lamp, gaming mice, and a controller. Open the live demo or run the app locally, then follow either path.

### Buyer · will it fit?

1. Search for **ottoman** and open **View in 3D**. Use **How we check** to inspect the size evidence.
2. Open **Compare colours**. Turn one model to compare both at the same angle and scale.
3. Choose **Try it in my room** and start with the **Sample bedroom**. Drag the ottoman around the plan to see where it clears or hits furniture. Drop a smaller product onto furniture to try a stacked layout.
4. On a compatible phone, choose **View in your room** and place a product through the camera at fixed scale. Use the 3D viewer and room planner on desktop.

<p align="center"><img src="docs/images/showcase-lamp-ar.jpg" width="620" alt="The coral desk lamp placed on a desk at 59.7 by 21.6 by 55.4 cm, first with its light off, then switched on"></p>

*Place the desk lamp at real size, then switch its light on and off: in iPhone Quick Look through the AR configuration control, or with the light button in the Android app. Mockup of the AR view.*

### Seller · make and repair a listing

1. Go to **Seller Centre → Add a new product**. Enter the item details and its measured size.
2. Upload front, left, back, and right photos, or use guided capture. Choose **Generate 3D model**. For the scan path, pick **3D scan** and use TrueSize Scan on a LiDAR-capable iPhone ([install guide](docs/install-truesize-scan.md)) or upload a metric GLB from another scan app.
3. Review the model and its size report. In the refine chat, describe the problem and tap the affected area. For a scan, try a request such as “Remove the slice of table under this.”
4. Inspect **Before and after**. Choose **Keep this change** when the repair looks right, then **Hold to publish** to put the listing in the shop.

**No-wait demo.** On **My products**, tap **Demo**. Then **Fill demo listing** and **Attach demo photos** fill the pitcher listing in two clicks, and **Generate 3D model** plays a recorded real run with no GPU wait.

![The seller flow on four phones: scan a desk lamp with LiDAR, build the model on the phone, check its measured size, then review and publish it](docs/images/showcase-seller.jpg)

*Screens 1–3 are mockups of the TrueSize Scan iPhone app. Every other screen in this README is the running app.*

## How it works

```mermaid
flowchart LR
    P["Seller photos + measurements"] --> W["Colab · cut out, generate, texture"]
    W --> Q["FastAPI · scale, measure, score"]
    S["iPhone Object Capture or metric GLB"] --> M["FastAPI · measure the scan"]
    Q --> R["Seller · review, refine, publish"]
    M --> R
    R --> B["Buyer · compare, check fit, place in AR"]
```

- **Photo path.** A Colab GPU worker uses Hunyuan3D-2mv for shape and Hunyuan3D-Paint for texture. The API fits the mesh to the seller’s measurements, measures the exported GLB, and checks the silhouette and proportions against the evidence. A photo model without a real size stays a shape preview. [Worker](truesize-app/worker/README.md) · [Geometry](truesize-app/api/app/geometry/true_size.py)
- **Scan path.** TrueSize Scan uses Apple Object Capture and uploads a GLB in metres. The API preserves its scale. If a scan and the typed dimensions disagree beyond tolerance, the seller must use the scan measurements or scan again before publishing. [iOS app](truesize-app/ios) · [Scan processing](truesize-app/api/app/scan.py)
- **Buyer fit.** My room accepts manual dimensions or a floor-plan image. GPT can read text and plan dimensions in live mode. Geometry checks clearance and footprint collisions. The Android AR app uses ARCore and the iPhone buyer flow uses Quick Look on supported devices. [Fit calculation](truesize-app/api/app/geometry/fit.py) · [Room planner](truesize-app/web/lib/plan.ts) · [Android app](truesize-app/android)

The storefront uses Next.js, TypeScript, Tailwind CSS, and Google’s `<model-viewer>`. FastAPI serves the API and models. SQLite stores listings, jobs, quality reports, and model versions.

## Use of Codex

**During development**, we used Codex to trace the seller and buyer flows and verify the demo setup. The project’s refinement evaluation replays seller requests and checks the tool chosen, the size, and the outline against seller photos. In one live test, a side-button edit moved the tapped surface up to 2 mm. The model kept its overall dimensions and lost less than one percentage point of outline overlap in every checked view. [Evaluation scenarios](truesize-app/eval/refine/README.md) · [Live test report](truesize-app/eval/refine/results/mouseB_run_5/report.md)

**Inside the product**, the refine chat can escalate to `codex exec` for custom mesh work. For a scan, Codex writes and runs a repair script on the backend host. For generated models, the Colab worker can run Codex with photo evidence and scripts that worked on earlier products. The backend checks the candidate and the seller can compare versions before keeping it. [Local scan repair](truesize-app/api/app/codex_local.py) · [Colab repair](truesize-app/worker/stage_codex.py)

## Static showcase

The showcase runs the buyer catalogue and room planner in the browser. The seller demo replays the pitcher run and publishes a sample listing in the current browser tab. Photo and scan uploads, live AI, and floor-plan image reading are available in the local app below.

After installing the local Python and Node dependencies, build from the repository root with the API virtual environment active.

```bash
python truesize-app/tools/export_showcase.py --build
python -m http.server 4173 --bind 127.0.0.1 --directory truesize-app/web/out
```

Open [localhost:4173](http://localhost:4173). The export reads the committed demo database and copies the buyer assets it references. It checks the output against the public file list and Cloudflare Pages limits.

To publish, upload only `truesize-app/web/out` to a [Cloudflare Pages Direct Upload project](https://developers.cloudflare.com/pages/get-started/direct-upload/). The export needs no Cloudflare environment variables or secrets. You can also use Wrangler without adding it to the project's dependencies.

```bash
npx wrangler pages deploy truesize-app/web/out --project-name YOUR_PAGES_PROJECT --branch main
```

iPhone Quick Look uses the exported USDZ where available, including the lamp. Android uses the browser's AR options. Build the native Android app locally for in-room lamp controls.

## Run locally

Use Python 3.14 and Node.js 22 or newer. The demo catalogue runs in mock mode with the checked-in assets. It needs no OpenAI key or GPU.

**Windows.** Run `.\truesize-app\start.bat dev` from the repo root. The script sets up the API and web app and can start an HTTPS tunnel if you have configured one. [Windows setup](truesize-app/README.md#run-it)

**macOS or Linux.** Run the API and web app in separate terminals. Start both from your clone.

```bash
cd truesize-app/api
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python -m uvicorn app.main:app --port 8000
```

```bash
cd truesize-app/web
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The site forwards API and asset requests to port `8000`.

| To try | What to set up |
| --- | --- |
| Seller workflow without a GPU | From `truesize-app/`, run `api/.venv/bin/python tools/fake_worker.py --loop` (Windows uses `api\.venv\Scripts\python`). The worker returns a stored sample and marks the result as simulated. |
| Live photo generation | Run the [Colab worker](truesize-app/worker/README.md#running-the-worker) with a T4 GPU, the site’s HTTPS address, and the matching `WORKER_TOKEN` from `api/.env`. |
| Live GPT and custom repair | Set `AGENT_MODE=live` and `OPENAI_API_KEY` in `api/.env` for GPT. Sign in to the Codex CLI on the API host for local scan repairs. For worker-side edits, run the notebook’s optional Codex setup cell. |
| Camera and AR on a phone | Open the site through its HTTPS tunnel. For Android’s native path, build and install [TrueSize AR](truesize-app/AGENTS.md#layout). To install the iPhone seller app, follow [Install TrueSize Scan](docs/install-truesize-scan.md). |

### Run the checks

```bash
# From the repo root with the API virtual environment active
python -m pytest -q truesize-app/api/tests
```

```bash
# From truesize-app/web after npm ci
npx next typegen
npx tsc --noEmit
npm run lint
```

## Project links and credits

- **Product source.** [Web storefront](truesize-app/web) · [FastAPI backend](truesize-app/api/app) · [Colab worker](truesize-app/worker) · [Refine evaluation](truesize-app/eval/refine)
- **Reference experiments.** [Hunyuan multi-view generation](TrueSize_3D_Generation) · [Photogrammetry and metric calibration](truesize/README.md) · [Original architecture plan](docs/02-system-architecture.md)
- **Support and contributions.** Open a repository issue with the route, steps, and device or browser. [Issue tracker](https://github.com/ZhuohengChew/TrueSize/issues) · [Contributing](CONTRIBUTING.md)
- **Built by Team AnyView.** [ZhuohengChew](https://github.com/ZhuohengChew) · [goh1217](https://github.com/goh1217) · [mkuangdotcom](https://github.com/mkuangdotcom)
- **Demo data.** The recliner and ottoman samples credit the Amazon Berkeley Objects dataset (CC BY-NC 4.0). The desk lamp model is by [Grab3D](https://grab3d.com/models/furniture/desk-lamp/) (CC0 1.0). [Demo listing metadata](truesize-app/api/seed/seed.json)

## License

The code is released under the [MIT License](LICENSE), copyright Team AnyView (M. K. Foo, C. Z. Goh and Z. H. Chew). The demo assets keep their own terms: the recliner and ottoman come from the Amazon Berkeley Objects dataset (CC BY-NC 4.0, non-commercial use only), and the desk lamp model is by Grab3D (CC0 1.0). The team took the photos for the other demo products and made their 3D models, and they are covered by the MIT License with the code.
