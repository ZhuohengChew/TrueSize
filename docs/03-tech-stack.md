# 3. Tech stack

Everything listed is free to use for this prototype except the OpenAI API, which is pay-per-use and can run in mock mode at no cost.

## 1. Summary

```mermaid
flowchart LR
    subgraph Front["Web app"]
        N[Next.js + TypeScript]
        T[Tailwind CSS]
        MV[model-viewer]
    end
    subgraph Back["Backend"]
        F[FastAPI + Python]
        S[SQLite + SQLModel]
        TR[trimesh + Pillow + NumPy]
        O[OpenAI Python SDK]
    end
    subgraph GPU["Colab worker"]
        H[Hunyuan3D-2mv + Paint]
        R[rembg]
    end
    Front --> Back --> GPU
    Back --> OA[OpenAI API]
```

## 2. Web app

| Tool | Used for | Why this one |
|---|---|---|
| **Next.js (App Router) + TypeScript** | Buyer and seller pages, proxy of `/api/*` to the backend | Named in our form; one app for both sides; easy to deploy later |
| **Tailwind CSS** | Shopee-style look (orange `#ee4d2d`, cards, mobile-first) | Fast to style without a design system |
| **`<model-viewer>` 4.x** (Google) | 3D viewer, AR button, dimension lines, exposure | Already proven in our viewer; AR with no app install |
| Browser **MediaDevices** (`getUserMedia`) | Camera in the capture copilot | Built in; needs HTTPS, which the tunnel provides |
| Browser **DeviceOrientation** | Level indicator (phone tilt) | Built in; iPhone asks the user for permission once |
| Canvas API | Local blur and brightness checks, ghost outline overlay | No extra library, instant feedback before any GPT call |
| `qrcode` (npm) | Phone handoff QR | Small and offline |

AR per platform:

| Phone | Mode | File |
|---|---|---|
| Android | TrueSize AR app (native ARCore, first choice), WebXR in Chrome (fallback) | `.glb` |
| iPhone | Quick Look | `.usdz`. model-viewer can create it from the `.glb` in the browser. If that proves unreliable on a real iPhone, we export `.usdz` in the worker instead. Verified in phase 1. |

All modes use `ar-scale="fixed"` so the buyer cannot resize the item. Checked in the model-viewer source: this turns scaling off in WebXR, sets `resizable=false` for Scene Viewer and `allowsContentScaling=0` for Quick Look. We set `ar-modes="webxr scene-viewer quick-look"`. WebXR is first because Scene Viewer closed immediately on our OPPO test phone, even with Google's sample model; WebXR opened. WebXR asks the buyer once for permission to use the camera for AR.

**Android AR app.** On the OPPO, WebXR placed the product off-centre and it kept swaying. The cause is model-viewer's WebXR mode: it never pins the item to an ARCore anchor and keeps moving it toward the latest floor reading. Checked over USB: Scene Viewer finishes itself inside `onCreate` even in 3D-only mode, with ARCore 1.57 and the Google app up to date, so it is the Google app's viewer that is broken on this phone, not ARCore. So Android now uses a small native app, `truesize-app/android/` (Kotlin, ARCore, SceneView 2.3.0 / Filament):

- The product is attached to an ARCore anchor on a measured horizontal plane, so it stays fixed while ARCore refines its map.
- Instant placement is off: it is only placed on a measured plane, never at a guessed distance.
- The Depth API is on where supported (it is on the OPPO).
- Scale is never editable. The model is shown 1 unit = 1 metre, with no re-scaling or re-centring.
- The top bar shows the size measured from the loaded `.glb`.
- Drag moves the anchor along the floor. Two-finger twist turns the product around the vertical axis only.

The web page opens it with a Chrome intent link (`truesize://ar?model=…&title=…`). If the app is missing, Chrome goes to `/ar-app`, which offers the APK (`/truesize-ar.apk`, built locally, not in git) or in-browser AR (`?ar=web`). iPhone stays on Quick Look.

Test phones: the OPPO Find X9 series is on Google's ARCore supported-device list with Depth API support. Any phone on that list, and any iPhone from the last several years, can run the AR.

## 3. Backend

| Tool | Used for | Why |
|---|---|---|
| **Python 3 + FastAPI + Uvicorn** | API, job queue, file serving | Same language as the 3D tools; named in our form |
| **SQLite + SQLModel** | Products, variants, jobs, reports, agent events | One file, no server, enough for a prototype |
| Local folder `api/data/` | Photos, models, renders | No cloud account needed |
| **trimesh + NumPy** | True-size scaling, orientation, size variants, measuring | Already used in `true_size.py` |
| **Pillow** | Downsizing images, recolouring textures for colour variants | Light |
| **OpenAI Python SDK** (Responses API) | The four agents: vision input, structured output, function calling | Official SDK |
| pytest | Tests for geometry, job states, agents in mock mode | |

Job queue: a table in SQLite. No Redis or Celery; one worker and a handful of jobs do not need them.

## 4. AI models

| Model | Role | Runs on | Cost |
|---|---|---|---|
| **OpenAI GPT (vision + function calling)** | Listing reader, capture copilot, QA agent, fit assistant | OpenAI API | Pay per use. See section 7 |
| **Tencent Hunyuan3D-2mv** | 3D shape from 4 side views (top and bottom are not accepted) | Colab T4 | Free |
| **Tencent Hunyuan3D-Paint (turbo)** | Texture; its generated top and bottom views are replaced by the seller's photos when given | Colab T4 | Free |
| **rembg (isnet-general-use)** | Background cut-out | Colab T4 | Free |

The OpenAI model is one setting, `OPENAI_MODEL`. We start with the cheapest vision-capable model on the account and switch to a stronger one only for the QA agent if the cheap one judges badly. The exact model name is chosen in phase 3 from the account's model list.

## 5. GPU worker

| Tool | Used for |
|---|---|
| **Google Colab, free T4** (15 GB GPU memory, 12.7 GB RAM) | Runs the worker notebook |
| Our tested notebook setup | Pinned `transformers==4.48.3`, `diffusers==0.32.2`, `huggingface_hub<1.0`; fp16 memory-mapped UNet load; no CPU offload |
| `requests` | Pulling jobs and posting results |
| Hunyuan's mesh renderer or pyrender | The 4 check renders |
| OpenCV / NumPy | Silhouette overlap (IoU) |

Limits: the browser tab must stay open, sessions last about 3 hours, the first start takes about 20 minutes to install and download models, one job at a time (about 10 minutes each).

## 6. Development and operations

| Tool | Used for |
|---|---|
| **OpenAI Codex** | Development agent for defined workstreams (see plan, section 6) |
| Claude Code | Development agent |
| `AGENTS.md` | One instruction file both coding agents read |
| Git + GitHub | Source control; task and review history |
| **ngrok** (free account) | Fixed HTTPS address for phones and for Colab, set by `NGROK_AUTHTOKEN` and `NGROK_DOMAIN` in `api/.env`. Same address every start. Free plan shows a "You are about to visit" page once per browser |
| cloudflared quick tunnel | Fallback when `NGROK_DOMAIN` is empty. No account. The address changes each time it starts |
| `start.bat` | Starts backend, web app and tunnel together |

Installed on the laptop already: Node 22, npm 10, Python 3.14, Git. To install: `ngrok` (`winget install ngrok.ngrok`, plus a free account), or `cloudflared` as the fallback.

## 7. Cost

| Item | Cost |
|---|---|
| Colab, tunnel, all libraries | Free |
| OpenAI API | No free tier for API use. With a small model and downsized images, one full listing (1 listing read, 4 to 8 photo checks, 1 to 3 QA checks) is expected to cost well under RM 0.50. To be measured in phase 3 and written here |

Cost controls:
- `AGENT_MODE=mock` is the default. Live mode is switched on only when testing agents and for demos.
- Images are downsized and sent at low detail.
- Local checks (blur, brightness, tilt) run first; GPT is called only for photos that pass them.
- A spending limit is set in the OpenAI dashboard by the key's owner.
- Token use per call is stored and shown in the timeline.

## 8. Not used, and why

| Option | Why not |
|---|---|
| Blender headless | Removed with the quick mode; trimesh covers our needs |
| TRELLIS.2, Hunyuan3D-2.1 | Need more than the free T4 |
| SAM 3 / Grounded SAM | rembg is enough for single products on plain backgrounds |
| Hosted 3D APIs (Meshy and similar) | Paid, and our own pipeline works |
| Cloudflare R2, Vercel, Railway | Optional last phase; not needed to demo |
| Redis, Celery, Postgres | Too heavy for one worker and a demo catalogue |
| Native mobile app | Web AR needs no install |

## 9. Licences

- Hunyuan3D-2: Tencent Hunyuan Community Licence. Not available in the EU, UK or South Korea. Fine for a Malaysian prototype; a commercial launch needs a licence review.
- model-viewer: Apache 2.0. trimesh, FastAPI, Next.js: MIT. rembg: MIT.
- The site imitates Shopee's layout for a Sea-hosted hackathon and is labelled "Prototype" on every page. It does not use Shopee's logo files.
