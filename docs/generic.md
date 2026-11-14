# The generic skill

The generic skill runs non-code work: research, writing, editing documents, summaries and comparisons. It shares the housekeeping skill's ledger, handoffs, learnings and self-review with code and replaces the spec with a brief. Every factual claim cites a source, and a fresh verifier checks the load-bearing ones. The procedure is in [SKILL.md](../skills/generic/SKILL.md) ([Codex version](../codex/skills/generic/SKILL.md)).

Invoke it as `/generic` (installed by hand) or `/frantic:generic` (plugin). Shared pieces are in [core.md](core.md).

## It needs the code and housekeeping skills

Generic uses the housekeeping skill in `${CLAUDE_SKILL_DIR}/../housekeeping/` for the ledger, handoffs, learnings and self-review, and reads the code skill's `SKILL.md` and `reference.md` from `${CLAUDE_SKILL_DIR}/../code/` for tiers and Codex, so install both beside it in the same skills folder. Its global `learnings.md` is the housekeeping skill's copy on a by-hand install; a plugin install uses `${CLAUDE_PLUGIN_DATA}/learnings.md`, seeded from that copy on first run. The plugin and the by-hand steps in [core.md](core.md#1-the-skills-agents-and-tools) install all three. The Codex port's generic reads `~/.codex/skills/housekeeping/` and `~/.codex/skills/code/` the same way.

## When to use it, and when not

Use it for research, writing, wordsmithing, editing or reviewing a document, or splitting such work across helpers. It works in any folder, a git repo or not.

It is not for code, tests, specs or a code repo's docs: those go to the [code skill](code.md). For a mixed task, start in generic and switch to code before any code is written; generic's outputs, such as research notes and drafts, become inputs to code's spec writer. Small non-code tasks go to one generic helper, with the verifier still running when claims are load-bearing.

## How a run goes

1. **Pin one folder.** The main thread records the working folder's absolute path in every brief.
2. **Never assume.** If a request has more than one reasonable reading that would change the output, the main thread asks you before briefing anyone. Your decisions go into briefs verbatim; its own guidance is labelled as a suggestion.
3. **Settle the brief.** The brief replaces the spec. Each item is settled with you before the split: goal, audience, format, length, scope (in and out), sources to use or avoid, acceptance criteria, output file path and time budget.
4. **Split by context.** Parts that need each other's material go to one helper; separate helpers get only parts that can finish without each other. Each output file has one owner, and one merge step at the end combines the parts.
5. **Spawn.** Claude parts use general-purpose agents at the code skill's tiers. With usable Codex, grunt work such as collating, reformatting or extracting from local files may go to Codex. Web research goes to Claude unless Codex network access was verified that session.
6. **Verify.** For research, a fresh verifier, not told the conclusion, checks every load-bearing claim against its cited source and reports each as confirmed, contradicted or unverifiable. It runs at the main model. For writing, a fresh reader checks the draft against the brief and checks that no claim, figure or quoted wording changed from the sources or your text. One fix round follows; what remains is reported instead of looping.
7. **Report.** You get the outputs and their paths, what was verified, what is unsourced or unverifiable, and pending decisions. The report ends with 2-3 "check these" questions, each tied to one specific claim you should confirm yourself.

Writing tasks add three steps: gather context first (audience, purpose, existing material and constraints), agree an outline and draft one section at a time, and run a reader test, where a fresh helper with none of the context reads the draft cold and reports what is unclear, missing or easy to misread.

Generic runs [humanizer](humanizer.md) last, before the verify step, on prose it writes to a file or sends; a wordsmithing request goes straight to humanizer, then to the writing check.

Every helper brief carries these rules: cite a source for every factual claim (a URL, a file path with line, or a document with page or section); mark a claim without one as unsourced; "not found" is a valid answer. Helpers write only their own output file. Nothing is committed, pushed, sent, posted or published unless you asked for it in that session.

## Codex helpers

Generic runs the code skill's Codex check once per session. A Codex brief carries no implementer definition, so generic writes the rules into the brief file itself. Outside a git repo, the Codex command adds `--skip-git-repo-check`. Everything else, including the timeout and its reporting margin, follows [code's reference](../skills/code/reference.md#codex-helpers). The safety rules in [code.md](code.md#safety-and-reports) apply.

## Ledger, handoffs and self-review

The ledger and handoffs follow the housekeeping skill, with the differences described in [core.md](core.md#the-ledger): `Folder:` replaces `Repo:`, and outside git the output files and their state replace the branch, status and commit lines. End of day, under the same conditions as code, housekeeping runs the [self-improvement review](core.md#the-self-improvement-review). For a non-git folder, the review's Codex opt-out check reads that folder's CLAUDE.md and AGENTS.md as it does a repo's.
