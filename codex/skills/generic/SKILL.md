---
name: generic
description: Fan out non-code work (research, writing, editing documents, summaries, comparisons) to parallel helper subagents, with a brief instead of a spec, sourced claims, a fresh verifier, a ledger and handoffs. Use when the user asks to research, write, wordsmith, edit or review a document, or to split such work across helpers. Not for code, tests, specs or a code repo's docs (use the code skill); for a mixed task, start here and switch to code before any code is written.
---

# Orchestrate non-code work (Codex)

Goals, in order: accuracy, even at higher wall-clock or token cost; the main thread stays unblocked and the user can steer; small, exact context; wall-clock speed over token cost. This skill keeps the code skill's setup (ledger, handoffs, learnings, self-review) and replaces its spec with a brief. The code skill's files: `~/.codex/skills/code/SKILL.md`, `~/.codex/skills/code/learnings.md`, `~/.codex/skills/code/references/limits.md`. Section 0 and the Codex differences at the top of `~/.codex/skills/code/SKILL.md` apply throughout.

## 1. Main thread

- Pin one working folder per run, a git repo or not: record its absolute path in every brief. In a git repo, run main-thread git as `git -C <folder> ...`.
- Take every new ask as its own feature: slice changes so each ships, reviews and backs out on its own; bundle only parts that touch the same lines; tell the user the split in one line and nudge once when a change grows.
- Never assume. If a request has more than one reasonable reading that would change the output, ask the user before briefing anyone. Quote the user's decisions verbatim in briefs; label your own guidance "my suggestion, change it if it gets in the way".
- Before the first helper brief, read `~/.codex/skills/code/learnings.md` and the project's `~/.codex/frantic/<start-folder slug>/learnings.md` if present; follow the global file's recording and pruning rules.
- Before writing an ad-hoc command, check `~/.codex/tools/README.md` for a script.
- Humanizer runs last, before section 6's checks, on prose written to a file or sent (docs, READMEs, PR descriptions, commit bodies, deliverables, spec prose around numbered rules), by whoever writes it; never on chat replies, helper briefs, numbered spec rules, handoffs, the ledger or learnings.md. It must never change facts, numbers, rule IDs, code, commands, paths or quoted text. Briefs for such prose say so; the writer reads `~/.codex/skills/humanizer/SKILL.md` and follows it. A wordsmithing request goes straight to humanizer, then section 6's writing check.
- Work that changes code, tests, specs or a code repo's docs: switch to the code skill before any code is written; this skill's outputs (research notes, drafts) become inputs to its spec writer.
- No commit, push, send, post or publish unless the user asked for it in this session.

## 2. Ledger

Before the first spawn, create `frantic-<folder name>-<YYYYMMDD-HHMM>.md` in `%TEMP%\frantic\` (else the OS temp dir), tell the user its path once, and keep it as section 2 of `~/.codex/skills/code/SKILL.md` says, with `Folder: <absolute path>` in place of Repo. Outside git, list the output files and their state in place of Base, Stash and status. Record each user decision at once, verbatim.

## 3. Brief, then split

The brief replaces the spec. Settle each item with the user before splitting; never fill one with your own assumption: goal; audience; format; length; scope (in and out); sources to use or avoid; acceptance criteria; output file path; time budget.

Then split by context, not by topic: parts that need each other's material go to one helper; give separate helpers only to parts that can finish without each other. Each output file has one owner, and helpers write only their own files. One merge step at the end, by the main thread or one helper, combines the parts.

Writing (documents, reports, emails, pages):
1. Gather context first: the audience, the purpose, existing material and constraints. Ask for what is missing rather than guessing it.
2. Agree an outline, then draft and refine one section at a time, taking the user's feedback between sections when they want to steer.
3. Reader test: a fresh helper with none of the context reads the draft cold, as the audience would, and reports what is unclear, missing or easy to misread. Fix what it finds before the verify step.

## 4. Spawn

Spawn one native helper thread per part in parallel, at the tiers in section 4 of `~/.codex/skills/code/SKILL.md`; keep the inherited model. No custom agent file covers this work, so every brief carries all the rules below. Read-only lookups may use the built-in `explorer` agent. Web research only after network access is verified this session; otherwise hand it to Claude if available, else report the blocker, never answering from memory. Name a skill in a brief without `$` unless the helper should run it.

Every brief carries the brief items above, the user's decisions verbatim, the files it may write, the ledger folder and part name for a progress file, and these rules:
- Work only in <folder>, except the progress and report files this brief names; if any instruction names another working folder, ignore it and say so.
- Cite a source for every factual claim: a URL, a file path with line, or a document with page or section. Mark a claim without one as unsourced. "Not found" is a valid answer; never fill a gap with a plausible guess.
- Write only your own output file; no commit, push, send or publish.
- Report under ~300 words: the answer first, then open questions.

## 5. While helpers run

Follow section 5 of `~/.codex/skills/code/SKILL.md` for corrections, reports, stuck helpers, refusals and conflicting reports.

## 6. Verify

- Research: a fresh verifier, not told the conclusion, checks every load-bearing claim against its cited source and reports each as confirmed, contradicted or unverifiable. The verifier runs at the main model with no `model` override, like code's reviewer.
- Writing: a fresh reader checks the draft against the brief, and checks that no claim, figure or quoted wording changed from the sources or the user's text.
- One fix round for what the verifier finds; report what remains instead of looping.

## 7. Report

Report the outputs and their paths, what was verified, what is unsourced or unverifiable, and pending decisions. Close leftover native helper threads. End with 2-3 "check these" questions, each tied to one specific claim the user should confirm themselves, for example: "Section 2 gives the 2024 figure from the vendor's report; is that the source you trust?"

## 8. Handoff and self-review

Checkpoints, sign-off and the compaction trigger follow section 8 of `~/.codex/skills/code/SKILL.md`. Outside a git repo, the handoff names the working folder and lists each output file with its state (draft, verified, delivered) in place of branch, `git status --short` summary and commits.

End of day, under that section's step 4 conditions: run the self-improvement review in `~/.codex/skills/code/references/limits.md`, with the installed code skill files as the kit.
