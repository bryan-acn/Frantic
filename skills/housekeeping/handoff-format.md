# Frantic handoff format

If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. Write `~/.claude/projects/<start-folder slug>/handoff.md`; replace the old file, under ~60 lines, no secrets. Slug: start-folder path with non-alphanumeric characters replaced by `-`, where transcripts live. If the pinned repo differs, also copy the handoff to `~/.claude/projects/<repo slug>/handoff.md`. In both copies, record `Twin: <other handoff's full path>` on its own line; keep durable links to start-folder files. After reading at session start, rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken). Copy the ledger to `handoff-files/` beside the original first at every checkpoint/sign-off; link it for ownership, IDs and decisions (the ledger wins where they differ):
- Date, pinned repo's absolute path, branch, `git status --short` summary, unpushed commits, what is deployed or running.
- Done this session, one line each with commit hashes.
- In progress: part, partial edits, progress, and what a new helper needs beyond the ledger; old IDs may not resume.
- Next steps in order, each marked user or Claude.
- Decisions this session absent from CLAUDE.md, AGENTS.md and the ledger, verbatim; propose adding durable ones.
- Gotchas learned (e.g. a sign-in that only worked on retry).
- Copy other scratchpad artefacts worth keeping to the same `handoff-files/`; list their paths.

Outside a git repo, the handoff names the working folder and lists each output file with its state (draft, verified, delivered) in place of branch, `git status --short` summary and commits.

With no ledger, record `Ledger: none` in place of the ledger link.
