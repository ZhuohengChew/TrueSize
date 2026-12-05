# 2. System architecture

## 1. Overview

Four parts. Only the Colab worker uses a GPU. The laptop runs light services only.

```mermaid
flowchart TB
    subgraph Phones["Phone or laptop browser"]
        BUY[Buyer pages]
        SELL[Seller Centre pages]
    end

    subgraph Laptop["Laptop: no GPU work"]
        TUN[ngrok tunnel, fixed address<br/>Cloudflare quick tunnel as fallback]
        WEB[Web app<br/>Next.js :3000]
        API[Backend API<br/>FastAPI :8000]
        DB[(SQLite)]
        FS[(File storage<br/>photos, glb, renders)]
        AG[Agent layer<br/>4 GPT agents + mock mode]
        GEO[Geometry service<br/>true-size, variants, fit maths]
    end

    subgraph Cloud["External services"]
        OAI[OpenAI API]
        COLAB[Google Colab T4<br/>pull worker: cut-out, Hunyuan3D,<br/>renders, overlap scores]
    end

    BUY & SELL --> TUN --> WEB
    WEB -- "/api/* proxied" --> API
    API --> DB & FS
    API --> AG --> OAI
    API --> GEO
    COLAB -- "1. asks for next job" --> TUN
    COLAB -- "2. posts result" --> TUN
```

Key decisions:

| Decision | Reason |
|---|---|
| One public address; the web app proxies `/api/*` to the backend | One tunnel, no cross-origin problems, the worker and the phones use the same URL |
| Colab **pulls** jobs; nothing connects into Colab | No tunnel on Colab, survives Colab restarts, closer to Colab's free-tier rules |
| All heavy steps (background cut-out, shape, texture, rendering) run in the worker | The laptop stays responsive |
| OpenAI key lives only in the backend `.env` | Never sent to the browser or to Colab |
| Every agent has a mock mode | The whole product runs with no key and no credit |
| Code computes numbers; GPT decides and explains | Results can be checked; GPT cannot invent a size |

## 2. Seller flow

```mermaid
sequenceDiagram
    autonumber
    actor S as Seller
    participant W as Web app
    participant A as Backend
    participant G as GPT agents
    participant C as Colab worker

    S->>W: Listing details, label photo
    W->>A: Save draft
    A->>G: Listing reader
    G-->>A: Size and attributes (structured)
    A-->>S: "Is 130 x 75 x 42 mm correct?"
    loop Each of 4 side views, then optional top and bottom
        S->>W: Take or upload photo
        W->>W: Local checks (blur, brightness, tilt)
        W->>A: Photo
        A->>G: Capture copilot
        G-->>S: Accept, or one retake instruction
    end
    S->>A: Generate 3D
    A->>A: Create job (queued)
    C->>A: Next job?
    A-->>C: Job + 4 to 6 photos
    C->>C: Cut-out, shape, texture, renders, overlap scores
    C->>A: Raw glb, renders, metrics
    A->>A: True-size scaling, proportion check
    A->>G: QA agent (photos, renders, numbers)
    alt Good
        G-->>A: publish(badge)
    else Shape is off, tries left
        G-->>A: regenerate(seed)
        A->>A: New job (back to queue)
    else A photo is the cause
        G-->>A: request_retake(view, instruction)
    end
    A-->>S: Review page: model, report, badge
    S->>A: Publish
```

## 3. Buyer flow

```mermaid
sequenceDiagram
    actor B as Buyer
    participant W as Web app
    participant A as Backend
    participant G as Fit assistant

    B->>W: Open product
    W->>A: Product, variants, model URLs
    W-->>B: 3D viewer, size chips, badge
    B->>W: Switch variant
    W-->>B: Variant model loads
    B->>W: View in your room
    W-->>B: AR at 100% size (TrueSize AR app on Android / Quick Look)
    B->>W: "Will it fit a 1.2 m gap, 60 cm deep?"
    W->>A: Fit question
    A->>G: Parse sentence into numbers
    A->>A: fit_calc (pure maths, tries both rotations)
    A->>G: Word the answer from the result
    A-->>B: Fits, 9 cm spare on each side
```

## 4. Generation job

### 4.1 States

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> claimed: worker takes it
    claimed --> cutout
    cutout --> shape
    shape --> texture
    texture --> uploaded: worker posts result
    uploaded --> scaling: backend
    scaling --> qa
    qa --> ready: publish decision
    qa --> queued: regenerate (while the score improves)
    qa --> queued: retexture, shape kept (while the score improves)
    cutout --> texture: retexture job skips shape
    qa --> needs_retake: photo problem
    claimed --> queued: no heartbeat for 3 min
    cutout --> failed
    shape --> failed
    texture --> failed
    needs_retake --> [*]
    ready --> [*]
    failed --> [*]
```

### 4.2 Worker protocol

All calls go out from Colab to the public address and carry `Authorization: Bearer <WORKER_TOKEN>`.

| Call | Purpose |
|---|---|
| `POST /api/worker/claim` | Returns the oldest queued job (id, seed, settings, photo URLs, `kind`) or `204` if none. `retexture` and `codex_edit` also carry `source_url`, the kept version: `retexture` skips the shape step and paints it again; `codex_edit` adds `spec`, `seller_words`, `history`, `library` (up to 8 Codex scripts that worked on other products, each with its product, seller's words, spec and score, so the same kind of fix can start from one) and `timeout_s`. `rerun_prepared` adds `prepare` (`view`, `box` as fractions), sharpened before the shape step |
| `POST /api/worker/jobs/{id}/progress` | State and percent; also the heartbeat, sent every 30 s |
| `POST /api/worker/jobs/{id}/result` | Multipart: `raw.glb`, renders and cut-outs (4 to 6 of each), `metrics.json`; a Codex edit also sends `script` and `log` |
| `POST /api/worker/jobs/{id}/fail` | Error text |
| `POST /api/worker/hello` | Sent when idle so the site can show "GPU worker online" |

If the worker is offline the site says so, the job waits in the queue, and nothing is lost. A claimed job with no heartbeat for 3 minutes returns to the queue.

### 4.3 What the worker does per job

1. Download the 4 side photos and, if given, the top and bottom photos.
2. Cut out the background (rembg), centre and pad: the tested `make_views.py` logic.
3. Shape with Hunyuan3D-2mv from the 4 side views only (its view slots are fixed to front, left, back, right). Unload the shape model.
4. Texture with Hunyuan3D-Paint. It renders 6 views of the mesh (4 sides, straight down, straight up), generates a coloured image for each, then bakes them into the texture. If a top or bottom photo exists, a small wrapper replaces the generated top or bottom image with the seller's photo before baking:
   - align the photo's cut-out to the mesh's top or bottom silhouette (search over 90° rotations, mirror, scale and shift; keep the best overlap);
   - if the best overlap is below 0.8, skip the replacement and only report it to QA;
   - raise that view's bake weight (default 0.05) so the real photo wins over the side views on that face.
   This is the default for the top and bottom because Hunyuan's baker blends the edges and fills the gaps best. Fine print the swap blurs (the views are about 512 px) is fixed afterwards by `project_photos` (§6).
   Unload the texture model. The two models never sit in memory together; this is what avoids the Colab RAM crash.
5. Render the model from the 4 side directions plus top and bottom.
6. Compute the silhouette overlap (IoU) between each cut-out and its render, for every photo given.
7. Post everything.

Open point to settle in phase 2: step 3 and 4 need a clean memory hand-over inside one long-running process. The current notebook does it with a session restart. The plan is to run each stage as a separate Python subprocess so memory is freed when it exits. See risk R2 in the plan.

## 5. Agent layer

### 5.1 Common design

- One module per agent. Each has a `run()` that takes typed input and returns typed output (JSON schema enforced by the API's structured output).
- Each agent has a **mock** implementation with fixed, realistic answers. `AGENT_MODE=mock|live` in `.env`.
- The model name is one setting (`OPENAI_MODEL`), default the cheapest vision-capable model available on the account.
- Images are downsized (longest side 768 px) and sent at low detail to keep cost small.
- Every call writes an `agent_event` row: agent, input summary, tool calls, decision, token count. The Agent timeline in the Seller Centre reads this table.

### 5.2 QA agent loop

```mermaid
flowchart TD
    IN[Job result arrives] --> M[Code computes evidence:<br/>W/L and H/L error, IoU per view,<br/>mesh checks: holes, floaters, face count]
    M --> P[GPT sees: each photo beside its render,<br/>the numbers, attempts used]
    P --> D{GPT calls one tool}
    D -->|publish| B[Badge set by code rule:<br/>Verified, Corrected, or Seller-stated]
    D -->|regenerate seed| Q[New job, attempt + 1]
    D -->|request_retake view, instruction| R[Seller is asked for one photo]
    D -->|flag_listing reason| F[Stated size contradicts photos:<br/>seller must confirm the size]
    D -->|retexture / project_photos / tint_region| T[Texture fixed, shape kept;<br/>re-scored, best version kept]
    T --> IN
    Q --> LIM{2 attempts in a row<br/>with no gain?}
    LIM -->|yes| BEST[Pick the attempt with the best score,<br/>mark as Corrected]
    LIM -->|no| IN
```

Guard rails enforced in code, not left to GPT:

| Rule | Value |
|---|---|
| Automatic attempts (regenerate and texture fixes) | No fixed count; quality comes before time. Attempts continue while the best score improves and stop after two attempts in a row with no gain. Free Colab GPU time per day is the only hard limit, and the seller can stop it at any time |
| Badge "TrueSize Verified" | Only if both ratio errors are within 10% and mean IoU is 0.80 or more |
| Publishing | Always needs the seller's click |
| Size shown to the buyer | Always the measured size of the final file |
| Regeneration settings | `steps` 30 to 80, `octree_resolution` 256 to 420, `guidance_scale` 3 to 9; anything else is dropped |
| Retake | Only for a view the seller actually gave |
| Flag | Only when a stated size exists |
| GPT unavailable or its answer rejected | The fixed policy in `agents/qa_agent.by_rule` decides; the timeline records why |
| After the last attempt | The attempt with the best score (outline match less proportion error) is shown |
| A retake or a size flag | Blocks publishing until a new run, a corrected size, or the seller's "the size is correct" |
| Texture fixes | Used instead of a full regeneration when the shape is right and only colours or details are wrong, so a good shape is never thrown away. Quality decides, not time: `retexture` for a texture that is wrong or blurry across the model, `project_photos` or `tint_region` for one region. Every version is re-rendered and scored (colour difference to the photos, outline match), and the best one is kept, including the version before the fix. Same stop rule as above |

The fixed policy, in order: a photo that matches better mirrored (retake, "left and right swapped"); proportions over 30% from the stated size while the unfitted model matches the photos at least as well (flag); one view under 65% and 15 points below the rest (retake that view); proportions or outline under the Verified limits while the score is still improving (regenerate with more steps, finer resolution for a weak outline, stronger guidance for wrong proportions); otherwise publish.

Thresholds are starting values. They are tuned on the test set in phase 7.

### 5.3 Tools per agent

| Agent | Tools (functions GPT may call) |
|---|---|
| Listing reader | none; returns structured output `{length_mm, width_mm, height_mm, confidence, source, material, questions[]}` |
| Capture copilot | none; returns `{accept, issues[], instruction}` |
| QA agent | `publish(reason)`, `regenerate(reason, steps, octree_resolution, guidance_scale)`, `request_retake(reason, view, instruction)`, `flag_listing(reason)`, `retexture(reason)`, `project_photos(reason, views, region?)`, `tint_region(reason, view, region, colour?)`. The seed is drawn by code. A region is a box on a photo; code turns it into texture pixels |
| Fit assistant | `fit_calc(space_mm, product_mm, clearance_mm)` |
| Refine agent (phase 3b) | Route A fixed operations on a tapped region (`scale_region`, `move_region`, `flatten`, `smooth_region`, `delete_region`, `fill_holes`, `remove_floaters`, `add_primitive`, `tint_region`); `codex_edit(seller_words, spec, region)` as a Colab job in which Codex writes and checks a geometry or texture script (the seller's words go in unchanged beside GPT's spec); `rerun_prepared(view, region)`; `retexture`, `request_photo`, `ask(question)` when the request is unclear, `set_finish`, `rotate`, `answer(text)`. Every edit passes a code acceptance check against the original photos; the stated size is locked. See `04`, phase 3b |

## 6. Geometry service (backend, CPU, each under a few seconds)

| Function | What it does |
|---|---|
| `true_size` | Existing logic: ratio check, per-axis fit to stated size, floor at y = 0, metres, non-metal material |
| `orient` | Rotate in 90° steps so the tagged front faces the viewer |
| `material` | Set metallic and roughness from the seller's finish choice |
| `variant_size` | Rescale the base model to a size variant's L, W, H |
| `variant_colour` | Recolour the base texture: shift hue and saturation toward the chosen colour, keep shading. Works for single-colour products; multi-colour products need a photo set per colour |
| `project_photos` | Sharpen detail from the seller's full-size photos on the finished texture, for fine print or a logo that Hunyuan's 512 px views blurred. Align each cut-out to the model's render from the same view (the pose search the worker already does; top and bottom also try 90° turns and a mirror), then copy photo pixels into the texture where that view sees the surface nearly head-on, blending at the edges. A view whose outline match is under 0.8 is skipped and only reported to QA. Optional region limits it to one box on a photo. Not the routine top and bottom step: that is the swap in §4.3 |
| `tint_region` | Shift the colour of one region toward the photo's colour there (or a given colour), keeping shading |
| `optimise` | Reduce texture to 1024 px and compress so phones load it fast |
| `fit_calc` | Compare product box with the space, both floor rotations, with clearance |

## 7. Data model

```mermaid
erDiagram
    PRODUCT ||--o{ VARIANT : has
    PRODUCT ||--o{ PHOTO : has
    PRODUCT ||--o{ JOB : has
    JOB ||--o| QA_REPORT : produces
    JOB ||--o{ AGENT_EVENT : logs
    PRODUCT ||--o{ AGENT_EVENT : logs
    VARIANT ||--o| MODEL_ASSET : shows
    JOB ||--o| MODEL_ASSET : creates
    JOB ||--o{ JOB : "parent of (versions)"
    PRODUCT ||--o{ REFINE_TURN : chat

    PRODUCT {
        int id
        string title
        string category
        float price
        string description
        float length_mm
        float width_mm
        float height_mm
        string size_source
        string finish
        string status
        string badge
    }
    VARIANT {
        int id
        int product_id
        string kind
        string name
        string colour_hex
        float length_mm
        float width_mm
        float height_mm
    }
    PHOTO {
        int id
        int product_id
        string view
        string path
        string check_result
    }
    JOB {
        int id
        int product_id
        string state
        int attempt
        int seed
        int progress
        datetime heartbeat_at
        string error
        string kind
        int parent_job_id
        string edit_json
    }
    REFINE_TURN {
        int id
        int product_id
        int variant_id
        string role
        string text
        string point_json
        string images_json
        int job_id
    }
    MODEL_ASSET {
        int id
        string glb_path
        string usdz_path
        float length_mm
        float width_mm
        float height_mm
    }
    QA_REPORT {
        int job_id
        float wl_error
        float hl_error
        float mean_iou
        string decision
        string summary
    }
    AGENT_EVENT {
        int id
        string agent
        string decision
        string detail_json
        int tokens
        datetime at
    }
```

`status`: draft, generating, needs_action, review, live. `badge`: verified, corrected, stated. `PHOTO.view`: front, left, back, right (required), top, bottom (optional), label, detail (a close-up sent in the refine chat). `JOB.kind`: generate, retexture, edit (made in the backend), codex_edit, rerun_prepared; every model version is a job with its own `raw.glb`, and `parent_job_id` points at the version it was made from. `REFINE_TURN.role`: seller or agent.

## 8. Backend API (browser-facing)

| Method and path | Purpose |
|---|---|
| `GET /api/products` | Catalogue (filter, search) |
| `GET /api/products/{id}` | Product, variants, model URLs, badge, QA summary |
| `POST /api/seller/products` · `PATCH /api/seller/products/{id}` | Create and edit a draft |
| `POST /api/seller/read-listing` | Listing reader. Form fields `title`, `description`, optional `label` photo and `product_id` (for the timeline). Stores nothing; works before the listing is saved. The form then saves the confirmed size with `size_source` `typed` or `label` |
| `POST /api/seller/products/{id}/photos` | Upload a view photo; returns the copilot's check |
| `POST /api/seller/products/{id}/generate` | Create a job |
| `GET /api/seller/products/{id}/job` | Job state and progress (polled every 3 s) |
| `GET /api/seller/products/{id}/timeline` | Agent events |
| `POST /api/seller/products/{id}/orient` · `/regenerate` · `/publish` | Review actions |
| `POST /api/seller/products/{id}/variants` | Add a variant; builds its model |
| `GET /api/seller/products/{id}/refine` | Refine chat: turns, versions (with renders, score, which one is shown), status. `?colour=` for a colour variant |
| `POST /api/seller/products/{id}/refine` | One seller message. Form fields `message`, optional `point` and `normal` (JSON, metres on the shown model), `radius_mm`, `colour`, and up to 4 `detail_photos` (pasted, dropped or picked in the chat; a photo alone is a message too). The chat is its own page, `/seller/{id}/refine`, opened from the review page. Returns the agent's reply, the tool, whether a new version was kept and the check's numbers |
| `GET /api/seller/products/{id}/versions/{job_id}/compare` | Before and after: both versions as true-size models, the changed area painted orange on each (when only part changed), and one sentence with the change in mm and cm² |
| `POST /api/seller/products/{id}/versions/{job_id}/use` | Show an earlier version again (undo). Sends the listing back to review |
| `POST /api/products/{id}/fit` | Fit check |
| `GET /api/status` | Worker online or offline, agent mode |
| `GET /files/...` | Photos, models, renders |

## 9. Screens

| Side | Route | Screen |
|---|---|---|
| Buyer | `/` | Home and catalogue |
| Buyer | `/product/[id]` | Product page: gallery, 3D, AR, badge, variants, fit check |
| Buyer | `/compare?a=&b=` | Side-by-side compare |
| Buyer | `/cart` | Mock cart |
| Seller | `/seller` | My products |
| Seller | `/seller/new` and `/seller/[id]/edit` | Listing form with listing reader |
| Seller | `/seller/[id]/capture` | Capture copilot (camera) and upload |
| Seller | `/seller/[id]/generate` | Job progress and agent timeline |
| Seller | `/seller/[id]/review` | Model beside photos, QA report, orient, publish, variants |

## 10. Folder layout (new project folder)

```
truesize-app/
  AGENTS.md            guide for coding agents (Codex, Claude): commands, rules, structure
  README.md            how to run
  start.bat            starts backend, web app and tunnel
  web/                 Next.js app (buyer and seller pages)
  api/
    app/
      main.py          FastAPI app
      routes/          buyer, seller, worker
      agents/          listing_reader, capture_copilot, qa_agent, fit_assistant, mock
      geometry/        true_size, variants, fit, optimise
      models.py        database tables
    data/              SQLite file and stored files (not in git)
    seed/              pre-generated demo products
    tests/
    .env.example
  worker/
    truesize_worker.ipynb   Colab notebook: install, then worker loop
  eval/                test set, accuracy script, results
  docs/                these documents
```

## 11. Security and privacy

- The OpenAI key and the worker token are in `api/.env`, which is not committed.
- The worker token is typed into the Colab notebook by the team member running it.
- The tunnel address is public while it runs. The seller routes are not protected (no login), so the tunnel is started only for testing and demos.
- Uploaded photos stay on the laptop. Downsized copies go to OpenAI for the checks and to Colab for generation.
- Only seller-supplied information is used for a product. No web lookup.

## 12. Production path (for the pitch, not built)

| Prototype | Production |
|---|---|
| Colab pull worker | Serverless GPU (for example Modal or RunPod) running the same worker code |
| SQLite and local files | Postgres and object storage with a CDN |
| Tunnel | Normal hosting |
| Role switch | Shopee seller and buyer accounts |
| 4 fixed views | More views and newer models (Hunyuan3D-2.1 needs about 24 GB) |
