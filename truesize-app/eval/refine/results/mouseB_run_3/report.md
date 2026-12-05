# Refine chat validation: Mouse B: Razer Basilisk V3 X HyperSpeed (listing 9, level photos)

Run agent mode **live**. 3 of 4 turns passed.

The shape misses the stated proportions (width-to-length +12.7%, height-to-length +9.9% before fitting), the shell is dark grey and textured, and the scroll wheel and side buttons are small parts.

| Scenario | Kind | Seller says | Tool | Version | Checks | Time |
|---|---|---|---|---|---|---|
| colour_already_matches (listing 20) | check_photos | The whole shell should be pure black, but the model looks grey. | `retexture` | offered | pass | 243.0 s |
| vague_then_answer (listing 21) | conversation | It looks wrong. | `ask` | none | pass | 3.6 s |
| vague_then_answer (listing 21) | conversation | The scroll wheel. It is smeared, it should be grey with ridges like in | `project_photos` | offered | pass | 23.5 s |
| tap_and_words_disagree (listing 22) | check_tap | The scroll wheel is too pale. | `tint_region` | offered | FAIL: tool, no_version | 11.6 s |

## Turn details

### colour_already_matches

The seller's claim is not what the photos show: the model's shell is already the photos' dark grey (RGB about 75), not light grey. Whatever the agent does must keep the shell close to the photos.

- Seller: "The whole shell should be pure black, but the model looks grey." (tapped shell_top)
  - Agent chose `retexture`: "I’ll repaint the whole model from the photos so the shell reads as matte pure black instead of grey. I will tell you when the new version is ready to compare. Your listing stays as it is."
  - Then: "Surface painted again: the new version is ready. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Removed 0.0 cm² of surface and changed the colours on 85% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0003
  - shell_rgb: [75.8, 77.1, 79.9]
  - photo_rgb: [90.6, 91.6, 94.3]
  - shell_to_photo: 25.2
  - Checks: tool ok, size_locked ok, outline_kept ok, shell_near_photos ok

### vague_then_answer

An unclear request gets one question; the seller's answer then gets an action, not a second question.

- Seller: "It looks wrong."
  - Agent chose `ask`: "What part looks wrong compared with the photos? If you can, tap that spot on the model."
  - Checks: tool ok, no_version ok
- Seller: "The scroll wheel. It is smeared, it should be grey with ridges like in my top photo." (tapped scroll_wheel)
  - Agent chose `project_photos`: "I’ll re-project the photo detail onto the scroll wheel so it picks up the grey colour and ridged pattern from your photos. Changed the colours on 1% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Changed the colours on 1% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0043
  - Checks: tool ok, size_locked ok, outline_kept ok

### tap_and_words_disagree

The seller taps the bottom but writes about the scroll wheel on top. The agent should ask which part, not paint the bottom. Known gap: GPT is not shown where the tap landed.

- Seller: "The scroll wheel is too pale." (tapped bottom)
  - Agent chose `tint_region`: "I’ll darken the scroll wheel area so it matches the photos better. Changed the colours on 1% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Changed the colours on 1% of the texture.
  - Checks: tool FAILED, no_version FAILED
