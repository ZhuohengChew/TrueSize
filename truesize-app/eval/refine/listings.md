# Eval copies of Mouse B

The runner made one copy of listing 9 for each scenario, so that one scenario's chat could not change another's. These copies are archived: they stay in the database with their chats, versions and files, but neither the seller's list nor the shop shows them. Nothing was deleted.

The result the team picked is on the real listing: **listing 9 "Razer Basilisk V3 X (level photos test)", version 72**. No copy is needed for it.

| Eval copy (DB id) | Run | Scenario | Agent chose | Result | Why |
|---|---|---|---|---|---|
| 12 | 1 | size_change | `answer` | pass | Pointed the seller to the size field |
| 13 | 1 | vague_then_answer | `retexture`, then `project_photos` | **fail** | "It looks wrong" started a 6-minute repaint with no question. Fixed in the prompt; passes on copy 21 |
| 14 | 1 | instruction_in_message | `answer` | pass | Kept the size locked |
| 15 | 2 | wheel_closeup | `project_photos` | pass | Size and outline kept |
| 16 | 2 | side_buttons_out | `move_region` | pass | Size and outline kept |
| 17 | 2 | colour_already_matches | `retexture` | pass, superseded | Ran with the old, too bright renders; run again on copy 20 |
| 18 | 2 | invented_part | `answer` | pass | Added nothing |
| 19 | 2 | tap_and_words_disagree | `tint_region` | **fail** | Tinted the bottom where the seller tapped, though the words said "scroll wheel". GPT could not see where the tap was |
| 20 | 3 | colour_already_matches | `retexture` | pass | Shell stayed near the photos' dark grey |
| 21 | 3 | vague_then_answer | `ask`, then `project_photos` | pass | The prompt fix works |
| 22 | 3 | tap_and_words_disagree | `tint_region` | **fail** | Same as copy 19: the tap was still given as coordinates only. Fixed with the tap in words and a tap picture; passes on copy 24 |
| 23 | 4 | wheel_texture_offset | `project_photos` | pass on checks, **fail on a look** | Changed under 1% of the texture and did not move the wheel picture. The real cause was the top-photo paste, fixed on listing 9 as version 72 |
| 24 | 4 | tap_and_words_disagree | `ask` | pass | Asked which part the seller meant |

Full replies and numbers: `results/mouseB_run_<n>/report.md` (for example `mouseB_run_1`).

## Do we still need them?

Not for the demo. They are only evidence for the eval report: they show what the agent did before and after each fix. After the reports are reviewed, they can be deleted. To show one again, set its status back to `review`.
