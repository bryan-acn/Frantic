---
name: frantic
description: Run a coding task with a spec writer, then parallel background helper agents implementing the spec with readable names, one owner per file, a ledger file and a review on a frozen tree before handing back. Use when the user asks to orchestrate, delegate or parallelise work, or when a task has two or more parts that touch separate files (e.g. backend route plus UI plus tests). Also use before spawning any helper that edits files, and when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task

Goals, in order: the main thread is never blocked (users often send the rest of an instruction mid-turn); the main context stays small and exact; wall-clock speed over token cost; this kit's agents plus built-in agents and skills only.

The main-thread rules (keep the main thread free, delegate to background helpers, never sleep or poll, read conclusions only, relay short summaries, the handoff at session start, the pending-decisions file) come from the plugin's SessionStart hook, or from the CLAUDE.md snippet when the kit is installed by hand. They apply throughout.

Helpers: `frantic:spec-writer`, `frantic:implementer` and `frantic:reviewer`. Their definitions hold each role's fixed rules (shared tree, readable names, YAGNI, no commit unless authorised, stop on a denied call, report format; the spec format for the writer; the review checks for the reviewer), so briefs carry only the task-specific parts listed below. If the agents were copied into an agents folder by hand instead of installed with the plugin, drop the `frantic:` prefix.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Between unrelated tasks, suggest `/clear` so old context doesn't crowd the new one; write the handoff (section 8) first if anything is still open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes. The only exceptions are changes that don't alter behaviour (refactor, typo, test-only; section 3).
- Before the first helper brief of a session, read `${CLAUDE_SKILL_DIR}/learnings.md`. Whenever one of your mistakes is caught (by the user, a helper or yourself), append an entry there in its format, and promote a rule into this file when its root cause repeats.
- Tell the user once per session: progress is in the agent map (VS Code: click the agent count in the prompt box or type `/tasks`; terminal: `/tasks`); `/btw` asks a side question without interrupting; in the terminal, Ctrl+Enter sends queued messages now.

## 2. Ledger file

Before the first spawn, create `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir). One line per item:
- Baseline: `git status --short` and the hash from `git stash create` (`HEAD` if it prints nothing). It writes an unreferenced commit of tracked changes and leaves the working tree, index and stash list untouched, so it's safe in a shared tree; it skips untracked files, which is why the status goes in too. `/rewind` doesn't undo helper edits; git is the rollback.
- Ownership map: part, files, owner.
- Helpers: agent ID, part, effort, time budget, status (running, reported, consumed, failed, stopped), last report consumed.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Update it on every spawn, report and decision. After compaction or resume, re-read it before acting and address helpers by the IDs in it. Durable decisions: propose adding them to the project's CLAUDE.md or AGENTS.md (helpers don't load auto memory or this chat). If the main-thread rules name a pending-decisions file, add anything waiting on the user there and remove it once decided.

## 3. Spec, then split

- Before any implementation helper, spawn one `frantic:spec-writer`: effort `low` when the change touches one or two rules, otherwise unset. Never let an implementation helper write the spec instead; the writer's independence is what makes the spec a real acceptance test. Its brief: the user's request and decisions verbatim from the ledger, the code paths to read, and whether it is updating, backfilling or (later) filling in the code map. Its definition holds the spec location (`docs/specs/<area>.md`), the format and its ownership (spec files only, no code).
- The writer reports the rules added or changed, and any open questions. Approval gate: when the change alters behaviour users or security would notice (a new feature, a changed rule, a new or changed security rule), show the user the rule diff (each ID with one line) plus the open questions, and wait for a yes before the split. If the main-thread rules name a pending-decisions file, also add the gate there as one yes/no item (if you use a dashboard that reads that file, mark it `{ask: yes-no}` so it can show Yes and No buttons) and remove it once answered. Skip the gate for bug fixes that restore an existing rule, refactors, typos and test-only changes; otherwise put only the open questions to the user. Target behaviour the main thread puts in the writer's brief is a proposal; the gate is where the user accepts it.
- An area with no spec yet (the writer was introduced late in the project): the writer first backfills it from the code. A review checks every backfilled rule against the code before the normal spec-first flow applies.
- Skip the writer only when behaviour doesn't change (refactor, typo, test-only); the review then checks that the spec still holds. A bug fix updates the rule the bug broke, or adds it if none covered it.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and the client that calls it) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- List the parts and the files each edits. Every file gets one owner, including shared-append files (migrations, lockfiles, changelogs, version fields). Parts that share a file run in sequence; waiting beats a merge conflict. Read-only scouting can start before the split is final.
- Unknown layout: path-only Glob/Grep, or one `Explore` (it skips CLAUDE.md and can't be resumed).
- A part that touches an invariant or security rule in CLAUDE.md or AGENTS.md gets its own helper; its brief names the rule by heading without pasting it.
- Parts that write protected paths (`.claude/`, `~/.claude/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect a prompt.

## 4. Spawn

One `frantic:implementer` per part, all in one message, no `model` override. Set `effort` per call where the Agent tool supports it: `low` for lookups and mechanical edits, unset for implementation (the reviewer's definition sets `high`). Record each agent ID.

Each brief carries only the task-specific parts; the implementer's definition holds the rest (the spec as acceptance criteria, readable names, YAGNI, shared tree, private test state, no commit unless authorised, stop on a denied call, the report format):
- Goal and acceptance criteria, plus the user's decisions and exact wording from this chat that the part depends on.
- The spec file and rule IDs it implements.
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the scratchpad path and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise; the default is none.
- Fast path only (section 6): permission to fill in the Code and Tests cells of exactly its rules' code-map rows.

## 5. While helpers run

- User correction: SendMessage the helper by ID. If its goal or file list changed, TaskStop it, check `git status --short` for partial edits in its files, update the ledger and respawn.
- Report: act only if it's newer than the last one consumed in the ledger; a resumed helper reports again under the same ID. Forward edits it needs in another owner's file to that owner.
- Stuck or silent (past its budget, a dashboard if you use one shows Stuck, `/tasks` or ListAgents shows no progress):
  1. Check for a pending permission prompt first. If there is one, tell the user and add it to the pending-decisions file if the main-thread rules name one.
  2. Read its progress file, then SendMessage asking for a status under 50 words. It arrives only at its next tool round, so a hung command won't see it.
  3. Still nothing: TaskStop, check `git status --short` for partial edits in its files, then resume or respawn with a narrower brief that says what to keep.
- Failed on an API error: resume it with SendMessage once the error clears.
- Permission denial: don't retry or re-dispatch the same action; tell the user (repeated blocks pause auto mode).
- Edits outside its files (`git status --short` against the map): ask the owner or the user; don't revert by hand.
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- `Concurrent subagent limit reached`: don't retry; start the part when another helper finishes.

## 6. Integrate, freeze, review

1. When every part has reported, check `git status --short` and `git diff --stat <baseline>` against the map. Only if helpers reported cross-file edits or interface mismatches, spawn one `frantic:implementer` fix-up helper to apply them; otherwise run the lint, format or encoding checks named in CLAUDE.md yourself (summary line only). In parallel, resume the spec writer to fill in the code map and fix any rule that changed during integration (it owns only the spec files). Fast path: when the change has at most two rules and one implementation helper, that helper's brief lets it fill in the Code and Tests cells of exactly those rules' code-map rows (no rule text) and the writer isn't resumed; if a rule turned out wrong, resume the writer as usual. Wait for both; the tree is now frozen. If the repo has a spec check (e.g. `scripts/check_specs.py` in its pre-commit hook: every rule has a code-map entry pointing to an existing file and symbol, and at least one test or a `manual:` reason), run it now; if it has none, propose adding one. Then commit the frozen tree locally on the feature branch (never on the default branch; no push) after the project's pre-commit checks pass, because `security-review` reads commits and finds nothing in an uncommitted diff; the reviewer reviews `git diff <baseline>...HEAD`. Fixes after review are committed the same way before the re-review.
2. In parallel:
   - Run the full suite yourself as a background shell command; keep only the summary line.
   - Spawn one background `frantic:reviewer` (its definition sets `high` effort and holds the review checks: `code-review` matched to risk, `security-review` where it matters, the spec rule by rule, readable names, triage). Its brief: the baseline hash, the ledger path, the spec files and rule IDs, and the scratchpad path.
   Never run review skills from the main thread; the turn waits on them.
3. Send real findings to the owning helper, each with a regression test and an instruction to grep for and fix every other instance of the same pattern. Push back on findings that contradict a user decision and tell the user. Rerun the suite after fixes.
4. Re-review at most once, and only if fixes changed behaviour beyond the finding's lines. Record a `git stash create` hash before the fixes; the re-review covers only `git diff <that hash>` and gets the earlier findings, so it confirms they're fixed instead of starting over. Then report what remains instead of looping.

## 7. Report

What changed, which files, spec files and rule IDs added or changed, test and check summary lines, review findings and how each was handled, and what still waits on the user. Stop leftover helpers and monitors. The local review commits are the only commits made without asking; push, PR and merge only when asked.

## 8. Handoff: end of day and after compaction

Two triggers:
- The user says they're off for the day, signing off or wrapping up: do steps 1 to 4.
- The compaction hook wakes you after an automatic compaction (idle or context limit; the user may be away): a checkpoint. Do steps 2 to 4 only, from the ledger and the compaction summary; helpers keep running, and their in-progress lines say they were still running at the checkpoint.

1. Ask running helpers for a status under 50 words. Let any that are nearly done finish; TaskStop the rest after checking `git status --short` for partial edits in their files. Run the project's end-of-day steps from CLAUDE.md or AGENTS.md only if the user asked (e.g. stopping a dev environment).
2. Write `handoff.md` in the project's Claude folder, `~/.claude/projects/<project slug>/` (the folder holding this session's transcript and `memory/`), outside the repo so it's never committed, replacing any older one. Keep it under ~60 lines, no secrets:
   - Date, repo, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, files, partial edits, how far it got. A fresh session may not be able to resume old helper IDs, so write what a new helper needs.
   - Next steps in order, each marked user or Claude.
   - Decisions made this session that aren't in CLAUDE.md or AGENTS.md yet, verbatim; propose adding the durable ones.
   - Gotchas learned (e.g. a sign-in that only worked on retry).
   - Anything worth keeping from the session scratchpad: copy it to `handoff-files/` in that same folder first (scratchpads are per session) and list the paths.
3. If the main-thread rules name a pending-decisions file, make sure everything waiting on the user is in it, and the handoff links to it instead of repeating it; otherwise list those items in the handoff.
4. Tell the user in one line the handoff path and that they can run /clear (only the user can); the main-thread rules read the handoff at the start of the cleared session.

Next session, the main-thread rules have Claude read the handoff first: check its state claims cheaply (`git status`, branch) before acting, then rename it to `handoff-<date>.md` so it isn't read twice.

Worktrees, scale-out and limits: `${CLAUDE_SKILL_DIR}/reference.md`. Read it only when one comes up.
