# Frantic ledger format

The SKILL.md body that creates the ledger names it and its folder. One line per item:
- `Repo: <absolute path>`; `Base: <full hash from git rev-parse HEAD>`; `git status --short`; `Stash: <hash>` if `git stash create` prints one; it keeps tracked pre-existing changes without changing the tree, index or stash list but omits untracked files, so list those explicitly. Never record `HEAD` as a hash. `/rewind` doesn't undo helper edits.
- The `Codex:` line from the code skill's Codex check.
- Ownership map: part, files, owner.
- Helpers: part, owner (claude or codex), tier (plus model and effort only where they differ from the tier table), time budget, status (running, reported, consumed, failed, stopped), last report consumed; for Claude the agent ID; for Codex the shell task ID, report path and Codex session ID.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

A generic run records `Folder: <absolute path>` in place of Repo; outside git, list the output files and their state in place of Base, Stash and status.
