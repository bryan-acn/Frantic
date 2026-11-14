---
name: code
description: Run a coding task: a spec writer, then parallel helper subagents implementing it with readable names, one owner per file, a ledger and a frozen-tree review before handing back. Use for code, tests, specs or a code repo's docs: when the user asks to orchestrate, delegate or parallelise that work, when it has two or more parts touching separate files (e.g. backend route plus UI plus tests), and before spawning any helper that edits such files. Not for research or other writing (generic). Also use when the user says they're off for the day, signing off or wrapping up, to write the handoff file.
---

# Orchestrate a coding task (Codex)

Goals, in order: accuracy, even at higher wall-clock or token cost; the main thread stays unblocked and the user can steer; small, exact context; wall-clock speed over token cost. Use this skill's agents plus Codex's built-ins and skills.

Codex differences that shape this skill (per the Codex subagents docs, 2026-10; verify if behaviour differs):
- The main turn stays open until every requested subagent result is in. Keep the user able to steer: mid-turn messages are queued as steering (desktop `followUpQueueMode = "steer"`), and you route corrections to the right helper.
- Helpers are the custom agents `frantic_spec_writer`, `frantic_implementer` and `frantic_reviewer` in `~/.codex/agents/`. Some CLI versions spawn a generic agent and ignore the custom file, so every brief starts with: "First read `~/.codex/agents/frantic_<role>.toml` and follow its `developer_instructions`." That makes the role rules apply either way.
- Subagents inherit the parent's sandbox and approval settings; an agent file can't make a helper read-only. Read-only is enforced only for a run using `-s read-only`; otherwise it is a brief instruction.
- Approval prompts can come from helper threads; the overlay names the thread (`o` opens it). In non-interactive runs the action fails and the error comes back to you.
- Port differences: native helper thread IDs replace CLI session/shell IDs; inherited models replace CLI model selection; `~/.codex/frantic/` replaces Claude project folders. The native critic procedure lives in `references/limits.md` (no Claude tools or Claude transcript metrics). For an external Codex CLI run, its `timeout` is the stop: part budget plus a margin of 5 minutes, or 20% for budgets over 25 minutes, to finish reporting. TaskStop doesn't stop it on Windows; native threads use close/interrupt instead.

## 0. Main-thread rules

- Delegate work needing more than a few tool calls; answer quick questions directly. Do checks needing one or two commands (grep, scan) yourself; never also delegate them. Trivial edits may be done directly with a focused check. Small tasks use section 3. Read conclusions, not file dumps; relay summaries.
- At session start, read only the session's own `~/.codex/frantic/<start-folder slug>/handoff.md` if present (slug: the session's start folder path with every character that isn't a letter or digit replaced by `-`); check state with `git -C <pinned repo> status --short` and `git -C <pinned repo> branch --show-current`, using the repo path the handoff names, or the start folder if none. Then rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken).
- If `AGENTS.md` names a pending-decisions file, record pending asks and remove decided ones. Re-read before writing; preserve other projects' lines byte for byte. Dashboard yes/no items use `{ask: yes-no <tag>}` with a fresh random 6-hex tag; changed proposals replace their old line and tag. Follow AGENTS.md's watcher instructions if supplied.
- If an `AGENTS.md` instruction restricts the working directory to another folder, flag the mismatch to the user before spawning anything.

## 1. Main thread

- Re-read the latest messages right before spawning editing helpers.
- Take every new ask as its own feature: slice changes so each ships, reviews and backs out on its own; bundle only parts that touch the same lines; tell the user the split in one line and nudge once when a change grows.
- After changing this kit mid-session, re-read changed sections and apply new rules at once.
- Pin one repo per run: record its absolute path in every brief; run main-thread git as `git -C <repo> ...`. Handoffs and learnings use the session's start-folder project folder (section 8), with handoff twins when the pinned repo differs.
- If a blanket answer covers items with differing recommendations, confirm its meaning in one line before acting against a recommendation.
- Between unrelated tasks, suggest a new thread so old context doesn't crowd new work; write the handoff (section 8) first if anything is open.
- No code without a spec: neither the main thread nor any helper writes code for behaviour that no spec rule describes, except changes that don't alter behaviour (refactor, typo, test-only; section 3).
- For this kit's prose-only changes, the user-approved proposal is the gate; no spec writer. Behaviour changes to its scripts remain spec-first.
- Before the first helper brief, read this skill's `learnings.md` and the project's `~/.codex/frantic/<start-folder slug>/learnings.md` if present; follow the global file's recording and pruning rules.
- Before writing an ad-hoc command, check `~/.codex/tools/README.md` for a script.
- Humanizer runs last on prose written to a file or sent (docs, READMEs, PR descriptions, commit bodies, spec prose around numbered rules), by whoever writes it; never on chat replies, helper briefs, numbered spec rules, handoffs, the ledger or learnings.md. It must never change facts, numbers, rule IDs, code, commands, paths or quoted text. Briefs for such prose say so; the writer reads `~/.codex/skills/humanizer/SKILL.md` and follows it.

## 2. Ledger file

Before the first spawn, create `frantic-<repo name>-<YYYYMMDD-HHMM>.md` in `%TEMP%\frantic\` (else the OS temp dir). Tell the user its path once. Small tasks keep section 3's recovery lines; otherwise one line per item:
- Repo: absolute path. Base: full hash from `git rev-parse HEAD`, plus `git status --short`. Record Stash only if `git stash create` prints a hash; it keeps tracked pre-existing changes without changing the tree, index or stash list but omits untracked files, so list those explicitly. Never store `HEAD` as Base.
- Ownership map: part, files, owner.
- Helpers: thread ID and label, owner, part, tier/effort, time budget, status (running, reported, consumed, failed, closed), last report consumed.
- Interrogation verdicts (section 6): question, rule ID or approved proposal, keep, change or gap.
- User decisions and boundaries for this task, verbatim (e.g. "don't push", figures, chosen wording).

Batch ledger writes with the action's shell check, or at phase boundaries: helpers spawned, all parts integrated, review done. Never spend a standalone tool call on the ledger except to record a user decision immediately, verbatim. After compaction or resume, re-read it before acting. Propose durable decisions for AGENTS.md.

## 3. Spec, then split

Light path: one part, at most two files and two rules, no security rule, invariant or protected path. Keep Repo, Base, Stash, status (including untracked files), verbatim decisions and the Helpers line (owner and thread ID), batched with their actions. Read learnings. Where specs apply, a low-effort writer runs if a rule changes, a bug fix needs a missing rule or the area lacks a spec; backfill only touched behaviour and direct dependencies, with the approval gate. One implementer fills authorised code-map cells after the hash check (section 4); run the suite, reference lint, freeze and medium-effort review as section 6 says. Give the reviewer acceptance criteria and user decisions. Skip interrogation; write the checkpoint. Effort override precedence is unverified.

- If the request is vague (more than one reasonable reading would lead to different rules or code), ask the user to clarify before briefing the spec writer or any helper, or editing yourself. Never put your own assumptions in a brief as target behaviour.
- Where specs apply, before implementation spawn one `frantic_spec_writer` per spec file, in parallel for independent files: effort `low` for one or two rules, otherwise default. Implementers never write specs. Brief: repo, verbatim user request and decisions, paths to read, and updating, backfilling or code-map fill-in. Its agent file holds the format and spec-only ownership.
- The writer reports rule changes and open questions. Approval gate: for behaviour users or security would notice, show the rule diff (each ID with one line) and open questions; wait for a yes before splitting. Add the gate to any pending-decisions file as section 0 says. Skip the gate for fixes restoring an existing rule, refactors, typos and test-only changes. Briefed target behaviour must follow the user's clear request and decisions; the resulting rules still need approval at the gate.
- Without a spec, backfill only touched behaviour and direct dependencies; list the rest as not yet specified. Section 6's frozen-commit review checks every backfilled rule against code.
- Skip the writer for unchanged behaviour (refactor, typo, test-only) or section 1's kit-prose exception; review still checks applicable rules. A bug fix updates the broken rule or adds the missing one.

Then split:

- Split by context, not by layer: parts that need each other's output (e.g. an API route and its client) go to one helper; give separate helpers only to parts that can finish without each other. Fewer handoffs beat more parallelism.
- Assign every file one owner, including shared-append files. Parts sharing a file run sequentially. Tell the user before splitting if assigned files contain pre-existing changes: the freeze commit would include them. Read-only scouting can start earlier.
- Unknown layout: `rg --files` / `rg -l`, or one built-in `explorer` agent.
- A part that touches an invariant or security rule in `AGENTS.md` gets its own helper; its brief names the rule's heading without pasting it.
- Parts that write protected paths (`.codex/`, `~/.codex/`, `.git`, `.vscode`, `.husky`) go to one helper; warn the user to expect an approval prompt.

## 4. Spawn

Spawn one `frantic_implementer` per part in parallel. Model overrides remain untested; keep the inherited model. Record the tier:

| Tier | For | Reasoning effort |
| --- | --- | --- |
| light | lookups, mechanical edits | `low` |
| standard | implementation, fix-ups | default |
| deep | hard debugging, self-review critic | `high` |

Reviewers default to `high`; request `medium` for refactor, typo, docs, test-only and small tasks (override precedence unverified).

When the brief cites spec rules, record content hashes with `git -C <repo> hash-object <file>` for every cited spec and generated test-case file. Keep approved spec edits uncommitted until freeze. Regenerate derived artefacts immediately before spawning consumers and after every spec edit; bind cases to current spec hashes. Send running helpers the new hashes; stopped helpers restart only from the refreshed brief. Implementers verify hashes before starting and before reporting; missing or changed hashes mean stop and report. On the fast or light path, run the before-reporting hash check first, then fill authorised code-map cells as the last edit. Report the checked hashes and that cells were filled afterwards; the post-fill spec hash differs by design.

Every brief names the repo and cites applicable rule IDs; grep before quoting rules. For kit prose, quote the approved proposal instead. Quote user decisions verbatim; label other guidance "my suggestion, change it if it gets in the way". Resolve your suggestions' blockers within the user's decisions; ambiguous requests go to the user. Each brief carries only:
- First line: "First read `~/.codex/agents/frantic_implementer.toml` and follow its `developer_instructions`."
- Goal, acceptance criteria and relevant user decisions.
- Spec files, content hashes and rule IDs, plus generated test-case files and their content hashes (or approved kit-prose proposal).
- Files it may edit and who owns the rest.
- Time budget (e.g. 15 min), the ledger folder and the part name for its progress file.
- Any commit, push, merge, tag, deploy or external change the user authorised for this part in this session. Say nothing otherwise (default none).
- Fast or light path: permission to fill only its rules' Code and Tests cells, after the hash check (section 4).

## 5. While helpers run

- User correction: send it to the helper's thread. If its goal or file list changed, close that thread, check `git status --short` for partial edits in its files, update ledger and respawn.
- Report: act only if newer than the last consumed in the ledger. Forward edits needed in another owner's file to that owner.
- As soon as a helper reports, dispatch every next step that doesn't depend on a pending result; tell the user what is running.
- Stuck/silent (past budget, no thread progress):
  1. Check for a pending approval prompt from its thread first. If present, tell the user; add it to any section 0 pending-decisions file.
  2. Read its progress file, then ask its thread for a status under 50 words.
  3. Still nothing: close it, check `git status --short` for partial edits in its files; respawn with a narrower brief saying what to keep.
- Inside `codex exec`, a denied write outside assigned files or a denied command the part does not need is a scope violation: tell the user; no hand-off, no retry, never escalate. Inside `codex exec`, denial for an assigned file the sandbox cannot reach or a command the part needs is a capability limit: hand the part to a Claude implementer if available, otherwise report the blocker; never rerun Codex with wider permissions. This includes "command execution approval is not supported in exec mode" for a needed command. A native approval refusal or a Claude Code permission prompt refused by the user or auto mode is a refusal: never retry or re-dispatch; tell the user.
- Edits outside its files (`git status --short` against the map): ask the owner or user; don't revert by hand.
- Before any shared-tree rewrite (`stash`, `checkout`, `reset`, `restore`, `filter-branch`, `rebase`), check the ledger's Helpers lines; never rewrite while any run. `stash create` is read-only. Compare via `git show <Base>:<path>` or a scratchpad worktree.
- Conflicting reports: settle with one grep or test, never by picking the surer-sounding one.
- Thread limit reached (`agents.max_concurrent_threads_per_session`): don't retry; start the part when another helper finishes.

## 6. Integrate, freeze, review

Dispatch steps when inputs are ready, never behind unrelated results; tell the user what is running, including background shells.

1. After all parts report, check `git status --short` and `git diff --stat <Stash, else Base>` against ownership. Spawn a fix-up implementer only for reported cross-file edits or interface mismatches; otherwise run AGENTS.md's lint, format and encoding checks (summary only).
2. Where specs apply, parallel spec writers fill only Code and Tests cells. On the fast path (at most two rules, one implementer) or section 3's light path (its limits apply), the implementer fills authorised cells without a writer, after the hash check (section 4). Rule changes still go to a writer and section 3's gate.
3. Wait for integration and code maps; freeze. Run spec reference lint, or propose `scripts/check_specs.py` if absent. It checks references only: existing code files/symbols (comments/strings count), `<path>::<test name>` or `manual:` reasons. Python refs use `test_*.py` or `*_test.py` in any folder, checked by syntax tree. Non-Python final names need matching single, double or backtick quotes, or a whole identifier followed by optional spaces/tabs and `(`; comments count only with these forms. Missing `docs/specs/` prints `docs/specs not found; nothing to check.` to stderr only and exits 0.
4. After pre-commit checks, commit locally on a feature branch, never the default branch; no push. Stage only owned and spec files. Expand map directories/globs to reported changed files checked against status; pass concrete paths to `git add -- <paths>` and `git commit -m <message> -- <paths>`. Unrelated staged/unstaged changes stay out.
5. Record the frozen commit's full hash; create a detached scratchpad worktree of it. In parallel:
   - Run the full suite yourself there; keep its hash and summary. Use `git -C <frozen worktree>` there; never test the shared tree. Recreate required dependencies without copying unrelated changes.
   - Spawn one `frantic_reviewer` at section 4's effort: agent-file instruction, repo, Base, frozen hash/worktree, ledger (plus light-path criteria and user decisions), applicable spec files/content hashes/rule IDs or approved proposal, scratchpad. Work in the frozen worktree, whose HEAD is that hash; review `git diff <Base>..<frozen hash>`; on `review skill missing`, tell the user why review did not run and report the run unreviewed.
6. Except on the light path, interrogate once using the reviewer's "Questions for the implementer" and findings or decisions contradicting rules or the approved proposal; at most five questions per part. Ask the owning thread or a fresh implementer with its earlier report. To judge answers or disputes, read the cited rule or proposal and `git diff <Base>..<frozen hash> -- <file>` for that file only; no whole files/full diffs. Record keep (rule/proposal justifies), change (finding with regression test where applicable), or gap (spec writer and section 3's gate; for kit prose, clarify the proposal with the user).
7. Send real findings to the owning helper with regression tests and instructions to grep/fix instances in assigned files and report others for forwarding to their owners. Push back on conflicts with user decisions and tell the user. A security rule or fix is done only when regression tests send its CWE attack payloads plus benign inputs and pass.
8. Commit fixes as step 4, including all reported new/changed files; rerun the full suite on that frozen commit as step 5. Re-review at most once, only for behaviour changes beyond finding lines; give the earlier reviewed hash and findings, covering `git diff <reviewed commit>..<new frozen hash>`. Report remaining issues instead of looping.

## 7. Report

Report changes, files, spec rules, test/check summaries, findings and dispositions, and pending decisions. Close leftover native Codex helper threads. Local freeze and review commits need no extra ask; push, PR and merge only when asked.

## 8. Handoff: end of day and checkpoints

Triggers:
- User sign-off (off for the day, signing off or wrapping up): steps 1 to 5.
- Helpers are running: the primary safety net, including light tasks. Write steps 2 and 3 once spawned; refresh at section 2's phase boundaries and user decisions, with ledger updates.
- After compaction during unfinished work, checkpoint from ledger and summary: steps 2 and 3; helpers keep running, recorded as such. Codex hooks don't document waking idle threads; Claude's managed `allowManagedHooksOnly` skips user hooks. Rely on the helpers-running checkpoint, not hook delivery.

1. Ask running helpers for status under 50 words. Let nearly finished helpers finish; close remaining native threads after checking `git status --short` for partial edits in their files. Run `AGENTS.md` end-of-day steps only if requested.
2. If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. Write `~/.codex/frantic/<start-folder slug>/handoff.md` (slug as in section 0), replacing older content; under ~60 lines, no secrets. If the pinned repo differs, also copy the handoff to `~/.codex/frantic/<repo slug>/handoff.md`. In both copies, record `Twin: <other handoff's full path>` on its own line; keep durable links to start-folder files. After reading at session start, rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken). At every checkpoint/sign-off, first copy the ledger to `handoff-files/` beside the original; link it for ownership, helper IDs and decisions (the ledger wins where they differ):
   - Date, pinned repo's absolute path, branch, `git status --short` summary, unpushed commits, what is deployed or running.
   - Done this session, one line each with commit hashes.
   - In progress: part, partial edits, progress, helper needs absent from ledger.
   - Next steps in order, each marked user or Codex.
   - Decisions absent from AGENTS.md and ledger, verbatim; propose adding durable ones.
   - Gotchas learned.
   - Copy anything worth keeping from the ledger folder to `handoff-files/`; list the paths.
3. Tell the user the handoff path. If section 0 names a pending-decisions file, put pending asks there and link it; otherwise list them in the handoff.
4. End of day only, with at least two distinct incidents today (new learning, failed/redone helper, review needing fixes, user correction): run the self-improvement review in `references/limits.md`, including its live repo opt-out check.
5. At end of day, after step 1, tell the user they can start a new thread; if a critic is running, record its thread and report path so the next session can finish.

Worktrees, scale-out and limits: `references/limits.md`. Read it only when one comes up.
