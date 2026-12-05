# TrueSize AR: seller demo script

The words to say at each step of the seller demo on `localhost:3000/seller`, in demo mode. For each step:

- **Do**: what you click.
- **Say**: the line for the audience (short, out loud).
- **What it's for**: what the step or field does, and what GPT, Codex or the code does with it later. Use this for Q&A, or say one sentence of it when you have time.

Target time: about **2 minutes** for the seller part. Lines marked *(optional)* can be cut.

---

## Before you start

- Demo is **on** (dark "Demo on" button on My products). The finished pitcher listing is hidden, so the audience doesn't see the result before you make it.
- The 4 pitcher photos (front, left, back, right) are on the laptop and easy to find.
- "AI assistant: live" shows on My products. If it says "practice mode", GPT isn't connected; the steps still work with code rules.
- Each run saves a real draft listing (details only). After each rehearsal, delete it.

---

## Step 1. My products

**Do:** Show the My products page.

**Say:** "This is Seller Centre. A small seller with only a phone wants to list a hand-painted pitcher."

**What it's for:** Starts where every Shopee seller already works. TrueSize adds to the normal listing flow; there is nothing new to learn.

**The status tags on this page:**

| Tag | Meaning |
|---|---|
| Draft | Details saved, photos or the 3D model not done yet |
| Generating 3D | The GPU is building the model. The seller can leave the page |
| Needs action | The QA agent found a problem it can't fix alone (for example, a photo must be retaken) |
| Ready to review | The model is built and checked; it waits for the seller to approve |
| Live | Buyers can see it, turn it in 3D and place it in their room |

---

## Step 2. Add a new product → Fill demo listing

**Do:** Click **+ Add a new product**, then **Fill demo listing**.

**Say:** "Normally the seller types the listing. To save time, I'll fill it in one click. These are the seller's own words; nothing comes from the internet."

**What it's for:** The demo button only saves typing. Every field is a normal field that a seller fills in. Then walk through the fields (next steps).

**Fairness rule (say it if asked):** TrueSize uses only what the seller gives: their text, size and photos. It never looks the product up online.

---

## Step 3. The listing fields

Point at each field as you name it. If short of time, say only the first sentence and the size line.

**Say:** "Each field is used later by the AI or by the 3D pipeline."

| Field | What it's for now | What GPT, Codex or the code uses it for later |
|---|---|---|
| **Product name** | The shop title | The **listing reader** (GPT) reads it with the description to find the size. The **QA agent** and **refine agent** see it as context |
| **Category** | Where the product shows in the shop | Shop filter only. Not sent to GPT |
| **Price, Stock** | Normal listing data | Not used by the AI |
| **Description** | The seller's normal text | 1. The **listing reader** finds the size written in it ("29 cm high × 20 cm wide").<br>2. The **QA agent** may only call a part "missing" if the seller named it here, so GPT can't invent parts.<br>3. The **refine agent** and **Codex** get it as context when the seller asks for a fix |
| **Colour name and colour** | What buyers see on the colour switch | Compared with the colour measured in the photos. The model's texture is matched to the photos' colour when it's built |
| **Real size: L × W × H** | The most important field | The 3D model is scaled to exactly this size, so AR shows the product at **true size**. The size check compares the model's shape with it. The buyer's **"Will it fit?"** answer is worked out from it |
| **Surface finish (Glossy)** | How shiny the product is | Sets the 3D material, so the glazed pitcher reflects light like the real one and doesn't look too dark or plastic |

**Say (the size line):** "The size is the heart of TrueSize. Photos have no scale. This number is what makes the 3D model true size."

### *(optional)* Read from description

**Do:** In "Real size", click **Read from description**.

**Say:** "GPT reads the size out of the seller's own text. If the text and the box label disagree, it asks which one is right."

**What it's for:** Sellers often write the size in the description and leave the size fields empty or wrong. GPT only reads the numbers; code converts the units and checks that every number GPT quotes is really in the text, so it can't make up a size.

---

## Step 4. Save and add photos → upload 4 photos

**Do:** Click **Save and add photos**. Upload front, left, back and right.

**Say:** "Four phone photos, one from each side. The capture copilot checks every photo as it arrives."

**What it's for:**

- The 3D generator needs all 4 sides to build the shape and paint the surface, **including the back**, which a normal listing photo often hides.
- The **capture copilot** checks each photo before any GPU time is spent. Code measures blur, light, tilt and whether the product is cut off. In live mode, GPT also looks for what code can't see: a wrong side, clutter, a missing part. GPT can add a problem, but it can never accept a photo the code rejected.
- Later, these same photos are the "answer key": the model is compared with them to check its shape and colour.

**Why it matters:** A bad photo makes a bad 3D model. Catching it here saves a 10-minute GPU job.

---

## Step 5. Build 3D model

**Do:** Click **Build 3D model**. The real **Check the 3D model** page opens at once.

**Say:** "On a free GPU this takes about ten minutes, so the demo shows the saved result of a real run of these same photos."

**What it's for:** The photos go to the GPU worker (Google Colab). Hunyuan3D builds the shape from the 4 views and paints it from the photos. Then code scales the model to the seller's exact size.

**Be honest here:** Say "saved real run". Every model, score and badge on the next screens is a real saved result, worked out by the backend's own rules.

---

## Step 6. Check the model: "Resized to seller's size"

**Do:** Point at the badge, the **Size check** card and the QA note at the top.

**Say:** "Every model is checked against the seller's own photos. The size is right, but the model faces the wrong way, so it only gets 'Resized to seller's size', not 'Checked'."

**What it's for:**

- **Outline match (71%)**: code draws the model's outline from the front, left, back and right, and lays each one over the matching photo. "Checked" needs 80% or more.
- **Why only 71%:** the generator returned the model turned 90°. Its front is where the left photo should be, so every photo is compared with the wrong side.
- **QA agent:** it reads the measurements and says what to do next. Here: turn it a quarter. Code checks its choice, so a wrong answer can't publish a bad model.

---

## Step 7. Turn right: "Checked"

**Do:** Click **Turn right** once.

**Say:** "One quarter turn, no GPU, about a second. Now each side of the model lines up with its photo. The outline matches at 92%, so the size is **checked**."

**What it's for:** "Turn a quarter" means turning the model 90° about its upright axis. It is instant because the model is rebuilt from the saved GPU output; nothing is generated again. The score goes from 71% to 92% (front 93%, left 93%, back 87%, right 94%) because the outlines are now compared with the right photos.

### The three badges

The badge is set **by code, never by GPT**, so the AI can't simply say "looks fine".

| Badge | What it means | When |
|---|---|---|
| ✓ **Checked** | The size is checked: the model's proportions are within 10% of the stated size **and** its outline matches the seller's photos by 80% or more | Both checks pass |
| **Resized to seller's size** | The model was scaled to the seller's numbers, but the photos couldn't confirm the shape | One check fails |
| **Seller's number** | The size comes only from the seller; nothing could be checked | No size or no usable check |

**Why badges matter:**

- **Buyers** see at once which sizes they can trust. Today every listing looks equally trustworthy.
- **Honest sellers** get rewarded with a visible "Checked".
- **Shopee** gets a signal against wrong-size listings, the cause of many "not as described" returns.

**If asked "Can a seller fake it?":** if the typed size doesn't match the shape in the photos by more than 10%, the badge drops. The seller can't type their way to "Checked".

---

## Step 8. Fix the model with AI

**Do:** Click **Fix the model with AI**. Type the message (and attach the screenshot if you like), then press Enter:

> The painting on the 3D model doesn't look like my real pitcher. See my screenshot: the face is almost gone, I can't see the eyes, nose or mouth, only a few random black strokes. The colours are washed out too, it looks pale mint green, but the real glaze is warm cream yellow with bold black lines, like in my front photo. The shape and size are fine, please only fix the painting.

**Say:** "The size is right, but the face on the pitcher is missing. The seller just says so in plain words, like talking to ChatGPT."

**What it's for:**

- The **refine agent** (GPT) reads the seller's words, the photos, the description and the measured facts. It picks **one** tool: a quick fixed edit, paint the surface again, turn it, ask a question, or a **Codex** job. Here it picks "paint the surface again".
- **Codex** runs for fixes no preset tool can do: it writes a Python script that edits the 3D model, renders it, compares it with the photos and repeats until it matches.
- The **size is locked**: no fix can change it. Only the size field does.

**Why it matters:** AI 3D is never perfect. The seller needs a simple way to fix it without 3D skills.

---

## Step 9. Before and after → Keep this change

**Do:** Click **See before and after in 3D**. Turn one model: the other turns with it. Click **Keep this change**.

**Say:** "Before and after, side by side. The face and the warm yellow glaze are back, painted again from the seller's four photos. Size and shape are unchanged, and the outline still matches at 92%."

**What it's for:** The seller compares the change before keeping it. Every version is saved, so any change can be undone.

---

## Step 10. Hold to publish

**Do:** Go back to **Review**. Point at the size lines and "Checked". **Press and hold** Hold to publish.

**Say:** "The AI did the work; the seller only approves. Now it's live, with a checked size, ready for buyers to place in their room."

**What it's for:**

- **Hold, not tap:** a stray tap can't publish by mistake.
- **Size lines** on the model are the real measurements buyers will see.
- Nothing goes live without the seller's approval.

**Bridge to the buyer side:** "Now let's switch to the buyer." Click **Back to shop** and open the vase.

---

## How Codex fixes a model (for Q&A)

Be exact: in the pitcher demo the refine agent picked **paint the surface again** (retexture), not Codex. Codex is the route for changes no preset tool can do.

1. **Who finds the problem:** the seller, in their own words, maybe with a tapped spot and a close-up photo. The **refine agent** (GPT) turns that into a spec: the part, the change (in mm or a colour), which photos show it, and "done when". Code checks the spec before anything runs.
2. **What Codex gets:** in Colab, an isolated folder with the model (`source.glb`), the seller's cut-out photos, the spec, and two files:
   - `edit_ops.py`: tested edits (find region, move, scale, flatten, smooth, delete, fill holes, add a shape, tint).
   - `stage_render.py`: renders the model from each photo's side and scores the outline match.
   - Plus `library/`: scripts that already fixed similar requests on other products, to start from.
   No network, no backend address, no token. The overall size is locked.
3. **How it fixes:** Codex writes `edit.py`, runs it, renders the result, compares it with the photos, and repeats until the change is made and no view's outline match drops by more than 1 point.
4. **The check after Codex:** the backend scores the new version again itself. If any view is more than 1 point worse, it is **not offered** and the listing is unchanged. If it passes, the seller sees Before and after and decides.
5. **Real example (recliner, local runs):** "The legs are light blue inside, the real legs are dark brown wood" became a Codex job that recoloured only the four legs. A second request, "the front leg points inward", turned the legs to match the side photos.

---

## One-line summary of each AI part (for Q&A)

| Part | Kind | Job | Guard rail |
|---|---|---|---|
| Listing reader | GPT | Reads the size from the description and the box label | Code checks every quoted number is really there |
| Capture copilot | Code + GPT | Checks each photo, says how to retake it | GPT can't accept a photo code rejected |
| QA agent | GPT | Picks the next step after each build | Code checks the choice; the badge is decided by code |
| Refine agent | GPT | Turns the seller's words into one fix | Size locked; result checked against the photos |
| Codex | Codex | Writes a 3D edit script when no tool fits | Runs isolated in Colab; result checked before the seller sees it |
| Fit assistant (buyer) | GPT | Reads the buyer's room size from a sentence | Every number in the answer comes from code |

**Core message:** "Code measures. AI decides. The seller approves."
