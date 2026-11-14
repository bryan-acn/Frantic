---
name: code
description: Run a coding task: a spec writer, then parallel background helpers implementing it with readable names, one owner per file, a ledger and a frozen-tree review before handing back. Use for code, tests, specs or a code repo's docs: when the user asks to orchestrate, delegate or parallelise that work, when it has two or more parts touching separate files (e.g. backend route plus UI plus tests), and before spawning any helper that edits such files. Not for research or other writing (generic). Also use when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task

Use this kit's agents, built-ins and skills, plus Codex CLI when available (section 1).

The main-thread rules come from the plugin's SessionStart hook or, for a by-hand install, the CLAUDE.md snippet; they apply throughout.

Helpers: `frantic:spec-writer`, `frantic:implementer` and `frantic:reviewer` (drop the `frantic:` prefix for agents copied into an agents folder by hand). Their definitions hold each role's fixed rules; briefs carry only the task-specific parts below.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Take every new ask as its own feature: slice changes so each ships, reviews and backs out on its own; bundle only parts that touch the same lines; tell the user the split in one line and nudge once when a change grows.
- After changing this kit mid-session, re-read changed sections and apply new rules at once.
- Pin one repo per run: record its absolute path in every brief; run main-thread git as `git -C <repo> ...`. Handoffs, learnings and metrics use the session's start-folder project folder (section 8), with handoff twins when the pinned repo differs.
- Do checks needing one or two commands (grep, scan) yourself; never also delegate them.
- If a blanket answer covers items with differing recommendations, confirm its meaning in one line before acting against a recommendation.
- Between unrelated tasks, suggest `/clear` so old context doesn't crowd new work; write the handoff (section 8) first if anything is open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes, except changes that don't alter behaviour (refactor, typo, test-only; section 3).
- For this kit's prose-only changes, the user-approved proposal is the gate; no spec writer. Behaviour changes to its scripts remain spec-first.
- Before the first helper brief of a session, read the global learnings file and, if it exists, the project's `~/.claude/projects/<start-folder slug>/learnings.md` (slug as in section 8). If `${CLAUDE_PLUGIN_DATA}` still starts with `$` (by-hand install), the global file is `${CLAUDE_SKILL_DIR}/learnings.md`; else it is `${CLAUDE_PLUGIN_DATA}/learnings.md`: if missing, create its folder and copy `${CLAUDE_SKILL_DIR}/learnings.md` there. Append global lessons there; its header says when to add, promote and delete entries.
- Before writing an ad-hoc command, check `${CLAUDE_SKILL_DIR}/../../tools/README.md` for a script.
- Humanizer runs last on prose written to a file or sent (docs, READMEs, PR descriptions, commit bodies, spec prose around numbered rules), by whoever writes it; never on chat replies, helper briefs or numbered spec rules. It must never change facts, numbers, rule IDs, code, commands, paths or quoted text. Briefs for such prose say so: Claude helpers invoke `frantic:humanizer` (plugin) or `humanizer` (by hand); Codex helpers read `${CLAUDE_SKILL_DIR}/../humanizer/SKILL.md` by absolute path.
- Codex check, once per session before the first spawn, in the Bash tool: `command -v codex`, else the newest VS Code extension's binary, on Windows `"$(ls -d ~/.vscode/extensions/openai.chatgpt-* | sort -V | tail -1)/bin/windows-x86_64/codex.exe"` (resolve it each session, never from a saved path; other platforms not checked). Then `<codex> login status` must exit 0 with `Logged in` in its output; anything else means none. Record `Codex: <path>` or `Codex: none` in the ledger; `Codex: none (repo opts out)` when the repo's CLAUDE.md or AGENTS.md says not to use Codex (delegating sends repo contents to OpenAI). With none, Claude does all the work at section 4's Claude tiers.

## 2. Ledger file

Before the first spawn, create `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir). One line per item:
- `Repo: <absolute path>`; `Base: <full hash from git rev-parse HEAD>`; `git status --short`; `Stash: <hash>` if `git stash create` prints one; it keeps tracked pre-existing changes without changing the tree, index or stash list but omits untracked files, so list those explicitly. Never record `HEAD` as a hash. `/rewind` doesn't undo helper edits.
- The `Codex:` line (section 1).
- Ownership map: part, files, owner.
- Helpers: part, owner (claude or codex), tier (plus model and effort only where they differ from the tier table), time budget, status (running, reported, consumed, failed, stopped), last report consumed; for Claude the agent ID; for Codex the shell task ID, report path and Codex session ID.
- Interrogation verdicts (section 6): question, rule ID or approved proposal, keep, change or gap.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Never spend a tool call on the ledger alone: append lines in the shell call of the action they record (e.g. `git status --short` after a report), or batch them with the checkpoint (section 8) at phase boundaries (helpers spawned, all parts integrated, review done). Exception: record a user decision at once, verbatim. After compaction or resume, re-read the ledger before acting and address helpers by its IDs. Propose durable decisions for the project's CLAUDE.md or AGENTS.md (helpers don't load auto memory or this chat).

## 3. Spec, then split

- Light path: one part, at most 2 files and 2 rules, no security rule, invariant or protected path. Keep Repo, Base, Stash, status (including untracked files), Codex, verbatim decisions and the Helpers line (owner and IDs), batched with their actions. Run the Codex check; assign by the owner rule below. Where specs apply, a low-effort writer runs if a rule changes, a bug fix needs a missing rule or the area lacks a spec; backfill only touched behaviour and direct dependencies, with the approval gate. One implementer fills authorised code-map cells after the hash check (section 4); run the suite, spec check, freeze and medium-effort review (section 6). Skip interrogation; write the checkpoint. Trivial edits (typo, doc line, one-line restoration of an existing rule) may be made directly (Edit or byte-safe writes per `implementer.md`), then a focused check.
- If the request is vague (more than one reasonable reading would lead to different rules or code), ask the user before briefing any helper or editing yourself. Never put your own assumptions in a brief as target behaviour.
- Where specs apply, before implementation spawn one `frantic:spec-writer` per spec file, in parallel for independent files: effort `low` for one or two rules, otherwise unset. Implementers never write specs. Brief: repo, verbatim user request and decisions, paths to read, and updating, backfilling or code-map fill-in.
- The writer reports rules added or changed and open questions. Approval gate: for behaviour users or security would notice (a new feature, a changed rule, a new or changed security rule), show the user the rule diff (each ID with one line) and open questions; wait for a yes before the split. If the main-thread rules name a pending-decisions file, also add the gate there as one yes/no item (task-list skill) and remove it once answered. Skip the gate for bug fixes restoring an existing rule, refactors, typos and test-only changes; otherwise put only the open questions to the user. Briefed target behaviour must follow the user's clear request and decisions; the resulting rules still need approval at the gate.
- Without a spec, the writer backfills touched behaviour and direct dependencies; lists the rest as not yet specified. Section 6's frozen-commit review checks every backfilled rule against the code.
- Skip the writer for unchanged behaviour (refactor, typo, test-only) or section 1's kit-prose exception; review still checks applicable rules. A bug fix updates the broken rule or adds the missing one.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and its client) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- Assign every file one owner, including shared-append files. Parts sharing a file run sequentially. Tell the user before splitting if assigned files contain pre-existing changes: the freeze commit would include them. Read-only scouting can start earlier.
- Unknown layout: path-only Glob/Grep, or one scout: Codex read-only when available (`reference.md`, Codex helpers), else one `Explore` (it skips CLAUDE.md and can't be resumed).
- A part that touches an invariant or security rule in CLAUDE.md or AGENTS.md gets its own helper; its brief names the rule's heading without pasting it.
- Parts that write protected paths (`.claude/`, `~/.claude/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect a prompt.
- Owner per part. With `Codex: none`, every part goes to a `frantic:implementer`. With Codex, Claude keeps the spec writer, approval gate, split, ledger, integration, reviewer and final validation; Codex gets implementation parts, mechanical edits, integration fix-ups and read-only scouting. These stay on a `frantic:implementer`: parts touching an invariant or security rule in CLAUDE.md or AGENTS.md, writing protected paths or anything outside the repo (Codex's sandbox denies them and can't ask for approval), or needing a Claude-only skill or tool.

## 4. Spawn

One helper per part, all in one message: Agent calls for Claude parts, background shell commands for Codex parts. Pick a tier per part; record it in the ledger:

| Tier | For | Claude (`model`, `effort` per Agent call) | Codex (`-m`, `model_reasoning_effort`) |
| --- | --- | --- | --- |
| light | lookups, renames, mechanical edits | `sonnet`, `low` | `gpt-6-luna`, `low` |
| standard | implementation, fix-ups | `sonnet`, unset | `gpt-6.1-sol`, `medium` |
| deep | hard debugging, self-review critic | no override | `gpt-6-astra`, `high` |

- The spec writer, reviewer and any part touching an invariant or security rule in CLAUDE.md or AGENTS.md get no `model` override; they inherit the main model.
- Codex model names are as of 2026-11-02. Refreshing them, the `-m` and effort rules, the command and finding its session ID: `reference.md`, Codex helpers.
- A failed part (excluding scope violations) escalates one tier at most, then goes to a `frantic:implementer` with no override.

For spec briefs, record content hashes with `git -C <repo> hash-object <file>` for every cited spec and generated test-case file. Keep approved spec edits uncommitted until freeze. Regenerate derived artefacts immediately before spawning consumers and after every spec edit; bind cases to current spec hashes. Send running helpers refreshed hashes (Codex: queue for resume after exit); restart stopped helpers from refreshed briefs only. Implementers verify hashes before starting and before reporting; missing or changed hashes mean stop and report. On the fast or light path, run the before-reporting hash check first, then fill authorised code-map cells as the last edit. Report the checked hashes and that cells were filled afterwards; the post-fill spec hash differs by design.

In every brief, name the repo and cite applicable rule IDs; grep before quoting rules. For kit prose, quote the approved proposal instead. Quote user decisions verbatim; label other guidance "my suggestion, change it if it gets in the way". Resolve your suggestions' blockers within the user's decisions; ambiguous requests go to the user. Implementer briefs carry only:
- Goal, acceptance criteria, and the user's decisions and exact wording the part depends on.
- Spec files, content hashes and rule IDs, plus generated test-case files and their content hashes (or approved kit-prose proposal).
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the scratchpad path and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise (default none).
- Fast or light path: authorise only its rules' Code and Tests cells, after the hash check (section 4).
- Codex only: build it with `reference.md`'s command, which adds the working-folder line and definition body, so you never re-read the definition. A read-only scout gets the short scout brief there instead (no definition, no progress file).
- Codex only: restate the repo's code standards as checkable limits in the task brief (e.g. maximum function length, names from the spec's Terms section); prose like "readable" alone was followed loosely.

## 5. While helpers run

- User correction: SendMessage the Claude helper by ID; changed goal or files means TaskStop, check partial edits with `git status --short`, update ledger and respawn. Codex follows its timeout rule below.
- Report: act only if newer than the last consumed in the ledger; a resumed helper reports again under the same ID. Forward edits it needs in another owner's file to that owner.
- A finished Claude helper: resume it only if it reported less than ~5 minutes ago or the work needs its own reasoning (interrogation). Its prompt cache expired after 5 idle minutes in observed runs (undocumented), so a later resume rewrites its whole context. Otherwise give findings, fix-ups and the code-map fill-in to a fresh helper with a narrow brief (findings or edits, rule IDs or approved proposal, files, the earlier report); it takes over those files. Respawn a spec writer fresh on the current spec file rather than resuming it repeatedly.
- Stuck or silent (past its budget, a dashboard if you use one shows Stuck, `/tasks` or ListAgents shows no progress):
  1. Check for a pending permission prompt first; if present, tell the user and add it to any pending-decisions file the main-thread rules name.
  2. Read its progress file, then SendMessage asking for a status under 50 words. It arrives only at its next tool round, so a hung command won't see it.
  3. Still nothing: TaskStop, check `git status --short` for partial edits in its files, then resume or respawn with a narrower brief saying what to keep.
- Failed on an API error: resume it with SendMessage once the error clears.
- Inside `codex exec`, a denied write outside assigned files or a denied command the part does not need is a scope violation: tell the user; no hand-off, no retry, never escalate. Inside `codex exec`, denial for an assigned file the sandbox cannot reach or a command the part needs is a capability limit: hand the part to a Claude implementer; never rerun Codex with wider permissions. A Claude Code permission prompt refused by the user or auto mode is a refusal: never retry or re-dispatch; tell the user. See `reference.md` for exec-mode approval errors.
- Edits outside its files (`git status --short` against the map): ask the owner or the user; don't revert by hand.
- Before any shared-tree rewrite (`stash`, `checkout`, `reset`, `restore`, `filter-branch`, `rebase`), check the ledger's Helpers lines; never rewrite while any run. `stash create` is read-only. Compare via `git show <Base>:<path>` or a scratchpad worktree.
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- `Concurrent subagent limit reached`: don't retry; start the part when another helper finishes.
- Codex has no SendMessage; TaskStop doesn't stop it on Windows. Its `timeout` is the stop: part budget plus a margin of 5 minutes, or 20% for budgets over 25 minutes, to finish reporting. Read only the `-o` report; corrections, errors and denials: `reference.md`.

## 6. Integrate, freeze, review

Dispatch each step when inputs are ready, never behind unrelated results; tell the user what is running, including background shells (absent from the agent list).

1. After all parts report, check `git status --short` and `git diff --stat <Stash, else Base>` against ownership. Only reported cross-file edits or interface mismatches need a fix-up helper (Codex standard unless section 3 excepts it; otherwise `frantic:implementer`). Otherwise run CLAUDE.md's lint, format and encoding checks yourself; keep summaries.
2. Where specs apply, parallel spec writers fill only Code and Tests cells (section 5's resume rule). On the fast path (at most two rules, one implementer) or section 3's light path (its limits apply), the implementer fills authorised cells without a writer, after the hash check (section 4). Rule changes still go to a writer and section 3's gate.
3. Wait for integration and code maps; freeze. Run the repo's spec check, or propose `scripts/check_specs.py` if absent. It checks references only: existing code files/symbols (comments/strings count), `<path>::<test name>` or `manual:` reasons. Python refs use `test_*.py` or `*_test.py` in any folder, checked by syntax tree. Non-Python final names need matching single, double or backtick quotes, or a whole identifier followed by optional spaces/tabs and `(`; comments count only with these forms. Missing `docs/specs/` prints `docs/specs not found; nothing to check.` to stderr only and exits 0.
4. After pre-commit checks, commit locally on a feature branch, never the default branch; no push. Stage only owned and spec files. Expand map directories/globs to reported changed files checked against status; pass concrete paths to `git add -- <paths>` and `git commit -m <message> -- <paths>`. Unrelated staged/unstaged changes stay out. `security-review` needs commits.
5. Record the frozen commit's full hash; create a detached scratchpad worktree of it. In parallel:
   - Run the full suite yourself there as a background shell command; keep its hash and summary. Use `git -C <frozen worktree>` there; never test the shared tree. Recreate required dependencies without copying unrelated changes.
   - Spawn one background `frantic:reviewer`: repo, Base, frozen hash/worktree, ledger (plus light-path acceptance criteria and user asks), applicable spec files/content hashes/rule IDs or approved proposal, scratchpad. Work in the frozen worktree, whose HEAD is that hash; review `git diff <Base>..<frozen hash>`. Effort `medium` for refactor, typo, test-only, docs and light path; otherwise `high` (the Agent call's effort replaces the definition's; assumed, not verified in docs).
   Never run review skills from the main thread; the turn waits on them.
6. Except on the light path, interrogate the owner once using the reviewer's "Questions for the implementer" and findings or decisions contradicting rules or the approved proposal; at most five questions per part. Use SendMessage or `codex exec resume`. To judge answers or disputes, read the cited rule or proposal and `git diff <Base>..<frozen hash> -- <file>` for that file only; no whole files/full diffs. Record keep (rule/proposal justifies), change (finding with regression test where applicable), or gap (spec writer and section 3's gate; for kit prose, clarify the proposal with the user).
7. Send real findings to the owner or fresh helper (section 5; resume Codex), with regression tests and instructions to grep/fix instances in assigned files and report others for forwarding to their owners. Push back on conflicts with user decisions and tell the user. A security rule or fix is done only when regression tests send its CWE attack payloads plus benign inputs and pass.
8. Commit fixes as step 4, including all reported new/changed files; rerun the full suite on that frozen commit as step 5. Re-review at most once, only for behaviour changes beyond finding lines; give the earlier reviewed hash and findings, covering `git diff <reviewed commit>..<new frozen hash>`. Report remaining issues instead of looping.

## 7. Report

Report changes, files, spec rules, test/check summaries, findings and dispositions, and pending decisions. Stop leftover Claude helpers and monitors; Codex follows `reference.md`. Local freeze and review commits need no extra ask; push, PR and merge only when asked.

## 8. Handoff: end of day and after compaction

Triggers:
- User sign-off (off for the day, signing off or wrapping up): steps 1 to 5.
- Helpers are running: the primary safety net, including light tasks. Write steps 2 and 3 once spawned; refresh at section 2's phase boundaries and user decisions, with ledger updates.
- Compaction hook during a run: steps 2 and 3 from ledger and summary; helpers keep running, recorded as such. Managed `allowManagedHooksOnly` skips user hooks, so this trigger may never fire; rely on the helpers-running checkpoint.

1. Ask running Claude helpers for status under 50 words; for a Codex helper (it can't be messaged), read its progress file and check whether its shell still runs. Let nearly finished ones finish; TaskStop remaining Claude helpers after checking `git status --short` for partial edits in their files. For Codex runs, follow `reference.md`, Codex helpers. Run CLAUDE.md or AGENTS.md end-of-day steps only if the user asked (e.g. stopping a dev environment).
2. If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. Write `~/.claude/projects/<start-folder slug>/handoff.md`; replace the old file, under ~60 lines, no secrets. Slug: start-folder path with non-alphanumeric characters replaced by `-`, where transcripts live. If the pinned repo differs, also copy the handoff to `~/.claude/projects/<repo slug>/handoff.md`. In both copies, record `Twin: <other handoff's full path>` on its own line; keep durable links to start-folder files. After reading at session start, rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken). Copy the ledger to `handoff-files/` beside the original first at every checkpoint/sign-off; link it for ownership, IDs and decisions (the ledger wins where they differ):
   - Date, pinned repo's absolute path, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, partial edits, progress, and what a new helper needs beyond the ledger; old IDs may not resume.
   - Next steps in order, each marked user or Claude.
   - Decisions this session absent from CLAUDE.md, AGENTS.md and the ledger, verbatim; propose adding durable ones.
   - Gotchas learned (e.g. a sign-in that only worked on retry).
   - Copy other scratchpad artefacts worth keeping to the same `handoff-files/`; list their paths.
3. Tell the user the handoff path. If main-thread rules name a pending-decisions file, put pending asks there and link it; otherwise list them in the handoff.
4. End of day only, with at least two distinct incidents today (new learning, failed/redone helper, review needing fixes, user correction) and usable Codex: run `${CLAUDE_SKILL_DIR}/self-review.md`, including its live repo opt-out check.
5. At end of day, after step 1, tell the user they can run /clear (only the user can); the main-thread rules read the handoff when the cleared session starts. If step 4 started the critic, say it runs in the background; no need to wait.

Worktrees, scale-out, limits and Codex helpers: `${CLAUDE_SKILL_DIR}/reference.md`. Read it only when needed.
