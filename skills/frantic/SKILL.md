---
name: frantic
description: Run a coding task with a spec writer, then parallel background helper agents implementing the spec with readable names, one owner per file, a ledger file and a review on a frozen tree before handing back. Use when the user asks to orchestrate, delegate or parallelise work, or when a task has two or more parts that touch separate files (e.g. backend route plus UI plus tests). Also use before spawning any helper that edits files, and when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task

Goals, in order: the main thread is never blocked (users often send the rest of an instruction mid-turn); the main context stays small and exact; wall-clock speed over token cost; this kit's agents plus built-in agents and skills only, plus the Codex CLI for grunt work when it's available (section 1).

The main-thread rules come from the plugin's SessionStart hook, or from the CLAUDE.md snippet when the kit is installed by hand. They apply throughout.

Helpers: `frantic:spec-writer`, `frantic:implementer` and `frantic:reviewer` (drop the `frantic:` prefix if the agents were copied into an agents folder by hand). Their definitions hold each role's fixed rules, so briefs carry only the task-specific parts listed below.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Between unrelated tasks, suggest `/clear` so old context doesn't crowd the new one; write the handoff (section 8) first if anything is still open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes. The only exceptions are changes that don't alter behaviour (refactor, typo, test-only; section 3).
- Before the first helper brief of a session, read the global `${CLAUDE_SKILL_DIR}/learnings.md` and, if it exists, the project's `~/.claude/projects/<project slug>/learnings.md` (slug as in the handoff rule). The global file's header says when to add, promote and delete entries.
- Codex check, once per session before the first spawn, in the Bash tool: `command -v codex`, else the newest VS Code extension's binary, on Windows `"$(ls -d ~/.vscode/extensions/openai.chatgpt-* | sort -V | tail -1)/bin/windows-x86_64/codex.exe"` (resolve it each session, never from a saved path; other platforms not checked). Then `<codex> login status` must exit 0 with `Logged in` in its output; anything else means none. Record `Codex: <path>` or `Codex: none` in the ledger. Record `Codex: none (repo opts out)` when the repo's CLAUDE.md or AGENTS.md says not to use Codex (delegating sends repo contents to OpenAI). With none, Claude does all the work, with the Claude tiers of section 4.

## 2. Ledger file

Before the first spawn, create `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir). One line per item:
- `Base: <full hash from git rev-parse HEAD>` and the `git status --short` output, plus `Stash: <hash>` if `git stash create` prints one (an unreferenced commit of tracked pre-existing changes; it leaves the working tree, index and stash list alone, so it's safe in a shared tree, but skips untracked files, hence the status). Never write `HEAD` for a hash. `/rewind` doesn't undo helper edits; git is the rollback.
- `Codex: <path>` or `Codex: none` (section 1).
- Ownership map: part, files, owner.
- Helpers: part, owner (claude or codex), tier (plus model and effort only where they differ from the tier table), time budget, status (running, reported, consumed, failed, stopped), last report consumed; for Claude the agent ID; for Codex the shell task ID, report path and Codex session ID.
- Interrogation verdicts (section 6): question, rule ID, keep, change or spec gap.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Never spend a tool call on the ledger alone: append its lines in the same shell call as the action they record (e.g. the `git status --short` after a report), or batch them at the phase boundaries (helpers spawned, all parts integrated, review done) together with the checkpoint (section 8). A user decision is the exception: record it at once, verbatim. After compaction or resume, re-read the ledger before acting and address helpers by the IDs in it. Durable decisions: propose adding them to the project's CLAUDE.md or AGENTS.md (helpers don't load auto memory or this chat).

## 3. Spec, then split

- Small task (one part, at most 2 files and 2 rules, no security rule, invariant or protected path): take the light path. The ledger holds only the `Base:`, `Stash:`, `git status --short` and `Codex:` lines, each written in the call that produces it, plus user decisions verbatim and the Helpers line for its one part (owner, and for Codex its session ID). The Codex check runs as usual; the one implementation part goes to Codex when available (owner rule below). A spec writer at `low` effort runs only if a rule changes, a bug fix adds a missing rule or the area has no spec (it backfills only the touched behaviour; the approval gate still applies). One implementer fills its own code-map rows (fast path, section 6); the main thread runs the suite and the spec check and commits as in section 6; the reviewer runs at effort `medium` (its brief: section 6); no interrogation and no checkpoint. Trivial edits (a typo, a doc line, a one-line fix restoring an existing rule): the main thread may make them itself, with the Edit tool or byte-safe writes as `implementer.md`'s scripted-edit rule says, and validate them with a focused check.
- If the request is vague (more than one reasonable reading would lead to different rules or code), ask the user to clarify before briefing the spec writer or any helper, or editing yourself. Never put your own assumptions in a brief as target behaviour.
- Before any implementation helper, spawn one `frantic:spec-writer`: effort `low` when the change touches one or two rules, otherwise unset. Never let an implementation helper write the spec instead; the writer's independence is what makes the spec a real acceptance test. Its brief: the user's request and decisions verbatim from the ledger, the code paths to read, and whether it is updating, backfilling or (later) filling in the code map.
- The writer reports the rules added or changed, and any open questions. Approval gate: when the change alters behaviour users or security would notice (a new feature, a changed rule, a new or changed security rule), show the user the rule diff (each ID with one line) plus the open questions, and wait for a yes before the split. If the main-thread rules name a pending-decisions file, also add the gate there as one yes/no item, as the task-list skill says, and remove it once answered. Skip the gate for bug fixes that restore an existing rule, refactors, typos and test-only changes; otherwise put only the open questions to the user. Target behaviour in the writer's brief must follow the user's clear request and decisions; the resulting rules still need approval at the gate.
- An area with no spec yet (the writer was introduced late in the project): the writer first backfills only the behaviour the change touches and what it directly depends on, and lists the rest of the area as not yet specified. A review checks every backfilled rule against the code before the normal spec-first flow applies.
- Skip the writer only when behaviour doesn't change (refactor, typo, test-only); the review then checks that the spec still holds. A bug fix updates the rule the bug broke, or adds it if none covered it.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and the client that calls it) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- List the parts and the files each edits. Every file gets one owner, including shared-append files (migrations, lockfiles, changelogs, version fields). Parts that share a file run in sequence; waiting beats a merge conflict. If the baseline status shows pre-existing changes in a file the map assigns, tell the user before the split: the freeze commit (section 6) would include them. Read-only scouting can start before the split is final.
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

- The spec writer, the reviewer and any part touching an invariant or security rule in CLAUDE.md or AGENTS.md get no `model` override, so they inherit the main model.
- Codex model names are as of 2026-11-02. Refreshing them, the `-m` and effort rules, the command and finding its session ID: `reference.md`, Codex helpers.
- A failed part escalates one tier at most, then goes to a `frantic:implementer` with no override.

In every brief, cite spec behaviour by rule ID ("as <AREA>-<n> says"); to restate a rule, grep it and quote it. Quote user decisions verbatim and label everything else "my suggestion, change it if it gets in the way"; when one of your suggestions blocks a helper, decide it yourself within the user's clear request and decisions; ambiguity in that request goes to the user (section 3). An implementer's brief carries only:
- Goal and acceptance criteria, plus the user's decisions and exact wording from this chat that the part depends on.
- The spec file and rule IDs it implements.
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the scratchpad path and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise; the default is none.
- Fast path only (section 6): permission to fill in its rules' Code and Tests cells.
- Codex only: build it with the command in `reference.md`, which adds the working-folder line and the definition body, so you never re-read the definition. A read-only scout gets the short scout brief there instead (no definition, no progress file).

## 5. While helpers run

- User correction: SendMessage the helper by ID. If its goal or file list changed, TaskStop it, check `git status --short` for partial edits in its files, update the ledger and respawn.
- Report: act only if it's newer than the last one consumed in the ledger; a resumed helper reports again under the same ID. Forward edits it needs in another owner's file to that owner.
- A finished Claude helper: resume it only if it reported less than ~5 minutes ago or the work needs its own reasoning (interrogation). Its prompt cache expired after 5 idle minutes in observed runs (not documented), so a later resume re-writes its whole context. Otherwise give findings, fix-ups and the code-map fill-in to a fresh helper with a narrow brief (findings or edits, rule IDs, files, the earlier report); it takes over those files. Respawn a spec writer fresh on the current spec file rather than resuming it again and again.
- Stuck or silent (past its budget, a dashboard if you use one shows Stuck, `/tasks` or ListAgents shows no progress):
  1. Check for a pending permission prompt first. If there is one, tell the user and add it to the pending-decisions file if the main-thread rules name one.
  2. Read its progress file, then SendMessage asking for a status under 50 words. It arrives only at its next tool round, so a hung command won't see it.
  3. Still nothing: TaskStop, check `git status --short` for partial edits in its files, then resume or respawn with a narrower brief that says what to keep.
- Failed on an API error: resume it with SendMessage once the error clears.
- Permission denial: don't retry or re-dispatch the same action; tell the user (repeated blocks pause auto mode).
- Edits outside its files (`git status --short` against the map): ask the owner or the user; don't revert by hand.
- Never rewrite the shared tree while helpers run (`git stash`, `checkout`, `reset`, `restore`): their edits vanish under them. To compare with Base, use `git show <Base>:<path>` or a `git worktree` in the scratchpad.
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- `Concurrent subagent limit reached`: don't retry; start the part when another helper finishes.
- Codex helpers have no SendMessage, and TaskStop doesn't stop them on Windows. Read only the `-o` report; corrections, stuck runs, errors and denied writes: `reference.md`, Codex helpers.

## 6. Integrate, freeze, review

Dispatch each step below as soon as its inputs are ready, never behind a pending result it doesn't use (a test run, a review); tell the user what is running, background shells included (they don't show in the agent list).

1. When every part has reported, check `git status --short` and `git diff --stat <Stash, else Base>` against the map. Only if helpers reported cross-file edits or interface mismatches, spawn one fix-up helper to apply them (Codex standard tier when available, unless a section 3 exception applies; else `frantic:implementer`); otherwise run the lint, format or encoding checks named in CLAUDE.md yourself (summary line only). In parallel, the spec writer fills in the code map (fresh, unless section 5 allows a resume), editing only the Code and Tests cells. A rule whose text must change comes back as a rule change, and the approval gate of section 3 applies when users or security would notice. Fast path: when the change has at most two rules and one implementation helper, that helper's brief lets it fill in the Code and Tests cells of exactly those rules' code-map rows and no writer runs; a rule that turned out wrong goes to the writer as a rule change. Wait for both; the tree is now frozen. If the repo has a spec check (e.g. `scripts/check_specs.py` in its pre-commit hook), run it now; if it has none, propose adding that script. It only checks references: each rule's code-map entry names an existing file and a symbol in it (a mention in a comment or string counts) and a `<path>::<test name>` test or a `manual:` reason; a missing `docs/specs/` passes silently. Then commit the frozen tree locally on the feature branch (never on the default branch; no push) after the project's pre-commit checks pass, staging only the map's files and the spec files. Where the map lists a directory or glob (e.g. `codex/**`), first expand it to the files the helpers reported changing, checked against `git status --short`, and pass only file paths, never a directory or glob, which would also stage untracked pre-existing files under it: `git add -- <paths>`, then `git commit -m <message> -- <paths>`, so pre-existing changes elsewhere, staged or not, stay out. `security-review` reads commits and finds nothing in an uncommitted diff.
2. In parallel:
   - Run the full suite yourself as a background shell command; keep only the summary line.
   - Spawn one background `frantic:reviewer`. Its brief: the `Base` hash, the ledger path (on the light path, also the small-task acceptance criteria and the user's asks), the spec files and rule IDs, and the scratchpad path; it reviews `git diff <Base>..HEAD`. Pass effort `medium` on the Agent call for refactor, typo, test-only and docs changes and on the light path; otherwise its definition's `high` applies.
   Never run review skills from the main thread; the turn waits on them.
3. Interrogate the owning implementer, one round, only on the reviewer's "Questions for the implementer" that bear on a finding or a spec rule, plus any design decision in its report that contradicts a spec rule; at most 5 questions per part. Deliver by SendMessage to a Claude implementer, by `codex exec resume` to a Codex one (`reference.md`, Codex helpers). Judge each answer against the spec and record a verdict in the ledger: keep (the spec justifies it); change (it becomes a finding for step 4, with a regression test); spec gap (to the spec writer, and the approval gate of section 3 applies if behaviour changes).
4. Send real findings, including interrogation verdicts of change, to the owner or a fresh helper (section 5; a Codex owner by resuming its session), each with a regression test and an instruction to grep for and fix every other instance of the same pattern. Push back on findings that contradict a user decision and tell the user. Rerun the suite after fixes.
5. Re-review at most once, and only if fixes changed behaviour beyond the finding's lines. Before the fixes, record the reviewed commit's hash (`git rev-parse HEAD`) in the ledger, and commit the fixes as in step 1, listing the map's files, the spec files and every file the fixes report adding or changing. The re-review gets that hash and the earlier findings and covers only `git diff <reviewed commit>..HEAD`, so it confirms they're fixed instead of starting over. Then report what remains instead of looping.

## 7. Report

What changed, which files, spec files and rule IDs added or changed, test and check summary lines, review findings and how each was handled, and what still waits on the user. Stop leftover Claude helpers and monitors. For Codex runs, follow `reference.md`, Codex helpers. The local review commits are the only commits made without asking; push, PR and merge only when asked.

## 8. Handoff: end of day and after compaction

Three triggers:
- The user says they're off for the day, signing off or wrapping up: do steps 1 to 5.
- Helpers are running (a session can end without warning): write a checkpoint with steps 2, 3 and 5 once they're spawned (or at once if helpers are already running when this trigger first applies to the session, e.g. after a mid-run kit update), and refresh it only at the phase boundaries of section 2 and on a user decision, in the same call as the ledger lines.
- The compaction hook wakes you after an automatic compaction during a run (idle or context limit; the user may be away): a checkpoint. Do steps 2, 3 and 5 only, from the ledger and the compaction summary; helpers keep running, and their in-progress lines say they were still running at the checkpoint.

1. Ask running Claude helpers for a status under 50 words; for a Codex helper, which can't be messaged, read its progress file and whether its shell is still running instead. Let any that are nearly done finish; TaskStop the remaining Claude helpers after checking `git status --short` for partial edits in their files. For Codex runs, follow `reference.md`, Codex helpers. Run the project's end-of-day steps from CLAUDE.md or AGENTS.md only if the user asked (e.g. stopping a dev environment).
2. Write `handoff.md` in the project's Claude folder, `~/.claude/projects/<project slug>/` (the folder holding this session's transcript and `memory/`), outside the repo so it's never committed, replacing any older one. Keep it under ~60 lines, no secrets. It names the ledger's path for parts, owners, helper and Codex session IDs and decisions instead of repeating them (at end of day, copy the ledger to `handoff-files/` first):
   - Date, repo, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, partial edits, how far it got. A fresh session may not be able to resume old helper IDs, so add what a new helper needs that the ledger lacks.
   - Next steps in order, each marked user or Claude.
   - Decisions made this session that aren't in CLAUDE.md, AGENTS.md or the ledger, verbatim; propose adding the durable ones.
   - Gotchas learned (e.g. a sign-in that only worked on retry).
   - Anything else worth keeping from the session scratchpad: copy it to `handoff-files/` in that same folder first (scratchpads are per session) and list the paths.
3. If the main-thread rules name a pending-decisions file, make sure everything waiting on the user is in it, and the handoff links to it instead of repeating it; otherwise list those items in the handoff.
4. End of day only, if today had a frantic run with an incident (a new learnings entry, a failed or redone helper, a review that needed fixes, a user correction) and Codex is usable (a repo's opt-out doesn't count): run the self-improvement review in `${CLAUDE_SKILL_DIR}/self-review.md`.
5. Tell the user in one line the handoff path and that they can run /clear (only the user can); the main-thread rules read the handoff at the start of the cleared session. If step 4 started the critic, add that it runs in the background and they needn't wait for it.

Worktrees, scale-out, limits and Codex helpers: `${CLAUDE_SKILL_DIR}/reference.md`. Read it only when one comes up.
