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

- Delegate work that needs more than a few tool calls to helpers with precise briefs; answer quick questions directly. Read helper conclusions, not their file dumps; relay a short summary. The user doesn't see helper reports.
- At session start, if `~/.codex/frantic/<project slug>/handoff.md` exists (slug: the repo's absolute path with every character that isn't a letter or digit replaced by `-`), read it first, check its state claims cheaply (`git status`, branch), then rename it to `handoff-<date>.md`.
- If `AGENTS.md` names a pending-decisions file, put anything waiting on the user there and remove it once decided.
- If an `AGENTS.md` instruction restricts the working directory to another folder, tell the user about the mismatch before spawning anything.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Between unrelated tasks, suggest a new thread so old context doesn't crowd the new one; write the handoff (section 8) first if anything is still open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes. The only exceptions are changes that don't alter behaviour (refactor, typo, test-only; section 3).
- Before the first helper brief of a session, read the global `learnings.md` in this skill's folder and, if it exists, the project's `~/.codex/frantic/<project slug>/learnings.md` (slug as in section 0). Whenever one of your mistakes is caught (by the user, a helper or yourself), append an entry in the global file's format: to the global file if the root cause would bite in a different repo, told without the project's internals; otherwise, and for the project detail behind a general lesson, to the project file. When a root cause repeats, promote a global rule into this file, or propose a project rule for the repo's `AGENTS.md` (helpers never read the project file).
- Tell the user once per session: helper threads show in the active-subagent panel (IDE) or via `/subagents` (CLI), and messages sent mid-turn steer the run.

## 2. Ledger file

Before the first spawn, create `frantic-<repo name>-<YYYYMMDD-HHMM>.md` in `%TEMP%\frantic\` (else the OS temp dir). Tell the user its path once. One line per item:
- Baseline: `git status --short` and the hash from `git stash create` (`HEAD` if it prints nothing). It writes an unreferenced commit of tracked changes and leaves the working tree, index and stash list untouched, so it's safe in a shared tree; it skips untracked files, which is why the status goes in too. Git is the rollback for helper edits.
- Ownership map: part, files, owner.
- Helpers: thread label, part, reasoning effort, time budget, status (running, reported, consumed, failed, closed), last report consumed.
- Interrogation verdicts (section 6): question, rule ID, keep, change or spec gap.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Update it on every spawn, report and decision. After compaction or resume, re-read it before acting. Durable decisions: propose adding them to the project's `AGENTS.md` (helpers don't see this chat).

## 3. Spec, then split

- Before any implementation helper, spawn one `frantic_spec_writer`: reasoning effort `low` when the change touches one or two rules, otherwise the default. Never let an implementation helper write the spec instead; the writer's independence is what makes the spec a real acceptance test. Its brief: the user's request and decisions verbatim from the ledger, the code paths to read, and whether it is updating, backfilling or (later) filling in the code map. Its agent file holds the spec location (`docs/specs/<area>.md`), the format and its ownership (spec files only, no code).
- The writer reports the rules added or changed, and any open questions. Approval gate: when the change alters behaviour users or security would notice (a new feature, a changed rule, a new or changed security rule), show the user the rule diff (each ID with one line) plus the open questions, and wait for a yes before the split. If section 0 names a pending-decisions file, also add the gate there as one yes/no item (mark it `{ask: yes-no}` if a dashboard reads that file) and remove it once answered. Skip the gate for bug fixes that restore an existing rule, refactors, typos and test-only changes; otherwise put only the open questions to the user. Target behaviour you put in the writer's brief is a proposal; the gate is where the user accepts it.
- An area with no spec yet: the writer first backfills it from the code. A review checks every backfilled rule against the code before the normal spec-first flow applies.
- Skip the writer only when behaviour doesn't change (refactor, typo, test-only); the review then checks that the spec still holds. A bug fix updates the rule the bug broke, or adds it if none covered it.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and the client that calls it) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- List the parts and the files each edits. Every file gets one owner, including shared-append files (migrations, lockfiles, changelogs, version fields). Parts that share a file run in sequence; waiting beats a merge conflict. Read-only scouting can start before the split is final.
- Unknown layout: `rg --files` / `rg -l`, or one built-in `explorer` agent.
- A part that touches an invariant or security rule in `AGENTS.md` gets its own helper; its brief names the rule by heading without pasting it.
- Parts that write protected paths (`.codex/`, `~/.codex/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect an approval prompt.

## 4. Spawn

Spawn one `frantic_implementer` per part, all in the same request so they run in parallel. Don't override the model yet: Codex's subagent docs list `model` as an agent-file key and per-spawn overrides may depend on `expose_spawn_agent_model_overrides`, but neither has been tested here, so model tiers wait for a live spawn test. Set reasoning effort per spawn: `low` for lookups and mechanical edits, the default for implementation (the reviewer's agent file sets `high`). Record each thread label.

Each brief carries only the task-specific parts; the agent file holds the rest:
- First line: "First read `~/.codex/agents/frantic_implementer.toml` and follow its `developer_instructions`."
- Goal and acceptance criteria, plus the user's decisions and exact wording from this chat that the part depends on. Quote decisions verbatim; label anything else "my suggestion, change it if it gets in the way".
- The spec file and rule IDs it implements. Refer to spec behaviour by rule ID; don't restate it.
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
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- Thread limit reached (`agents.max_concurrent_threads_per_session`): don't retry; start the part when another helper finishes.

## 6. Integrate, freeze, review

1. When every part has reported, check `git status --short` and `git diff --stat <baseline>` against the map. Only if helpers reported cross-file edits or interface mismatches, spawn one `frantic_implementer` fix-up helper to apply them; otherwise run the lint, format or encoding checks named in `AGENTS.md` yourself (summary line only). In parallel, spawn the spec writer again (its earlier thread, if still open) to fill in the code map and fix any rule that changed during integration. Fast path: when the change has at most two rules and one implementation helper, that helper's brief lets it fill in the Code and Tests cells of exactly those rules' code-map rows (no rule text) and the writer isn't respawned; if a rule turned out wrong, use the writer as usual. Wait for both; the tree is now frozen. If the repo has a spec check (e.g. `scripts/check_specs.py`), run it now; if it has none, propose adding one. Then commit the frozen tree locally on the feature branch (never on the default branch; no push) after the project's pre-commit checks pass. The reviewer reviews `git diff <baseline>...HEAD`. Fixes after review are committed the same way before the re-review.
2. In parallel:
   - Run the full suite yourself; keep only the summary line.
   - Spawn one `frantic_reviewer`. Its brief: the first-line instruction to read its agent file, the baseline hash, the ledger path, the spec files and rule IDs.
3. Interrogate the owning implementer, one round, before sending findings. Skip it for low-effort mechanical parts. Ask at most 5 questions per part: the reviewer's "Questions for the implementer" plus your own picks from the implementer's "Design decisions". Send them to the implementer's thread (the earlier thread if still open, else a fresh `frantic_implementer` whose brief carries the questions, its earlier design decisions and the spec rule IDs). Each answer: why this way, the alternatives rejected, the rule or test that backs it, in at most ~100 words, with no code changes while answering. Judge each answer against the spec and record a verdict in the ledger: keep (the spec justifies it); change (it becomes a finding for step 4, with a regression test); spec gap (to the spec writer, and the approval gate of section 3 applies if behaviour changes). Settle a disputed fact with one grep or test, not by taking the surer-sounding side.
4. Send real findings, including interrogation verdicts of change, to the owning helper, each with a regression test and an instruction to grep for and fix every other instance of the same pattern. Push back on findings that contradict a user decision and tell the user. Rerun the suite after fixes.
5. Re-review at most once, and only if fixes changed behaviour beyond the finding's lines. Record a `git stash create` hash before the fixes; the re-review covers only `git diff <that hash>` and gets the earlier findings, so it confirms they're fixed instead of starting over. Then report what remains instead of looping.

For any security rule or fix, the plan includes behaviour probes with the standard payloads for its CWE plus a benign-input check before it's called done. Compiling proves syntax only.

## 7. Report

What changed, which files, spec files and rule IDs added or changed, test and check summary lines, review findings and how each was handled, and what still waits on the user. Close leftover helper threads. The local review commits are the only commits made without asking; push, PR and merge only when asked.

## 8. Handoff: end of day and checkpoints

Triggers:
- The user says they're off for the day, signing off or wrapping up: do steps 1 to 4.
- Helpers are running (a session can end without warning): write a checkpoint with steps 2 to 4 as soon as they start, and refresh it when the ledger changes (new decision, helper reported, commit).
- Context was compacted (the thread starts with a compaction summary), automatically or not: write a checkpoint with steps 2 to 4 from the ledger and the summary before continuing. Helpers keep running; their in-progress lines say they were still running at the checkpoint. Codex has a `PostCompact` hook (matcher `manual` or `auto`) and a `SessionStart` hook whose `source` is `compact`, which can inject context after compaction. Nothing documented wakes an idle thread, so an unattended thread still relies on you noticing the summary and on the checkpoint above, which already covers a session that dies mid-run.

1. Ask running helpers for a status under 50 words. Let any that are nearly done finish; close the rest after checking `git status --short` for partial edits in their files. Run the project's end-of-day steps from `AGENTS.md` only if the user asked.
2. Write `~/.codex/frantic/<project slug>/handoff.md` (slug as in section 0), outside the repo so it's never committed, replacing any older one. Keep it under ~60 lines, no secrets:
   - Date, repo, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, files, partial edits, how far it got. A new thread can't resume old helper threads, so write what a new helper needs.
   - Next steps in order, each marked user or Codex.
   - Decisions made this session that aren't in `AGENTS.md` yet, verbatim; propose adding the durable ones.
   - Gotchas learned.
   - Anything worth keeping from the ledger folder: copy it to `handoff-files/` next to the handoff and list the paths.
3. If section 0 names a pending-decisions file, make sure everything waiting on the user is in it, and the handoff links to it instead of repeating it; otherwise list those items in the handoff.
4. Tell the user in one line the handoff path and that they can start a new thread; section 0 reads the handoff at the start of the next session.

Worktrees, scale-out and limits: `references/limits.md`. Read it only when one comes up.
