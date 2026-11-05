# Frantic

Frantic is a way of working with Claude Code: three helper agents, two skills and a block of user-level rules for your `~/.claude/CLAUDE.md`, plus optional spec templates, AGENTS.md rules and a spec checker, that together keep the main conversation free while background helpers do the work, spec first, and hand back reviewed changes. It can also use [Codex](#codex) for helpers or as the main thread. You install it by hand, by copying files into `~/.claude` (see [Install](#install)). The repo is also packaged as a Claude Code plugin, but our managed settings block that route; see [Plugin install](#plugin-install-not-available-under-our-managed-settings).

License: TBD.

## The workflow

1. **One main thread that never blocks.** Beyond trivial edits and quick reads, work goes to a background helper; Claude says who is doing what and ends its turn, so you can correct the instruction while work runs. Small tasks take a light path.
2. **Spec first.** Behaviour is written down as numbered, testable rules in `docs/specs/<area>.md` by a separate spec-writer helper before any code. Changes you'd notice wait for your yes on the rule diff. No code for behaviour no rule describes.
3. **One owner per file.** Work is split by context; every file has exactly one helper that may edit it, and parts that share a file run in sequence.
4. **Frozen-tree review.** When every part has reported, the tree is frozen and committed locally on the feature branch. The full suite and a reviewer run in parallel; the reviewer runs `/code-review` (plus `/security-review` where it matters) over `git diff <Base>..HEAD`, with `Base` always a commit hash, and checks each spec rule. Interrogation follows relevant reviewer questions or a design decision that contradicts a rule.
5. **A pending-decisions list.** Everything waiting on you goes in one file, so asks don't get lost in scrollback while several helpers run. "task list" shows it.
6. **A handoff, written three ways.** Outside the repo: at sign-off, at phase boundaries and user decisions during a run, and after automatic compaction during an active run (with the optional hook). It links to the ledger for detail. The next session reads it first and checks it against git.
7. **A learnings log in two places.** Caught mistakes get a root cause and a rule, read before the session's first brief. General lessons go in `skills/frantic/learnings.md`; repo-only lessons go in `~/.claude/projects/<project slug>/learnings.md`. One-line fixes are promoted immediately; others when their cause repeats. Promoted entries are deleted.
8. **Model tiers, and Codex when it's there.** Each part gets a light, standard or deep tier; see [Codex](#codex) for both model mappings and helper routing.
9. **A self-improvement loop you review.** At sign-off after a day with an incident, a Codex critic proposes at most three changes to the kit; Claude questions it, and each proposal waits for your yes or no. See [The self-improvement review](#the-self-improvement-review).

## The pieces

| Piece | Path | Implements |
| --- | --- | --- |
| User-level rules (required) | `templates/CLAUDE.md.snippet` | Step 1 in every session, the routing line to the skill, reading the handoff at session start, the pending-decisions file. Appended to `~/.claude/CLAUDE.md` |
| Helper agents | `agents/spec-writer.md`, `agents/implementer.md`, `agents/reviewer.md` | The fixed rules of each role: shared tree, readable names, YAGNI, no commit unless authorised, stop on a denied call, report format; the spec format for the writer; the review checks for the reviewer |
| `frantic` skill | `skills/frantic/` | Steps 1-4, 6 and 9: ledger, spec, approval, ownership, helpers, freeze, review and handoff, plus the small-task light path. Global and project learnings are read before the first brief; promoted lessons leave the log. See [Codex](#codex) for CLI helpers. `self-review.md` holds the [self-improvement review](#the-self-improvement-review), read only at sign-off; `frantic_metrics.py` prints a day's content-free token metrics for it |
| `task-list` skill | `skills/task-list/` | Step 5: shows the pending-decisions file as a numbered list and applies your answers |
| Project-level rules | `templates/AGENTS.md.snippet` | Step 2 and the review rules as project conventions every helper loads |
| Spec templates | `templates/docs/specs/` | The spec format, with a worked example area |
| Spec checker | `tools/check_specs.py`, `tools/test_check_specs.py` | Lints code-map references to files, symbols and named tests |
| Plugin packaging (plugin install only) | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `hooks/hooks.json`, `hooks/session-start.md` | Not used when you install by hand. See [Plugin install](#plugin-install-not-available-under-our-managed-settings) |
| Compaction handoff hook (optional) | `hooks/compaction-handoff.md`, the PostCompact entry in `hooks/hooks.json` | Step 6 after automatic compaction during an active run. By hand, see step 2 of [Install](#install) |
| Codex-side port (optional) | `codex/skills/frantic/`, `codex/agents/frantic_*.toml` | Frantic with Codex as the main thread; see [Codex](#codex) and step 8 of [Install](#install) |

The optional AGENTS.md lines tell helpers outside the skill to go spec first; the checker catches broken code-map references.

## How the pieces fit

- **The CLAUDE.md snippet is the always-on policy and router.** It keeps the main thread free, routes work to helpers and tracks handoffs and pending decisions. Helpers also load CLAUDE.md, but their definitions tell them to ignore its whole main-thread section (delegation, frantic, handoffs, pending decisions and the rest).
- **The routing line connects it to the skill.** The snippet says: "Before spawning any helper that edits files, invoke the skill `frantic:frantic` (plugin) or `frantic` (installed by hand) unless it's already loaded this session." Without it the skill rarely triggers on its own: a delegation rule is already satisfied by plain Agent calls, so Claude never gets to matching the skill's description, and the procedure isn't in context.
- **The agents are the roles.** `spec-writer`, `implementer` and `reviewer` carry each role's fixed rules in their definitions, so the main thread's brief carries only the task: goal, rule IDs, files, budget. An agent's definition body becomes its system prompt, and it still loads your CLAUDE.md files.
- **The skill is the on-demand procedure.** The ledger, spec writer, approval gate, ownership map, spawns, freeze, review and handoff steps are long, so they load only when needed, which keeps every other session's context small.
- **Templates and tools are optional project pieces.** The AGENTS.md snippet, spec templates and spec checker are copied into each repo that wants them.
- **To force it,** type `/frantic` followed by the task.
- **Routing is reliable, not mechanical.** The snippet guarantees the routing line is in context; whether Claude follows it depends on the model, which it usually does (in a test of the by-hand install, the main session loaded the skill on its own and spawned `spec-writer`, then `implementer`, then `reviewer`). If a session delegates without the skill, type `/frantic` or remind Claude of the rule.

## Codex

### Two ways to use it

With Claude as the main thread, Codex CLI helpers are automatic when detected. Once per session, before the first spawn, the skill checks PATH for `codex`, falling back to the newest OpenAI VS Code extension's copy, then requires `codex login status` to exit 0 with `Logged in` in its output. Without a usable Codex, Claude does all the work. A repo opts out by saying not to use Codex in its CLAUDE.md or AGENTS.md.

For Codex as the main thread, install the separate port in `codex/` using [install step 8](#8-the-codex-side-port-optional).

In a Claude-led run:

| Who | Work |
| --- | --- |
| Claude | Spec writer, approval gate, split, ledger, integration, review and final validation |
| Codex | Implementation parts, mechanical edits, integration fix-ups and read-only scouts |
| Always Claude | Parts touching an invariant or security rule in CLAUDE.md or AGENTS.md; protected paths (`.claude/`, `~/.claude/`, `.git`, `.vscode`, `.husky`); anything outside the repo; Claude-only skills or tools |

Delegating sends repo contents to OpenAI under your Codex sign-in. Check your organisation's policy first.

### Model tiers

The Claude-led skill's section 4 maps each part to these models and efforts:

| Tier | For | Claude (`model`, `effort` per Agent call) | Codex (`-m`, `model_reasoning_effort`) |
| --- | --- | --- | --- |
| light | lookups, renames, mechanical edits | `sonnet`, `low` | `gpt-6-luna`, `low` |
| standard | implementation, fix-ups | `sonnet`, unset | `gpt-6.1-sol`, `medium` |
| deep | hard debugging only | no override | `gpt-6-astra`, `high` |

The spec writer, reviewer and security-invariant parts inherit Claude's main model. The reviewer uses `high` effort, overridden with `medium` for refactor, typo, test-only and docs changes and the light path. Codex model names were recorded on 2026-11-02; refresh them from `~/.codex/models_cache.json` in section 4 of `skills/frantic/SKILL.md`. Every CLI helper passes its model explicitly. Never use `ultra`: it delegates to its own agents, breaking the helper's no-subagents rule.

The Codex main-thread port waits for a live spawn test before using model tiers. It currently sets `low` reasoning effort for lookups and mechanical edits, the default for implementation, and `high` in the reviewer agent file.

### Safety and reports

Editing helpers use only `-s workspace-write`; read-only scouts use `-s read-only`. An outside-workspace write under the home folder was denied in testing, and escalation failed immediately because exec mode cannot ask for command approval. OS temp writes worked. Never use `--approve-for-me`, any `--dangerously-*` flag, `-s danger-full-access` or `--add-dir` to widen writes; give parts needing broader writes to Claude. A run outside a git repo needs `--skip-git-repo-check`.

The main thread reads the `-o` report, grepping the JSONL only for `thread_id`; on a nonzero exit it also reads the last roughly 20 stderr lines. Codex cannot receive messages, and TaskStop doesn't stop it on Windows: let the run finish, then use `codex exec resume` with the correction. If harmful work must stop, ask the user to end `codex.exe` in an elevated Task Manager. Exit 0 can accompany a denied write; hand denied parts to Claude without widening permissions.

### What's unverified

The reference's Codex checks used codex-cli 0.164.0-alpha on Windows on 2026-11-02. These remain unverified or were not re-checked:

- Extension binary locations on other platforms, the logged-out login-status exit code, and the error text when an account lacks a requested model.
- Whether `-o` writes the report under `read-only`, and the convention that Codex loads AGENTS.md rather than CLAUDE.md. Briefs explicitly request CLAUDE.md when it holds the repo's rules.
- Whether `timeout` stops a Codex run on Windows (TaskStop doesn't; see reference.md), and whether resume preserves the working folder and sandbox through the documented overrides. Check git status against the assigned files afterwards.

The sandbox observations above are test results, not guarantees. For exact commands, model refresh steps and failure handling, see [Codex helpers in reference.md](skills/frantic/reference.md#codex-helpers).

## When it's worth it

- Tasks with two or more parts touching separate files (route plus UI plus tests, a migration plus its callers).
- Longer work where you want to keep talking to Claude while it runs.
- Projects where you want behaviour written down as testable rules that a later reader can check.
- Small behaviour changes (one part, at most two files and two rules, no security rule, invariant or protected path), through the [light path](#the-frantic-skill): the usual Codex check, a ledger of the baseline, the part's Helpers line and your decisions, a `low`-effort writer only when a rule changes or the area has no spec, one implementer (Codex when available), the suite and spec check, a local commit and a `medium`-effort review.

### When it isn't

- Trivial edits (a typo, a doc line, a one-line fix restoring an existing rule): the main thread may edit directly and validate with a focused check.
- Tight token budgets. Frantic deliberately trades tokens for wall-clock time and a small main context. Each helper loads your CLAUDE.md files and re-reads the code it needs, so even the light path costs more than doing the work in the main thread, and a full run several times as much. See [Codex](#codex) for delegation under your Codex sign-in.
- Exploratory work where the target behaviour isn't known yet (prototyping, open-ended debugging). Explore with quick reads or a read-only scout, then bring frantic in once the behaviour can be stated as a rule.
- Repos without git. The baseline, rollback and review steps all rely on git.

## Prerequisites

- Claude Code, a recent version. Several features below have minimum versions; compare `claude --version` with the table.
- A git repo, and a feature branch for each task. The skill commits the frozen tree locally before review (see "Known limitations").
- Write access to your own `~/.claude` folder (skills, agents and CLAUDE.md). No admin, Python or Node needed for the install itself.
- On Windows, Git Bash if you want the skill to use the Monitor tool (the docs say Monitor is only available on Windows when Git Bash is installed).
- For the spec checker: Python 3.9 or later (standard library only); pytest to run its tests.
- Optional: the Codex CLI, signed in, and Git Bash on Windows for its Bash tool commands; see [Codex](#codex) for detection, policy and verification limits. The [self-improvement review](#the-self-improvement-review) also needs Python 3 for `frantic_metrics.py`.
- A project CLAUDE.md (or AGENTS.md) that lists your test commands (including how to run one test file), the lint/format checks to run before handing work back, and any invariants or security rules that must not be weakened. Helpers load CLAUDE.md automatically, so these apply to every helper without being repeated in each brief.

### Claude Code features it relies on

Checked against the docs at https://code.claude.com/docs in October 2026. Where a minimum version is given, it is the one the docs state.

| Feature | Used for | Status |
| --- | --- | --- |
| Agent frontmatter `name`, `description`, `effort`, `background` | The three agents; `effort: high` on the reviewer; `background: true` on all three | Confirmed (sub-agents) |
| Agent tool, built-in `Explore` agent | Scouting. Subagents spawned from the main conversation start in the background by default. Explore starts without your CLAUDE.md and can't be resumed. | Confirmed (sub-agents page) |
| Per-call `effort` on the Agent tool | `low` for lookups and small spec changes; it overrides the agent's `effort` field | Confirmed, v2.1.292+ |
| Per-call `model` on the Agent tool | `sonnet` for the light and standard tiers | In the Agent tool's schema (November 2026); not re-checked against the docs |
| SendMessage | Resuming a helper by agent ID with a correction or follow-up | Confirmed |
| TaskStop | Stopping a stuck Claude helper | Confirmed; does not stop Codex on Windows |
| ListAgents | One of the "is it stuck?" checks | Exists, but the docs tie it to cross-session messaging; it may not be available in your session. Verify for your version |
| Monitor | Waiting for CI or deploys without polling | Confirmed. Each watch has a deadline (5 min default, 30 max). Windows needs Git Bash |
| Background shell commands | Running the full test suite | Confirmed |
| `/tasks` | Seeing running helpers and shells (terminal and VS Code) | Confirmed |
| VS Code agent map | Clicking the "N agents" count in the prompt box | Confirmed, v2.1.269+ (`/tasks` in VS Code v2.1.277+) |
| `/btw` | Side questions that don't interrupt the turn | Confirmed |
| Ctrl+Enter | Sending queued messages now instead of waiting | Confirmed, v2.1.275+. In terminals that don't report extended keys, use Ctrl+X Ctrl+S |
| `${CLAUDE_SESSION_ID}`, `${CLAUDE_SKILL_DIR}` | Ledger file name; path to `reference.md` | Confirmed (skills page, string substitutions; `${CLAUDE_SKILL_DIR}` is the skill's own folder) |
| Skill discovery and frontmatter | `name` and `description` in SKILL.md | Confirmed. Only `description` is recommended; `name` defaults to the folder name |
| `/code-review` | Review step | Confirmed as a bundled skill |
| `/security-review` | Review step for security-sensitive changes | Confirmed as a built-in command Claude can reach through the Skill tool. The skill assumes it reviews commits, not uncommitted changes; verify for your version |
| `/rewind` | Not used for rollback | Confirmed: the docs say rewind usually doesn't restore subagent edits, so the skill uses git as the rollback |

Facts in `skills/frantic/reference.md` (worktree settings, `CLAUDE_CODE_EFFORT_LEVEL` overriding per-call effort, agent teams) come from the docs as of 2026-10 and weren't all re-checked for this README; its Codex facts come from the CLI's help and test runs, dated in that section. Verify for your version.

## Install

Install by hand: copy the skills and agents into `~/.claude` and append the rules to `~/.claude/CLAUDE.md`. It needs no admin and works under our managed settings. Steps 1-3 are required; steps 4-6 are per repo and optional; step 7 checks the result.

Get the files:

```sh
git clone <repo-url> frantic
```

The commands below assume you run them from the folder that contains the clone. `~` is your home folder (`$HOME` in PowerShell). Installed this way the skills are `/frantic` and `/task-list`, and the agents `spec-writer`, `implementer` and `reviewer`.

### 1. The skills and agents

Before copying, check whether `~/.claude/skills/frantic`, `~/.claude/skills/task-list` or `~/.claude/agents/{spec-writer,implementer,reviewer}.md` already exist. These commands may overwrite them; leave out any you want to keep and compare by hand. Generic agent names may clash. Reinstalling also overwrites the installed `frantic/learnings.md`: copy new entries back to this repo first.

User level (all your projects), macOS / Linux:

```sh
mkdir -p ~/.claude/skills ~/.claude/agents
cp -R frantic/skills/frantic frantic/skills/task-list ~/.claude/skills/
cp frantic/agents/*.md ~/.claude/agents/
```

User level, Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.claude\agents" | Out-Null
Copy-Item -Recurse frantic\skills\frantic, frantic\skills\task-list "$HOME\.claude\skills\"
Copy-Item frantic\agents\*.md "$HOME\.claude\agents\"
```

Project level (one repo, shared with everyone who clones it): copy the same folders into `<repo>/.claude/skills/` and `<repo>/.claude/agents/` instead, and commit them.

### 2. The user-level rules

Read `templates/CLAUDE.md.snippet`, then append it to `~/.claude/CLAUDE.md` (create the file if missing). This is how the always-on main-thread rules and the routing line that makes Claude load the `frantic` skill get into every session; without it the skill rarely triggers and nothing tells the main thread to delegate. Delete the last line and the comment above it unless you use a dashboard that reads the pending-decisions file, in which case fill in your watcher command.

On Windows PowerShell 5.1, don't append with `Add-Content` or `Set-Content` without checking the encoding; they can write the system code page. Pasting in an editor is the safe route.

Optional: the handoff after automatic compaction. A PostCompact hook wakes Claude after automatic compaction (idle or the context limit; matcher `auto` excludes `/compact`). It writes a checkpoint only if a Frantic ledger shows helpers running or work in progress; otherwise it does nothing without loading the skill. Copy `hooks/compaction-handoff.md` to `~/.claude/hooks/compaction-handoff.md` and merge this into `~/.claude/settings.json`, replacing `<home>` with your absolute home path using forward slashes (e.g. `C:/Users/you`):

```json
{
  "hooks": {
    "PostCompact": [
      {
        "matcher": "auto",
        "hooks": [
          {
            "type": "command",
            "command": "cat \"<home>/.claude/hooks/compaction-handoff.md\" >&2; exit 2",
            "asyncRewake": true
          }
        ]
      }
    ]
  }
}
```

`asyncRewake` runs the hook in the background; exit code 2 shows its stderr to Claude and wakes it even when the session is idle. The command needs `sh` (on Windows, Git Bash); whether it works under PowerShell isn't checked. With `allowManagedHooksOnly` in managed settings, user hooks are skipped (see [Plugin install](#plugin-install-not-available-under-our-managed-settings)), so the hook won't run; the rest of the install is unaffected.

### 3. The pending-decisions file

Create `~/.claude/pending-decisions.md` with one line, `# Pending decisions`. To use another path, change it in your CLAUDE.md; both skills read the path from there.

### 4. The project-level rules (per repo)

Copy `templates/AGENTS.md.snippet` into the repo's `AGENTS.md` or `CLAUDE.md` and fill in the placeholders (`<your test command>` and so on). If you use `AGENTS.md`, put `@AGENTS.md` on a line in `CLAUDE.md` so Claude Code imports it (whether your version also reads `AGENTS.md` without the import isn't checked here; verify for your version).

### 5. The spec templates (per repo)

Copy `templates/docs/specs/README.md` to `<repo>/docs/specs/README.md`. Use `example-area.md` as a model, then delete it: its references point to files your repo lacks. No upfront specs needed: the writer backfills the touched behaviour and its direct dependencies, listing the rest as not yet specified.

### 6. The spec checker (optional, per repo)

```sh
mkdir -p <repo>/scripts <repo>/tests
cp frantic/tools/check_specs.py <repo>/scripts/
cp frantic/tools/test_check_specs.py <repo>/tests/
```

`test_check_specs.py` looks for the checker next to itself, so after copying change its `SCRIPT` line to `SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_specs.py"`. Then add the pre-commit hook and the drift test under "Spec checker" below.

### 7. Check it loaded

The docs say Claude Code picks up added or edited skills under `~/.claude/skills/` or `.claude/skills/` within the current session, but a top-level skills directory created after startup needs `/reload-skills`. CLAUDE.md changes apply from the next session. Start a new session, type `/` and look for `frantic` and `task-list`. Give it a task with two or more parts touching separate files: the main session should load the `frantic` skill on its own and spawn `spec-writer`, then `implementer`, then `reviewer`.

### 8. The Codex-side port (optional)

`codex/` holds the `frantic` skill and its three agents adapted for Codex as the main thread (Codex's subagent mechanics, `apply_patch`, a per-project handoff under `~/.codex/frantic/`). It is kept in sync with the Claude kit by hand, so it can lag behind. Skip it if you only use Claude Code.

Before copying, check whether `~/.codex/skills/frantic` or `~/.codex/agents/frantic_*.toml` already exist. The commands below may overwrite them without asking. Leave out any you want to keep and compare them by hand. Copying also overwrites the installed `~/.codex/skills/frantic/learnings.md` and any entries added there; copy those entries aside first.

macOS / Linux:

```sh
mkdir -p ~/.codex/skills ~/.codex/agents
cp -R frantic/codex/skills/frantic ~/.codex/skills/
cp frantic/codex/agents/*.toml ~/.codex/agents/
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\.codex\skills", "$HOME\.codex\agents" | Out-Null
Copy-Item -Recurse frantic\codex\skills\frantic "$HOME\.codex\skills\"
Copy-Item frantic\codex\agents\*.toml "$HOME\.codex\agents\"
```

## Sharing it

There is nothing to publish. Push the repo and send colleagues the clone URL; each of them clones it and follows [Install](#install).

- **Private repos:** `git clone` uses the git sign-in already on your machine.
- **Releasing a change:** push it and tell colleagues to pull and copy the changed files again. When `templates/CLAUDE.md.snippet` changes, they update the matching block in their `~/.claude/CLAUDE.md` by hand.
- **Everyone who works in one repo:** commit the skills and agents under `<repo>/.claude/skills/` and `<repo>/.claude/agents/` (project level in step 1). Each person still adds the snippet to their own `~/.claude/CLAUDE.md`.

## The pieces in detail

### The frantic skill

**Triggers.** In practice it loads through the routing line (see "How the pieces fit") or when you type `/frantic`. Its description also matches when you ask it to orchestrate, delegate or parallelise work, or give it a task with two or more parts touching separate files (e.g. "add the API route, the UI form and tests"). It also triggers when you say you're off for the day, signing off or wrapping up, to write the handoff. To invoke it explicitly, type `/frantic` followed by the task.

**Small task.** One part, at most two files and two rules, with no security rule, invariant or protected path, takes the light path: a ledger of only the baseline (`Base`, `Stash` if any, `git status --short`), the Codex line, the part's Helpers line and your decisions; the usual Codex check, with the part going to Codex when available; a writer at `low` only for a rule change, a missing rule or an area with no spec (approval still applies); one implementer filling its code-map cells; main-thread suite, spec check and local commit; reviewer at `medium`, with the acceptance criteria and your asks in its brief; no interrogation or checkpoint. Trivial edits can stay in the main thread with a focused check.

**A run, step by step.** Example: "Add a `--dry-run` flag to the `sync` command that prints what would change, and show it on the web status page."

1. **Main thread.** Claude creates a scratchpad ledger with `Base: <full git rev-parse HEAD hash>`, `git status --short` and, if present, a `git stash create` hash for rollback of tracked pre-existing changes. Ledger updates piggyback on existing calls or phase boundaries; user decisions are recorded immediately, verbatim. Claude announces the dispatch and ends its turn, re-reading your messages before editing helpers start.
2. **Spec writer.** If your request has more than one reasonable reading leading to different rules or code, Claude asks you to clarify before briefing the writer or any helper. One background `spec-writer` updates `docs/specs/sync.md` (and, say, `web-status.md`) with numbered rules. It edits no code. For an unspecced area it backfills only touched behaviour and direct dependencies, listing the rest as unspecified and suspected bugs as open questions.
3. **Approval gate.** Because this is a new feature, Claude shows you the rule diff (each rule ID with one line) and the open questions, and waits for your yes. The gate also goes in the pending-decisions file. Bug fixes that restore an existing rule, refactors, typos and test-only changes skip the gate.
4. **Split.** Claude lists the parts and the files each edits. The CLI flag and the status page don't need each other's output, so they get separate helpers; a shared file (a changelog, a lockfile) gets exactly one owner.
5. **Background helpers.** All helpers start in one message, with routing and model tiers as in [Codex](#codex). Each brief has only the task: the goal, the spec rule IDs (the acceptance criteria), the files it may edit and a time budget. The agent definition adds the fixed rules: readable names, YAGNI, "no commit, push, stash, checkout or repo-wide formatters" and a report in under ~300 words.
6. **While they run.** Corrections reach Claude helpers through SendMessage; see [Codex](#codex) for CLI corrections. Stuck Claude helpers get a permission check, status ping, then TaskStop and a narrower respawn. After about 5 idle minutes, use a fresh, narrowly briefed Claude helper unless the work needs the owner's reasoning. This cache lifetime was observed, not documented. Progress appears in `/tasks` or the agent map.
7. **Integrate and freeze.** Claude checks status and the diff against ownership and runs project checks. A fresh spec writer (or eligible resume) fills only Code and Tests cells; rule changes return to the approval gate. With at most two rules and one implementer, that helper may fill those cells if briefed to do so. After the spec check, Claude commits only assigned files and specs locally on the feature branch; unrelated pre-existing changes stay out.
8. **Review.** The full suite runs alongside a `reviewer` over `git diff <Base>..HEAD`. It runs `/code-review`, adds `/security-review` for security-sensitive changes, checks every rule and triages findings. Relevant alternatives become questions for the implementer. Security rules name their CWE and attack-payload and benign-input cases; the reviewer checks those probes exist and ran.
9. **Interrogate.** Only relevant reviewer questions or design decisions contradicting a rule trigger one round, at most five questions per part. The implementer answers without editing code. Claude records keep, change or spec-gap verdicts. The light path skips this step.
10. **Fixes.** Findings and change verdicts go to the owner or a fresh helper with a regression test; findings contradicting your decisions are pushed back. At most one re-review, over `git diff <reviewed commit>..HEAD`, using the hash recorded before fixes.
11. **Report.** What changed, which files and rule IDs, test summary lines, review findings and how each was handled, and what still waits on you. No push, PR or merge unless you ask.
12. **Handoff.** Checkpoints follow helpers spawning (or apply at once if helpers are already running when the trigger first applies, e.g. after a mid-run kit update), all parts integrating, review finishing and user decisions. The compaction hook adds one only during an active run. At sign-off Claude checks progress, lets nearly finished helpers finish and stops the remaining Claude helpers; Codex runs follow the Windows handling in `skills/frantic/reference.md`, Codex helpers. It writes `~/.claude/projects/<project slug>/handoff.md`, under ~60 lines with no secrets, linking the ledger for owners, IDs and decisions; at sign-off it first preserves the ledger in `handoff-files/`. The next session reads the handoff, checks git and dates the file so it is not read twice.

`skills/frantic/reference.md` covers worktrees, scale-out, limits and Codex helpers; the skill reads it only when one comes up. `skills/frantic/self-review.md` holds the self-improvement review and is read only at sign-off.

### The self-improvement review

At sign-off, if the day had a frantic run with an incident (a new learnings entry, a failed or redone helper, a review that needed fixes, or a correction from you), Claude starts a Codex critic in the background; you needn't wait for it. Quiet days and days without Codex are skipped.

- **Input: a digest, not transcripts.** The day's handoffs, ledgers and learnings entries, the commit subjects of the repos touched, and the output of `skills/frantic/frantic_metrics.py` (numbers only). Raw transcripts would cost more and send other repos' content to OpenAI. A repo that opts out of Codex contributes nothing.
- **Output: at most three proposals** against the installed skill, reference, learnings and agent definitions, each citing the day's evidence and naming what it removes or replaces; a pure addition needs a measured cost. The critic runs read-only and writes no files.
- **One round of questions.** Claude resumes the critic's session once to ask why it proposes each, then gives each a keep or reject verdict with a one-line reason.
- **Your review.** Every proposal, including those Claude would reject, goes in the pending-decisions file as a yes/no item for your next session. A yes is implemented through the normal flow in this repo; then reinstall. If the session ends before the critic finishes, the handoff records its Codex session, and the next session finishes the review.

It is Claude-side only: the Codex port would need Claude as its critic, and that isn't built. Steps and commands: section 8 of `skills/frantic/SKILL.md` and `skills/frantic/self-review.md`.

### The agents

- **`spec-writer`** owns only `docs/specs/*.md` and edits no code. Its definition holds the spec location and format, backfilling, code-map fill-in, and the report (rules added or changed, open questions).
- **`implementer`** implements one part, and also does integration fix-ups. Its definition holds the spec-as-acceptance-criteria rule, readable names, YAGNI, file ownership, progress notes, shared-tree and test-state rules, and the report format.
- **`reviewer`** edits nothing. Its definition holds the review checks (`code-review` matched to risk, `security-review` where it matters, the spec rule by rule, readable names, triage) and sets `effort: high`.

All three set `background: true` and inherit the session's model unless overridden; see [Codex](#codex) for model tiers and which work goes to CLI helpers.

### The task-list skill

Say "task list", "what do you need from me" or "what's pending" (or type `/task-list`). Claude syncs the pending-decisions file with the conversation (adds asks that are missing, removes ones already done), then shows a numbered "Needs your input" list with one recommendation each, plus an FYI list. Answer by number, e.g. "1 yes, 3 skip".

Each line in the file looks like `- [<project>] Action in one sentence. Detail. Recommend: <option>.` If you use a dashboard that reads the file, yes/no items end with `{ask: yes-no <tag>}` so it can show buttons, and CLAUDE.md can name a watcher command that waits for the dashboard's answers. No dashboard is included; without one, leave that markup out and answer in chat.

Updates re-read the shared file and preserve other projects' lines byte for byte. Changed proposals replace their old lines with fresh tags, so old answers cannot approve new wording.

### The CLAUDE.md snippet

Main-thread rules for every session: trivial edits may be made directly; other work beyond ~3 quick reads goes to a background helper, with the skill loaded before editing helpers spawn. Forward corrections, read and relay conclusions, keep handoffs and pending decisions. Helpers ignore these orchestration rules; review commands run only in the reviewer.

`hooks/session-start.md` is the plugin-only equivalent: the plugin's SessionStart hook prints it in place of the snippet. The two files hold the same rules and must stay in sync. Both name each skill in its by-hand and plugin form (`frantic` or `frantic:frantic`, `task-list` or `frantic:task-list`), so either file works with either install. They differ only in the heading, the "unless CLAUDE.md names another" clause on the pending-decisions path (hook text only), and the optional dashboard line (snippet only). When you change one, change the other.

### The AGENTS.md snippet

Project conventions every helper loads: spec first; minimal changes and YAGNI without skimping on tests, security or reliability; regression tests that fail without the fix; search for every instance of a fixed pattern. Review commands run in the reviewer: `/code-review` at high for code (lower for typo, docs or test-only changes), plus `/security-review` where sensitive. Fill in test and check commands.

### Spec format

One file per component or feature area at `docs/specs/<area>.md`, describing how the code behaves now (not a history of requests). A request updates the affected specs rather than adding a file. Specs are committed with the code.

Sections: Purpose; Behaviour as numbered rules `<AREA>-<n>`, each testable; Interfaces; Errors and edge cases; Security and invariants (name the CLAUDE.md heading, don't copy it); Decisions (your wording and the date); Code map (rule -> `file:symbol` and the tests that pin it, or `manual: <reason>`); Open questions. `templates/docs/specs/README.md` has the exact format rules, and `templates/docs/specs/example-area.md` a worked example. A tiny one:

```markdown
## Behaviour

- **GREET-1** `greet <name>` prints `Hello, <name>!` and exits 0.
- **GREET-2** `greet` with no name prints `Hello, world!` and exits 0.

## Code map

| Rule | Code | Tests |
| --- | --- | --- |
| GREET-1 | `src/greet.py:greeting_for` | `tests/test_greet.py::test_greets_by_name` |
| GREET-2 | `src/greet.py:greeting_for` | `tests/test_greet.py::test_default_name` |
```

Rule IDs are never reused; if a rule is removed, leave its number out rather than renumbering.

### Spec checker

`tools/check_specs.py` is a reference lint available for any repo. It checks format, existing files and symbols, and named tests; it does not prove behaviour or test coverage. A symbol mentioned only in a comment or string passes; a missing `docs/specs/` passes silently. Standard library only, no network. Run from the project root after installing:

```sh
python scripts/check_specs.py            # working tree
python scripts/check_specs.py --staged   # the git index, as in a clean clone
```

What it enforces:

1. **Scope.** Every `docs/specs/*.md` except `README.md`, relative to the current working directory (the project root). It reads only those specs and the files their code maps cite. `--staged` exports the git index into a temporary directory (`git checkout-index --all --prefix=<temp dir>/`), checks that, and deletes it, so untracked, gitignored and unstaged files don't count.
2. **Rule definitions.** A rule is a column-0 line in the Behaviour section starting `- **<AREA>-<n>** ` (upper-case letters, a positive integer without leading zeros). Any other column-0 `- **` line there is a malformed definition. More than one Behaviour section, no Behaviour section, no rules, or an ID defined twice (in one file or across files) fails.
3. **Code map table.** Exactly one table under `## Code map` with the header `| Rule | Code | Tests |` and a separator row; each row has three cells and one rule ID. A defined rule with no row, a row for an undefined rule, or two rows for one rule fails.
4. **Code cell.** Backticked `path` or `path:symbol` refs (text in parentheses is ignored). The path must exist with exact case and no wildcards; a symbol must not be a line number (they drift) and must appear in the file as a whole identifier. Terraform addresses (`resource`, `data.`, `variable.`, `output.`, `module.`, `locals.`) are matched against their block openings.
5. **Tests cell.** `manual: <reason>`, or backticked `<path>::<test name>` refs for any language, with exact-case existing files. Python (a path ending in `.py` in any case) keeps `tests/<file>.py::<test>` / `tests/<file>.py::<TestClass>::<test>` and optional `[param]`, checked by syntax tree (helpers, nested functions and strings do not count). Other files only need the last `::`-separated name to appear: a whole identifier, or a verbatim substring for names such as `renders the card`. Comments count there.
6. **No placeholders.** "to be implemented" anywhere in a Code map fails.
7. **Output.** One line per problem, `<spec file>: <rule ID or ->: <problem>`, in file-name order then file order; exit 1 with problems, otherwise print nothing and exit 0.
8. **Wiring.** Run `--staged` from the pre-commit hook and a drift test from your suite (below). `tools/test_check_specs.py` has fixture-based unit tests for each failure kind and for `--staged`.

Pre-commit hook, `.git/hooks/pre-commit` (git runs hooks from the top of the working tree; on macOS/Linux make it executable with `chmod +x`):

```sh
#!/bin/sh
exec python scripts/check_specs.py --staged
```

Use `python3` or `py` if that's what your machine has. `.git/hooks/` isn't tracked by git, so every clone needs the hook added by hand; the drift test is the tracked safety net.

Drift test, e.g. `tests/test_specs.py`:

```python
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_specs_pass_the_spec_check():
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_specs.py")], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout
```

For example, `src/card.test.ts::renders the card` checks the file and name, without collecting or running the test.

## Customising

Fork the repo and edit your copy, then copy the changed files again; or edit your installed copies under `~/.claude` directly. Common changes:

- Model tiers and effort levels (see [Codex](#codex) and section 4 of `skills/frantic/SKILL.md`), and the reviewer's `effort` (frontmatter of `agents/reviewer.md`); the `code-review` level rule is in the reviewer's checks.
- Time budgets (section 4 of the skill) and the ~300-word report limit (the report section of each agent).
- The spec location and format (`agents/spec-writer.md`). Keep the spec README, the checker and the AGENTS.md lines in step.
- The readable-names examples (`agents/implementer.md` and `agents/reviewer.md`, and the Codex copies `codex/agents/frantic_implementer.toml` and `codex/agents/frantic_reviewer.toml`), to match your language's conventions.
- The handoff path and length (section 8 of the skill). If you change the path, change it in the CLAUDE.md snippet (and your `~/.claude/CLAUDE.md`) and in `hooks/session-start.md` too.
- The main-thread rules: `templates/CLAUDE.md.snippet`, kept in sync with its plugin-only twin `hooks/session-start.md` (see above).
- The pending-decisions path, in your CLAUDE.md.
- The `description` in a skill's or agent's frontmatter, if it triggers too often or not often enough.

Removing the spec writer or the approval gate changes the workflow's core guarantees; do it knowingly.

## Uninstall

1. Delete `~/.claude/skills/frantic/`, `~/.claude/skills/task-list/` and the three agent files under `~/.claude/agents/` (or the same under `.claude/` in a repo), and remove the "Staying Responsive" section from `~/.claude/CLAUDE.md`.
2. Remove the Frantic conventions from any project's AGENTS.md or CLAUDE.md.
3. Delete `handoff.md`, `handoff-<date>.md` and `handoff-files/` from the folders under `~/.claude/projects/`, and `~/.claude/pending-decisions.md`, if you no longer want them.
4. In a repo that used the checker, remove the pre-commit hook line, `scripts/check_specs.py` and its tests.
5. If you installed the Codex port, delete `~/.codex/skills/frantic/`, `~/.codex/agents/frantic_*.toml` and `~/.codex/frantic/` (the per-project handoffs).

Start a new session afterwards. Specs under `docs/specs/` stay in your repos; they are ordinary files.

## Known limitations

- **It commits locally without asking.** Before review the skill commits the frozen tree on the current feature branch (never the default branch, never pushed), because the review step needs commits. Start on a feature branch.
- **Helpers share your working tree.** No worktrees by default; file ownership and sequencing prevent conflicts. Don't edit the files a helper owns while it runs. Worktrees are covered in `reference.md`, and the skill asks before using them.
- **`/rewind` doesn't undo helper edits.** The docs say rewind usually doesn't restore subagent edits. Git is the rollback; the ledger records the baseline hash.
- **Queued messages arrive only between tool calls.** The skill keeps its own turns short so they land quickly, but a message sent while a long command runs waits for it.
- **Cost.** The full path uses a writer, implementer and reviewer, more for multiple parts. The light path skips the writer unless a rule changes or the area has no spec, and gives its one part to Codex when available; trivial edits can stay in the main thread.
- **Concurrency.** 20 concurrent subagents per session by default (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`); the skill waits rather than retrying when it hits the limit.
- **Permission prompts from background helpers** surface in your main session and hold that helper until you answer. Protected paths (`.claude/`, `.git`, `.vscode`, `.husky`) usually prompt.
- **Old helper IDs** may not be resumable in a fresh session, which is why the handoff records what a new helper would need.
- **No browser.** For UI changes the helpers can't click through your app unless you give them a tool that can; ask for manual reproduction steps.
- **The spec checker checks references, not behaviour.** Python test names get syntax-tree checks; other languages get file and name checks. Missing specs pass.
- **Codex helpers can't be messaged mid-run.** See [Codex](#codex) for corrections, sandbox limits and model refreshes.
- **Custom agents don't get the built-in `general-purpose` prompt.** A custom agent's system prompt is its definition body plus environment details, so the three definitions carry everything the role needs.

## Plugin install (not available under our managed settings)

The repo is also packaged as a Claude Code plugin: `.claude-plugin/marketplace.json` makes it its own marketplace, and the plugin adds a SessionStart hook (`hooks/hooks.json`) that prints `hooks/session-start.md` into every session in place of the CLAUDE.md snippet. Under our managed settings this route doesn't work:

- **The marketplace is blocked.** `strictKnownMarketplaces` is an allowlist of the marketplace sources users can add and install from ([settings reference](https://code.claude.com/docs/en/settings-reference#strictknownmarketplaces)), so `claude plugin marketplace add` for this repo fails with "Marketplace source '...' is blocked by enterprise policy. Allowed sources: ...".
- **Plugin hooks are skipped.** With `allowManagedHooksOnly` set, Claude Code skips user, project, local and plugin hooks; the only exception is hooks from plugins force-enabled in managed `enabledPlugins` ([hooks reference, "Hook locations"](https://code.claude.com/docs/en/hooks#hook-locations)). A plugin loaded anyway (for one session with `claude --plugin-dir <path-to-clone>`, which still loads its skills and agents under that policy) gets neither the main-thread rules nor the routing line. To confirm, start a session with `claude --debug-file <path>` (it turns on debug logging) and look in that file for "Skipping plugin hooks - allowManagedHooksOnly is enabled and no managed plugins".

It only works where an admin adds this repo to the allowed marketplace sources (`strictKnownMarketplaces`) and force-enables `frantic@frantic` in managed `enabledPlugins`. Force-enabled plugins are exempt from `allowManagedHooksOnly`, so the hook runs too. (The docs exclude plugins with a `command` source from that exemption; this plugin's source is `"./"` in a git marketplace, not a `command` source.)

### Commands

From your shell (Claude Code v2.1.292 or later for the one-command form):

```sh
claude plugin install frantic --marketplace <repo-url>
```

Or in two steps, from your shell or as `/plugin ...` inside a session:

```sh
claude plugin marketplace add <repo-url>
claude plugin install frantic@frantic
```

`<repo-url>` is this repo's full clone URL with `https://` (or `git@host:path` for SSH); on GitHub, `owner/repo` also works, but for any other host send the full URL. A private repo clones with the git credentials already on your machine (a credential helper for HTTPS, or an SSH key that needs no passphrase prompt); Claude Code runs `git` with prompts turned off. If `marketplace add` fails with an authentication error, run `git clone <repo-url>` once in a terminal so your credential helper stores a sign-in, then try again. The install defaults to user scope (every project); pass `--scope project` to enable it for a repo's collaborators. For everyone in one repo, run `claude plugin marketplace add <repo-url> --scope project` there once and commit the `.claude/settings.json` it writes; each teammate who trusts the folder then has the marketplace registered and still installs the plugin themselves.

With the plugin, the hook replaces step 2 of [Install](#install); still create the pending-decisions file (step 3; the task-list skill also creates it when missing) and, if you use a dashboard, add the snippet's last line to `~/.claude/CLAUDE.md`. Steps 4-6 are the same. Don't also install by hand: if both are present, disable one (`claude plugin disable frantic@frantic`) so each skill and agent loads under one name.

Plugin installs from your shell load in the next session, or after `/reload-plugins`. Plugin names are namespaced: the skills are `/frantic:frantic` and `/frantic:task-list`, the agents `frantic:spec-writer`, `frantic:implementer` and `frantic:reviewer`. Type `/` and look for `frantic:frantic` and `frantic:task-list`; `claude plugin details frantic` lists the skills, agents and hook.

Releasing a change: the plugin pins `version` in `.claude-plugin/plugin.json`, so users stay on that version until it changes; bump it with every change you publish. Auto-update is off by default for marketplaces like this one; users run `claude plugin update frantic@frantic` or turn auto-update on in `/plugin`.

Uninstall: `claude plugin uninstall frantic@frantic`, then `claude plugin marketplace remove frantic` (removing the marketplace also uninstalls its plugins).

How the hook works: on every session start (new, resumed, after `/clear` or compaction) it runs `cat` on `hooks/session-start.md`, and Claude Code adds the output to the main conversation's context. Helpers shouldn't get it: SessionStart is a session event and subagents have their own SubagentStart event (not stated outright in the docs; verify for your version). The hook needs `cat` on your shell path: on macOS and Linux Claude Code runs hook commands with `sh`; on Windows with Git Bash, or PowerShell (where `cat` is an alias for `Get-Content`) when Git Bash isn't installed.

Sources: [Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces), [Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md).

Claude Code features this route relies on, checked as in [Prerequisites](#claude-code-features-it-relies-on):

| Feature | Used for | Status |
| --- | --- | --- |
| Plugins: `.claude-plugin/plugin.json`, default `skills/`, `agents/`, `hooks/hooks.json` folders | Packaging | Confirmed (plugin manifest reference, plugin components). The minimum version for plugins as a whole isn't stated there; verify for your version |
| Marketplace from a git URL on any host, plugin source `"./"` | Installing from this repo | Confirmed (marketplace reference, install plugins). URLs containing `/_git/` (Azure DevOps) or ending in `.git` are read as git sources. Private repos need a git credential helper; Claude Code never prompts |
| `claude plugin install <name> --marketplace <source>` | One-command install | Confirmed, v2.1.292+ |
| SessionStart hook, plain stdout added to Claude's context | The always-on rules | Confirmed (hooks reference). Output is capped at 10,000 characters; the rules are well under |
| Hook shell: `sh`, Git Bash, or PowerShell without Git Bash; `${CLAUDE_PLUGIN_ROOT}` | Running `cat` on the rules file | Confirmed (hooks reference, plugin manifest reference). That PowerShell's `cat` alias reads the file isn't stated in the Claude Code docs; it's standard PowerShell, but verify on a Windows machine without Git Bash |
| Plugin namespacing: skills `/<plugin>:<skill>`, agents `<plugin>:<name>` | `frantic:frantic`, `frantic:task-list`, `frantic:implementer` and so on | Confirmed (skills, plugin components). Whether the bare `/frantic` also resolves to a plugin skill isn't stated; this kit always uses the full name |
| Plugin agents | The three agents | Confirmed (plugin components). Plugin agents ignore `permissionMode`, `hooks` and `mcpServers`; this kit sets none |
