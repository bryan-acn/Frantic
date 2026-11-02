---
name: frantic
description: Run a coding task with a spec writer, then parallel background helper agents implementing the spec with readable names, one owner per file, a ledger file and a review on a frozen tree before handing back. Use when the user asks to orchestrate, delegate or parallelise work, or when a task has two or more parts that touch separate files (e.g. backend route plus UI plus tests). Also use before spawning any helper that edits files, and when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task

Goals, in order: the main thread is never blocked (users often send the rest of an instruction mid-turn); the main context stays small and exact; wall-clock speed over token cost; this kit's agents plus built-in agents and skills only, plus the Codex CLI for grunt work when it's available (section 1).

The main-thread rules (keep the main thread free, delegate to background helpers, never sleep or poll, read conclusions only, relay short summaries, the handoff at session start, the pending-decisions file) come from the plugin's SessionStart hook, or from the CLAUDE.md snippet when the kit is installed by hand. They apply throughout.

Helpers: `frantic:spec-writer`, `frantic:implementer` and `frantic:reviewer`. Their definitions hold each role's fixed rules (shared tree, readable names, YAGNI, no commit unless authorised, stop on a denied call, report format; the spec format for the writer; the review checks for the reviewer), so briefs carry only the task-specific parts listed below. If the agents were copied into an agents folder by hand instead of installed with the plugin, drop the `frantic:` prefix. When Codex is available, grunt work goes to Codex helpers instead: Codex CLI runs started as background shell commands (sections 3 and 4).

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Between unrelated tasks, suggest `/clear` so old context doesn't crowd the new one; write the handoff (section 8) first if anything is still open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes. The only exceptions are changes that don't alter behaviour (refactor, typo, test-only; section 3).
- Before the first helper brief of a session, read the global `${CLAUDE_SKILL_DIR}/learnings.md` and, if it exists, the project's `~/.claude/projects/<project slug>/learnings.md` (slug as in the handoff rule). Whenever one of your mistakes is caught (by the user, a helper or yourself), append an entry in the global file's format: to the global file if the root cause would bite in a different repo, told without the project's internals; otherwise, and for the project detail behind a general lesson, to the project file. When a root cause repeats, promote a global rule into this file, or propose a project rule for the repo's AGENTS.md or CLAUDE.md (helpers, Codex included, never read the project file).
- Codex check, once per session before the first spawn: `codex` on PATH, else the newest binary in the VS Code extension, and `codex login status` exits 0 with `Logged in` in its output (the exit code when logged out is unverified; how: `${CLAUDE_SKILL_DIR}/reference.md`, Codex helpers). Record `Codex: <path>` or `Codex: none` in the ledger. Record `Codex: none` also when the repo's CLAUDE.md or AGENTS.md says not to use Codex (delegating sends repo contents to OpenAI). With none, Claude does all the work, with the Claude tiers of section 4.
- Tell the user once per session: progress is in the agent map (VS Code: click the agent count in the prompt box or type `/tasks`; terminal: `/tasks`); `/btw` asks a side question without interrupting; in the terminal, Ctrl+Enter sends queued messages now.

## 2. Ledger file

Before the first spawn, create `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir). One line per item:
- Baseline: `git status --short` and the hash from `git stash create` (`HEAD` if it prints nothing). It writes an unreferenced commit of tracked changes and leaves the working tree, index and stash list untouched, so it's safe in a shared tree; it skips untracked files, which is why the status goes in too. `/rewind` doesn't undo helper edits; git is the rollback.
- `Codex: <path>` or `Codex: none` (section 1).
- Ownership map: part, files, owner.
- Helpers: part, owner (claude or codex), tier, model, effort, time budget, status (running, reported, consumed, failed, stopped), last report consumed; for Claude the agent ID; for Codex the shell task ID, report path and Codex session ID.
- Interrogation verdicts (section 6): question, rule ID, keep, change or spec gap.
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
- Unknown layout: path-only Glob/Grep, or one scout: a Codex read-only scout when Codex is available (`reference.md`, Codex helpers), else one `Explore` (it skips CLAUDE.md and can't be resumed).
- A part that touches an invariant or security rule in CLAUDE.md or AGENTS.md gets its own helper; its brief names the rule by heading without pasting it.
- Parts that write protected paths (`.claude/`, `~/.claude/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect a prompt.
- Owner per part. With `Codex: none`, every part goes to a `frantic:implementer`. With Codex, Claude keeps the spec writer, the approval gate, the split, the ledger, integration, the reviewer and final validation, and Codex gets the grunt work: implementation parts, mechanical edits, integration fix-ups and read-only scouting. These stay on a `frantic:implementer`: parts touching an invariant or security rule in CLAUDE.md or AGENTS.md; parts writing protected paths or anything outside the repo (Codex's sandbox denies them and can't ask for approval); parts needing a Claude-only skill or tool.

## 4. Spawn

One helper per part, all in one message: Agent calls for Claude parts, background shell commands for Codex parts. Pick a tier per part and record it in the ledger:

| Tier | For | Claude (`model`, `effort` per Agent call) | Codex (`-m`, `model_reasoning_effort`) |
| --- | --- | --- | --- |
| light | lookups, renames, mechanical edits | `sonnet`, `low` | `gpt-6-luna`, `low` |
| standard | implementation, fix-ups | `sonnet`, unset | `gpt-6.1-sol`, `medium` |
| deep | hard debugging only | no override | `gpt-6-astra`, `high` |

- The spec writer, the reviewer and any part touching an invariant or security rule in CLAUDE.md or AGENTS.md get no `model` override, so they inherit the main model (the reviewer's definition sets `high` effort).
- Codex model names as of 2026-11-02; refresh them from Codex's model list (`reference.md`, Codex helpers). Always pass `-m`, because a user's config default may be its most expensive model. Never use the `ultra` effort: it delegates to its own agents, which breaks the implementer's no-subagents rule.
- A failed part escalates one tier at most, then goes to a `frantic:implementer` with no override.
- Record each agent ID, or each Codex part's shell task ID, report path and session ID (the command and how to find the ID: `reference.md`, Codex helpers).

Each brief carries only the task-specific parts; the implementer's definition holds the rest (the spec as acceptance criteria, readable names, YAGNI, shared tree, private test state, no commit unless authorised, stop on a denied call, the report format):
- Goal and acceptance criteria, plus the user's decisions and exact wording from this chat that the part depends on.
- The spec file and rule IDs it implements.
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the scratchpad path and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise; the default is none.
- Fast path only (section 6): permission to fill in the Code and Tests cells of exactly its rules' code-map rows.
- Codex only: the working-folder line and the definition body, both added by the command in `reference.md`, so you never re-read the definition. A read-only scout gets the short scout brief there instead (no definition, no progress file).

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
- Codex helpers have no SendMessage. Read only the `-o` report, plus the last ~20 lines of the `.err` file on a nonzero exit; never the JSONL. A correction: don't TaskStop it, which doesn't stop Codex on Windows; let it finish, then resume its session with the correction. A stuck run past its budget: ask the user to end it, or wait it out (`reference.md`, Codex helpers). Then check `git status --short` for partial edits in its files and resume or respawn. A report saying a write or command was denied means the part needs Claude: hand it to a `frantic:implementer`, don't rerun it with wider permissions.

## 6. Integrate, freeze, review

1. When every part has reported, check `git status --short` and `git diff --stat <baseline>` against the map. Only if helpers reported cross-file edits or interface mismatches, spawn one fix-up helper to apply them (Codex standard tier when available, unless a section 3 exception applies; else `frantic:implementer`); otherwise run the lint, format or encoding checks named in CLAUDE.md yourself (summary line only). In parallel, resume the spec writer to fill in the code map and fix any rule that changed during integration (it owns only the spec files). Fast path: when the change has at most two rules and one implementation helper, that helper's brief lets it fill in the Code and Tests cells of exactly those rules' code-map rows (no rule text) and the writer isn't resumed; if a rule turned out wrong, resume the writer as usual. Wait for both; the tree is now frozen. If the repo has a spec check (e.g. `scripts/check_specs.py` in its pre-commit hook: every rule has a code-map entry pointing to an existing file and symbol, and at least one test or a `manual:` reason), run it now; if it has none, propose adding one. Then commit the frozen tree locally on the feature branch (never on the default branch; no push) after the project's pre-commit checks pass, because `security-review` reads commits and finds nothing in an uncommitted diff; the reviewer reviews `git diff <baseline>...HEAD`. Fixes after review are committed the same way before the re-review.
2. In parallel:
   - Run the full suite yourself as a background shell command; keep only the summary line.
   - Spawn one background `frantic:reviewer` (its definition sets `high` effort and holds the review checks: `code-review` matched to risk, `security-review` where it matters, the spec rule by rule, readable names, triage). Its brief: the baseline hash, the ledger path, the spec files and rule IDs, and the scratchpad path.
   Never run review skills from the main thread; the turn waits on them.
3. Interrogate the owning implementer, one round, before sending findings. Skip it for light-tier mechanical parts. Ask at most 5 questions per part: the reviewer's "Questions for the implementer" plus your own picks from the implementer's "Design decisions". Deliver by SendMessage to a Claude implementer, by `codex exec resume` to a Codex one (section 5; `reference.md`, Codex helpers). Each answer: why this way, the alternatives rejected, the rule or test that backs it, in at most ~100 words, with no code changes while answering. Judge each answer against the spec and record a verdict in the ledger: keep (the spec justifies it); change (it becomes a finding for step 4, with a regression test); spec gap (to the spec writer, and the approval gate of section 3 applies if behaviour changes). Settle a disputed fact with one grep or test, not by taking the surer-sounding side.
4. Send real findings, including interrogation verdicts of change, to the owning helper (a Codex owner by resuming its session), each with a regression test and an instruction to grep for and fix every other instance of the same pattern. Push back on findings that contradict a user decision and tell the user. Rerun the suite after fixes.
5. Re-review at most once, and only if fixes changed behaviour beyond the finding's lines. Record a `git stash create` hash before the fixes; the re-review covers only `git diff <that hash>` and gets the earlier findings, so it confirms they're fixed instead of starting over. Then report what remains instead of looping.

## 7. Report

What changed, which files, spec files and rule IDs added or changed, test and check summary lines, review findings and how each was handled, and what still waits on the user. Stop leftover helpers, Codex shells and monitors. The local review commits are the only commits made without asking; push, PR and merge only when asked.

## 8. Handoff: end of day and after compaction

Three triggers:
- The user says they're off for the day, signing off or wrapping up: do steps 1 to 4.
- Helpers are running (a session can end without warning): write a checkpoint with steps 2 to 4 as soon as they start, and refresh it when the ledger changes (new decision, helper reported, commit).
- The compaction hook wakes you after an automatic compaction (idle or context limit; the user may be away): a checkpoint. Do steps 2 to 4 only, from the ledger and the compaction summary; helpers keep running, and their in-progress lines say they were still running at the checkpoint.

1. Ask running Claude helpers for a status under 50 words; for a Codex helper, which can't be messaged, read its progress file and whether its shell is still running instead. Let any that are nearly done finish; TaskStop the rest after checking `git status --short` for partial edits in their files. Run the project's end-of-day steps from CLAUDE.md or AGENTS.md only if the user asked (e.g. stopping a dev environment).
2. Write `handoff.md` in the project's Claude folder, `~/.claude/projects/<project slug>/` (the folder holding this session's transcript and `memory/`), outside the repo so it's never committed, replacing any older one. Keep it under ~60 lines, no secrets:
   - Date, repo, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, files, partial edits, how far it got. A fresh session may not be able to resume old helper IDs, so write what a new helper needs (for a Codex part, also its session ID, the `thread_id`).
   - Next steps in order, each marked user or Claude.
   - Decisions made this session that aren't in CLAUDE.md or AGENTS.md yet, verbatim; propose adding the durable ones.
   - Gotchas learned (e.g. a sign-in that only worked on retry).
   - Anything worth keeping from the session scratchpad: copy it to `handoff-files/` in that same folder first (scratchpads are per session) and list the paths.
3. If the main-thread rules name a pending-decisions file, make sure everything waiting on the user is in it, and the handoff links to it instead of repeating it; otherwise list those items in the handoff.
4. Tell the user in one line the handoff path and that they can run /clear (only the user can); the main-thread rules read the handoff at the start of the cleared session.

Next session, the main-thread rules have Claude read the handoff first: check its state claims cheaply (`git status`, branch) before acting, then rename it to `handoff-<date>.md` so it isn't read twice.

Worktrees, scale-out, limits and Codex helpers: `${CLAUDE_SKILL_DIR}/reference.md`. Read it only when one comes up.
