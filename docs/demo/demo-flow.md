# TrueSize AR: demo flow plan

Status: **plan only**. The demo page (replay mode) is built later. This file fixes the order, the steps and what to say, so that page can be built to match.

The live demo is slide 5 of `pitch-deck-v2.md`. Order agreed: **seller first, then buyer, then the buyer's room**.

Roles: **Speaker** (no device), **Driver A** (laptop, projected), **Driver B** (phone, mirrored).

---

## 1. The story: one product, from the seller's phone to the buyer's room

Use **one product, "item A", from start to end**. The seller creates it, the buyer finds that same listing, checks it, places it in AR and in their room, and buys it. Judges follow one object, so every step is easy to link to the one before.

- **Item A must be furniture**, so the room step makes sense. Suggested: the **ottoman** (3 colours, small enough to believe, fits many gaps).
- If slide 2 shows a real Shopee review, it should be about the same kind of product as item A ("stool smaller than expected", "colour not the same").

## 2. Every step answers one pain from the slides

| Pain (slides 1–3) | Who | Answered in |
|---|---|---|
| P1. "Will it fit?" Buyers guess from a number | Buyer | B6, B7, R1–R3 |
| P2. Flat photos hide the back and the shape | Buyer | B2 |
| P3. The size is missing, wrong or can't be trusted | Buyer, Shopee | S2, S3, S9, B3 |
| P4. Same photo for every colour | Buyer | S8, B4 |
| P5. Small sellers can't afford a 3D studio | Seller | S1–S5, S10 |
| P6. AI 3D output can be wrong | Seller, Shopee | S6, S7 |
| P7. "True size" is a claim until someone measures it | Everyone | S3, B7 |

## 3. Time budget

The full seller → buyer → room story needs about **3:30**. Deck v2 gives the demo 2:45. Find the extra 45 s in the slides (see §8, Q1).

| Part | Steps | Time |
|---|---|---|
| A. Seller: phone to checked 3D listing | S1–S10 | 1:35 |
| B. Buyer: see it, trust it, try it | B1–B8 | 1:25 |
| C. Buyer's room: does my cart fit? | R1–R4 | 0:30 |
| **Total** | | **3:30** |

---

## 4. Part A: Seller (1:35)

**Bridge from slide 4:** "Meet Aina. She sells home furniture on Shopee with only a phone. Let's list her ottoman."

| # | Do | Say | Why it is in the demo | Solves |
|---|---|---|---|---|
| S1 | Seller Centre → **Add a new product**. Fill the name, category and price | "Aina adds a product the usual way." | Starts from the screen every seller knows. No new skill | P5 |
| S2 | Paste her normal **description** (material, colour, what's in the box). Pick the finish ("Cloth, leather"). Tap **Read from description**, then **Add label photo** of the box. The listing reader fills L × W × H and asks **"Which is right?"** because the text and the label disagree | "She didn't type a size. The AI read it from her text and her box label, and caught that they disagree." | True size starts with the right numbers. A wrong number here means a wrong-size model later | P3 |
| S3 | **Size photo**: the product on the floor with a bank card or A4 sheet beside it. The measured width matches the typed size | "A card on the floor proves the width. No tape measure needed." | Gives a measured size, not only a typed one. Cut first if short of time | P3, P7 |
| S4 | **Photos**: 4 sides with the capture copilot. Show one bad photo (cut off or dark) → the tip → retake | "It checks every photo like a photographer, before any GPU time is spent." | Sellers only have a phone. Bad photos make bad models | P5 |
| S5 | **3D model**: the build progress runs (replay, sped up) | "On a free GPU this takes about ten minutes. We'll skip ahead." | Be open about the wait. Judges trust honest timing | P5 |
| S6 | **QA agent** in the timeline: attempt 1 rejected (wrong shape or colour) → rebuilt → passes | "The first model was wrong. The QA agent saw it and rebuilt it. Nobody asked it to." | Shows AI that decides and acts, the AI-Native direction | P6 |
| S7 | **Seller finds a problem**: on Review, Aina taps a wrong part and types it in the refine chat ("this leg bends inward"). The agent hands it to **Codex** → **Before and after** → **Keep** | "Aina spots something the AI missed. She says it in plain words. No preset tool fits, so Codex writes one, checks it against her photos, and the size stays locked." | The one place Codex works inside the product. Sets up slide 7 | P6, Use of Codex |
| S8 | **Add a colour**: pick the dark colour, add its photos, its own model is built (replay) | "Every colour gets its own photos and its own model." | Without this step, the buyer's colour switch has no source | P4 |
| S9 | **Badge**: the size check gives **TrueSize Verified**. Tap it to show what was checked | "The model's shape matches her size within 10%, so it earns the badge. If it didn't, the badge would say so." | Turns "checked by AI" into something buyers can see | P3 |
| S10 | **Hold to publish** | "Her only job: check and approve." | The seller stays in control. Nothing goes live without her | P5, P6 |

**Bridge to Part B:** "Now I'm a buyer, looking for an ottoman."

## 5. Part B: Buyer (1:25)

| # | Do | Say | Why it is in the demo | Solves |
|---|---|---|---|---|
| B1 | Shop home → Aina's ottoman, with its 3D tag and badge | "Same shop, same grid. That's the listing Aina just published." | Shows it fits inside Shopee and links the two halves | (link) |
| B2 | Product page: rotate the 3D model, stop on the **back**, zoom on a detail | "No swiping through photos. Every angle, including the back." | The moment a flat photo can't copy. Hold the back for 2 s | P2 |
| B3 | Point at the L × W × H lines. Tap **TrueSize Verified** | "This size is checked, not just typed." | Buyers need a number they can trust | P3 |
| B4 | **Switch colours**, end on the dark one, rotate a little | "Each colour is its own model. Dark colours still show their shape." | Colour mix-ups are a top review complaint | P4 |
| B5 | (Optional) **Compare** two colours or two items at the same scale | "Side by side, at real scale." | Size makes sense next to something else. Cut if short of time | P1 |
| B6 | **Will it fit?**: type *"gap between my sofa and the wall is 80 cm, 50 cm deep"* | "Fits, with this much spare on each side. The numbers come from code, not from the AI." | The hook question answered in one line | P1 |
| B7 | Phone: **View in your room**. Place it on the floor. Try to pinch: the size stays. Hold a tape measure against it | "Real size, in my room. Pinch is locked. What you see is what arrives." | Proof the audience sees for themselves | P1, P7 |
| B8 | **Add to cart** | "Into the cart. But will it fit with everything else I'm buying?" | Leads into the room part | (link) |

## 6. Part C: The buyer's room (0:30)

| # | Do | Say | Why it is in the demo | Solves |
|---|---|---|---|---|
| R1 | **My room**: upload a floor-plan picture. The AI reads the rooms and sizes. Tap the living room | "I upload my floor plan once. The AI reads the room sizes." | No tape measure, no typing room sizes | P1 |
| R2 | The bed, sofa and wardrobe are already placed from the shelf | "My furniture is already in." | Shows real gaps, not an empty box | P1 |
| R3 | **Place the cart items** in the room: the ottoman fits with spare shown; a second cart item turns grey where it hits the sofa | "Everything in my cart, in my room. This one fits, that one doesn't, before I pay." | The full answer to "will it fit?", for a whole order | P1 |
| R4 | Remove the item that doesn't fit → **Checkout** | "I buy what fits. No return truck." | Closes the story on fewer returns, slide 8's point | P1 |

**Back to slides:** "So how does the AI decide on its own?" → slide 6.

---

## 7. What you left out, and what I added

| Gap | Why it matters | Where it now sits |
|---|---|---|
| **One product end to end** | Judges follow one object; the seller's work becomes the buyer's listing | §1, B1 |
| **Where the size comes from** (label photo, "Which is right?", card or A4 check) | "True size" needs a true number first. It is your main idea | S2, S3 |
| **The QA agent finds problems by itself**, not only the seller | Shows autonomous AI, not just a chat | S6 |
| **Codex named in the refine step** | Use of Codex is a judging criterion | S7 |
| **The seller adds colours** | Otherwise the buyer's colour switch comes from nowhere | S8 |
| **Hold to publish**: the seller approves | AI does the work, the human signs off | S10 |
| **Honest wait time** | Replay hides 10 minutes; say so before a judge asks | S5 |
| **The badge sheet**: what was checked | Turns the badge from a sticker into proof | S9, B3 |
| **AR proof with a tape measure** | The only live proof of true size | B7 |
| **Add to cart → checkout** | Ends on the business result: a sale that isn't returned | B8, R4 |
| **The floor-plan reader** in My room | Your room step already has it; it removes the tape measure | R1 |

## 8. Things to decide or build

**Gaps between this flow and the app today**

- **Cart in the room (R3) is new.** My room now places shop products and stand-in furniture, not the cart. Needs a "place my cart" option, or the driver picks the cart items by hand.
- **Replay mode is new.** It is the static demo page you planned. Suggested rule:
  - **Replay** only the slow parts: 3D build (S5, S8), the QA rebuild (S6), the Codex fix (S7).
  - **Keep real** everything that is instant: forms, listing reader in mock mode, badge, 3D viewer, colours, compare, Will it fit?, AR, My room. Judges score what works, so don't fake what already works.
  - Replay **real saved results** (real models, real agent logs from `docs/demo/recliner`), and say "replay of a real run" on screen. Keep the run logs open for Q&A.
- **The AR proof needs a real object.** You can't bring a real ottoman, so the tape measure in B7 only shows the model's size, not a match with a real item. Options: (a) shoot a real small stool or box at the venue as item A; (b) keep the AR ottoman and add a 5 s clip of the mouse next to the real mouse.

**Questions for the team**

- **Q1. Time.** The demo needs about 3:30, not 2:45. Which slides give up 45 s? Suggestion: shorten slide 3 to 15 s, and merge slide 7 into S7 (Codex is already shown there).
- **Q2. Item A.** Ottoman, recliner, or a real item shot at the venue?
- **Q3. Replay vs live.** Agree the rule above, and whether one real job runs live on a second screen during the pitch.
- **Q4. Problem in S6 and S7.** Which real faults do you show: what the QA agent rejects, and what the seller fixes? It must be a real fault in item A's saved results, not invented.
- **Q5. Cart in the room.** Build "place my cart" (new feature), or place items from the shop by hand?
