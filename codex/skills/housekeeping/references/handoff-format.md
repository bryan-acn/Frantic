# Frantic handoff format (Codex)

If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. Write `~/.codex/frantic/<start-folder slug>/handoff.md` (slug as in section 0 of `~/.codex/skills/code/SKILL.md`), replacing older content; under ~60 lines, no secrets. If the pinned repo differs, also copy the handoff to `~/.codex/frantic/<repo slug>/handoff.md`. In both copies, record `Twin: <other handoff's full path>` on its own line; keep durable links to start-folder files. After reading at session start, rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken). At every checkpoint/sign-off, first copy the ledger to `handoff-files/` beside the original; link it for ownership, helper IDs and decisions (the ledger wins where they differ):
- Date, pinned repo's absolute path, branch, `git status --short` summary, unpushed commits, what is deployed or running.
- Done this session, one line each with commit hashes.
- In progress: part, partial edits, progress, helper needs absent from ledger.
- Next steps in order, each marked user or Codex.
- Decisions absent from AGENTS.md and ledger, verbatim; propose adding durable ones.
- Gotchas learned.
- Copy anything worth keeping from the ledger folder to `handoff-files/`; list the paths.

Outside a git repo, the handoff names the working folder and lists each output file with its state (draft, verified, delivered) in place of branch, `git status --short` summary and commits.

With no ledger, record `Ledger: none` in place of the ledger link.
