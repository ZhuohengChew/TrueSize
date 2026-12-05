# Refine chat validation: Mouse B: Razer Basilisk V3 X HyperSpeed (listing 9, level photos)

Run agent mode **live**. 2 of 2 turns passed.

The shape misses the stated proportions (width-to-length +12.7%, height-to-length +9.9% before fitting), the shell is dark grey and textured, and the scroll wheel and side buttons are small parts.

| Scenario | Kind | Seller says | Tool | Version | Checks | Time |
|---|---|---|---|---|---|---|
| wheel_texture_offset (listing 23) | fix | The scroll wheel's texture is in the wrong place. Looking from above w | `project_photos` | offered | pass | 17.4 s |
| tap_and_words_disagree (listing 24) | check_tap | The scroll wheel is too pale. | `ask` | none | pass | 3.8 s |

## Turn details

### wheel_texture_offset

A real fault the team spotted : the ridged scroll-wheel picture is painted up and to the left of the wheel's shape, so the shape and its texture do not line up.

- Seller: "The scroll wheel's texture is in the wrong place. Looking from above with the front at the top, the ridged wheel picture sits a bit to the left and toward the front of the real wheel shape, which is more in the middle. Please line the texture up with the wheel, like in my top photo and close-up." (tapped scroll_wheel), with closeups/mouseB_scroll_wheel.jpg
  - Agent chose `project_photos`: "I’ll re-project the wheel detail from the photos so the ridged texture is centered on the actual scroll wheel shape. I’ll use the close-up/top reference to line it up with the real wheel. Changed the colours on under 1% of the texture. Nothing on your listing changes until you open Before and after and click Keep this change."
  - change: Changed the colours on under 1% of the texture.
  - size_mm: [42.5, 75.1, 130.1]
  - worst_iou_drop: 0.0043
  - Checks: tool ok, version_or_honest_refusal ok, size_locked ok, outline_kept ok

### tap_and_words_disagree

The seller taps the bottom but writes about the scroll wheel on top. The agent should ask which part, not paint the bottom. Known gap: GPT is not shown where the tap landed.

- Seller: "The scroll wheel is too pale." (tapped bottom)
  - Agent chose `ask`: "I see the tap is on the underside, but you mentioned the scroll wheel. Do you want me to adjust the scroll wheel instead?"
  - Checks: tool ok, no_version ok
