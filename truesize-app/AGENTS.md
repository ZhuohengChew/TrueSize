# Guide for coding agents (Codex, Claude Code)

TrueSize is a Shopee-style prototype: a seller uploads photos, an AI pipeline builds a 3D model at real size, a buyer places it in their room with AR. Read `../docs/` first: `01` what it does, `02` architecture, `03` stack, `04` plan and phases.

## Layout

| Path | What |
|---|---|
| `web/` | Next.js 16 app (buyer and seller pages). Proxies `/api/*` and `/files/*` to the backend |
| `api/app/` | FastAPI backend: `routes/`, `geometry/`, `agents/`, `models.py`, `storage.py`, `config.py` |
| `api/seed/` | Pre-generated demo listings and the seed script |
| `api/data/` | SQLite file and stored files. Not in git. Safe to delete; `start.bat` rebuilds it |
| `api/tests/` | pytest. Light: no GPU, no network |
| `worker/` | Colab worker (GPU): `worker_loop.py` and four `stage_*.py` scripts. Edit the scripts, then run `build_notebooks.py`. Nothing here runs on the laptop |
| `tools/fake_worker.py` | Stand-in worker for testing the seller flow with no GPU; returns a stored sample model |
| `eval/` | Accuracy test set and results |
| `tools/tunnel.py` | Public HTTPS address for phones and Colab |
| `android/` | TrueSize AR app for Android (Kotlin, ARCore, SceneView). Opened from the product page by `truesize://ar?model=…`. Build: `cd android && gradlew assembleRelease`, then copy `app/build/outputs/apk/release/app-release.apk` to `web/public/truesize-ar.apk` |

## Commands

| Task | Command (from `truesize-app/`) |
|---|---|
| Start everything | `start.bat` (production) or `start.bat dev` |
| Backend only | `cd api && .venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload` |
| Web only | `cd web && npm run dev` |
| Backend tests | `cd api && .venv\Scripts\python -m pytest -q` |
| Web checks | `cd web && npx next typegen && npx tsc --noEmit && npx eslint .` (`typegen` makes the route types; without them `tsc` fails on a fresh copy) |
| Test the seller flow with no GPU | `api\.venv\Scripts\python tools\fake_worker.py` after pressing "Generate 3D model" |
| Rebuild the Colab notebooks | `api\.venv\Scripts\python worker\build_notebooks.py` |
| Rebuild demo listings | `cd api && .venv\Scripts\python -m seed.seed` |

## Rules

1. **No heavy jobs on the laptop.** Background cut-out, 3D generation, texture and rendering run only in the Colab worker. Never install torch, rembg or Hunyuan3D into `api/.venv`.
2. **Mock mode is the default.** Every GPT agent has a mock implementation. The whole product must run with `AGENT_MODE=mock` and no key.
3. **Never commit `api/.env`.** Keys are never written into code, logs or chat.
4. **Code measures, GPT decides and explains.** Sizes, ratios, overlap scores and fit margins come from code. The trust badge comes from `geometry.true_size.badge_for`, never from GPT.
5. **The size shown to a buyer is measured from the final `.glb`**, never copied from the seller's form.
6. **No real size, no AR.** A listing without a seller-stated size shows a 3D shape preview only.
7. **Only seller-supplied information** is used for a product. No web lookup.
8. glTF conventions: y is up, metres, model on the floor at y = 0. Length is the longer horizontal side.
9. Do not use Shopee logo files.
10. Next.js 16 differs from older versions; read `web/AGENTS.md` and the docs it points to before changing routing or config. Pages fetch data in client components through `lib/api.ts`.
11. Each backend change needs a test in `api/tests/`. UI text is plain English, sentence case.

## Status

See `../docs/04-implementation-plan.md` for phases and findings. Done: phases 0 and 1, the phase 2 seller flow, and the phase 3 QA agent (`api/app/agents/qa_agent.py`, wired in `jobs.finish_result`). The worker has run for real in Colab . Open in phase 2: top and bottom photo projection. Also built in phase 3: the listing reader (`agents/listing_reader.py`, `POST /api/seller/read-listing`). Phase 4 capture copilot built (`agents/capture_copilot.py`, `/seller/[id]/capture`), with the distance check from `app/framing.py` (u2netp cut-out model, fetched once into `api/data/models/`; `FRAMING=off` turns it off, and tests run with it off). Phase 5 colour variants built (`app/variants.py`, `/compare`, demo set from `tools/import_abo_variants.py`); every photo, job and QA query must say whether it wants the product's own rows or one variant's (`jobs.own_photos`, `jobs.latest_job(..., variant_id)`). Next: a live GPT run with a real key, then phase 3b.
