# AGENTS.md

TrueSize AR: a mock Shopee site where a seller's photos become a true-size 3D model that buyers place in their room with AR. Built for the Sea x OpenAI Hackathon Malaysia (5 Dec 2026). Codex reads this file. Claude Code reads it through `CLAUDE.md`.

## Start here

1. [`docs/PROGRESS.md`](docs/PROGRESS.md): current state, who is on what, what is next.
2. [`docs/DECISIONS.md`](docs/DECISIONS.md): changes to the plan. It overrides the plan.
3. [`docs/README.md`](docs/README.md): map of the repo and the plan documents. Read only the parts your task needs.

Before commit or merge work, read [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Rules

- Heavy jobs (3D generation, GPU work, large downloads) run in the Colab worker, never on a laptop.
- GPT agents run in mock mode by default. Live mode needs a key in `.env`.
- Use only seller-supplied product data. No web lookup (fairness rule).
- Ask your human before you change the API, the data model or the worker protocol (`02` §8, §7, §4.2), add a dependency, or delete files.
- Never commit `.env`, keys or tokens.
- Never commit to, push, force-push or locally merge into `main`. Merging happens on GitHub.
- Branch from fresh `main`, not from another unmerged branch.
- Keep the squash-merge description short: it becomes the commit body on `main`. Above `---`, write at most 400 characters: `What`, `Why`, `Tested`, `Left` and `Phase`. Don't list commits or files. Do not put PR or MR numbers in `PROGRESS.md`.
- Squash-merge only, with the command in [`06` §6](docs/06-git-workflow.md#6-squash-merging-for-whoever-merges). Never use a merge commit or GitHub's default message. After a merge, start the next task from fresh `main`.
- Commit, push, open merge requests and squash-merge only when your human asks.
- Run the tests your change touches. Say what you ran and what you could not run.
- Update `docs/PROGRESS.md` before you open a PR.

## Commands

```bash
python -m pytest truesize/tests                    # prototype maths tests, CPU only
pip install -r truesize-app/api/requirements.txt   # once, in a virtual environment
python -m pytest truesize-app/api/tests            # backend tests: mock mode, no GPU, no key
```

Start and web commands for `truesize-app/` are in [`truesize-app/AGENTS.md`](truesize-app/AGENTS.md), written for Windows.
