# Frantic

Frantic is a kit for delegating coding work in Claude Code: three helper agents, two skills and user-level rules, with optional spec templates and a reference checker. It keeps the main conversation available while helpers implement specified behaviour and return reviewed changes. It also supports [Codex](#codex) helpers and a separate Codex main-thread port.

Install by copying files into your configuration folders. The repo also ships as a Claude Code plugin, subject to [managed-settings restrictions](#plugin-install-not-available-under-our-managed-settings).

License: TBD.

## The workflow

You describe the change; Frantic plans it, farms it out and brings it back reviewed, while the main conversation stays free for you to keep talking. Accuracy comes first, ahead of speed and token cost.

- **You decide the behaviour.** Before any code, a spec writer turns your request into numbered rules. Anything users or security would notice waits for your yes, and a vague request comes back as a question instead of a guess.
- **Parallel work without collisions.** The change is split into parts that run in the background, and every file has one owner, so helpers never overwrite each other. You can add or correct instructions mid-run.
- **Codex does the grunt work.** When the Codex CLI is available, implementation and mechanical edits go to Codex; Claude keeps the spec, the review and the final check.
- **Reviewed before it reaches you.** The finished change is committed locally and checked against the spec, with the full test suite run on the same snapshot. A security fix counts as done only when tests with real attack payloads pass.
- **Nothing lost if the session ends.** Progress is checkpointed during a run, and an end-of-day handoff lets the next session pick up where you left off.
- **Decisions don't get buried.** Everything waiting on you goes to one pending-decisions list, which the task-list skill shows on request.

How each step works is in [The pieces in detail](#the-pieces-in-detail) below and in [SKILL.md](skills/frantic/SKILL.md) ([Codex version](codex/skills/frantic/SKILL.md)).

## The pieces

| Piece | Source | Purpose |
| --- | --- | --- |
| User-level rules | [CLAUDE.md snippet](templates/CLAUDE.md.snippet) | Always-on routing, responsiveness, handoffs and pending decisions |
| Helper agents | [agents/](agents/) | Spec writer, implementer and reviewer role rules |
| Frantic skill | [skills/frantic/](skills/frantic/) | Delegation, integration, review and recovery |
| Task-list skill | [skills/task-list/](skills/task-list/) | Show pending decisions and apply answers |
| Project rules | [AGENTS.md snippet](templates/AGENTS.md.snippet) | Specs, testing and review conventions |
| Spec templates | [templates/docs/specs/](templates/docs/specs/) | Format and worked example |
| Spec checker | [tools/check_specs.py](tools/check_specs.py) | Lint code-map references |
| Hooks | [hooks/](hooks/) | Plugin session rules and optional compaction checkpoint |
| Codex port | [codex/](codex/) | Skill and native agent definitions for Codex |

## How the pieces fit

The CLAUDE.md snippet supplies the routing instruction to load Frantic before spawning editing helpers. The skill holds the longer procedure so it need not load in every conversation. Agent definitions hold fixed role rules; briefs carry the task, acceptance criteria, ownership and budget. Helpers ignore the main-thread orchestration rules.

The project snippets and checker are optional additions to individual repos. They make spec and validation conventions available outside Frantic too.

To invoke the by-hand installation explicitly, type `/frantic` followed by the task. If a session delegates without loading the skill, use that command or remind it of the routing rule. These are model instructions, not mechanical enforcement.

## Codex

### Two ways to use it

With Claude leading, the skill checks once per session for `codex` on PATH, then the newest OpenAI VS Code extension's binary. It requires `codex login status` to exit 0 and print `Logged in`. A repo can opt out in CLAUDE.md or AGENTS.md; otherwise usable Codex receives implementation, mechanical edits, integration fix-ups and read-only scouting. Without it, Claude handles those parts.

Claude keeps specification, approval, coordination, integration, review and final validation. Parts touching project security rules or invariants, protected paths, files outside the repo, or Claude-only tools stay with Claude. Delegation sends repo contents to OpenAI under your Codex sign-in.

For Codex as the main thread, follow [install step 8](#8-the-codex-side-port-optional). Its native helpers inherit sandbox and approval settings. Its turn stays open while results are pending; follow-up messages steer the work. See the [port's runtime differences](codex/skills/frantic/SKILL.md).

### Model tiers

The Claude-led kit maps light work, standard implementation and deep debugging to model/effort tiers in [SKILL.md section 4](skills/frantic/SKILL.md#4-spawn). The spec writer, reviewer and security-invariant parts inherit the main model. The reviewer normally uses high effort, with medium for the documented lower-risk cases.

Every CLI helper passes its model explicitly. The recorded Codex names are dated 2026-11-02; refresh them using the [reference instructions](skills/frantic/reference.md#codex-helpers). The native Codex port keeps the inherited model because spawn overrides remain unverified. Never use `ultra` for CLI helpers: the reference records that it delegates further, violating their no-subagents rule.

### Safety and reports

Editing CLI helpers use `workspace-write`; scouts use `read-only`. Do not widen permissions with `--approve-for-me`, `--dangerously-*`, `danger-full-access` or `--add-dir`. Inside `codex exec`, a denied write outside assigned files or a denied command the part does not need is a scope violation: tell the user; no hand-off, no retry, never escalate. Inside `codex exec`, denial for an assigned file the sandbox cannot reach or a command the part needs is a capability limit: hand the part to a Claude implementer; never rerun Codex with wider permissions. This includes "command execution approval is not supported in exec mode" for a needed command. A Claude Code permission prompt refused by the user or auto mode is a refusal: never retry or re-dispatch; tell the user.

Read the `-o` report, the JSONL `thread_id` match, and, on nonzero exit, the last roughly 20 stderr lines. Exit 0 can still accompany a denied write.

The CLI run's `timeout` budget is its stop, including time to report. On Windows, TaskStop ends only the shell and leaves Codex running. Git Bash timeout stopped Codex and its child command in the 2026-11-05 test; expiry can leave partial edits and no report. Wait for exit before resuming with corrections and check those edits. An earlier emergency stop requires the user to end that run's `codex.exe` in elevated Task Manager. Commands and evidence are in [reference.md](skills/frantic/reference.md#codex-helpers).

### What's unverified

The reference records Windows tests with codex-cli 0.164.0-alpha and the later timeout test. Re-check after upgrades. Outstanding checks include binary locations on other platforms, logged-out status, unavailable-model errors, report writing under `read-only`, and resume folder/sandbox overrides. Native custom-agent loading and effort overrides also vary by version; briefs explicitly tell helpers to read their role file.

## When it's worth it

Use Frantic for independent parts touching separate files, longer work you want to steer, or changes needing durable behaviour rules. Small tasks use the checkpointed [light path in section 3](skills/frantic/SKILL.md#3-spec-then-split).

### When it isn't

Trivial edits can stay in the main thread with a focused check. Explore unclear target behaviour before starting implementation. Frantic costs more tokens than a single thread, and its baseline and review workflow requires git.

## Prerequisites

- Recent Claude Code, a git repo and a feature branch. Review includes local commits without a separate ask; pushing, PRs and merging require a request.
- Write access to your configuration folders. Copying the kit needs no admin, Python or Node.
- Project CLAUDE.md or AGENTS.md with full-suite and single-file test commands, lint/format checks, invariants and security rules.
- Python 3.9+ for the standard-library spec checker; pytest for its tests. The Claude-side metrics script also needs Python 3.
- Git Bash on Windows for the documented Codex CLI commands and Monitor. Optional CLI helpers need Codex signed in; the native port needs the review skill described in step 8.

### Claude Code features it relies on

The kit uses background agents and shell commands, SendMessage, TaskStop, per-call model/effort, skill discovery, `/code-review`, and `/security-review` for sensitive changes. `/tasks` shows running work. Monitor is optional; its documented Windows setup needs Git Bash.

The earlier installation checks recorded per-call effort and the one-command plugin install at v2.1.292+. Treat those as version notes, not guarantees for every client. See [reference.md](skills/frantic/reference.md) for recorded limits and environment overrides, and check your installed version if a tool or setting differs.

## Install

Steps 1-3 install the Claude kit; 4-6 add optional project conventions; 7 verifies it. Step 8 installs the separate Codex port.

```sh
git clone <repo-url> frantic
```

Run the copy commands from the folder containing the clone. `~` means your home folder (`$HOME` in PowerShell). By-hand names are `/frantic`, `/task-list`, `spec-writer`, `implementer` and `reviewer`.

### 1. The skills and agents

Check for existing destination folders and agent files before copying; these commands may overwrite them, and generic agent names may clash. Compare custom copies by hand. Preserve new entries in the installed `frantic/learnings.md` before reinstalling.

macOS / Linux:

```sh
mkdir -p ~/.claude/skills ~/.claude/agents
cp -R frantic/skills/frantic frantic/skills/task-list ~/.claude/skills/
cp frantic/agents/*.md ~/.claude/agents/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills", "$HOME\.claude\agents" | Out-Null
Copy-Item -Recurse frantic\skills\frantic, frantic\skills\task-list "$HOME\.claude\skills\"
Copy-Item frantic\agents\*.md "$HOME\.claude\agents\"
```

For a shared project installation, copy those folders into `<repo>/.claude/skills/` and `<repo>/.claude/agents/` instead and commit them.

On update, pull this repo, preserve local learnings/customisations, and copy the changed files again. Also update the user-level block in step 2: copying skills and agents does not update CLAUDE.md.

### 2. The user-level rules

For a first install, read [templates/CLAUDE.md.snippet](templates/CLAUDE.md.snippet) and append it to `~/.claude/CLAUDE.md`, creating the file if needed. This supplies the always-on rules and routing line.

For an existing install, replace the old Frantic block headed `## Staying Responsive (main thread only, helpers ignore it)` with the current snippet. Replace through the end of that block, preserving unrelated sections. Do not append a duplicate. Reapply your pending-decisions path and dashboard watcher customisations. The updated block includes repo-pinned git commands and frozen-commit evidence for disputed findings.

Delete the optional dashboard comment and last bullet unless you use a dashboard; otherwise fill in its watcher command. In PowerShell 5.1, paste with an editor or explicitly preserve encoding: unchecked `Add-Content`/`Set-Content` can write the system code page. Start a new session after changing CLAUDE.md.

Optional compaction checkpoint: copy `hooks/compaction-handoff.md` to `~/.claude/hooks/compaction-handoff.md` (create the directory), and merge this into `~/.claude/settings.json`. Replace `<home>` with your absolute home path using forward slashes, such as `C:/Users/you`:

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

The hook requests a checkpoint only when a ledger shows unfinished work. Its `auto` matcher excludes manual `/compact`; the command needs `sh`/Git Bash. With managed `allowManagedHooksOnly`, user hooks are skipped, so this trigger may never fire. Helpers-running checkpoints are the primary recovery mechanism, including light tasks; see [section 8](skills/frantic/SKILL.md#8-handoff-end-of-day-and-after-compaction).

### 3. The pending-decisions file

Create `~/.claude/pending-decisions.md` containing `# Pending decisions`. To use another path, change it in CLAUDE.md; both skills read that setting.

### 4. The project-level rules (per repo)

Copy [templates/AGENTS.md.snippet](templates/AGENTS.md.snippet) into the project's AGENTS.md or CLAUDE.md and fill in test/check placeholders and project-specific security areas. If using AGENTS.md, put `@AGENTS.md` in CLAUDE.md so Claude imports it. Direct AGENTS.md loading without that import was not verified here. Keep the optional worktree restriction only if it applies, filling in its setup placeholder.

### 5. The spec templates (per repo)

Copy `templates/docs/specs/README.md` to `<repo>/docs/specs/README.md`. Use `example-area.md` as a model, then delete the example: its references point to files your repo lacks. No upfront specification of the whole repo is needed; writers backfill touched behaviour and direct dependencies.

### 6. The spec checker (optional, per repo)

```sh
mkdir -p <repo>/scripts <repo>/tests
cp frantic/tools/check_specs.py <repo>/scripts/
cp frantic/tools/test_check_specs.py <repo>/tests/
```

The test file expects the checker beside it. After copying, change its `SCRIPT` line to:

```python
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_specs.py"
```

Add the pre-commit hook and drift test under [Spec checker](#spec-checker).

### 7. Check it loaded

Start a new session, type `/`, and look for `frantic` and `task-list`. If the top-level skills directory was created after startup, use `/reload-skills`; CLAUDE.md changes still need a new session. Give it a nontrivial feature request: it should load Frantic and use the spec writer, implementer and reviewer as applicable.

### 8. The Codex-side port (optional)

The port uses native Codex agents and handoffs under `~/.codex/frantic/`. It is maintained separately from the Claude kit. Check for existing `~/.codex/skills/frantic` and `~/.codex/agents/frantic_*.toml`; compare customisations and preserve installed learnings before overwriting.

macOS / Linux:

```sh
mkdir -p ~/.codex/skills ~/.codex/agents
cp -R frantic/codex/skills/frantic ~/.codex/skills/
cp frantic/codex/agents/*.toml ~/.codex/agents/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.codex\skills", "$HOME\.codex\agents" | Out-Null
Copy-Item -Recurse frantic\codex\skills\frantic "$HOME\.codex\skills\"
Copy-Item frantic\codex\agents\*.toml "$HOME\.codex\agents\"
```

The Codex reviewer requires the `$review-agent` skill. It is not bundled in this repo: install or enable it in your Codex environment and verify it is available before a run. If absent, the reviewer stops with `review skill missing`; the main thread tells the user why review did not run and reports the run unreviewed. See [the reviewer definition](codex/agents/frantic_reviewer.toml).

Confirm Frantic and all three custom agents are available in your Codex session. Some versions ignore custom agent files at spawn, so the port also tells each helper to read its role file. Setup details and limits are in [the port reference](codex/skills/frantic/references/limits.md).

## Sharing it

Share the clone URL; colleagues follow Install. Private clones use their existing git sign-in. For updates, pull and repeat the relevant copy steps, including replacing the CLAUDE.md block in step 2. Project-level skills and agents can be committed, but each user still needs the user-level rules.

## The pieces in detail

### The frantic skill

The skill covers spec approval, ownership, helpers, freeze, review and handoff; follow [sections 1-8](skills/frantic/SKILL.md#1-main-thread) for the lifecycle. The [light path](skills/frantic/SKILL.md#3-spec-then-split) retains checks, frozen review and checkpoints. Worktrees, CLI commands and platform limits live in [reference.md](skills/frantic/reference.md).

Handoffs and learnings use the session's start-folder project folder. If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. When the pinned repo differs, also copy the handoff into the repo's project folder. In both copies, record `Twin: <other handoff's full path>` on its own line. At session start, read the local handoff and check state with `git -C <pinned repo> status --short` and `git -C <pinned repo> branch --show-current`, using the repo path the handoff names, or the start folder if none. Then rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) so neither remains live. The Codex port follows the same procedure under `~/.codex/frantic/`.

### The self-improvement review

At sign-off after at least two distinct incidents that day, the Claude-led kit can start a Codex critic. It proposes at most three evidence-based changes; Claude questions it once and keeps or rejects each. Only kept proposals get yes/no questions; rejected ones are FYI with reasons. The [full procedure](skills/frantic/self-review.md) includes live repo opt-out checks: an opted-out, missing or unreadable repo in the digest scope skips the review. No usable Codex also skips it.

The digest contains handoffs, ledgers, dated learnings, commit subjects and content-free metrics. Metrics read transcripts locally but print no message/tool content. The [Codex port has its own native critic procedure](codex/skills/frantic/references/limits.md#self-improvement-review), without Claude transcript metrics.

To inspect metrics:

```sh
python -I skills/frantic/frantic_metrics.py <project-folder> --date YYYY-MM-DD --codex-home <codex-home>
```

The date defaults to local today; Codex home defaults to `~/.codex`. Claude stages have weighted shares; the `codex helpers` stage reports linked runs' raw tokens separately. The `unlinked codex` totals cell reports exec-run counts and raw tokens, with `-` in session columns, excluding runs linked from other project folders and non-exec sessions. Wall-clock minutes and rework rows (`failed or stopped helpers`, `respawned parts`) include linked Codex work. Unfinished turns count as failed/stopped even if still running; completed-but-denied work can be missed. Wall-clock includes idle time. Exact linking, token fields and limits are in [the metrics spec](docs/specs/frantic-metrics.md).

### The agents

The [spec writer](agents/spec-writer.md) owns specs, the [implementer](agents/implementer.md) owns its assigned files, and the [reviewer](agents/reviewer.md) reads and tests the frozen commit. Role definitions carry naming, ownership, validation and report rules. Claude review uses `code-review` and, where needed, `security-review`; native Codex review uses the dependency in install step 8.

### The task-list skill

Say "task list", "what do you need from me", or `/task-list` to synchronise pending decisions and show numbered asks with recommendations and FYIs. Answer by number. File lines use `- [<project>] ...`; updates preserve other projects' lines. Optional dashboard yes/no items use `{ask: yes-no <tag>}` with fresh tags for changed proposals. No dashboard is included; without one, answer in chat. See [the skill](skills/task-list/SKILL.md).

### The CLAUDE.md snippet

The [snippet](templates/CLAUDE.md.snippet) supplies always-on main-thread rules. [hooks/session-start.md](hooks/session-start.md) is its plugin equivalent; keep both aligned when customising. The hook permits a CLAUDE.md override for the pending-decisions path; the snippet also has the optional dashboard line. Update installed blocks using [step 2](#2-the-user-level-rules).

### The AGENTS.md snippet

The [project snippet](templates/AGENTS.md.snippet) covers spec-first work, YAGNI, regression tests that fail without the fix, searching for repeated defects and reviewer commands. Fill in your own test commands and security areas.

### Spec format

Specs live in `docs/specs/<area>.md`, with stable numbered rules and a Code map linking each rule to code and tests. The [template README](templates/docs/specs/README.md) defines the sections and syntax; [example-area.md](templates/docs/specs/example-area.md) shows them. Retired rule IDs are never reused.

Briefs bind cited specs and generated test-case files by content hash using `git -C <repo> hash-object <file>`. Approved spec edits remain uncommitted until freeze. Implementers verify hashes before starting and reporting; on the fast or light path, run the before-reporting hash check first, then fill authorised code-map cells as the last edit. Report the checked hashes and that the cells were filled afterwards; the post-fill spec hash differs by design. Refresh derived cases after spec edits. See [section 4](skills/frantic/SKILL.md#4-spawn).

### Spec checker

The checker validates references and format, not behaviour or coverage. It uses the standard library, makes no network calls and never executes cited files. After installation, run from the project root:

```sh
python scripts/check_specs.py
python scripts/check_specs.py --staged
```

1. **Scope.** Check `docs/specs/*.md` except README.md. `--staged` checks a temporary git-index export and removes it afterwards; untracked, ignored and unstaged files do not count.
2. **Rule definitions.** Behaviour rules use column-0 `- **<AREA>-<n>** ` definitions. Missing, malformed or duplicate definitions fail.
3. **Code map.** One table with `Rule`, `Code` and `Tests` columns, exactly one row per rule.
4. **Code cells.** Backticked `path` or `path:symbol` refs must exist with exact case. Code symbols in comments/strings can pass; Terraform addresses get block checks. Paths must stay inside the project root, rejecting traversal, absolute paths and links/junctions escaping it (SPEC-12/14).
5. **Tests cells.** Backticked test refs or `manual: <reason>`. Python refs use `test_*.py` or `*_test.py` in any folder, with `::test_name` or `::TestClass::test_name` and optional `[parameters]`. Syntax-tree checks reject nested helpers and string mentions (SPEC-9). Non-Python final names need matching single/double/backtick quotes, or a whole identifier followed by optional spaces/tabs and `(`. Bare mentions fail; matching quoted/call forms in comments can pass (SPEC-10).
6. **No placeholders.** "to be implemented" anywhere in a Code map fails.
7. **Output.** Problems print to stdout and exit 1; a clean check exits 0. Missing `docs/specs/` prints `docs/specs not found; nothing to check.` to stderr and exits 0 (SPEC-11). An existing empty specs folder is silent. Index-export failure prints one stderr line, no traceback/git output, and exits 2 (SPEC-13); invalid arguments also exit 2.
8. **Wiring.** Install the pre-commit hook and tracked drift test below. The copied checker tests cover reference and staged-index behaviour.

See [spec-checker rules](docs/specs/spec-checker.md) for exact rules and compatibility examples, including non-Python definitions that now need parentheses or quoted names.

Pre-commit hook, `.git/hooks/pre-commit`:

```sh
#!/bin/sh
exec python scripts/check_specs.py --staged
```

Use `python3` or `py` if needed. On macOS/Linux, make it executable with `chmod +x .git/hooks/pre-commit`. Hooks are not tracked; install this in every clone. Add a tracked drift test, for example `tests/test_specs.py`:

```python
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_specs_pass_the_spec_check():
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_specs.py")],
        cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr
```

## Customising

Edit your clone and reinstall, preserving installed learnings. Model tiers and budgets live in SKILL.md; role rules in agent definitions; project conventions in the snippets. Keep Claude/Codex counterparts aligned. Spec-format changes also need matching templates and checker rules. Handoff-path changes need the skill, snippet, installed CLAUDE.md and session hook updated together.

## Uninstall

Remove the two installed Claude skill folders and three agent files, the Frantic CLAUDE.md block and project conventions. Remove the optional compaction hook file and its settings entry. Remove pending decisions and project handoff files only if no longer wanted. For checker installations, remove its pre-commit line, script and tests.

For Codex, remove `~/.codex/skills/frantic/`, `~/.codex/agents/frantic_*.toml` and unwanted `~/.codex/frantic/` handoffs. Start a new session. Specs remain ordinary project files.

## Known limitations

- Helpers share the editing tree; avoid editing their owned files. Review and full-suite tests instead use the frozen commit's detached worktree, with dependencies recreated there.
- Git supplies recovery; `/rewind` is not a reliable undo for helper edits. Old helper IDs may not resume in a new session, so checkpoints copy the ledger into durable `handoff-files/`.
- Permission prompts can hold background helpers. Mid-turn corrections wait for tool boundaries; CLI Codex cannot receive messages while running.
- Model instructions do not guarantee compliance. Custom agent loading, sandbox observations and tool availability need checking for your client; see the references.
- The checker proves neither behaviour nor coverage. Symbolic-link tests skip where the OS cannot create links; skipped attack tests do not validate a security fix.
- UI verification needs browser tooling or manual reproduction steps. The kit provides no browser or dashboard.

## Plugin install (not available under our managed settings)

The repo is its own marketplace through `.claude-plugin/marketplace.json`. The plugin's SessionStart hook loads the main-thread rules instead of the CLAUDE.md snippet.

Our managed settings block this route: `strictKnownMarketplaces` restricts marketplace sources, and `allowManagedHooksOnly` skips user/project/plugin hooks unless the plugin is force-enabled through managed `enabledPlugins`. An admin must allow this marketplace and force-enable `frantic@frantic` for its hooks to run. The documented exception excludes command-source plugins; this marketplace uses `"./"`.

For policy troubleshooting, see the [settings reference](https://code.claude.com/docs/en/settings-reference#strictknownmarketplaces) and [hook locations](https://code.claude.com/docs/en/hooks#hook-locations). Loading `claude --plugin-dir <path-to-clone>` may expose skills/agents while hooks remain skipped. Debug with `claude --debug-file <path>` and look for `Skipping plugin hooks - allowManagedHooksOnly is enabled and no managed plugins`.

### Commands

Where policy permits, from the shell (one-command form recorded for v2.1.292+):

```sh
claude plugin install frantic --marketplace <repo-url>
```

Or in two steps, also available as `/plugin ...` inside a session:

```sh
claude plugin marketplace add <repo-url>
claude plugin install frantic@frantic
```

Use the full HTTPS/SSH clone URL; GitHub also accepts `owner/repo`. Private clones need stored HTTPS credentials or an SSH key usable without a prompt. For authentication failures, run `git clone <repo-url>` in a terminal to establish credentials before retrying.

Installation defaults to user scope; pass `--scope project` for project enablement. To share marketplace registration, run `claude plugin marketplace add <repo-url> --scope project` in the repo and commit its `.claude/settings.json`; teammates who trust the folder still install the plugin themselves.

The plugin replaces install steps 1-2, including the compaction hook. Still create the pending-decisions file in step 3 and add the optional dashboard bullet to CLAUDE.md if used. Steps 4-6 remain the same. Avoid duplicate by-hand/plugin installations; disable the plugin with `claude plugin disable frantic@frantic` if keeping the by-hand copy.

Start a new session or run `/reload-plugins`. Names are `/frantic:frantic`, `/frantic:task-list` and `frantic:spec-writer`, `frantic:implementer`, `frantic:reviewer`. Check `/` and `claude plugin details frantic`. Hooks need `cat`: the documented shell choices are `sh`, Git Bash, or PowerShell without Git Bash; verify the latter locally.

For releases, bump `.claude-plugin/plugin.json`'s version. Users run `claude plugin update frantic@frantic` or enable marketplace auto-update in `/plugin`. Uninstall with `claude plugin uninstall frantic@frantic`, then `claude plugin marketplace remove frantic`.

Further setup: [Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces), [Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md).
