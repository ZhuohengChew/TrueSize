# TrueSize AR: project documents

Status: **Sea x OpenAI Hackathon Malaysia (build day).** Plan in `04`; live state in [Progress](PROGRESS.md).

| # | Document | Read it to learn |
|---|---|---|
| 0 | [Hackathon briefing](00-hackathon-briefing.md) | Judging criteria, build directions, submission checklist |
| 1 | [Project description](01-project-description.md) | What we build, for whom, the full feature list, what is out of scope |
| 2 | [System architecture](02-system-architecture.md) | Components, data flow, the GPT agents, the Colab GPU worker, data model, API |
| 3 | [Tech stack](03-tech-stack.md) | Every tool and library, why it was chosen, what it costs |
| 4 | [Implementation plan](04-implementation-plan.md) | Build phases, acceptance checks, tasks for the team, risks, open questions |
| 5 | [Submitted form](05-submitted-form.md) | Record of our hackathon application answers. Superseded by 1 to 4 where they differ; do not build from it |
| 6 | [Git workflow](06-git-workflow.md) | One feature per commit on `main`, squash-merge, readable history (no PR numbers in Progress) |

Living documents, updated during the build:
- [Progress](PROGRESS.md): what is done, who is on what now, what is next, change log.
- [Decisions](DECISIONS.md): the few decisions that change the plan or a contract. Overrides the plan.

How we work: [`../AGENTS.md`](../AGENTS.md) holds the rules every agent loads. [`../CONTRIBUTING.md`](../CONTRIBUTING.md) covers the loop, the definition of done and reviews.

## Repo map

| Path | What it is | Status |
|---|---|---|
| `docs/` | The documents above | Active |
| `truesize-app/` | The product: `web/` (Next.js), `api/` (FastAPI), `worker/` (Colab notebook), `android/` (AR app), `tools/`, `eval/`. Layout and commands in [`truesize-app/AGENTS.md`](../truesize-app/AGENTS.md) | Active |
| `TrueSize_3D_Generation/` | Reference photo-to-3D pipeline (Hunyuan3D Colab notebook, tools, sample outputs) | Reference only |
| `truesize/` | Photogrammetry prototype: photos on a ChArUco board become a true-size GLB (COLMAP + OpenMVS) | Prototype, reference only |
| `.agents/skills/`, `.claude/skills/` | Shared skills: Codex reads the first, Claude Code the second. Same content in both | Active |
| `.github/` | PR template | Active |

Diagrams are written in Mermaid. They render on GitHub and in VS Code (Markdown preview with a Mermaid extension).
