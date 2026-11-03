---
name: task-list
description: Show a numbered list of everything waiting on the user's input or decision, so asks don't get lost in scrollback while many helpers run. Use when the user says "task list", "what do you need from me", "what's pending" or "what's waiting on me".
---

# Task list

The source of truth is the pending-decisions file that the main-thread rules name (the frantic plugin's session-start rules or the CLAUDE.md snippet; a path CLAUDE.md names wins; default `~/.claude/pending-decisions.md`; create it with the line `# Pending decisions` if it doesn't exist). One `- [<project>] ...` line per item.

Write each line as `- [<project>] Action in one sentence. Detail. Recommend: <option>.`

Every project's session shares this file: re-read it right before writing, change only your own project's lines and keep all others byte for byte. When a proposal changes, remove its old line and add a new one (with a fresh tag for a yes/no item), so an old answer can't approve the new version.

Yes/no items, only if CLAUDE.md says the user has a dashboard that reads this file: end the line with `{ask: yes-no <tag>}`, where `<tag>` is a fresh random 6-hex string, so the dashboard can show Yes and No buttons. If CLAUDE.md also names a watcher command that waits for the dashboard's answers, run it as a background command for the tags you asked; when it exits, treat each answer it prints as the user's answer, act on it, remove the line, and re-arm the watcher for the tags still open. At session start, run it once with a short timeout to pick up answers given while no session was watching. Without a dashboard, leave the markup out; the user answers in chat.

1. Sync first. Add any ask from this conversation that is still waiting on the user and isn't in the file yet; remove lines that are already decided or done (check cheaply where it's a fact: e.g. `git status`, `git rev-list --count @{u}..HEAD`, or a helper's report). Don't read large files to do this.
2. Reply with only the list, no preamble:

   ```
   Needs your input
   1. [project] <the decision, in one line> - recommend: <option>, because <short reason>
   2. ...

   FYI, no action needed
   - <items that are in progress and will need input later, one line each>
   ```

   - Number only items the user must act on: a decision, an approval, a sign-in, or a manual test only they can do. Put the most blocking first (something a helper is waiting on).
   - Each item stands alone: say what it is about without relying on earlier messages, and give one recommendation.
   - Leave out anything a helper or the main thread can do on its own.
   - If nothing needs input, say "Nothing needs your input right now." and the FYI lines.
3. The user may answer by number ("1 yes, 3 skip"). Act on each answer, update the file (remove decided lines), and confirm in one line per number.
