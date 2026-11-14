---
name: housekeeping
description: "Write Frantic checkpoints and handoffs and keep its shared records. Use when the user says they're off for the day, signing off or wrapping up (full sign-off, then the end-of-day self-review when its conditions hold), when they ask for a checkpoint or handoff, to record a learning, or after automatic compaction while Frantic helpers run. The code and generic skills keep their ledger format, handoffs, learnings and self-review here."
argument-hint: "[sign-off]"
---

# Housekeeping: Frantic checkpoints and sign-off

`<housekeeping dir>` is `${CLAUDE_SKILL_DIR}`; its other files use only the names defined here, so write resolved paths into every command. The ledger is `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir). `<project folder>` is `~/.claude/projects/<start-folder slug>/`; slug: the session's start-folder path with every character that isn't a letter or digit replaced by `-`. `<learnings file>`: if `${CLAUDE_PLUGIN_DATA}` still starts with `$` (by-hand install), `${CLAUDE_SKILL_DIR}/learnings.md`; else `${CLAUDE_PLUGIN_DATA}/learnings.md` (if missing, create its folder and copy `${CLAUDE_SKILL_DIR}/learnings.md` there).

Invoke this skill once per session; after compaction, invoke it again only if this text is gone.

## Handoff: checkpoints and sign-off

Triggers:
- User sign-off (off for the day, signing off or wrapping up, or the argument `sign-off`): steps 1 to 5.
- A bare invocation of this skill, or a workflow skill's checkpoint while helpers run: steps 2 and 3.
- A request to record a learning: append it to the general or project learnings file as step 2 says, with no handoff.
- Compaction hook during a run: steps 2 and 3 from ledger and summary; helpers keep running, recorded as such. Managed `allowManagedHooksOnly` skips user hooks, so this trigger may never fire; the workflow skills' helpers-running checkpoint is the primary safety net.

1. Ask running Claude helpers for status under 50 words; for a Codex helper (it can't be messaged), read its progress file and check whether its shell still runs. Let nearly finished ones finish; TaskStop remaining Claude helpers after checking `git status --short` for partial edits in their files. For Codex runs, follow the code skill's `reference.md`, Codex helpers (`<housekeeping dir>/../code/reference.md`). Run CLAUDE.md or AGENTS.md end-of-day steps only if the user asked (e.g. stopping a dev environment).
2. Append each mistake caught since the last checkpoint and not yet recorded, as `<housekeeping dir>/learnings.md`'s header says: general lessons to `<learnings file>`, project ones to `<project folder>/learnings.md`. Then write the handoff as `<housekeeping dir>/handoff-format.md` says. With no ledger, write it only when the user invoked this skill, recording `Ledger: none`.
3. Tell the user the handoff path. If main-thread rules name a pending-decisions file, put pending asks there and link it; otherwise list them in the handoff. When the user invoked this skill, end with this project's pending items numbered as the task-list skill shows them, without its answer step.
4. End of day only, with at least two distinct incidents today (new learning, failed/redone helper, review needing fixes, user correction) and usable Codex: run `<housekeeping dir>/self-review.md`, including its live repo opt-out check.
5. At end of day, after step 1, tell the user they can run /clear (only the user can); the main-thread rules read the handoff when the cleared session starts. If step 4 started the critic, say it runs in the background; no need to wait.
