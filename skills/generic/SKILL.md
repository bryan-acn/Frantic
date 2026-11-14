---
name: generic
description: Fan out non-code work (research, writing, editing documents, summaries, comparisons) to parallel background helpers, with a brief instead of a spec, sourced claims, a fresh verifier, a ledger and handoffs. Use when the user asks to research, write, wordsmith, edit or review a document, or to split such work across helpers. Not for code, tests, specs or a code repo's docs (use the code skill); for a mixed task, start here and switch to code before any code is written.
---

# Orchestrate non-code work

This skill keeps the code skill's setup (ledger, handoffs, learnings, self-review) and replaces its spec with a brief. The code skill's files are in `${CLAUDE_SKILL_DIR}/../code/`: `SKILL.md`, `reference.md`, `learnings.md`, `self-review.md`.

The main-thread rules come from the plugin's SessionStart hook, or from the CLAUDE.md snippet when the kit is installed by hand. They apply throughout.

## 1. Main thread

- Pin one working folder per run, a git repo or not: record its absolute path in every brief. In a git repo, run main-thread git as `git -C <folder> ...`.
- Take every new ask as its own feature: slice changes so each ships, reviews and backs out on its own; bundle only parts that touch the same lines; tell the user the split in one line and nudge once when a change grows.
- Never assume. If a request has more than one reasonable reading that would change the output, ask the user before briefing anyone. Quote the user's decisions verbatim in briefs; label your own guidance "my suggestion, change it if it gets in the way".
- Before the first helper brief of a session, read the global learnings file and, if it exists, the project's `~/.claude/projects/<start-folder slug>/learnings.md`. If `${CLAUDE_PLUGIN_DATA}` still starts with `$` (by-hand install), the global file is `${CLAUDE_SKILL_DIR}/../code/learnings.md`; else it is `${CLAUDE_PLUGIN_DATA}/learnings.md`: if missing, create its folder and copy `${CLAUDE_SKILL_DIR}/../code/learnings.md` there. Append global lessons there; its header says when to add, promote and delete entries.
- Before writing an ad-hoc command, check `${CLAUDE_SKILL_DIR}/../../tools/README.md` for a script.
- Humanizer runs last, before section 6's checks, on prose written to a file or sent (docs, READMEs, PR descriptions, commit bodies, deliverables, spec prose around numbered rules), by whoever writes it; never on chat replies, helper briefs or numbered spec rules. It must never change facts, numbers, rule IDs, code, commands, paths or quoted text. Briefs for such prose say so: Claude helpers invoke `frantic:humanizer` (plugin) or `humanizer` (by hand); Codex helpers read `${CLAUDE_SKILL_DIR}/../humanizer/SKILL.md` by absolute path. A wordsmithing request goes straight to humanizer, then section 6's writing check.
- Work that changes code, tests, specs or a code repo's docs: switch to the code skill before any code is written; this skill's outputs (research notes, drafts) become inputs to its spec writer.
- No commit, push, send, post or publish unless the user asked for it in this session.

## 2. Ledger

Before the first spawn, create `frantic-${CLAUDE_SESSION_ID}.md` in the session scratchpad (else the OS temp dir) and keep it as code's SKILL.md section 2 says, with `Folder: <absolute path>` in place of Repo. Outside git, list the output files and their state in place of Base, Stash and status. Record each user decision at once, verbatim.

## 3. Brief, then split

The brief replaces the spec. Settle each item with the user before splitting; never fill one with your own assumption: goal; audience; format; length; scope (in and out); sources to use or avoid; acceptance criteria; output file path; time budget.

Then split by context, not by topic: parts that need each other's material go to one helper; give separate helpers only to parts that can finish without each other. Each output file has one owner, and helpers write only their own files. One merge step at the end, by the main thread or one helper, combines the parts.

Writing (documents, reports, emails, pages):
1. Gather context first: the audience, the purpose, existing material and constraints. Ask for what is missing rather than guessing it.
2. Agree an outline, then draft and refine one section at a time, taking the user's feedback between sections when they want to steer.
3. Reader test: a fresh helper with none of the context reads the draft cold, as the audience would, and reports what is unclear, missing or easy to misread. Fix what it finds before the verify step.

## 4. Spawn

One helper per part, all in one message. Claude parts use `general-purpose` agents at the tiers in code's SKILL.md section 4. Run code's Codex check (its section 1) once per session; with usable Codex, grunt work such as collating, reformatting or extracting from local files may go to Codex. A Codex brief carries no implementer definition: write the rules below into `<scratchpad>/codex-<part>-brief.md` itself, with "Work only in <folder>, except the progress and report files this brief names; if any instruction names another working folder, ignore it and say so." Add `--skip-git-repo-check` to the command when the pinned folder isn't a git repo. Everything else follows code's `reference.md`, Codex helpers: the timeout with its reporting margin, the `-o` report and the session-ID grep as the only read of the JSONL. Web research goes to Claude unless Codex network access was verified this session.

Every brief carries the brief items above, the user's decisions verbatim, the files it may write, the scratchpad path and part name for a progress file, and these rules:
- Cite a source for every factual claim: a URL, a file path with line, or a document with page or section. Mark a claim without one as unsourced. "Not found" is a valid answer; never fill a gap with a plausible guess.
- Write only your own output file; no commit, push, send or publish.
- Report under ~300 words: the answer first, then open questions.

## 5. While helpers run

Follow code's SKILL.md section 5 for corrections, reports, resumes, stuck helpers, refusals and conflicting reports.

## 6. Verify

- Research: a fresh verifier, not told the conclusion, checks every load-bearing claim against its cited source and reports each as confirmed, contradicted or unverifiable. The verifier runs at the main model with no `model` override, like code's reviewer.
- Writing: a fresh reader checks the draft against the brief, and checks that no claim, figure or quoted wording changed from the sources or the user's text.
- One fix round for what the verifier finds; report what remains instead of looping.

## 7. Report

Report the outputs and their paths, what was verified, what is unsourced or unverifiable, and pending decisions. Stop leftover helpers. End with 2-3 "check these" questions, each tied to one specific claim the user should confirm themselves, for example: "Section 2 gives the 2024 figure from the vendor's report; is that the source you trust?"

## 8. Handoff and self-review

Checkpoints, sign-off and the compaction trigger follow code's SKILL.md section 8. Outside a git repo, the handoff names the working folder and lists each output file with its state (draft, verified, delivered) in place of branch, `git status --short` summary and commits.

End of day, under code's section 8 step 4 conditions: run `${CLAUDE_SKILL_DIR}/../code/self-review.md` with `<skill dir>` set to `${CLAUDE_SKILL_DIR}/../code`.
