# 4. Implementation plan

Status: **Approved for the Malaysia edition (5 Dec 2026).** Live state: [Progress](PROGRESS.md).

| Phase | State |
|---|---|
| 0 Setup | Built. Open: team runs the worker spike in Colab (`truesize-app/worker/spike_two_stage.ipynb`) |
| 1 Buyer core | Built. Product page checked on the OPPO through the tunnel. Open: the ruler test in AR (a person must hold the phone), and an iPhone test |
| 2 Seller core and worker | Seller flow built and tested end to end. Worker run for real in Colab: mouse B (3 attempts, too tall from high-angle photos) and a recliner chair (Verified on the first attempt, proportions within 7.5%, match 92%). Open: top and bottom photo projection, and extra photos for surfaces the four views miss (the inside of the chair arms) |
| 3 GPT agents | QA agent built and tested in mock mode and with a scripted GPT (39 backend tests). QA agent reads the title and description; missing parts shown on the review page; listing reader built (74 backend tests). QA run on real Colab output (mock mode), with the high-angle retake rule added from it. Open: a live run with a real key (label photos are only read live); the cost per listing |
| 3b Refine chat | Built in mock mode: route A operations (`geometry/edit_ops.py`), the acceptance check (`geometry/acceptance.py`), backend scoring (`geometry/scoring.py`), `agents/refine_agent.py`, versions and undo, and the chat panel on the review page. "Done when" (a), (c), (d), (e) pass in tests and in the browser. Worker `codex_edit` and `rerun_prepared` are written but not yet run in Colab. Open: the Codex spike and a GPT check with the hackathon credits. QA texture tools (`retexture`, `project_photos`, `tint_region`), the score-based stop rule and the Hunyuan top/bottom swap are built too; the swap and `retexture` still need a Colab run |
| 4 Capture copilot | Built: camera page (`/seller/[id]/capture`) with a tilt-sensor level guide and live darkness warning; each upload is checked (tilt, blur, light, size) and stored with the photo; GPT adds framing checks in live mode. Checked on the OPPO: 79° from above rejected, 6° level accepted. Distance hint added: a small cut-out model (u2netp via onnxruntime, CPU, about 0.4 s a photo, `api/app/framing.py`) finds the product; the copilot flags a product (or something touching it) running off the edge, too close (over 90% of the frame) and too small (under 20%). A side photo more than 50% bigger or smaller than the front only gets a tip, not a retake: the worker rescales each cut-out on its own (`stage_cutout.py`), so distance changes perspective, not scale, and a big product against a wall cannot always be shot from as far. The camera shows the front photo's size as green guide lines; Retake on the photos page and the step buttons open the camera at any view. Checked on the OPPO (mouse): a cloth pressed against the mouse was flagged, since the generator's cut-out would take it in too. Fixed on the way: with `cacheComponents` a revisited camera page came back black. Clear-surface and contrasting-background tips added after a cluttered desk spoiled a model (section 10). Open: iPhone test (no device), GPT check with a real key; usability improvements U1 to U7 (section 10) |
| 5 Variants and compare | Colour variants built: each colour has its own photos, Colab job and model (`api/app/variants.py`; `variant_id` on photos, jobs and QA reports). A colour's job never touches the product's own model, cover or status, and buyers see a colour only once its model is ready. Product page colour swatches switch model, photos, size and badge; `/compare` shows two colours or two products at the same scale (pinned camera distance, zoom off, turning one turns the other) with a size table. Demo set: an ABO ottoman in Tan, Grey and Light Blue (`tools/import_abo_variants.py`, ABO spin photos, CC BY-NC 4.0, credited on the page). ABO's dimension field for it is the shipping box; the size comes from the listing text. The ottoman and the Verified recliner are in the demo seed (`api/seed/`, colours included), so a fresh setup shows all four listings with no GPU. Open: a seller screen to add colours (the import script stands in), size variants |
| 6 to 7 | In progress; see [Progress](PROGRESS.md) |

Findings from phases 0 to 2:

- `truesize-app/` lives in this monorepo; no second `git init` for the app alone.
- A listing with no seller-stated size shows a 3D shape preview only: no size lines, no AR.
- **AR on Android uses our own ARCore app.** On the OPPO test phone, Google's Scene Viewer closes at once, even with Google's own sample model and in 3D-only mode (checked over USB). In-browser AR (WebXR) opened but placed the product off-centre and kept swaying, because model-viewer does not anchor it. The native app in `truesize-app/android/` anchors the product to the measured floor with the scale locked. WebXR stays as the fallback, Quick Look for iPhone. See `03` for details.
- **Photo match is scored after a camera-pose search.** Sellers photograph from above (25 to 40 degrees on our mouse photos), so a level render matched only 64 to 86%. The worker now searches camera height and side angle per photo; both mice then score 90 to 95%. The found camera height is stored and can drive capture advice in phase 4.
- **Photos from above make the model too tall; the QA now asks for a level retake.** The first real worker run on Colab (mouse B, 3 attempts, about 15 minutes each) came out 25 to 37% too tall every time. The pose search found every side photo taken 25 to 40 degrees above. The shape model assumes level photos, so a new seed cannot fix it. When the proportions miss and a side photo is 25 degrees or more above, the QA asks for a level retake of that photo (and names the others). It no longer regenerates or flags the stated size in that case. Code enforces this even when GPT proposes otherwise.
- The match is scored on the model fitted to the stated size, which is what buyers see.
- **3D colours now match the seller's photos.** The generator paints slightly darker and warmer than the photos (the ottoman's tan and grey drifted toward orange), and the viewer brightened every model 1.5 times. On the phone the ottoman rendered 15 to 35% lighter than its photos, with grey looking taupe. The model build now scales each texture channel so its median matches the product in the photo cut-outs (capped between 0.7 and 1.4, logged as `colour_gain`), and the viewers use exposure 1. Rendered colours are now within 8 to 12% of the photos with the same hue.
- Demo listings carry real scores from `stage_render.py`. Mouse A is "TrueSize Verified" (proportions -6.3% and +7.7%, match 93%). Mouse B is "Size corrected" (height +19.8%).
- Turning the model, or correcting the size or finish, rebuilds it from the stored generator output in about a second. No GPU.
- Regenerating a live listing takes it offline until the seller publishes again.
- Textures are kept at full 2048 px (accuracy first) and stored as JPEG, which makes the file much smaller.
- **The QA agent can tune the generator, not only reroll it.** A regeneration carries a new seed plus `steps`, `octree_resolution` and `guidance_scale`, kept inside a tested range by code. After the automatic attempts, the attempt with the best score is the one shown, not simply the last.
- **A wrong stated size is told apart from a wrong shape.** If the generator's proportions are more than 30% from the stated size and fitting the model to that size did not improve the match with the photos, the listing is flagged for the seller instead of regenerated.
- **GPT failure never blocks a job.** No key, no credit, a timeout or an answer that breaks a rule all fall back to the fixed policy, and the timeline says so.
- `tools/fake_worker.py` stands in for Colab in tests. Its results are marked as samples in the Seller Centre.
- The tested tools were copied, not moved; `truesize/` is left as it was.

Revised plan: optional top and bottom photos (texture and QA only; the shape model takes side views only), AR scale facts checked against the model-viewer source and the ARCore device list, QR limited to laptops, worker spike moved forward, reuse of the tested `truesize/` code.

## 1. Review of the idea

The idea as described: *a mock Shopee site with a seller page (upload pictures, give description and context for a better model) and a buyer page (view the model, use AR).*

This is the right shape for the product. It shows the whole story end to end and gives the GPT agents a real place to work. What it leaves out:

| # | Left out | Why it matters | Where it is covered |
|---|---|---|---|
| 1 | **How the true size gets in.** Photos carry no scale. | Without L × W × H there is no true size and no AR value | Size fields, listing reader, label photo (S2, S3) |
| 2 | **The 10-minute wait.** Generation is not instant. | A seller staring at a spinner is a bad demo | Job queue with live status; seller can leave; pre-generated demo listings (S6) |
| 3 | **Review before publish.** | AI output can be wrong; the seller must approve | Review page, orientation fix, regenerate, retake (S9) |
| 4 | **What happens when the result is bad.** | This is where GPT earns its place | QA agent with regenerate and retake decisions (S8) |
| 5 | **Where GPT acts, visibly.** | Judges need to see the AI working, not hear about it | Agent timeline (S11), four named agents |
| 6 | **Trust signal for the buyer.** | "Is this size real?" is the core promise | Three-level badge (B6) |
| 7 | **Laptop buyers.** AR needs a phone. | Judges may open it on a laptop | QR handoff (B5) |
| 8 | **iPhone and Android differ.** | AR silently fails on one of them otherwise | `.glb` and `.usdz` paths, tested on both (B4) |
| 9 | **HTTPS.** Camera and AR do not work on plain `http`. | Nothing works on a phone without it | Tunnel |
| 10 | **Model orientation and material.** | A model facing backwards or rendered as dark metal looks broken | Orient and material steps |
| 11 | **File size on mobile data.** | A 20 MB model loads slowly on stage | Optimise step |
| 12 | **GPU worker offline, GPT unavailable, no credit.** | The demo must survive all three | Queue keeps jobs; mock mode; seeded listings |
| 13 | **Proof of accuracy.** | "True size" is a claim that needs numbers | Test set and accuracy table (phase 7) |
| 14 | **Variants, compare, fit check.** | Promised in the form | Phases 5 and 6 |
| 15 | **Honest limits.** | Glass, mirrors, thin wire items fail | Copilot warns; listed in the pitch |
| 16 | **Where Codex fits.** | It is a judging criterion | Section 6 |
| 17 | **Top and bottom of the product.** The shape model only takes the 4 side views | Some products are judged by their underside or top (labels, ports, feet) | Optional top and bottom photos, used for texture and QA ([01, 5.4](01-project-description.md#54-top-and-bottom-views)) |

## 2. Confirmed requirements

| Topic | Decision |
|---|---|
| Build timing | One-day hackathon build at the Malaysia edition |
| Who writes code | Claude Code and Codex are both acceptable; GPT or Codex must be part of the system |
| Generation | Live through a Colab pull worker, plus pre-generated demo listings |
| OpenAI key | Uncertain whether billing is active. Use the cheapest model. Mock mode must exist |
| Hosting | Laptop plus free tunnel |
| Features | Fit check, colour and size variants, live capture copilot, side-by-side compare, on top of the core |
| Demo items | The two mice for now; furniture later |
| Fairness rule | Only seller-supplied context is used for a product. No web lookup of extra data |
| Roles | Role switch, no login |
| AR phones | Android and iPhone |
| Laptop load | No heavy local jobs. All heavy steps run in Colab |

## 3. Phases

```mermaid
flowchart LR
    P0[0 Setup] --> P1[1 Buyer core]
    P1 --> P2[2 Seller core + Colab worker]
    P2 --> P3[3 GPT agents]
    P3 --> P3B[3b Refine chat]
    P3 --> P4[4 Capture copilot]
    P3 --> P5[5 Variants + compare]
    P3 --> P6[6 Fit check]
    P3B --> P7
    P4 & P5 & P6 --> P7[7 Accuracy, polish, demo]
```

After phase 1 there is always a working demo. Each later phase adds to it without breaking it.

### Phase 0: Setup

| Task | Result |
|---|---|
| Create `truesize-app/` with `web/`, `api/`, `worker/`, `eval/`; `git init` | Clean repository |
| `AGENTS.md`: structure, commands, rules (no heavy local jobs, mock mode default, never commit `.env`) | Both coding agents follow the same rules |
| Backend skeleton, database tables, file storage | `GET /api/status` answers |
| Web skeleton with Shopee-style header, role switch, "Prototype" label | Both sides reachable |
| Seed script: load the two mouse models as live listings | Catalogue is not empty |
| Move the tested code from `truesize/` (`true_size.py`, `make_views.py`, `render_preview.py`, tests) into the new structure; `TrueSize_3D_Generation/` is a duplicate and is left untouched | One copy of each tool |
| Worker spike in Colab, run by the team while phases 0 and 1 are built: one script that runs shape, then texture, as two subprocesses in one session with no manual restart | Risk R2 settled before phase 2 depends on it |
| `start.bat` and tunnel instructions | One double-click start |

**Done when:** the site opens on the laptop and shows two seeded products.

### Phase 1: Buyer core

| Task | Result |
|---|---|
| Catalogue with category filter and search | B1 |
| Product page: gallery, price, description, mock cart | B2, B10 |
| 3D viewer with size chips and dimension lines | B3 |
| AR button: native ARCore app on Android (WebXR fallback), Quick Look on iPhone, scale locked; test on one Android (OPPO Find X9) and one iPhone | B4 |
| "Move your phone slowly" hint before placing | Better surface map, better scale |
| QR handoff, shown only on a laptop | B5 |
| Badge with explanation sheet | B6 |

**Done when:** on both phones, Mouse B appears on a real desk in AR, a ruler held against it reads 13 cm within 5 mm, and a pinch does not resize it. The measured error is written down for the pitch.

### Phase 2: Seller core and Colab worker

| Task | Result |
|---|---|
| My products list, listing form with size and context fields | S1, S2, S12 |
| Upload 4 required side photos plus optional top and bottom, with view tags | S4 |
| Job table, worker endpoints, heartbeat, requeue on timeout | Queue |
| Worker notebook: install cells from the tested notebook, then a loop that claims, cuts out, generates, renders, scores, posts | Colab worker |
| Stage isolation so shape and texture never share memory | No RAM crash |
| Backend post-processing: true size, orient, material, optimise | S7 |
| Progress page, review page (model beside photos, orient, regenerate, publish) | S6, S9 |
| Last, after the rest works: top and bottom photo projection, a wrapper around the paint step that swaps in the real photo after silhouette alignment (`02` §4.3); top and bottom renders and IoU (renders and IoU **built**). Moves to phase 7 if phase 2 runs late | Real top and underside |

**Done when:** uploading the Mouse A photos in the Seller Centre produces a live listing with no manual step other than "Generate" and "Publish", and stopping Colab mid-job leaves the job safely queued. With a bottom photo of Mouse A added, the underside of the model shows the real feet and label; without it, the job still succeeds.

### Phase 3: GPT agents

| Task | Result |
|---|---|
| Agent layer with mock and live modes, event logging | Base. **Built** |
| QA agent with the four tools and the code guard rails | S8. **Built** |
| Agent timeline | S11. **Built** (review page) |
| QA agent reads the seller's description and context (for example "has a side scroll wheel", "cable detaches") and checks the renders for those parts; a missing part named in the description counts against publish | GPT judges against what the seller said, not only the outline. **Built** (backend): GPT lists `missing_parts`; code keeps only parts whose words are in the listing; a publish with a missing part becomes a regeneration at a finer `octree_resolution` while attempts remain, otherwise the seller is told. Mock mode cannot see images, so it does not check parts |
| Listing reader: text and label photo to confirmed size | S3. **Built**: `agents/listing_reader.py` and `POST /api/seller/read-listing`. GPT reports numbers as written; code converts units, sets length as the longer side, checks every number is quoted from the description, and asks when the label and description disagree by more than 5%. Mock mode reads the text only. On the form: "Let AI read the size", nothing filled until the seller confirms (layout from the team's UI design) |
| QA agent texture fixes: `retexture` (the `retexture` worker job from phase 3b, brought forward), `project_photos` and `tint_region` as tools, the region found by comparing each photo with its render; used instead of a full regeneration when only colours or details are wrong; every version scored and the best kept (`02` §5.2) | A good shape is kept and its texture brought as close to the photos as possible |
| Live run with a real key on a real Colab result (worker notebook run end to end, T5) | Proves GPT plus Colab together, not only the fake worker |
| Choose the model; measure cost per listing; write it into the tech stack | Cost known |

**Done when:** (a) with mock mode everything runs with no key; (b) with live mode, a deliberately wrong stated size (for example height doubled) is flagged, and a deliberately bad photo set triggers a retake request for the right view; (c) on a real Colab job, a description naming a part the model lacks stops a plain publish.

Note on what GPT can change. The shape generator (Hunyuan3D-2) takes photos only; it has no text input. So the QA agent uses the description to judge the result and acts through the levers it has: new seed and settings, a retake of one photo, a size flag. Changing the model itself from the seller's words is phase 3b.

### Phase 3b: Refine chat

The seller reviews the model, finds a part that is wrong, and tells the AI in a chat beside the viewer, the way one prompts ChatGPT or Claude: "the scroll wheel is missing", "the base should be flat", "this knob should stand out 1 mm more", "this side is lighter in real life". They tap the spot on the model; a close-up photo is optional. The refine agent reads the message, the tapped spot, the original photos, the description and the measurements, chooses a route, and shows the new version beside the old one. The seller keeps or undoes it. If the request is unclear (which part, how much, no photo shows it), the agent asks one short question before it starts a Colab job; a clear request goes ahead at once. To the seller it is one chat, like talking to Codex or ChatGPT; the routes below are hidden.

The original photos are the ground truth. What the seller describes is usually already in the photos and was lost by the generator (photos are shrunk to about 512 px; `octree_resolution` limits thin parts), so every edit is checked against those photos, not against the text alone.

Three routes, from the most reliable to the most open:

| Route | What it does | Where | Typical requests |
|---|---|---|---|
| A. Fixed operations | GPT picks one tested operation on the tapped region: `scale_region(axis, mm, falloff)`, `move_region`, `flatten(plane)`, `smooth_region`, `delete_region`, `fill_holes`, `remove_floaters`, `add_primitive(box, cylinder, d, at)`, `tint_region(colour)` | Backend, trimesh, seconds | Flatten the base, thicken or raise a knob, delete a fragment, lighten one side |
| B. Codex edit job | Codex runs non-interactively (Codex CLI `exec` mode) with the mesh, all the photos including close-ups, the tapped region, the seller's exact words, GPT's spec (the region, the target change in mm or colour, which photos show it, what counts as done), a summary of the chat and the earlier attempts with their scores. It writes a geometry or texture script (may call the route A library and `project_photos`), renders the result, compares it with the photos and iterates, then returns a new `.glb` and the script | Colab, isolated, a few minutes | Free-form local fixes route A cannot express, in shape or in texture |
| C. Photo preparation and rerun | Crop tighter and sharpen the region the seller pointed at, then regenerate at a higher `octree_resolution` | Colab, about 10 minutes | A part that is clearly in the photo but missing from the model |

Plus `retexture(reference_photo?)` (paint stage only on the kept shape), `request_photo(view or part, instruction)`, `set_finish`, `rotate`, and `answer(text)` for a request no route can do, which the agent explains instead of faking.

Editing the photos with an image model to add a part (for example `gpt-image-1`) is not planned: the part is normally already in the photo, and a painted part is evidence the seller did not supply. It can be tried later as an experiment.

Region selection: the tapped point is cast onto the mesh; the region grows by surface distance up to a radius the agent sets (default 10 mm), shown highlighted to the seller before anything runs.

| Task | Result |
|---|---|
| **Spike first (half a day):** run Codex in Colab on the Mouse A mesh and photos with "flatten the base" and "make the scroll wheel stand out 1 mm"; record outline match before and after, time and cost | Decides whether route B is a demo feature or a stretch goal |
| Chat panel on the review page; tap marks a point (raycast), region shown highlighted; optional close-up upload stored as view `detail` | Seller points at the problem |
| Route A operations in `geometry/edit_ops.py` with tests (Codex workstream) | Reliable, fast fixes; also the library route B calls |
| `agents/refine_agent.py`: routes, tools, mock mode with keyword rules, guard rails | S13 |
| Worker job types `codex_edit`, `retexture` and `rerun_prepared` | Routes B and C, texture fixes in about 3 minutes |
| Acceptance check in code after every edit (below) | No edit makes the model less true |
| Model versions: compare old and new, undo, the edit script kept with the version | Seller never loses a good model; edits are inspectable |
| Chat turns, scripts and check results in the agent timeline | Judges see GPT and Codex acting on the seller's words |

Acceptance check, enforced in code for every route; a failing edit is discarded and the agent says why:

| Rule | Value |
|---|---|
| Outline match against the **original** photos | Must not drop by more than 1 point in any view |
| Stated size | Locked; chat never changes it, only the size field does |
| Change outside the selected region | Under 0.5 mm; texture pixels outside it unchanged |
| Texture edit | Colour difference to the original photos in the region must drop |
| Faces removed | At most 15% |
| Mesh | Still one closed solid on the floor at y = 0 |
| Badge | Recomputed by code; the badge sheet says "Edited by seller" with the list of edits |
| Colab runs from chat | No fixed count. For each seller message, jobs keep running while the score improves; after two attempts in a row with no gain the best version is shown. Free Colab GPU time per day is the only hard limit, and the seller can stop at any time |
| Codex job | Isolated in Colab. In: mesh, region, the seller's exact words, GPT's spec, a summary of the chat so far, every photo (including `detail` close-ups), and the earlier attempts with their scripts and scores, so each job builds on the last instead of starting fresh. Out: only `.glb`, script and log; a 30-minute limit per job, only to stop a stuck job; no access to the backend or keys other than its own |
| Publishing | A changed model goes back to review and needs the seller's publish |

If Codex or GPT is unavailable (no key, no credit), route A still works in mock mode by keyword rules.

Buyers do not edit models. A buyer's "the size or shape looks wrong" report goes to the seller as a note on the listing.

**Done when:** on the Mouse A model, (a) "delete this" on a tapped fragment and "the base should be flat" succeed through route A in seconds; (b) "make the scroll wheel stand out 1 mm" succeeds through route A or B and the outline match holds; (c) "the left side is lighter in real life" changes the texture; (d) an edit that would break the outline match is rejected with a plain reason; (e) everything in (a) and (d) runs in mock mode with no key.

### Phase 4: Capture copilot

| Task | Result |
|---|---|
| Camera page with ghost outline per view and step indicator; top and bottom steps marked "optional, skip" | S5 |
| Level indicator from tilt sensor; distance hint from how much of the frame the object fills | S5 |
| Local blur and brightness checks | Instant feedback |
| GPT check per accepted shot; one plain instruction on failure | S5 |

**Done when:** a first-time user captures 4 accepted views of an object in under 3 minutes on both phones, and a tilted or cropped shot is rejected with a useful instruction.

### Phase 5: Variants and compare

| Task | Result |
|---|---|
| Seller adds size and colour variants; backend builds variant models | S10 |
| Variant switch on the product page | B7 |
| Compare page: two models, same scale, difference table | B8 |

**Done when:** switching size changes the measured chips to the variant's size, a recoloured mouse looks plausibly recoloured, and two products stand side by side at correct relative size.

### Phase 6: Fit check

| Task | Result |
|---|---|
| `fit_calc` with both rotations and clearance; tests | Maths |
| Fit assistant: sentence to numbers, tool call, worded answer; number fields as a fallback input | B9 |

**Done when:** ten test sentences (mixed cm, m, inches; two and three dimensions) give correct verdicts, and the answer never contains a number that `fit_calc` did not produce.

### Phase 7: Accuracy, polish, demo

| Task | Result |
|---|---|
| Test set: every product with ruler-measured size; script reports ratio error and IoU per product | Accuracy table for the pitch |
| Tune QA thresholds on the test set | Fewer wrong decisions |
| Furniture and decor listings (when photos arrive) | Pitch-relevant catalogue |
| Empty, loading and error states; mobile layout pass | Build quality |
| Demo script (6 minutes), backup video recording, pre-generated listings checked | Demo ready |
| Optional: deploy to Vercel and Railway for a permanent link | Only if the team wants it |

**Done when:** a teammate who has not seen the product completes the demo script on a phone without help.

## 4. Suggested timeline

Targets, not promises; phase 2 carries the most technical risk.

| Order | Phases |
|---|---|
| First | 0 and 1 |
| Next | 2 |
| Then | 3 |
| Then | 3b |
| Then | 4, 5, 6 (cut scope here first if late) |
| Last in the plan (polish and demo) | 7 |

## 5. Testing

| Level | What | How |
|---|---|---|
| Unit | Geometry (true size, variants, fit), job state machine, agents in mock mode | pytest; seconds; safe to run on the laptop |
| API | Seller flow with a fake worker script that posts a stored model | pytest; no GPU |
| End to end | Real Colab job | Manual, in Colab |
| Device | AR and camera on one Android and one iPhone | Manual checklist per phase |
| Accuracy | Test set | `eval/` script; results kept in the repo |

Nothing heavy runs on the laptop. The fake worker lets every phase be tested without Colab.

## 6. Use of Codex

Judging criterion 6 in the briefing is "Use of Codex: depth of Codex's contribution to building the product". Using GPT inside the product does not by itself score on this criterion, and work done by Claude does not either. This is the team's call; the plan below keeps the option open at low cost.

Recommended: give Codex its own clearly bounded workstreams and keep the evidence.

| Codex workstream | Why it suits Codex | Evidence to keep |
|---|---|---|
| Accuracy loop (phase 7): run the test set, read the errors, propose and apply pipeline changes, re-run | Measurable before and after | Error table per iteration, Codex task logs |
| Refine edits (phase 3b): the route A operation library, and Codex itself as the route B edit job inside the product | Codex both builds and runs in the product | Spike results, edit scripts per version, pull request |
| Fit check (phase 6) | Self-contained, test-driven | Pull request and tests |
| Variants and compare (phase 5) | Self-contained | Pull request |
| Code review of every phase | Cheap, continuous | Review comments |

`AGENTS.md` and these documents are written so Codex can pick up any phase. If the team prefers Codex to build more, any phase after phase 0 can be assigned to it.

## 7. What the team needs to do

| # | Task | Steps | Needed by |
|---|---|---|---|
| T1 | **Approve or correct these documents** | Read the four files; reply with changes | Now |
| T2 | **OpenAI key** | The key pasted in chat should be treated as exposed. 1. Open platform.openai.com, API keys. 2. Revoke that key. 3. Create a new one. 4. In Billing, check whether a payment method or credit exists and set a low monthly limit. 5. When phase 3 starts, paste the new key into `api/.env` yourself. Do not send it in chat. | Phase 3 |
| T3 | Install the tunnel tool | Make a free ngrok account, put `NGROK_AUTHTOKEN` and `NGROK_DOMAIN` in `api/.env`, then run `winget install ngrok.ngrok`. Fallback with no account: `winget install Cloudflare.cloudflared` (address changes every start) | Phase 1 |
| T4 | Phones | One Android (OPPO Find X9 is on the ARCore list) and one iPhone for AR and camera tests. Google Play Services for AR must be installed on the Android phone | Phase 1 |
| T5 | Run the Colab worker | Open the worker notebook, choose T4, run the cells, paste the tunnel address and worker token, keep the tab open during tests | Phase 2 onward |
| T6 | Mouse A real size | Measure length, width, height with a ruler | Phase 0 |
| T6b | Mouse A bottom photo | One photo straight down on the underside, same light as the side photos | Phase 2 |
| T7 | Furniture and decor photos | 3 to 5 items, 4 side photos each following the photo guide (top photo where useful), plus ruler-measured L, W, H for each | Phase 7 (earlier is better) |
| T8 | Decide the Codex role (section 6) | Reply with which workstreams Codex takes | Before phase 5 |

## 8. Risks

| # | Risk | Likelihood | Effect | Response |
|---|---|---|---|---|
| R2 | Running shape then texture in one unattended Colab process runs out of RAM | Medium | Worker crashes | Run each stage as its own subprocess; if needed, two-pass worker (all shapes, restart, all textures) |
| R3 | OpenAI key has no credit | Medium | Agents cannot run live | Mock mode from day one; team checks billing (T2) |
| R4 | Cheapest GPT model judges 3D quality poorly | Medium | Wrong QA decisions | Code guard rails decide the badge; stronger model for QA only |
| R5 | iPhone AR: browser-made `.usdz` fails | Medium | No AR on iPhone | Export `.usdz` in the worker; test in phase 1. The scale lock itself is confirmed in the model-viewer source (`allowsContentScaling=0`) |
| R11 | A photo does not line up with the model (perspective, wrong rotation) | Medium | Smeared texture on that face | Silhouette alignment with an overlap threshold; below it the swap or `project_photos` is skipped and the photo is used for QA only; every texture change is re-scored and the better version kept |
| R12 | AR scale error on large items (a few cm on a sofa) | Low | Buyer doubts the size | Size chips and fit check give exact numbers; the badge sheet states the AR tolerance |
| R6 | Colour variants look wrong on multi-colour products | High | Feature looks weak | Limit to single-colour products; otherwise require photos per colour |
| R7 | Colab disconnects or free GPU is unavailable at the demo | Medium | No live generation | Demo uses pre-generated listings; live job is a bonus shown on a second screen |
| R8 | Tunnel address changes on restart | Solved | Worker and phones lose the address | A free ngrok account gives a fixed address (`NGROK_DOMAIN` in `api/.env`); without it `start.bat` falls back to Cloudflare and prints the new address and a QR. The worker notebook saves the address on Drive |
| R9 | Furniture results are worse than the mice (thin legs, large flat surfaces) | Medium | Weaker pitch | Test early with one chair; choose demo items that generate well; state limits honestly |
| R13 | Codex edit job is slow, costly or breaks Hunyuan's dense meshes | Medium | Route B unusable | Spike before building; route A fixed operations as the reliable path; acceptance check rejects bad edits |
| R10 | Venue Wi-Fi blocks tunnels or is slow | Medium | Phones cannot reach the site | Phone hotspot as backup; backup video |

## 9. Open questions

Defaults are used unless the team says otherwise.

| # | Question | Default |
|---|---|---|
| Q1 | Project folder and name | `D:\sea openai\truesize-app\`, local git; GitHub repo created later by the team |
| Q2 | Site language | English only |
| Q3 | Product name on the site | "Shopee TrueSize (Prototype)" in Shopee-style orange |
| Q4 | Online furniture photos as test items | Not planned. Four clean, consistent views of one item with a stated size are rare online, and the team's own photos reflect real seller use better. Will be done only if the team asks, using only the images and the size printed in that listing |
| Q5 | Codex role | Section 6 recommendation |
| Q6 | Permanent deployment | Not built unless requested in phase 7 |

## 10. Usability improvements for later

Logged for later; pick up after the main features (phases 3b, 5, 6 and 7). Until then the seller is told to use a plain, clear surface and a background that contrasts with the product, with nothing else in the photo (camera page and photo tips).

Found on the first job with the Drive-cached worker (listing 7, job 11): the four side photos were level (3 to 7 degrees), but the Colab cut-out kept everything that stands out from the background (a cloth, a laptop at the edge, small desk items). The model came out 2.2 times too tall, and the QA agent blamed a camera angle of 60 degrees. The cut-out model has no idea which object is the product.

| # | Improvement | Why | Where | Effort |
|---|---|---|---|---|
| U1 | Per-photo clutter warning: the laptop's framing model also counts other large objects around the product and asks the seller to move them away | Catches clutter while the seller is still at the product | `api/app/framing.py`, `capture_copilot.py` | Small |
| U2 | Colab cut-out drops only objects touching the photo edge, and keeps everything fully inside the frame | Removes background things such as the laptop. Unlike a "keep the biggest object" filter, it keeps every piece of a set (chairs of a dining set, a lamp and its shade) | `worker/stage_cutout.py` | Small |
| U3 | QA agent reads the phone tilt stored with each photo before blaming the camera angle; level photos with cut-outs of very different size point at clutter, answered with "clear the background and retake" | Stops wrong advice such as "lower the phone" for level photos | `api/app/agents/qa_agent.py` | Small |
| U4 | Background contrast check: warn when the product and the background are a similar colour (a black mouse on a black desk) | Parts that blend in get cut away | `capture_copilot.py` | Small |
| U5 | Seller taps the product (each piece of a set) on one photo, and a point-prompted cut-out model (Segment Anything) on Colab cuts out only what was tapped | The robust way to say what the product is, for busy rooms and multi-piece products | Worker and a tap screen | Large |
| U6 | In live mode, GPT points out the objects in each photo that match the listing title | Same as U5 without a tap; needs the API key | `capture_copilot.py` | Medium |
| U7 | Free ngrok shows a "You are about to visit" page once per browser. A paid ngrok plan or a Cloudflare named tunnel on our own domain removes it | One extra tap for each judge's phone | `tools/tunnel.py` | Small, costs money |

Known limits that a clean background does not fix: very thin or see-through parts (cables, thin chair legs, glass), and anything the product stands on (a box or side table counts as part of the product).
