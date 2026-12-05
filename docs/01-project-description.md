# 1. Project description

## 1. One-line summary

**TrueSize AR** lets a Shopee seller turn a few phone photos into a 3D model at real-world size, and lets a buyer place that model in their own room with AR before buying. GPT agents guide the photo capture, read the listing, check the 3D result and answer "will it fit?".

## 2. Problem

| Who | Problem today |
|---|---|
| Buyer | Sees only flat photos. Cannot tell how big the item really is or whether it fits the space. Stated dimensions may be missing or wrong. |
| Small seller | Cannot afford 3D modelling or a studio. Pays for returns and bad reviews when the item is "not as described". |
| Platform (Shopee) | Loses money and trust on size-related returns. AR is available only to big brands. |

## 3. Solution

A mock Shopee site with two sides that share one product catalogue.

```mermaid
flowchart LR
    subgraph Seller["Seller Centre"]
        A[Fill listing details] --> B[Take or upload 4 photos,<br/>optional top and bottom,<br/>with capture copilot]
        B --> C[AI generates 3D model]
        C --> D[True-size scaling<br/>and QA agent check]
        D --> E[Seller reviews<br/>and publishes]
    end
    subgraph Buyer["Buyer app"]
        F[Browse products] --> G[Product page<br/>3D viewer and size]
        G --> H[View in your room AR<br/>at 100% size]
        G --> I[Variants, compare,<br/>fit check]
    end
    E --> F
```

## 4. Users and roles

| Role | Device | What they do |
|---|---|---|
| Seller | Phone (capture) or laptop (upload) | Creates a listing, supplies photos and context, reviews the model, publishes |
| Buyer | Phone (AR) or laptop (3D viewer) | Browses, inspects in 3D, places in room, compares, checks fit |
| GPT agents | Backend | Four agents, described in section 6 |
| GPU worker | Google Colab | Runs Hunyuan3D. Not a person; listed because someone must keep the tab open |

There is no login. A switch in the header changes between **Buyer** and **Seller Centre**. One demo seller and one demo buyer exist.

## 5. Features of the complete version

### 5.1 Seller side

| # | Feature | Detail |
|---|---|---|
| S1 | Listing form | Title, category, price, description, stock. Standard Shopee-style fields. |
| S2 | **Size and context fields** | Length, width, height and unit. Which side is the front. Material and finish (matte, glossy, metal, fabric, wood, glass). See 5.3. |
| S3 | Listing reader (GPT) | Reads the title, description and an optional photo of the box label or spec sheet. Fills the size fields and asks the seller to confirm. Flags text that contradicts itself. |
| S4 | Photo upload | Upload 4 required photos tagged front, left, back, right, plus optional top and bottom photos. See 5.4. |
| S5 | **Live capture copilot** | Camera inside the site. Ghost outline per view, level indicator from the phone's tilt sensor, distance hint, instant local checks (blur, brightness), then a GPT check per shot with a plain instruction if the shot must be retaken. |
| S6 | Generation job | "Generate 3D" creates a job. The page shows live status (queued, cut-out, shape, texture, scaling, QA) and an estimated time. The seller may leave and come back. |
| S7 | True-size step | Proportion check against the stated size, then scaling to the stated size. Existing `true_size.py` logic. |
| S8 | **QA agent** | Compares renders of the model with the original photos and the stated size. Decides: publish, regenerate with another seed, or ask for one specific retake. Keeps trying while the result improves and stops after two attempts in a row with no gain, then shows the best attempt. |
| S9 | Review and publish | Seller sees the model beside the photos, the QA report and the trust badge. Can fix orientation (rotate in 90° steps), accept, regenerate or retake. Nothing goes live without the seller's click. |
| S10 | Variants | Seller adds colour variants (name plus colour picker) and size variants (name plus L, W, H). |
| S11 | Agent timeline | A visible log of what each agent checked and decided, in plain words. This is the proof of the AI's work for sellers and for judges. |
| S12 | My products | List of listings with status: draft, generating, needs action, live. |
| S13 | Refine chat | On the review page the seller taps a wrong part of the model, describes the problem in plain words and can attach a close-up photo. The refine agent fixes it with a tested geometry operation, a Codex edit job that writes and checks its own geometry script, or a sharper rerun, and every edit must still match the original photos. The new version is shown beside the old one with undo; the stated size never changes from chat. |

### 5.2 Buyer side

| # | Feature | Detail |
|---|---|---|
| B1 | Home and catalogue | Shopee-style grid, category filter, search by title. An "AR" tag marks listings that have a 3D model. |
| B2 | Product page | Photo gallery plus a 3D tab. Price, description, variants, mock "Add to cart". |
| B3 | 3D viewer | Rotate and zoom. Measured L, W, H shown as chips and as dimension lines on the model. |
| B4 | **View in your room** | AR at fixed 100% scale. Android uses the small TrueSize AR app (native ARCore, anchored to the floor), with in-browser AR as the fallback; iPhone uses Quick Look. See 5.5 for why the size holds on any phone. |
| B5 | Phone handoff | On a phone, the AR button opens AR directly, as it would in the Shopee app. Only on a laptop, which cannot do AR, does the button show a QR code that opens the same product on the phone. A fallback for judges on laptops and for projector demos. |
| B6 | **Trust badge** | "TrueSize Verified" (proportions matched the stated size within 10%), "Size corrected" (model was adjusted to the stated size) or "Seller-stated size" (no check possible). Tapping it explains what was checked. |
| B7 | Colour and size variants | Switching a variant changes the 3D model and the size chips. |
| B8 | Side-by-side compare | Two variants or two products in one 3D scene at the same scale, with a size difference table. |
| B9 | **Fit check** | Buyer types the space ("gap between sofa and wall is 1.2 m, 60 cm deep"). The answer says fits or does not fit, the spare gap per side, and whether rotating the item helps. |
| B10 | Mock cart | Add to cart and a cart page. No payment. |

### 5.3 What context the seller gives, and why

Only information a real seller has. Nothing is looked up from the web for a product.

| Seller input | Used for | Required |
|---|---|---|
| 4 side photos (front, left, back, right) | Shape and texture generation | Yes |
| Length × width × height | True-size scaling, proportion check, badge | Yes (typed, or read from the label photo and confirmed) |
| Which photo is the front | Correct orientation in viewer and AR | Yes (comes from the view tag) |
| Category | Capture tips, AR placement (floor or wall), QA expectations | Yes |
| Material and finish | Material settings of the model (metal, roughness) so it is not rendered too dark or too shiny | Optional |
| Label or spec sheet photo | GPT reads dimensions from it | Optional |
| Top photo | Real texture on the top surface; QA check of the footprint | Optional |
| Bottom photo | Real texture on the underside; QA check of the underside | Optional |
| Variant colours and sizes | Variant models | Optional |

### 5.4 Top and bottom views

**How the top is known from 4 side photos.** The shape model (Hunyuan3D-2mv) has learned from a large set of 3D objects what shapes look like. The four side silhouettes fix the outline from every side, and the model fills in the top and bottom with the most likely surface. Side photos taken slightly from above (the photo guide asks for this) also show part of the top. For most products this gives a good top and a guessed bottom.

**What the optional photos change.** Checked in the Hunyuan3D-2 source:

| Stage | Accepts top or bottom? | Consequence |
|---|---|---|
| Shape (Hunyuan3D-2mv) | No. The view slots are fixed to front, left, back, right | The photos cannot change the geometry |
| Texture (Hunyuan3D-Paint) | It already paints 6 views, including straight down and straight up, but invents those two | We replace the invented top and bottom views with the seller's real photos before the texture is baked |
| QA | Yes | The model is rendered from above and below and compared with the photos |

So an optional top or bottom photo gives a real texture on that face (labels, ports, rubber feet, a printed base) and lets the QA agent catch a wrong underside, for example a solid bottom where the real product is hollow. It does not change the shape. If the QA agent finds the underside shape wrong, it says so in the review page and the seller decides.

### 5.5 Why the AR size is right on any phone

AR does not draw the product at a fixed size on the screen. ARCore (Android) and ARKit (iPhone) track the room in real metres using the camera and motion sensors. The model file is also in metres, and the product is pinned to the detected floor or desk.

| Situation | What happens |
|---|---|
| Bigger or smaller screen | Bigger or smaller picture of the same scene; the product still lines up with a real ruler |
| Walking closer or away | It looks bigger or smaller, like a real object |
| Pinch to resize | Turned off (`ar-scale="fixed"`); moving and rotating still work |
| Camera zoom | AR uses the main camera with no zoom control |

Expected error is about 1 to 3% of the size, mostly from how well the phone has mapped the surface: a few millimetres on a mouse, a few centimetres on a sofa. Phones with depth sensors (iPhone Pro LiDAR) do better. The buyer is asked to move the phone slowly for a second before placing, which improves the surface map. This is measured on real phones in phase 1.

## 6. The AI in the product

| Agent | When it runs | Input | Output | Uses GPT for |
|---|---|---|---|---|
| **Listing reader** | Seller fills the form | Title, description, label photo | Structured size and attributes, questions for the seller | Reading text and images into structured data |
| **Capture copilot** | Each photo | The photo, the expected view, earlier shots | Accept, or one instruction ("move back, the top is cut off") | Vision judgement |
| **QA agent** | After each generation | Photos, renders of the model, proportion numbers, silhouette overlap scores | A decision made through tools: `publish`, `regenerate`, `request_retake` | Reasoning over evidence and choosing an action |
| **Fit assistant** | Buyer asks | Buyer's sentence, product size | Verdict and explanation | Understanding the sentence and wording the answer |

Design rule: **code measures, GPT decides and explains.** All numbers (dimensions, ratios, overlap scores, fit margins) are computed by ordinary code. GPT never invents a measurement.

Image-to-3D is done by Tencent Hunyuan3D-2mv (shape) and Hunyuan3D-Paint (texture). They are not OpenAI models; the QA agent supervises them.

OpenAI Codex is used during development (see [04, section 6](04-implementation-plan.md#6-use-of-codex)).

## 7. Demo scope

- Demo listings are **pre-generated** so nothing waits on stage. The live seller flow also works: a new job reaches Colab and comes back in about 10 minutes.
- First listings: the two computer mice already generated. Furniture and home decor are added when the team has photos (see [04, section 7](04-implementation-plan.md#7-what-the-team-needs-to-do)).
- Target category for the pitch stays furniture and home decor.

## 8. Out of scope

| Not included | Reason |
|---|---|
| Real accounts, payment, orders, chat | Not what is being judged |
| Fashion try-on | Future work |
| Real-time 3D generation in seconds | Needs a paid GPU; a production note covers it |
| AR room measuring (measure the gap with the camera) | Future work; the fit check takes typed sizes |
| Real Shopee integration | The site is a clearly labelled prototype in Shopee's style |
| Transparent, mirror-like or very thin objects | Known weakness of image-to-3D; the capture copilot warns the seller |

## 9. Changes from the submitted form

| Form said | Now | Why |
|---|---|---|
| Blender "quick mode" where GPT writes a modelling script | Removed | Hunyuan handles simple and complex shapes; one path is easier to make reliable |
| TRELLIS.2 as alternative | Removed for now | Needs more GPU memory than the free Colab T4 |
| SAM 3 / Grounded SAM for cut-out | rembg | Already works, runs in the worker, no extra model |
| GPT "writes" or "builds" the model | GPT supervises: checks, decides, triggers regeneration | Honest description of what works |
| Cloudflare R2, Vercel, Railway | Local files and a tunnel for now; cloud deployment is an optional last phase | No accounts needed, nothing to pay |
| Self-hosted NVIDIA GPU worker | Google Colab free T4 as a pull worker | No own GPU is used |
| Fashion listed in stakeholders | Furniture and home decor only | Matches the scope section of the form itself |
| Video capture (MediaRecorder) | Photos only | The generator takes fixed views; video adds nothing |
| Fit check, variants, compare | Kept | |
| Not in the form | Capture copilot with live guidance, trust badge with three levels, agent timeline, phone handoff QR | Added |
