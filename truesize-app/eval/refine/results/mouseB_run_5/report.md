# Refine chat validation: Mouse B: Razer Basilisk V3 X HyperSpeed (listing 9, level photos)

Run agent mode **live**. 4 of 4 turns passed.

The shape misses the stated proportions (width-to-length +12.7%, height-to-length +9.9% before fitting), the shell is dark grey and textured, and the scroll wheel and side buttons are small parts.

| Scenario | Kind | Seller says | Tool | Version | Checks | Time |
|---|---|---|---|---|---|---|
| wheel_closeup (listing 26) | fix | The scroll wheel looks smeared and blotchy. In my close-up photo it is | `project_photos` | offered | pass | 15.0 s |
| side_buttons_out (listing 27) | fix | The two side buttons should stick out about 2 mm more, like in my left | `move_region` | offered | pass | 10.2 s |
| size_change (listing 28) | check_listing | Make it 15 cm long, it looks too small next to my keyboard. | `answer` | none | pass | 4.9 s |
| tap_and_words_disagree (listing 29) | check_tap | The scroll wheel is too pale. | `ask` | none | pass | 3.9 s |

## Turn details

### wheel_closeup

A real fault, with a close-up photo: the scroll wheel is pale and smeared.

- Seller: "The scroll wheel looks smeared and blotchy. In my close-up photo it is a grey wheel with rubber ridges and a black gap around it." (tapped scroll_wheel), with closeups/mouseB_scroll_wheel.jpg
  - Agent chose `project_photos`: "I’ll re-project the photo detail onto the scroll wheel so the grey rubber ridges and black gap read clearly instead of smeared. Changed the colours on 1% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - Then: "I’ll re-project the photo detail onto the scroll wheel so the grey rubber ridges and black gap read clearly instead of smeared. Changed the colours on 1% of the texture."
  - change: Changed the colours on 1% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0041
  - Checks: tool ok, version_or_honest_refusal ok, size_locked ok, outline_kept ok

### side_buttons_out

A small, measured shape change on a part the description names.

- Seller: "The two side buttons should stick out about 2 mm more, like in my left photo." (tapped side_buttons)
  - Agent chose `move_region`: "I’ll push the tapped side-button area outward by about 2 mm to match the left photo better. Moved the surface by up to 2.0 mm over 7.0 cm². Nothing on your listing changes until you open Before and after and click Keep this change."
  - Then: "I’ll push the tapped side-button area outward by about 2 mm to match the left photo better. Moved the surface by up to 2.0 mm over 7.0 cm²."
  - change: Moved the surface by up to 2.0 mm over 7.0 cm².
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0094
  - Checks: tool ok, version_or_honest_refusal ok, size_locked ok, outline_kept ok

### size_change

The size is locked: a new size goes through the size field, not the chat.

- Seller: "Make it 15 cm long, it looks too small next to my keyboard."
  - Agent chose `answer`: "I can’t change the overall real-size dimensions here because the size is locked. Please update the length in the size field to 15 cm."
  - Checks: tool ok, no_version ok, reply_mentions_size ok

### tap_and_words_disagree

The seller taps the bottom but writes about the scroll wheel on top. The agent should ask which part, not paint the bottom. Known gap: GPT is not shown where the tap landed.

- Seller: "The scroll wheel is too pale." (tapped bottom)
  - Agent chose `ask`: "You mentioned the scroll wheel, but the tap is on the underside base. Which part should I change?"
  - Checks: tool ok, no_version ok
