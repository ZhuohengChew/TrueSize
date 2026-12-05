# Progress

The live state of the build. Every person and every agent reads this at the start of a session and updates it before merging to `main`. A teammate should understand where we are in under two minutes.

**Last updated:** Sea x OpenAI Hackathon Malaysia (build day) · see phase board and Next

## How to update this file

- **Start a task:** add a row to "Now".
- **Finish a task (when it lands on `main`):** remove your row from "Now", update the phase board, add one line at the top of the change log.
- **Find a problem:** add it to "Blocked". If it changes the plan, also write it in [`DECISIONS.md`](DECISIONS.md).
- Keep it short. Extra detail belongs in the squash-merge body on GitHub, not here. When the change log passes 40 lines, move the oldest lines to `progress-archive.md`.
- Merge conflict here? Keep both sides (see [`06` §5 — sync with `main`](06-git-workflow.md#5-syncing-with-main)).

## Snapshot

- **Building:** TrueSize AR, a mock Shopee site with true-size 3D and AR for listings. Plan: [`01`–`04`](README.md).
- **Event:** Sea x OpenAI Hackathon Malaysia.
- **Exists today:** `truesize-app/` (web shop, backend, Colab worker, Android AR app). Reference folders `truesize/` and `TrueSize_3D_Generation/` (math and pipeline experiments) stay in the repo for lookup only.
- **Current phase:** phases 0 to 4 are built, with checks still open. Phase 5 colour variants are in; size variants are open.

## Team and areas

Fill this in at kickoff. Areas must not overlap, so two agents never edit the same files at the same time.

| Person | GitHub | Main agent | Area (owned paths) |
|---|---|---|---|
| | | | |

## Phase board

Phases and "Done when" checks are in [`04-implementation-plan.md` §3](04-implementation-plan.md#3-phases). Findings from the build are at the top of that file.

| Phase | Status | Owner | Notes |
|---|---|---|---|
| 0 Setup | In progress | Chang Zhe | Built. "Done when" check not recorded |
| 1 Buyer core | In progress | Chang Zhe | Built. Open: ruler test in AR, iPhone test |
| 2 Seller core + Colab worker | In progress | Chang Zhe | Built, real Colab runs. Open: top and bottom photo texture |
| 3 GPT agents | In progress | Chang Zhe | Built and tested in mock mode. Open: live run with a real key (T2) |
| 3b Refine chat | In progress | Chang Zhe | Built in mock mode: route A edits, acceptance check, versions and undo, chat panel; QA texture tools and the stop rule. Open: Colab run of `retexture`, the swap, `rerun_prepared` and `codex_edit`; live GPT and Codex |
| 4 Capture copilot | In progress | Chang Zhe | Built, checked on one Android phone: guided camera (next side automatically), side row instead of six tabs, picture tips, upload with examples. Open: iPhone, live GPT check, a real LiDAR scan (Next, item 1) |
| 5 Variants + compare | In progress | Chang Zhe | Colour variants and compare page are in. Sellers add, photograph, build, publish and remove colours (palette, hex code or the phone's colour picker). Open: size variants, a real Colab job for a colour, an iPhone check of the colour picker |
| 6 Fit check | Done | mkuangdotcom | `fit_calc`, the fit assistant (code rules in mock mode), `POST /api/products/{id}/fit`, "Will it fit?" on the product page. The ten-sentence check passes. Open: GPT reading with a real key, a browser check of the box |
| 7 Accuracy, polish, demo | In progress | mkuangdotcom | Card or A4 size check: the width measured on the floor against the typed size. Open: a real-phone test, a zoom for marking the corners, the demo script |

Status values: `Not started` · `In progress` · `Done` (its "Done when" check passed) · `Blocked`.

## Now

One row per open task. Remove the row when the work is merged.

| Who | Agent | Task |
|---|---|---|
| | | Point CONTRIBUTING at TrueSize; record AnyView → TrueSize move (5 Dec) |

## Next

In order. Take the top item that nobody is on.

1. **Real 3D scan with LiDAR (owner's go; design = the AR Code Object Capture video).** A web page cannot do it: Safari gives no LiDAR or ARKit, so the web walk-round only took photos and was dropped. Apple Object Capture (RealityKit, iOS 17, iPhone 12 Pro and later with LiDAR) does what the video shows: find the object and fit a box the seller can resize, a capture dial that fills with a live point cloud, three passes round the object (or flip it for the bottom), then a USDZ model built on the phone in a few minutes, at real-world scale from the depth data. Steps: (a) now, a "3D scan" upload on the Photos page: the seller scans with a LiDAR app (Scaniverse, free, exports GLB; AR Code saves USDZ, which needs converting) and uploads the GLB; TrueSize measures it and compares it with the typed size ("measured by scan"). Needs the owner's yes on the API and data model: an upload endpoint and a scan source on the model. (b) then our own iPhone app from Apple's sample "Scanning objects using Object Capture": on open it checks `ObjectCaptureSession.isSupported` and says the phone cannot scan when it is false (no LiDAR, older chip, iOS before 17), then scans and uploads straight to TrueSize. Needs Xcode (not installed on the build Mac) and a test on the owner's iPhone 12 Pro. Limits from Apple: avoid reflective, transparent or very thin objects. Sources: WWDC23 "Meet Object Capture for iOS", the RealityKit Object Capture docs.
2. Team reads the plan changes for colour variants in `01`–`04` and confirms them (T1).
3. Shoot one furniture item on a phone (T7): 4 side photos and a ruler-measured size. The demo shows it beside the studio-photo items, and the pitch says which is which (`DECISIONS.md`).
4. Live GPT run with a real key (phase 3).
5. Repo owner applies the GitHub settings in [`06` §8](06-git-workflow.md#8-github-settings-repo-owner-one-time).
6. Fill in "Team and areas" above.
7. Texture quality (`DECISIONS.md`), in this order: the Hunyuan top and bottom swap (phase 2), then the QA agent's texture tools `retexture`, `project_photos` and `tint_region` (phase 3), then texture scripts in the Codex edit job (phase 3b). Before choosing defaults, compare the swap with `project_photos` on the Mouse A bottom photo.

**Later, not now (ideas to keep):**

- Shared rooms: a community where buyers share a saved room with the place they live (condo or HDB block, unit type), so neighbours with the same layout can reuse it. Owner's idea; skipped for the hackathon.
- Floor-plan upload is in the app (`POST /api/rooms/read-plan`, practice mode, owner's go-ahead). Still later: one read per layout cached for every buyer in that building (a data-model change), and choosing the smallest model that reads real plans (needs a key and sample plans).
- Room scan with the phone camera: not in a web page for now. iPhone Safari has no WebXR; Apple's RoomPlan scan is for native apps on LiDAR iPhones. Android Chrome has partial WebXR (tap points on the floor), with no published accuracy. The upload and the typed size stay the way in; a scan could later fill the same room plan.

## Blocked / open questions

| Item | Waiting on |
|---|---|
| Plan approval (T1): `04` records approval; the team has to confirm it | Whole team |
| OpenAI key and billing (T2) | Key owner |
| Which work Codex takes (T8, `04` §6) | Team |

## Change log

Newest first. One line per feature on `main`: `commit title · who · one-line note` (no PR or MR numbers).

No entries yet. Add a line when a feature merges on build day only.
