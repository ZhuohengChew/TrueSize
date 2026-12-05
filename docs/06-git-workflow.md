# 6. Git workflow

How we commit and squash-merge to `main`. The goal: `main` reads as one line per feature, and anyone, human or agent, can tell what was built, why, and by whom.

**Team plan:** After the current cleanup lands, git history may be rebuilt as **one commit per feature** so the log reads like Malaysia build-day work. Until then, use short-lived branches if needed, but **living docs never record PR/MR numbers or branch names**—only the commit title that ends up on `main` (see `PROGRESS.md` change log).

## 1. The model in one picture

```mermaid
gitGraph
    commit id: "feat(api): add health check"
    commit id: "fix(worker): requeue on timeout"
    commit id: "feat(web): add room size hint"
```

- `main` is always working and always demoable. Nobody pushes to it directly.
- Every change goes through a short-lived branch and a pull request (PR).
- Every PR is **squash-merged**: all its commits become one commit on `main`. The PR title becomes that commit's first line, and the PR description becomes its body.
- A branch lives hours, not days. Merge at least once a day, and every 30 to 60 minutes during the event.

## 2. Opening a branch

### Name

```
<type>/<short-name>
<type>/p<phase>-<short-name>     when the work belongs to a phase in 04-implementation-plan.md
```

| Type | Use it for | Commit type it becomes |
|---|---|---|
| `feature/` | New behaviour a user or the demo can see | `feat` |
| `fix/` | Something that was broken now works | `fix` |
| `docs/` | Documentation only | `docs` |
| `refactor/` | Same behaviour, better code | `refactor` |
| `test/` | Tests only | `test` |
| `chore/` | Tooling, config, dependencies, repo setup | `chore` |
| `spike/` | A throwaway experiment to answer one question. Never merged: put the answer in `DECISIONS.md` if it changes the plan (otherwise in `PROGRESS.md`), then delete the branch | none |

Rules for `<short-name>`: lowercase, words joined by `-`, 2 to 5 words, says *what*, not *who*.

| Good | Bad | Why it's bad |
|---|---|---|
| `feature/p3-room-hint` | `feature/AR` | Too vague; capital letters |
| `fix/worker-requeue-timeout` | `fix/bug` | Says nothing |
| `feature/p7-demo-label` | `jiahui/fit` | Names a person, has no type |

(Examples only—use a **new** `type/short-name` per task; do not reuse old branch names from earlier work.)
| `docs/git-workflow` | `docs/update-docs-and-also-readme-and-plan` | Too long, more than one thing |

### Commands

```bash
git switch main
git pull                                  # always start from the latest main
git switch -c type/short-name             # e.g. feature/p3-room-hint — pick a new name each task
git push -u origin HEAD                   # publish it (first push only)
```

Then add a row to "Now" in [`PROGRESS.md`](PROGRESS.md) so the team and their agents know the area is taken.

### One branch, one feature

If you notice a second problem while working, don't fix it on this branch. Note it under "Next" in `PROGRESS.md`, or open a new branch from `main` for it. A PR that does one thing is quick to review and gives a clean line in `git log`.

## 3. Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/).

```
<type>(<scope>): <summary>
```

- **type**: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`, `revert`.
- **scope**: which part of the code it touches. Pick one:

  | Scope | Area |
  |---|---|
  | `web` | `truesize-app/web/` (Next.js pages and components) |
  | `api` | `truesize-app/api/` routes, models, database |
  | `agents` | the GPT agents (`api/app/agents/`) |
  | `geometry` | true size, variants, fit maths (`api/app/geometry/`) |
  | `worker` | Colab worker notebook and its protocol |
  | `eval` | test set and accuracy scripts |
  | `pipeline` | the `truesize/` and `TrueSize_3D_Generation/` prototypes |
  | `docs` | documentation |
  | `repo` | repo setup, CI, templates |

- **summary**: imperative mood ("add", not "added" or "adds"), lowercase start, no full stop, 72 characters or fewer for the whole line. Finish the sentence "This commit will …".

| Good | Bad |
|---|---|
| `feat(web): add AR button with fixed scale` | `AR stuff` |
| `fix(worker): requeue job when heartbeat times out` | `fixed bug` |
| `feat(agents): flag stated size that disagrees with photos` | `feat: Updated the QA agent to now also check sizes.` |
| `docs(docs): add git workflow` | `update` |

Commits *on your branch* should follow this format too, but they are squashed away. What lands on `main` is the PR title and description. Make those the best-written part.

Optional, one time: `git config commit.template .gitmessage` shows the format every time you commit.

## 4. Pull requests

Open the PR as soon as the branch has something to show. A draft PR is fine and tells the team what you're doing.

```bash
gh pr create --fill --draft      # or open it on github.com
```

### Title: this becomes the commit on `main`

The title uses exactly the commit format from section 3. GitHub may append `(#N)` on squash; that number is **not** copied into `PROGRESS.md`.

```
feat(web): add room size hint
```

### Description: this becomes the commit body

The template fills this in for you. Everything above the `---` line becomes the commit body on `main`, so write plain text and keep it to **400 characters or fewer**: one short sentence for each of `What`, `Why`, `Tested` and `Left`. Don't list commits or files.

```
What: Adds a "View in your room" button to the product page, at fixed true scale.
Why: Phase 1, B4. AR at true scale is the core promise.
Tested: Pixel 7 and iPhone 13, checked with a ruler. Not tested: iPad.
Left: QR handoff for laptops (B5).

Phase: 1
```

Longer detail, such as design notes, measurements or screenshots, goes below the `---` line. It stays on the PR page and out of `git log`.

End the body with `Phase:` and the phase number from `04-implementation-plan.md`, or `none`. As the last line, `git log` can search it (section 7).

Don't add attribution lines to commits or PRs: no `Co-authored-by:`, no "Generated with …", no line naming the agent that wrote the code.

The checklist below the `---` line is for the reviewer and does not go into the commit.

### Size

Aim for under ~400 changed lines. A bigger PR usually holds two features. Split it.

## 5. Syncing with `main`

When `main` moves on while you work:

```bash
git fetch origin
git merge origin/main            # bring main's changes into your branch
# fix any conflicts, run the tests, then:
git push
```

We **merge** main into branches instead of rebasing. With squash merging, the merge commits vanish anyway, and merging never needs a force-push. That makes it safe when a teammate or their agent also uses the branch.

### Resolving conflicts

- `docs/PROGRESS.md` and `docs/DECISIONS.md`: almost always **keep both sides**. In the change log, the newest entry goes on top. In `DECISIONS.md`, keep each decision once.
- Code: if you don't understand the other side's change, ask its author (the PR or "Now" in `PROGRESS.md` says who) before choosing.
- Always run the tests after resolving.

## 6. Squash-merging (for whoever merges)

Merging always happens **on GitHub**, never on a laptop. Don't run `git merge --squash` or `git merge` into `main`, and don't push `main`. Agents merge only when their human asks.

From the terminal, this squash-merges the PR and keeps only the description above the `---` line as the commit body. The branch is kept:

```bash
gh pr merge <PR number> --squash \
  --body "$(gh pr view <PR number> --json body -q .body | sed '/^---$/,$d')"
```

On the website:

1. Click **Squash and merge**.
2. Check the message box GitHub shows:
   - **Title**: the PR title with `(#N)`. Fix it if it doesn't follow section 3.
   - **Body**: keep everything above the `---` line. **Delete the `---` line and the checklist below it.**
   - The `Phase:` line must be the last line.
3. Confirm. Don't delete the branch.

Then, on your machine:

```bash
git switch main
git pull
```

Merged branches stay, so anyone can go back and read the individual commits.

**Never keep working on a branch after it has been squash-merged.** `main` now holds that work as one new commit, so git sees your old branch commits as different work, and the next PR conflicts with itself. Start a new branch from `main`.

### Work that depends on an unmerged branch

Avoid it: merge the first branch first. If you must stack branch B on branch A, then after A is squash-merged:

```bash
git fetch origin
git rebase --onto origin/main topic/stack-base topic/stack-followup   # move only the follow-up commits onto main
git push --force-with-lease                                             # only if nobody else uses topic/stack-followup
```

## 7. Reading the history

Squash merging makes `main` readable as a feature list:

```bash
git log --oneline main                     # one line per merged feature
git log main --grep="(web)"                # everything in the web app
git log main --grep="^Phase: 2$"           # everything for phase 2
git show <hash>                            # what, why and how tested for one feature
```

Agents: when a task touches an area, run `git log --oneline -15 -- <path>` to see what recently changed there and why.

## 8. GitHub settings (repo owner, one time)

These make the rules above automatic. Settings → General → Pull Requests:

- [ ] Allow squash merging: **on**. Default message: **Pull request title and description**.
- [ ] Allow merge commits: **off**. Allow rebase merging: **off**.
- [ ] Automatically delete head branches: **off**.

Settings → Rules → Rulesets → New branch ruleset for `main`:

- [ ] Require a pull request before merging (0 or 1 approvals, as the team prefers).
- [ ] Block force pushes.
