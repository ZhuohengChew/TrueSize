What:
Why:
Tested:
Left:

Phase: none

---

<!--
TITLE: type(scope): summary      e.g.  feat(web): add AR button with fixed scale
The title becomes the commit on main. Everything above the --- line becomes the commit body,
so write plain text there (no headings), 400 characters or fewer, and keep Phase as the last line.
Longer detail goes below the --- line.
Everything below the --- line is dropped when squash-merging.
-->

## Checklist (removed when squash-merging)

- [ ] Based on the latest `main` (new `type/short-name` branch if used; do not reuse old branch names)
- [ ] Title follows `type(scope): summary`, 72 characters or fewer
- [ ] Tests were run, or `Tested:` says what was not run and why
- [ ] `docs/PROGRESS.md` updated: row removed from "Now", phase board, change-log line
- [ ] `docs/DECISIONS.md` updated if the plan, the API, the data model or the worker protocol changed
- [ ] No secrets, `.env` files or large binaries

## Screenshots or demo (optional, removed when squash-merging)
