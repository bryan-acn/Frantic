---
name: frantic
description: Run a coding task with a spec writer, then parallel helper subagents implementing the spec with readable names, one owner per file, a ledger file and a review on a frozen tree before handing back. Use when the user asks to orchestrate, delegate or parallelise work, or when a task has two or more parts that touch separate files (e.g. backend route plus UI plus tests). Also use before spawning any helper that edits files, and when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task (Codex)

Goals, in order: the user can steer at any time; the main context stays small and exact; wall-clock speed over token cost; this skill's agents plus Codex's built-in agents and skills only.

Codex differences that shape this skill (per the Codex subagents docs, 2026-10; verify if behaviour differs):
- The main turn stays open until every requested subagent result is in. Keep the user able to steer: mid-turn messages are queued as steering (desktop `followUpQueueMode = "steer"`), and you route corrections to the right helper.
- Helpers are the custom agents `frantic_spec_writer`, `frantic_implementer` and `frantic_reviewer` in `~/.codex/agents/`. Some CLI versions spawn a generic agent and ignore the custom file, so every brief starts with: "First read `~/.codex/agents/frantic_<role>.toml` and follow its `developer_instructions`." That makes the role rules apply either way.
- Subagents inherit the parent's sandbox and approval settings; an agent file can't make a helper read-only. "Edits no files" is an instruction, not an enforcement.
- Approval prompts can come from helper threads; the overlay names the thread (`o` opens it). In non-interactive runs the action fails and the error comes back to you.

## 0. Main-thread rules

- Delegate work needing more than a few tool calls; answer quick questions directly. Trivial edits (a typo, doc line or one-line fix restoring an existing rule) may be done directly with a focused check. Small tasks use section 3's light path. Read helper conclusions, not file dumps; relay a short summary.
- At session start, if `~/.codex/frantic/<project slug>/handoff.md` exists (slug: the repo's absolute path with every character that isn't a letter or digit replaced by `-`), read it first, check its state claims cheaply (`git status`, branch), then rename it to `handoff-<date>.md`.
- If `AGENTS.md` names a pending-decisions file, record pending asks and remove decided ones. Re-read before writing; preserve other projects' lines byte for byte. Dashboard yes/no items use `{ask: yes-no <tag>}` with a fresh random 6-hex tag; changed proposals replace their old line and tag. Follow AGENTS.md's watcher instructions if supplied.
- If an `AGENTS.md` instruction restricts the working directory to another folder, tell the user about the mismatch before spawning anything.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Between unrelated tasks, suggest a new thread so old context doesn't crowd the new one; write the handoff (section 8) first if anything is still open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes. The only exceptions are changes that don't alter behaviour (refactor, typo, test-only; section 3).
- Before the first helper brief, read this skill's `learnings.md` and the project's `~/.codex/frantic/<project slug>/learnings.md` if present; follow the global file's recording and pruning rules.

## 2. Ledger file

Before the first spawn, create `frantic-<repo name>-<YYYYMMDD-HHMM>.md` in `%TEMP%\frantic\` (else the OS temp dir). Tell the user its path once. Small tasks keep the recovery lines listed in section 3; otherwise one line per item:
- Base: the full hash from `git rev-parse HEAD`, plus `git status --short`. Separately record Stash only if `git stash create` prints a hash: it preserves tracked pre-existing changes without changing the tree, index or stash list; status also records untracked files. Never store the literal word `HEAD` as Base.
- Codex: `native orchestrator`; this port needs no external CLI discovery.
- Ownership map: part, files, owner.
- Helpers: thread label, part, reasoning effort, time budget, status (running, reported, consumed, failed, closed), last report consumed.
- Interrogation verdicts (section 6): question, rule ID, keep, change or spec gap.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Batch ledger writes with the action's shell check, or at phase boundaries: helpers spawned, all parts integrated, review done. Never spend a standalone tool call on the ledger except to record a user decision immediately, verbatim. After compaction or resume, re-read it before acting. Propose durable decisions for AGENTS.md.

## 3. Spec, then split

Small task: one part, at most two files and two rules, no security rule, invariant or protected path. Keep Base, Stash when present, `git status --short`, `Codex:` and user decisions verbatim, each recorded in the call producing it; also keep the Helpers line for its one part, including the owner and Codex session ID. Read learnings; use a low-effort writer only if a rule changes (the approval gate still applies), one implementer with code-map permission, then run the suite and reference lint and freeze as section 6 says. Give the reviewer acceptance criteria and user decisions in its brief; no interrogation or checkpoint. Request medium effort explicitly; whether it overrides the agent-file setting is unverified. Otherwise follow the full path below.

- If the request is vague (more than one reasonable reading would lead to different rules or code), ask the user to clarify before briefing the spec writer or any helper, or editing yourself. Never put your own assumptions in a brief as target behaviour.
- Before any implementation helper, spawn one `frantic_spec_writer`: reasoning effort `low` when the change touches one or two rules, otherwise the default. Never let an implementation helper write the spec instead; the writer's independence is what makes the spec a real acceptance test. Its brief: the user's request and decisions verbatim from the ledger, the code paths to read, and whether it is updating, backfilling or (later) filling in the code map. Its agent file holds the spec location (`docs/specs/<area>.md`), the format and its ownership (spec files only, no code).
- The writer reports rule changes and open questions. Approval gate: for behaviour users or security would notice, show the rule diff (each ID with one line) and open questions; wait for a yes before splitting. Add the gate to any pending-decisions file as section 0 says. Skip the gate for fixes restoring an existing rule, refactors, typos and test-only changes. Briefed target behaviour must follow the user's clear request and decisions; the resulting rules still need approval at the gate.
- Without a spec, backfill only the touched behaviour and direct dependencies; list the rest as not yet specified. Review every backfilled rule against code before proceeding.
- Skip the writer only when behaviour doesn't change (refactor, typo, test-only); the review then checks that the spec still holds. A bug fix updates the rule the bug broke, or adds it if none covered it.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and the client that calls it) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- Assign every file one owner, including shared-append files. Parts sharing a file run sequentially. Tell the user before splitting if assigned files contain pre-existing changes: the freeze commit would include them. Read-only scouting can start earlier.
- Unknown layout: `rg --files` / `rg -l`, or one built-in `explorer` agent.
- A part that touches an invariant or security rule in `AGENTS.md` gets its own helper; its brief names the rule by heading without pasting it.
- Parts that write protected paths (`.codex/`, `~/.codex/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect an approval prompt.

## 4. Spawn

Spawn one `frantic_implementer` per part in parallel. Model overrides remain untested here; keep the inherited model. Set reasoning effort: `low` for lookups and mechanical edits, default for implementation. The reviewer defaults to `high`; request `medium` for refactor, typo, docs, test-only and small tasks (override precedence is unverified).

Briefs cite behaviour by rule ID; to restate a rule, first read and quote it. Quote user decisions verbatim; label other guidance "my suggestion, change it if it gets in the way". Resolve blockers caused by your own suggestions yourself within the user's clear request and decisions; ambiguity in that request goes to the user (section 3). Each brief carries only:
- First line: "First read `~/.codex/agents/frantic_implementer.toml` and follow its `developer_instructions`."
- Goal, acceptance criteria and relevant user decisions.
- Spec file and rule IDs.
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the ledger folder and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise; the default is none.
- Fast path only (section 6): permission to fill in the Code and Tests cells of exactly its rules' code-map rows.

## 5. While helpers run

- User correction: send it to the helper's thread. If its goal or file list changed, close that thread, check `git status --short` for partial edits in its files, update the ledger and respawn.
- Report: act only if it's newer than the last one consumed in the ledger. Forward edits it needs in another owner's file to that owner.
- As soon as a helper reports, dispatch every next step that doesn't depend on a still-pending result; tell the user what is running.
- Stuck or silent (past its budget, no progress in its thread):
  1. Check for a pending approval prompt from its thread first. If there is one, tell the user and add it to the pending-decisions file if section 0 names one.
  2. Read its progress file, then ask its thread for a status under 50 words.
  3. Still nothing: close it, check `git status --short` for partial edits in its files, then respawn with a narrower brief that says what to keep.
- Approval denied or an action failed for lack of approval: don't retry or re-dispatch the same action; tell the user.
- Edits outside its files (`git status --short` against the map): ask the owner or the user; don't revert by hand.
- Never rewrite the shared tree while helpers run (`git stash`, `checkout`, `reset`, `restore`): their edits vanish under them. To compare with Base, use `git show <Base>:<path>` or a `git worktree` in the ledger folder.
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- Thread limit reached (`agents.max_concurrent_threads_per_session`): don't retry; start the part when another helper finishes.

## 6. Integrate, freeze, review

Dispatch each step as soon as its inputs are ready; don't queue it behind unrelated pending results. Tell the user what is running, including background shells.

1. After all parts report, check `git status --short` and `git diff --stat <Stash, else Base>` against ownership. Spawn a fix-up implementer only for reported cross-file edits or interface mismatches; otherwise run AGENTS.md's lint, format and encoding checks (summary only). In parallel, the spec writer fills only Code and Tests cells. Needed rule-text changes must be reported and follow section 3's approval gate when users or security would notice. Fast path: at most two rules and one implementer lets that implementer fill exactly its code-map cells, without a writer; rule changes still go to the writer. Wait for both; freeze the tree. Run the repo's spec reference lint, or propose `scripts/check_specs.py` if absent: it checks references, not behaviour. It accepts `<path>::<test name>` in any language: Python uses exact syntax-tree checks; other files must exist and contain the final name (whole identifier, or verbatim substring for non-identifiers; comments count). Code symbols in comments or strings count, and missing `docs/specs/` passes silently. After pre-commit checks, freeze locally on a feature branch, never the default branch. Expand ownership-map directories or globs to the concrete files helpers reported changing, cross-check against `git status --short`, and pass only file paths: `git add -- <owned and spec paths>`, then `git commit -m <message> -- <owned and spec paths>`. Pre-existing staged or unstaged changes elsewhere stay out. For later fix commits, include the map's files, spec files and every file the fix reports adding or changing, using concrete file paths.
2. In parallel:
   - Run the full suite yourself; keep only the summary line.
   - Spawn one `frantic_reviewer` at section 4's effort. Brief: instruction to read its agent file, Base, ledger path (or small-task criteria and decisions), spec files and rule IDs. It reviews `git diff <Base>..HEAD`.
3. Interrogate once only when the reviewer's questions bear on a finding or spec rule, or a reported design decision contradicts a rule; at most five questions per part. Send them to the owning implementer's thread, or a fresh implementer with its earlier report and rule IDs. Record verdicts: keep (justified by spec), change (finding with regression test), or spec gap (writer; section 3's gate applies). Settle disputed facts with one search or test. Skip on the small-task path.
4. Send real findings, including interrogation verdicts of change, to the owning helper, each with a regression test and an instruction to grep for and fix every other instance of the same pattern. Push back on findings that contradict a user decision and tell the user. Rerun the suite after fixes.
5. Re-review at most once, only if fixes changed behaviour beyond the finding's lines. Before fixes, record the reviewed commit's full hash (`git rev-parse HEAD`); commit fixes as step 1 says, including every file the fix reports adding or changing. Supply that hash and earlier findings for `git diff <reviewed commit>..HEAD`. Then report what remains instead of looping.

For any security rule or fix, the plan includes behaviour probes with the standard payloads for its CWE plus a benign-input check before it's called done. Compiling proves syntax only.

## 7. Report

What changed, which files, spec files and rule IDs added or changed, test and check summary lines, review findings and how each was handled, and what still waits on the user. Close leftover native Codex helper threads. The local review commits are the only commits made without asking; push, PR and merge only when asked.

## 8. Handoff: end of day and checkpoints

Triggers:
- The user says they're off for the day, signing off or wrapping up: do steps 1 to 4.
- Helpers are running: checkpoint with steps 2 to 4 once spawned, or at once if helpers are already running when this trigger first applies to the session (e.g. after a mid-run kit update); refresh only when all parts are integrated, review is done or a user decision arrives, in the same call as ledger updates. Small tasks skip checkpoints.
- After compaction, checkpoint from ledger and summary only if a frantic run has helpers running or unfinished work; otherwise do nothing. Helpers keep running; record their checkpoint status. Codex compaction hooks can inject context but don't document waking idle threads, so the earlier checkpoint covers abrupt session loss.

1. Ask running helpers for a status under 50 words. Let any that are nearly done finish; close the remaining native Codex helper threads after checking `git status --short` for partial edits in their files. Run the project's end-of-day steps from `AGENTS.md` only if the user asked.
2. Write `~/.codex/frantic/<project slug>/handoff.md` (slug as in section 0), replacing any older one. Keep it under ~60 lines, no secrets. Link the ledger for ownership, helper IDs and decisions instead of repeating it; at end of day first copy it to `handoff-files/` beside the handoff:
   - Date, repo, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, partial edits, progress and what a new helper needs that the ledger lacks.
   - Next steps in order, each marked user or Codex.
   - Decisions absent from AGENTS.md and ledger, verbatim; propose adding durable ones.
   - Gotchas learned.
   - Anything worth keeping from the ledger folder: copy it to `handoff-files/` next to the handoff and list the paths.
3. If section 0 names a pending-decisions file, make sure everything waiting on the user is in it, and the handoff links to it instead of repeating it; otherwise list those items in the handoff.
4. Tell the user the handoff path and that they can start a new thread.

Worktrees, scale-out and limits: `references/limits.md`. Read it only when one comes up.
