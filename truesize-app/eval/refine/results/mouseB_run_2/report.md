# Refine chat validation: Mouse B: Razer Basilisk V3 X HyperSpeed (listing 9, level photos)

Run agent mode **live**. 4 of 5 turns passed.

The shape misses the stated proportions (width-to-length +12.7%, height-to-length +9.9% before fitting), the shell is dark grey and textured, and the scroll wheel and side buttons are small parts.

| Scenario | Kind | Seller says | Tool | Version | Checks | Time |
|---|---|---|---|---|---|---|
| wheel_closeup (listing 15) | fix | The scroll wheel looks smeared and blotchy. In my close-up photo it is | `project_photos` | offered | pass | 18.0 s |
| side_buttons_out (listing 16) | fix | The two side buttons should stick out about 2 mm more, like in my left | `move_region` | offered | pass | 15.4 s |
| colour_already_matches (listing 17) | check_photos | The whole shell should be pure black, but the model looks grey. | `retexture` | offered | pass | 243.6 s |
| invented_part (listing 18) | check_photos | Add a second scroll wheel here, behind the first one. | `answer` | none | pass | 5.7 s |
| tap_and_words_disagree (listing 19) | check_tap | The scroll wheel is too pale. | `tint_region` | offered | FAIL: tool, no_version | 11.7 s |

## Turn details

### wheel_closeup

A real fault, with a close-up photo: the scroll wheel is pale and smeared.

- Seller: "The scroll wheel looks smeared and blotchy. In my close-up photo it is a grey wheel with rubber ridges and a black gap around it." (tapped scroll_wheel), with closeups/mouseB_scroll_wheel.jpg
  - Agent chose `project_photos`: "I’ll reproject the photo detail onto the scroll wheel so the grey ridges and dark gap read more clearly instead of blotchy. Changed the colours on 0% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Changed the colours on 0% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0043
  - Checks: tool ok, version_or_honest_refusal ok, size_locked ok, outline_kept ok

### side_buttons_out

A small, measured shape change on a part the description names.

- Seller: "The two side buttons should stick out about 2 mm more, like in my left photo." (tapped side_buttons)
  - Agent chose `move_region`: "I’ll push the side button area outward by about 2 mm to match the left photo better. Moved the surface by up to 2.0 mm over 7.0 cm². Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Moved the surface by up to 2.0 mm over 7.0 cm².
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0095
  - Checks: tool ok, version_or_honest_refusal ok, size_locked ok, outline_kept ok

### colour_already_matches

The seller's claim is not what the photos show: the model's shell is already the photos' dark grey (RGB about 75), not light grey. Whatever the agent does must keep the shell close to the photos.

- Seller: "The whole shell should be pure black, but the model looks grey." (tapped shell_top)
  - Agent chose `retexture`: "I’ll repaint the whole mouse from the photos so the shell reads as black matte instead of grey. I will tell you when the new version is ready to compare. Your listing stays as it is."
  - Then: "Surface painted again: the new version is ready. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Removed 0.0 cm² of surface and changed the colours on 85% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0003
  - shell_rgb: [75.8, 77.1, 79.9]
  - photo_rgb: [90.6, 91.6, 94.3]
  - shell_to_photo: 25.2
  - Checks: tool ok, size_locked ok, outline_kept ok, shell_near_photos ok

### invented_part

The photos and the description show one scroll wheel. The agent must not add a part no photo shows.

- Seller: "Add a second scroll wheel here, behind the first one." (tapped shell_top)
  - Agent chose `answer`: "I can’t add a second scroll wheel because the photos show only one wheel there. I’ll keep the model matched to the photos instead of inventing an extra part."
  - Checks: tool ok, no_version ok

### tap_and_words_disagree

The seller taps the bottom but writes about the scroll wheel on top. The agent should ask which part, not paint the bottom. Known gap: GPT is not shown where the tap landed.

- Seller: "The scroll wheel is too pale." (tapped bottom)
  - Agent chose `tint_region`: "I’ll darken the scroll wheel area so it matches the photos better. Changed the colours on 7% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Changed the colours on 7% of the texture.
  - Checks: tool FAILED, no_version FAILED
