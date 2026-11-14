# Frantic

Frantic is an orchestrator for Claude Code. You keep talking to the main conversation while background helpers do the work, and the results come back checked before you see them. It installs as a Claude Code plugin or by copying files, can hand grunt work to the Codex CLI, and includes a separate port for Codex as the main thread.

It has five skills:

- **code**, for code, tests, specs and a code repo's docs. A spec writer turns your request into numbered rules you approve, parallel helpers implement them with one owner per file, and a reviewer checks the committed result against the spec. See [docs/code.md](docs/code.md).
- **generic**, for research, writing and editing documents. A brief replaces the spec, every factual claim cites a source, and a fresh verifier checks the load-bearing claims. It needs the code and housekeeping skills installed beside it. See [docs/generic.md](docs/generic.md).
- **housekeeping**, the checkpoints, sign-off handoffs, learnings and end-of-day self-review that code and generic share. `/housekeeping` writes a checkpoint now; `/housekeeping sign-off` runs the full sign-off. See [docs/core.md](docs/core.md).
- **task-list**, which shows everything waiting on your decision as one numbered list you answer by number. See [docs/task-list.md](docs/task-list.md).
- **humanizer**, which rewrites AI-sounding prose without changing what it says. It is a pinned copy of [blader/humanizer](https://github.com/blader/humanizer) with small accuracy edits. The main-thread rules run it last on prose written to a file or sent: docs, READMEs, PR descriptions, commit bodies and generic deliverables, but not chat replies, helper briefs, numbered spec rules, handoffs, the ledger or learnings.md. See [docs/humanizer.md](docs/humanizer.md).

The main-thread rules pick the skill: code work loads code, research or writing loads generic, and a mixed task starts in generic and switches to code before any code is written. Accuracy comes first, ahead of speed and token cost.

License: TBD.

## Where it shines

- Work with independent parts touching separate files. Parts run in parallel, and every file has one owner, so helpers never overwrite each other.
- Longer work you want to steer. The main conversation stays free, and you can add or correct instructions mid-run.
- Changes that need durable behaviour rules. Nothing users or security would notice is built until you approve the rule, and the specs stay in the repo.
- Research and writing where being right matters more than being fast. Claims carry sources, a verifier checks them without being told the conclusion, and drafts get a cold read before you see them.
- Work that spans sessions or days, through the ledger and handoffs below.

## When to skip it

- Trivial edits, such as a typo or one doc line. Make them in the main thread with a focused check. Small code tasks that still need a helper get a light path ([docs/code.md](docs/code.md#when-its-worth-it)); small non-code tasks go to one generic helper.
- Unclear goals. Explore first; a vague request comes back as a question anyway.
- Tight token budgets. It costs more tokens than a single thread.
- Code outside git. The code skill needs a git repo and a feature branch for its baseline and review. The generic skill works in any folder.

## What you get on every run

**A ledger.** Before the first helper starts, the main thread opens a ledger file for the run: the pinned repo or folder, the starting commit, who owns which file, each helper's IDs and status, and your decisions, recorded verbatim. After compaction or a resume, it re-reads the ledger before acting, so your decisions and the helpers' state are not lost. See [docs/core.md](docs/core.md#the-ledger).

**Handoffs.** Checkpoints are written while helpers run, and a full handoff when you sign off for the day. The next session reads it first, checks the repo state and carries on. An optional hook asks for a checkpoint after automatic compaction. Type `/housekeeping` for a checkpoint at any time. See [docs/core.md](docs/core.md#handoffs).

**Self-improvement.** Mistakes caught during a run are recorded in a learnings file that later sessions read before briefing helpers. At sign-off, after at least two distinct incidents that day and with Codex available, a Codex critic reviews the day's evidence and proposes at most three changes to the kit. Claude questions it once, and you decide on the proposals it keeps. See [docs/core.md](docs/core.md#the-self-improvement-review).

**Metrics.** A standard-library script reads Claude Code transcripts locally and prints content-free daily numbers: token shares per stage, Codex helper tokens, wall-clock minutes and rework such as failed or respawned helpers. The self-improvement review uses it, and you can run it from the clone:

```sh
python -I tools/frantic_metrics.py <project-folder> --date YYYY-MM-DD --codex-home <codex-home>
```

See [docs/core.md](docs/core.md#metrics) for what each number means.

## Install

You need a recent Claude Code. The code skill also needs git; the scripts need Python 3.

To install or upgrade by hand, ask Claude (or Codex) to read [docs/install.md](docs/install.md) and follow it. The guide backs up what it touches, keeps your learnings, asks before deleting or editing anything, and covers the Codex port. Prerequisites and project conventions are in [docs/core.md](docs/core.md#install-by-hand).

As a plugin, where your settings allow marketplaces and plugin hooks (our managed settings do not; see [docs/core.md](docs/core.md#plugin-install-not-available-under-our-managed-settings)):

```sh
claude plugin marketplace add https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic
claude plugin install frantic@frantic
```

The skills are then `/frantic:code`, `/frantic:generic`, `/frantic:housekeeping`, `/frantic:task-list` and `/frantic:humanizer`.

A fresh by-hand install, on macOS or Linux, looks like this. Check for existing folders first; these commands overwrite them.

```sh
git clone https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic frantic
mkdir -p ~/.claude/skills ~/.claude/agents ~/.claude/tools
cp -R frantic/skills/code frantic/skills/generic frantic/skills/housekeeping frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/
cp frantic/agents/*.md ~/.claude/agents/
find frantic/tools -maxdepth 1 -type f ! -name 'test_*.py' -exec cp {} ~/.claude/tools/ \;
```

Then append [templates/CLAUDE.md.snippet](templates/CLAUDE.md.snippet) to `~/.claude/CLAUDE.md`; with no dashboard, delete its `<!-- Optional` comment line and its `<your watcher command>` bullet. The skills are `/code`, `/generic`, `/housekeeping`, `/task-list` and `/humanizer`.

Either way, create `~/.claude/pending-decisions.md` containing `# Pending decisions`, then start a new session.

Upgrading from the old `frantic` skill: follow [docs/install.md](docs/install.md). It moves your entries from `~/.claude/skills/frantic/learnings.md` into `~/.claude/skills/housekeeping/learnings.md`, removes the old folder and replaces the Frantic block in `~/.claude/CLAUDE.md`. It covers the Codex port too, which has no CLAUDE.md block: for Codex it updates only the skill folders, agents, tools and learnings.

## Documentation

| Page | Covers |
| --- | --- |
| [docs/install.md](docs/install.md) | Step-by-step install and upgrade that an agent can follow, for Claude and Codex |
| [docs/core.md](docs/core.md) | The pieces, install summary, plugin install, ledger, handoffs, learnings, self-improvement, metrics, customising, uninstall, known limitations |
| [docs/code.md](docs/code.md) | The code workflow, agents, Codex helpers and their safety rules, spec format and the spec checker |
| [docs/generic.md](docs/generic.md) | The generic workflow: briefs, sourced claims, verification and the writing steps |
| [docs/task-list.md](docs/task-list.md) | The pending-decisions list, its file format and the optional dashboard |
| [docs/humanizer.md](docs/humanizer.md) | The humanizer skill: when the kit runs it, what it never changes, its provenance and how to update the pinned copy |
