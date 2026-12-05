---
name: explain
description: Explain code, a change, a design or a bug so a person understands it fast. Answer first in short, plain sentences (Simplified Technical English at about 80 percent), then add the smallest visual that makes the point clear, such as pseudocode, a call tree, a file tree, a diff, a Mermaid diagram or one focused HTML page. Use when someone asks to explain, walk through, "show me", compare options, or say what a change does. Also use when writing explanations in PR descriptions, PROGRESS.md, DECISIONS.md or handoff notes.
---

# Explain

This skill has two parts that always work together:

- **Write**: short, plain sentences in Simplified Technical English (§2).
- **Show**: the smallest visual that makes the point (§3).

The words carry the claims. The visual carries the shape. Use both, and keep each small.

## 1. Before you explain

1. **Read the code.** Explain what the code does, not what a plan says it should do. If the code and the plan differ, say so.
2. **Find the one question.** Answer that question. If the question is unclear, answer the most likely version and say which version you chose.
3. **Use real names.** Cite `path:line`, function names, endpoints and commands exactly as the code writes them.

## 2. Write: Simplified Technical English at about 80 percent

ASD-STE100 Simplified Technical English (STE) is the controlled English of aircraft maintenance manuals. Andrej Karpathy suggested asking models to write "80% of the way to ASD-STE100". At 80 percent, you keep the skeleton (short sentences, active voice, one meaning per word) and drop the stiffest parts (the approved-word list and the flat tone).

### Rules

1. **Answer first.** Do not repeat the question. Do not add a preamble or a closing summary.
2. **One idea per sentence.** Use 20 words or fewer for a step and 25 words or fewer for a description.
3. **Active voice. Name who does what.** Write "The worker posts the model", not "The model is posted".
4. **One word for one meaning.** When you name a concept, keep that name. Use the code's names, for example `job`, not "job", then "task", then "run".
5. **Define each necessary technical term once**, at first use.
6. **Number the steps.** Give one action per step, in the imperative: "Run the tests."
7. **One topic per paragraph**, with six sentences or fewer.
8. **Keep the small words.** Do not drop subjects, verbs or articles to save space.
9. **Say what you are not sure of**, in one plain sentence: "I did not run this." or "I am not sure the timeout is 3 minutes. Check `routes/worker.py`."
10. **Be concrete.** Prefer numbers, names and paths to adjectives.

### How strict

| Content | Strictness | Notes |
|---|---|---|
| Steps, setup, checklists, troubleshooting | ~100% | Every rule applies |
| Explaining code, a design or a change | ~80% | The default |
| Trade-offs, opinions, pitch text | ~60% | Keep rules 1, 3, 4 and 9. Allow some rhythm |

### Before and after

| Before | After |
|---|---|
| "It may be advisable to consider restarting the worker before proceeding further." | "Restart the worker. Then continue." |
| "The job is requeued if a heartbeat isn't received, which can happen when Colab disconnects or similar." | "The backend returns a claimed job to the queue when the worker sends no heartbeat for 3 minutes. This happens when Colab disconnects." |
| "Basically the QA thing checks the model and might regenerate or ask for photos or whatever." | "The QA agent scores each model. A low score on shape starts a regeneration (at most 2). A photo problem sets the job to `needs_retake`." |

## 3. Show: the smallest visual that makes the point

Climb only as high as the question needs. Most answers need one visual. Some need two. Almost none need more.

| The question is about… | Show it as |
|---|---|
| What some logic does | Pseudocode |
| What calls what at runtime | A call tree |
| How a UI is built | A component tree with the state and module boundaries that matter |
| Where code lives, or a broad refactor | A shallow file tree with a comment per line |
| How parts talk, how data flows, what states exist | A Mermaid diagram (`sequenceDiagram`, `flowchart`, `stateDiagram-v2`) |
| What a change does to an existing shape | A `diff` in that same shape |
| A target the reader will copy | The full code block |
| A visual UI, a layout, or a comparison too dense for Mermaid | One focused HTML page (§3.1) |

Pseudocode:

```text
on(heartbeat timeout, 3 min)
  if job.state is claimed
    job.state = queued
    log "requeued: no heartbeat"
```

Call tree:

```text
worker_loop
  claim_job            POST /api/worker/claim
  cut_out_photos
  generate_shape
  generate_texture
    send_progress      POST /api/worker/jobs/{id}/progress  (every 30 s)
  post_result          POST /api/worker/jobs/{id}/result
```

File tree:

```text
truesize-app/api/app/
├── routes/      # buyer, seller, worker endpoints
├── agents/      # the four GPT agents and their mock mode
└── geometry/    # true size, variants, fit maths
```

Mermaid:

```mermaid
sequenceDiagram
    participant Seller
    participant API
    participant Worker as Colab worker
    Seller->>API: POST /generate
    Worker->>API: POST /worker/claim
    API-->>Worker: oldest queued job
    Worker->>API: POST /jobs/{id}/result
    API-->>Seller: job state ready
```

Diff, in the shape of the thing that changes. For a call tree:

```diff
 worker_loop
   claim_job
+  check_gpu_memory
   cut_out_photos
   generate_shape
```

For a file layout:

```diff
 api/app/
 ├── routes/
+├── agents/
+│   └── qa_agent.py      # scores models, decides regenerate or retake
 └── geometry/
```

### 3.1 One focused HTML page

Use this only when text and Mermaid are not enough: a UI layout, a side-by-side comparison, or a value the reader should be able to change and watch.

- Write one self-contained file to `tmp/explain-<topic>.html`. `tmp/` is git-ignored. Do not commit the file unless your human asks.
- Make one point per page: a diagram, an infographic or a short slide deck, whichever fits.
- Use real labels and real data from the code. Match the product's look (Shopee orange `#ee4d2d`, cards, mobile-first).
- Make it work on desktop and on a phone.
- Open it for your human: `open tmp/explain-<topic>.html` (macOS), `start tmp\explain-<topic>.html` (Windows) or `xdg-open …` (Linux).

## 4. Put it together

Shape of a good explanation:

```text
1–3 sentences that answer the question.
One visual, placed next to the text it supports.
A few short notes on the parts of the visual that matter.
"Not verified: …", only if something is not verified.
```

- Keep only the calls, files, props, states and boundaries this question needs. Cut the rest.
- After a diagram, state the claims you stand behind in plain sentences. Readers check sentences more easily than diagrams.
- If there are options to decide between, show each option in the same visual shape so the reader can compare them.

## 5. Check before you send

- [ ] The first sentence answers the question.
- [ ] No sentence holds two ideas.
- [ ] No passive sentence hides who acts.
- [ ] Each concept has one name, and it matches the code.
- [ ] Each visual answers part of the question. Delete any visual that does not.
- [ ] Everything unverified is marked.

## Credits

- §3 is adapted from the `show-me` skill by HumanLayer (MIT licence). See [`LICENSE-show-me.txt`](LICENSE-show-me.txt). Source: https://github.com/humanlayer/skills/tree/main/plugins/show-me
- §2 follows ASD-STE100 Simplified Technical English at about 80 percent, as Andrej Karpathy suggested (October 2026). The rules here are a summary, not the full standard.
