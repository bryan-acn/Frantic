---
name: housekeeping
description: "Write Frantic checkpoints and handoffs and keep its shared records. Use when the user says they're off for the day, signing off or wrapping up (full sign-off, then the end-of-day self-review when its conditions hold), when they ask for a checkpoint or handoff, to record a learning, or after compaction during unfinished Frantic work. The code and generic skills keep their ledger format, handoffs, learnings and self-review here."
---

# Housekeeping: Frantic checkpoints and sign-off

Files: `~/.codex/skills/housekeeping/` (`learnings.md`, `references/ledger-format.md`, `references/handoff-format.md`, `references/self-review.md`); slug as in section 0 of `~/.codex/skills/code/SKILL.md`. Read this file once per session; after compaction, again only if its text is gone.

## Handoff: checkpoints and sign-off

Triggers:
- User sign-off (off for the day, signing off or wrapping up): steps 1 to 5.
- A direct request for a checkpoint, or a workflow skill's checkpoint while helpers run: steps 2 and 3.
- A request to record a learning: append it to the general or project learnings file as step 2 says, with no handoff.
- After compaction during unfinished work, checkpoint from ledger and summary: steps 2 and 3; helpers keep running, recorded as such. Codex hooks don't document waking idle threads; Claude's managed `allowManagedHooksOnly` skips user hooks. Rely on the helpers-running checkpoint, not hook delivery.

1. Ask running helpers for status under 50 words. Let nearly finished helpers finish; close remaining native threads after checking `git status --short` for partial edits in their files. Run `AGENTS.md` end-of-day steps only if requested.
2. Append each mistake caught since the last checkpoint and not yet recorded, as `learnings.md`'s header says: general lessons to `~/.codex/skills/housekeeping/learnings.md`, project ones to `~/.codex/frantic/<start-folder slug>/learnings.md`. Then write the handoff as `references/handoff-format.md` says; with no ledger, only on a direct request, recording `Ledger: none`.
3. Tell the user the handoff path. If code's section 0 names a pending-decisions file, put pending asks there and link it; otherwise list them in the handoff.
4. End of day only, with at least two distinct incidents today (new learning, failed/redone helper, review needing fixes, user correction): run the self-improvement review in `references/self-review.md`, including its live repo opt-out check.
5. At end of day, after step 1, tell the user they can start a new thread; if a critic is running, record its thread and report path so the next session can finish.
