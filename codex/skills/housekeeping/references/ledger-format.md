# Frantic ledger format (Codex)

The SKILL.md that creates the ledger names it and its folder. One line per item:
- Repo: absolute path. Base: full hash from `git rev-parse HEAD`, plus `git status --short`. Record Stash only if `git stash create` prints a hash; it keeps tracked pre-existing changes without changing the tree, index or stash list but omits untracked files, so list those explicitly. Never store `HEAD` as Base.
- Ownership map: part, files, owner.
- Helpers: thread ID and label, owner, part, tier/effort, time budget, status (running, reported, consumed, failed, closed), last report consumed.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

A generic run records `Folder: <absolute path>` in place of Repo; outside git, list the output files and their state in place of Base, Stash and status.
