# 5. Submitted form

The team's application answers to the hackathon Google Form, kept as a record. Docs 1 to 4 replace it where they differ; the differences are listed in [01, section 9](01-project-description.md#9-changes-from-the-submitted-form). Do not build from this file.

**Form prompt:** "What do you want to build? Be specific about who it is for, the problem, and what you plan to build during the hackathon." Required format:

1. **Stakeholder:** who is this for (the user or persona).
2. **Challenge:** what problem are they facing.
3. **Result:** what outcome you want for the stakeholders.
4. **Approach:** how you will build the solution (method, tech, scope).

Sections 1 to 4 below follow that format; sections 5 and 6 are the tech stack and scope the form placed inside Approach.

## 1. Stakeholders

- **Online buyers on Shopee** (furniture, home decor, fashion) who cannot see the product in real life before buying.
- **Small and medium Shopee sellers** with only a smartphone and ordinary photos, who cannot afford studio shoots, 3D modelling or AR content.
- **The platform (Shopee)**, which loses money and trust on every "not as described" return.

The form says "two users" (buyers, sellers) and adds the platform as a third bullet.

## 2. Challenge

Products are shown only as flat photos, so buyers guess how an item looks and fits:

- Furniture: will the sofa fit the living room and match the space?
- Decor: where would the lamp or wall art look best?
- Fashion: how will the dress look on my body?
- Variants: grey vs beige, large vs small. Switching colour or size often does not change the photo, so buyers cannot compare.
- Trust: dimensions are missing, wrong or misleading, and buyers cannot tell honest listings from careless ones.

Uncertainty causes hesitation, wrong purchases, returns and bad reviews, paid for by the seller; each return adds a delivery trip and packaging waste. Professional 3D is built by hand, so only big brands have it. Vision-language models can now read ordinary photos and listing text, work out what the product is and how big, and check that the two agree. That makes 3D and AR practical for any seller and gives buyers a verified size.

## 3. Result

- **Buyers** ("see it, compare it, place it"): rotate and zoom a 3D model; "View in your room" places it at true size through the phone camera; switch colours and sizes instantly; place two variants side by side in AR; a fit check says whether it fits their space. They buy with more confidence and get fewer surprises.
- **Sellers** ("a 3D studio in their pocket"): upload photos they already have; AI makes a 3D and AR listing in minutes with no 3D skills and no extra cost. Expected: better conversion, fewer returns and disputes.
- **Platform and society:** immersive shopping for every seller, not only big brands (levels the field for local MSMEs); fewer returns mean fewer wasted delivery trips, less packaging waste and less frustration; more trust through visible verified sizes.

## 4. Approach

During the one-day hackathon, build a working prototype in which an OpenAI agent is the core, serving sellers who list products and buyers who view them. The agent turns ordinary seller photos into verified, true-size 3D and AR listings. GPT-5.5 with vision and function calling does five jobs:

1. Reads photos and listing text and extracts true dimensions as structured JSON.
2. Flags listings where photos and stated size disagree.
3. Tells the seller which extra photo to take.
4. **Builds:** controls the 3D pipeline; for simple furniture writes the Blender script for a true-size model (the "reliable path").
5. **Verifies:** compares the finished render with the photos and stated size; publishes only if they match.

A specialist image-to-3D model handles complex shapes and GPT checks its output. The form names it TRELLIS.2 here, but its tech stack makes Hunyuan3D primary and TRELLIS.2 the alternative (see section 5).

**Seller side:** upload photos; image-to-3D produces a `.glb`; an OpenAI model reads title and description for real dimensions (for example "180 x 80 x 75 cm") and the model is scaled to true size; if photos are not enough (for example one angle) it names the extra photo needed.

**Buyer side:** Shopee-style product page with an interactive 3D viewer; "View in your room" opens the camera and places the product at real scale on the floor or a surface, via WebXR and `<model-viewer>` in the mobile browser with no app download; a fit check where the buyer enters or measures the space and the AI says whether the item fits.

## 5. Tech stack as submitted

| Area | Choice |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS |
| Capture | Browser Camera API (photos), MediaRecorder (video) |
| 3D viewer and AR | Google `<model-viewer>`; WebXR and Scene Viewer (Android); Quick Look (iOS) |
| AI agent | OpenAI GPT vision and function calling: capture guidance, product detection, size checks, 3D tool control, result verification |
| Image-to-3D | Tencent Hunyuan3D-2mv (multi-view shape) and Hunyuan3D-Paint (texture), self-hosted, one or more photos to `.glb`. TRELLIS.2 as alternative if Hunyuan struggles; hosted 3D API as backup if GPU setup fails |
| Quick mode | GPT to Blender Python: parametric true-size model with photo-projected textures |
| Product isolation | SAM 3 or Grounded SAM 2 (text-prompted masks from GPT); rembg fallback |
| True-size scaling | Seller-entered or listing-extracted dimensions; trimesh (scale and proportion check); optional AR measuring cross-check |
| 3D processing | trimesh (cleanup, real-size scaling); headless Blender (modelling, USDZ export, texture baking); glTF-Transform (compression, colour variants) |
| Backend | Python, FastAPI |
| Data and storage | SQLite, Cloudflare R2 |
| Deployment | Vercel (frontend), Railway (API), NVIDIA GPU worker for reconstruction |
| Development | OpenAI Codex |

## 6. Scope as submitted

- **Demo on the day:** furniture and home decor, end to end: seller uploads photos and refines the 3D model; buyer selects items, compares colour or specification, and places the item in a real room.
- **Next phase:** fashion virtual try-on with body tracking and a mirror view; future work because realistic try-on is too hard for one day.
- **Tools:** Codex for building; OpenAI models for understanding listings and checking quality; an image-to-3D model; web AR.
