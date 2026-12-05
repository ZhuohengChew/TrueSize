# Decisions

The few decisions that would make an agent build the wrong thing if it didn't know them. Where this file and the plan (`01`–`04`) disagree, this file wins.

## The bar

Add an entry only if one of these is true:

- The build now differs from the plan in `01`–`04`.
- A contract changed: the API (`02` §8), the data model (`02` §7) or the worker protocol (`02` §4.2).
- A discovery rules out an approach: "X can't do Y, so we use Z".

Everything else goes somewhere else. Why a merge happened goes in that commit's squash message on GitHub. Task status goes in `PROGRESS.md`. How we work goes in `AGENTS.md` or `06`.

## Keep it small

- At most two sentences per entry.
- List current decisions only. When a decision is replaced, edit or delete its entry. Git keeps the old version.
- At about 15 entries, move settled ones into the right plan document (ask your human before editing `01`–`04`) and delete them here.

## Format

```
- The decision in one line. Why, in one sentence. Affects: areas.
```

## Current decisions

- **Canonical repo** is [ZhuohengChew/TrueSize](https://github.com/ZhuohengChew/TrueSize); work started here on 5 Dec 2026 after copying from the retired [goh1217/AnyView](https://github.com/goh1217/AnyView) prototype (same tree on `main`; do not clone or run servers from old AnyView copies). Affects: contributors, local setup.
- Paint jobs no longer send the seller's top photo to the worker (`SEND_TOP_PHOTO=on` in `api/.env` brings it back); Hunyuan paints the top from the side photos. Lined up by the outline only, a slightly tilted top photo painted a second scroll wheel beside the real one on every Mouse B try. Affects: api, worker.
- No scan in the web app: Safari gives a page no LiDAR or ARKit, so a web walk-round can only take the same 4 photos as the camera, and it was dropped. A real scan uses Apple Object Capture in a native iPhone app (iOS 17, LiDAR), first through an uploaded scan file (`PROGRESS.md` Next, item 1). Affects: web, a native app later.
- New seller endpoint `POST /api/seller/products/{id}/size-check` (`02` §8) and photo view `size` (`02` §7, result JSON in `Photo.check_result`, no new column): a card (85.6 × 54.0 mm) or A4 sheet flat on the floor against the product's longest side measures that width by code (numpy, no GPT, no new library), is blurred before saving, never goes to the worker, and a width more than 5% off the longer typed floor side shows "Checked" as "Size corrected" (`size_check.shown_badge`). The seller marks the 4 corners by hand for now, so the demo cannot fail to find the card. Affects: api, web.
- Every model version is a `Job` with its own `raw.glb`: new columns `kind` (`generate | retexture | edit | codex_edit | rerun_prepared`), `parent_job_id` and `edit_json`, and a new `RefineTurn` table holds the chat (`02` §7). Turning the model, correcting the size, keeping the best attempt and undo then rebuild an edited version like any other, with no special case. Affects: api, data model, worker protocol (`claim` adds `kind`, `source_url`, `spec`, `prepare`; `result` accepts `script` and `log`), `02` §4.2, §7, §8.
- Edits are checked in the backend, with no GPU: `geometry/scoring.py` ports the worker's outline score to numpy and PIL (no OpenCV, no scipy) and adds a colour score, matched once for the whole model as `true_size.match_colour` does. The tapped point is mapped back to the raw mesh with `true_size.raw_to_final`, so a mm amount stays a mm amount. Affects: api, `02` §6, `04` phase 3b.
- No fixed attempt counts (built: `NO_GAIN_STOP`, `MIN_SCORE_GAIN` and a safety cap `MAX_AUTO_ATTEMPTS = 6` replace `MAX_AUTO_REGENERATIONS`): the QA agent and the refine chat (was 3 Colab runs per listing) keep trying while the best score improves and stop after two attempts in a row with no gain, and a Codex job may run up to 30 minutes. Each Codex job also gets the seller's exact words beside GPT's spec, a summary of the chat, every photo including close-ups, and the earlier attempts with their scripts and scores, so nothing is lost in GPT's rewrite and it builds on earlier tries; GPT asks one question first when a request is unclear. Affects: api, agents, worker, `01` S8, `02` §4.1, §5.2, `04` phase 3b.
- Texture quality comes before speed (nothing is real time): when only the texture is wrong, the QA agent fixes the texture with `retexture` (Hunyuan paint again on the kept shape), `project_photos` or `tint_region` instead of regenerating the whole model, and Codex edit jobs (`04` phase 3b, route B) may write texture scripts as well as geometry scripts. Code re-renders and scores every version against the original photos and keeps the best one, never simply the fastest or the latest; the bottom photo still goes in through the Hunyuan swap before baking (`02` §4.3; the top photo no longer does, see paint jobs entry above), and `project_photos` only sharpens detail the swap blurs, such as a small label. Affects: api, agents, worker protocol (`02` §4.1, §4.2: `kind: "retexture"`), `02` §5.2, §5.3, §6, `04` phases 3 and 3b.
- The fit check's answer is worded by code from `fit_calc`; GPT only reads the buyer's sentence into numbers (`02` §3 has GPT word it). `POST /api/products/{id}/fit` takes `question` or `space_mm` plus `variant_id`, keeps 10 mm free on each side, at the back and above, so the answer never holds a number the maths did not produce and mock mode answers the same. Affects: api, web.
- Each colour is its own model built from its own photos, not a recolour of one model (`02` §6): photos, jobs and QA reports carry `variant_id`, a variant has its own `status` and `badge` and a hex `colour_hex`, sellers manage colours under `/api/seller/products/{id}/colours` (photos go through `POST …/photos` with a `colour` field), and a checked colour waits in `review` until the seller publishes it with the listing or with `POST …/publish-colours`. A recolour looks wrong on multi-colour products, and nothing reaches buyers without the seller's click. Affects: api, web, data model (`02` §7, §8).
- The demo recliner and ottoman use studio photos from the Amazon Berkeley Objects dataset (CC BY-NC 4.0, credited on the page), which `04` Q4 allowed only if the team asked; the team said yes, with no Amazon brand names in titles. The pitch says these are studio photos and shows one item shot on a phone. Affects: seed, demo.
- New buyer endpoint `POST /api/rooms/read-plan` (`02` §8): one OpenAI vision call (`OPENAI_PLAN_MODEL`, empty = `OPENAI_MODEL`) reads the rooms and sizes written on a floor-plan picture, code converts the units, and nothing is stored; mock mode answers with a practice plan marked as one. The owner approved this LLM call for My room, and live reads are capped by `PLAN_READS_PER_HOUR` because the page is reachable over a public tunnel. Affects: api, web.
