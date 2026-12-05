# Contributing

How we work, for people and agents. The hard rules are in [`AGENTS.md`](AGENTS.md). The git details, with examples, are in [`docs/06-git-workflow.md`](docs/06-git-workflow.md).

## One-time setup

```bash
git clone https://github.com/ZhuohengChew/TrueSize.git
cd TrueSize
git config commit.template .gitmessage   # shows the commit format when you commit
gh auth login                            # lets you open and merge PRs from the terminal
```

Copy `.env.example` to `.env` where a folder has one. Never commit `.env`.

## The loop

1. **Pick a task.** Take the top free item in "Next" in [`docs/PROGRESS.md`](docs/PROGRESS.md).
2. **Start from fresh `main`.** Optional short branch (`type/short-name` in [`06` §2](docs/06-git-workflow.md#2-opening-a-branch)); use a **new** name per task.
   ```bash
   git switch main && git pull
   git switch -c type/short-name
   ```
3. **Claim it.** Add a row to "Now" in `PROGRESS.md`.
4. **Build with your agent.** Start each session with:
   > Read AGENTS.md and docs/PROGRESS.md. Then work on: *the task*. Plan only this task.
5. **Commit small and often** as `type(scope): summary`, for example `feat(web): add room size hint`.
6. **Push and open a PR** (a draft is fine early): `git push -u origin HEAD`, then `gh pr create --draft`. Write the title in commit format and fill in the template, keeping the part above `---` to 400 characters or fewer.
7. **Squash-merge on GitHub** when the tests you ran pass. See [`06` §6](docs/06-git-workflow.md#6-squash-merging-for-whoever-merges). Start the next task from fresh `main`.

Agents do steps 5 to 7 only when their human asks.

## Definition of done

- The change does what the task says, and the phase's "Done when" check in [`04`](docs/04-implementation-plan.md) still passes.
- Tests are added or updated, and they were run. If they could not be run, the PR says why.
- New settings and environment variables are in `.env.example`.
- `PROGRESS.md` is updated: your row is out of "Now", the phase board is current, and there is one change-log line.
- `DECISIONS.md` is updated only if the plan or a contract changed (see the bar at the top of that file).
- The squash-merge description says what changed, why, how it was tested, and what is left. `PROGRESS.md` gets the commit title only—no PR or MR number.

## Reviewing a PR

You have two minutes. Check:

- [ ] The title reads well as a line in `git log`.
- [ ] It does one thing, and the description says what was **not** tested.
- [ ] No secrets, `.env` files, PDFs or large binaries.
- [ ] It doesn't change the API, the data model or the worker protocol without a `DECISIONS.md` entry.
- [ ] `main` will still run after it is merged.

## Skills

Shared skills live in `.agents/skills/` (Codex) and `.claude/skills/` (Claude Code), with the same content in both. Both agents find them automatically.

- **`explain`**: ask "explain how the job queue requeues a job", or type `/explain` in Claude Code. You get the answer in short, plain sentences, with a diagram or code sketch when that is clearer.
- **Adding a skill:** create `.agents/skills/<name>/SKILL.md`, then copy the folder to `.claude/skills/<name>/` without its `agents/` subfolder.
