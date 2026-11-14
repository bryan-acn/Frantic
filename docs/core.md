# Frantic core: shared pieces and install

This page covers what the code, generic, housekeeping and task-list skills share: the pieces and how they fit, install and upgrade, the ledger, handoffs, learnings, the self-improvement review and metrics. Skill-specific detail is in [code.md](code.md), [generic.md](generic.md), [task-list.md](task-list.md) and [humanizer.md](humanizer.md).

## The pieces

| Piece | Source | Purpose |
| --- | --- | --- |
| User-level rules | [CLAUDE.md snippet](../templates/CLAUDE.md.snippet) | Always-on routing, responsiveness, handoffs and pending decisions |
| Helper agents | [agents/](../agents/) | Spec writer, implementer and reviewer role rules |
| Code skill | [skills/code/](../skills/code/) | Spec, delegation, integration, review and recovery for coding work |
| Housekeeping skill | [skills/housekeeping/](../skills/housekeeping/) | Checkpoints, sign-off, ledger format, handoffs, learnings and the self-improvement review |
| Generic skill | [skills/generic/](../skills/generic/) | Brief, delegation, sourced claims and verification for research and writing |
| Task-list skill | [skills/task-list/](../skills/task-list/) | Show pending decisions and apply answers |
| Humanizer skill | [skills/humanizer/](../skills/humanizer/) | Pinned, edited copy of blader/humanizer that the main-thread rules run last on prose written to a file or sent |
| Scripts | [tools/](../tools/) | Spec checker and metrics script; [tools/README.md](../tools/README.md) gives one usage line per script |
| Project rules | [AGENTS.md snippet](../templates/AGENTS.md.snippet) | Specs, testing and review conventions |
| Spec templates | [templates/docs/specs/](../templates/docs/specs/) | Format and worked example |
| Hooks | [hooks/](../hooks/) | Plugin session rules and optional compaction checkpoint |
| Codex port | [codex/](../codex/) | Code, generic, housekeeping and humanizer skills and native agent definitions for Codex |

## How the pieces fit

The CLAUDE.md snippet supplies the routing instruction: before spawning a helper for code, tests, specs or a code repo's docs, load code; for research, writing or editing documents, load generic; for a mixed task, start in generic and switch to code before any code is written. The skills hold the longer procedure so it need not load in every conversation. Agent definitions hold fixed role rules; briefs carry the task, acceptance criteria, ownership and budget. Helpers ignore the main-thread orchestration rules.

Code and generic keep their ledger format, handoffs, learnings and self-review in the housekeeping skill, read from `${CLAUDE_SKILL_DIR}/../housekeeping/`; generic also reads code's tiers and Codex mechanics from `../code/`. Install all three together. The Codex port reads `~/.codex/skills/housekeeping/` and `~/.codex/skills/code/` the same way. Both orchestrating skills check `tools/README.md` for a script before writing an ad-hoc command, and find it at `../../tools/` from their own folder.

The project snippets and checker are optional additions to individual repos. They make spec and validation conventions available outside Frantic too.

By-hand names are `/code`, `/generic`, `/housekeeping`, `/task-list`, `/humanizer`, `spec-writer`, `implementer` and `reviewer`. Plugin names are `/frantic:code`, `/frantic:generic`, `/frantic:housekeeping`, `/frantic:task-list`, `/frantic:humanizer` and `frantic:spec-writer`, `frantic:implementer`, `frantic:reviewer`. To invoke a skill explicitly, type its command followed by the task. If a session delegates without loading a skill, use that command or remind it of the routing rule. These are model instructions, not mechanical enforcement.

## Prerequisites

- Recent Claude Code. For the code skill, a git repo and a feature branch. Review includes local commits without a separate ask; pushing, PRs and merging require a request. The generic skill works in any folder, git or not.
- Write access to your configuration folders. Copying the kit needs no admin, Python or Node.
- For the code skill, a project CLAUDE.md or AGENTS.md with full-suite and single-file test commands, lint/format checks, invariants and security rules.
- Python 3.9+ for the standard-library spec checker; pytest for its tests. The metrics script in `tools/` also needs Python 3.
- Git Bash on Windows for the documented Codex CLI commands and Monitor. Optional CLI helpers need Codex signed in; the native port needs the review skill described in [The Codex-side port](#8-the-codex-side-port-optional).

### Claude Code features it relies on

The kit uses background agents and shell commands, SendMessage, TaskStop, per-call model/effort, skill discovery, `/code-review`, and `/security-review` for sensitive changes. `/tasks` shows running work. Monitor is optional; its documented Windows setup needs Git Bash.

The earlier installation checks recorded per-call effort and the one-command plugin install at v2.1.292+. Treat those as version notes, not guarantees for every client. See [reference.md](../skills/code/reference.md) for recorded limits and environment overrides, and check your installed version if a tool or setting differs.

## Install by hand

[install.md](install.md) is the install and upgrade guide: numbered steps, in sh and PowerShell, that your Claude or Codex session can read and follow for you. It detects what is installed, backs up everything it will touch, saves and merges your learnings, asks before deleting old folders or editing `~/.claude/CLAUDE.md`, and verifies the result. It never touches `~/.claude/projects/` or `~/.codex/frantic/`.

Sections 1-3 below install the Claude kit; 4-6 add optional project conventions for the code skill; 7 verifies it. Section 8 installs the separate Codex port. These numbers are not install.md's step numbers. `~` means your home folder (`$HOME` in PowerShell).

### 1. The skills, agents and tools

The skills `code`, `generic`, `housekeeping`, `task-list` and `humanizer` go in `~/.claude/skills/`, the three agent files in `~/.claude/agents/`, and the `tools/` scripts without their `test_*.py` files in `~/.claude/tools/`. Common agent names such as `implementer` may clash with agents you already have, so compare custom copies by hand. Preserve new entries in the installed `housekeeping/learnings.md` before reinstalling; install.md does this for you.

For a shared project installation, copy those folders into `<repo>/.claude/skills/`, `<repo>/.claude/agents/` and `<repo>/.claude/tools/` instead and commit them. The tools folder must sit beside the skills folder, because the skills look for it at `../../tools/`.

On update, pull this repo and rerun install.md. Copying skills and agents does not update CLAUDE.md, so install.md step 7 also replaces the user-level block.

Upgrading from the old `frantic` skill: it is now `code`, and its metrics script moved to `tools/`. install.md carries your entries from `~/.claude/skills/frantic/learnings.md` into `~/.claude/skills/housekeeping/learnings.md` and, with your yes, deletes the old folder. Project handoffs and project learnings under `~/.claude/projects/` stay where they are.

### 2. The user-level rules

The [CLAUDE.md snippet](../templates/CLAUDE.md.snippet) goes in `~/.claude/CLAUDE.md`, appended on a first install. On an existing install, it replaces the old Frantic block headed `## Staying Responsive (main thread only, helpers ignore it)` through the end of that block, keeping unrelated sections and without a duplicate. Reapply your pending-decisions path and dashboard watcher customisations. The updated block routes code work to the code skill and research or writing to the generic skill, and includes repo-pinned git commands and frozen-commit evidence for disputed findings. install.md shows you the diff before writing it.

Delete the optional dashboard comment and last bullet unless you use a dashboard; otherwise fill in its watcher command. In PowerShell 5.1, paste with an editor or explicitly preserve encoding: unchecked `Add-Content`/`Set-Content` can write the system code page. Start a new session after changing CLAUDE.md.

Optional compaction checkpoint, not covered by the guide: copy `hooks/compaction-handoff.md` to `~/.claude/hooks/compaction-handoff.md` (create the directory), and merge this into `~/.claude/settings.json`. Replace `<home>` with your absolute home path using forward slashes, such as `C:/Users/you`:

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

The hook requests a checkpoint only when a ledger shows unfinished work. Its `auto` matcher excludes manual `/compact`; the command needs `sh`/Git Bash. With managed `allowManagedHooksOnly`, user hooks are skipped, so this trigger may never fire. Helpers-running checkpoints are the primary recovery mechanism, including light tasks; see [Handoffs](#handoffs).

### 3. The pending-decisions file

Create `~/.claude/pending-decisions.md` containing `# Pending decisions`. To use another path, change it in your CLAUDE.md block; the main-thread rules and the task-list skill use the path CLAUDE.md names. install.md step 7 creates the file if it is missing.

### 4. The project-level rules (per repo)

Copy [templates/AGENTS.md.snippet](../templates/AGENTS.md.snippet) into the project's AGENTS.md or CLAUDE.md and fill in test/check placeholders and project-specific security areas. If using AGENTS.md, put `@AGENTS.md` in CLAUDE.md so Claude imports it. Direct AGENTS.md loading without that import was not verified here. Keep the optional worktree restriction only if it applies, filling in its setup placeholder.

### 5. The spec templates (per repo)

Copy `templates/docs/specs/README.md` to `<repo>/docs/specs/README.md`. Use `example-area.md` as a model, then delete the example: its references point to files your repo lacks. No upfront specification of the whole repo is needed; writers backfill touched behaviour and direct dependencies.

### 6. The spec checker (optional, per repo)

Each repo keeps its own copy of the checker, separate from the one in `~/.claude/tools/`:

```sh
mkdir -p <repo>/scripts <repo>/tests
cp frantic/tools/check_specs.py <repo>/scripts/
cp frantic/tools/test_check_specs.py <repo>/tests/
```

The test file expects the checker beside it. After copying, change its `SCRIPT` line to:

```python
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_specs.py"
```

Add the pre-commit hook and drift test under [Spec checker](code.md#spec-checker).

### 7. Check it loaded

Start a new session, type `/`, and look for `code`, `generic`, `housekeeping`, `task-list` and `humanizer`. If the top-level skills directory was created after startup, use `/reload-skills`; CLAUDE.md changes still need a new session. Give it a nontrivial feature request: it should load code and use the spec writer, implementer and reviewer as applicable. A research or writing request should load generic.

### 8. The Codex-side port (optional)

The port uses native Codex agents and handoffs under `~/.codex/frantic/`. It is maintained separately from the Claude kit. The skills `code`, `generic`, `housekeeping` and `humanizer` go in `~/.codex/skills/`, the `frantic_*.toml` agents in `~/.codex/agents/`, and the `tools/` scripts without tests in `~/.codex/tools/`. Its generic skill reads `~/.codex/skills/housekeeping/` and `~/.codex/skills/code/`, so install all three together. [install.md](install.md) covers the Codex side too, including carrying learnings over from an old `~/.codex/skills/frantic`; it keeps `~/.codex/frantic/`, which still holds handoffs and project learnings.

The Codex reviewer requires the `$review-agent` skill. It is not bundled in this repo: install or enable it in your Codex environment and verify it is available before a run. If absent, the reviewer stops with `review skill missing`; the main thread tells the user why review did not run and reports the run unreviewed. See [the reviewer definition](../codex/agents/frantic_reviewer.toml).

Confirm the code, generic, housekeeping and humanizer skills and all three custom agents are available in your Codex session. Some versions ignore custom agent files at spawn, so the port also tells each helper to read its role file. Setup details and limits are in [the port reference](../codex/skills/code/references/limits.md).

## Plugin install (not available under our managed settings)

The repo is its own marketplace through `.claude-plugin/marketplace.json`. The plugin's SessionStart hook loads the main-thread rules instead of the CLAUDE.md snippet, and the skills use the plugin's own `tools/` folder, so there are no scripts to copy.

Our managed settings block this route: `strictKnownMarketplaces` restricts marketplace sources, and `allowManagedHooksOnly` skips user, project, local and plugin hooks unless the plugin is force-enabled through managed `enabledPlugins`. An admin must allow this marketplace and force-enable `frantic@frantic` for its hooks to run. The documented exception excludes command-source plugins; this marketplace uses `"./"`.

For policy troubleshooting, see the [settings reference](https://code.claude.com/docs/en/settings-reference#strictknownmarketplaces) and [hook locations](https://code.claude.com/docs/en/hooks#hook-locations). Loading `claude --plugin-dir <path-to-clone>` may expose skills/agents while hooks remain skipped. Observed behaviour, not documented: an earlier check ran `claude --debug-file <path>` and saw the log line `Skipping plugin hooks - allowManagedHooksOnly is enabled and no managed plugins`. Neither that flag nor that message appears in Claude Code's docs, so treat both as a hint that may change.

### Commands

Where policy permits, from the shell (one-command form recorded for v2.1.292+):

```sh
claude plugin install frantic --marketplace https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic
```

Or in two steps:

```sh
claude plugin marketplace add https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic
claude plugin install frantic@frantic
```

Inside a session, `/plugin marketplace add https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic` and `/plugin install frantic@frantic` do the same, except that `/plugin install` does not install at once: it opens a panel where you choose the install scope.

Use the full HTTPS/SSH clone URL; GitHub also accepts `owner/repo`. Private clones need stored HTTPS credentials or an SSH key usable without a prompt. For authentication failures, run `git clone https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic` in a terminal to establish credentials before retrying.

Installation defaults to user scope; pass `--scope project` for project enablement. To share marketplace registration, run `claude plugin marketplace add https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic --scope project` in the repo and commit its `.claude/settings.json`; teammates who trust the folder still install the plugin themselves.

The plugin replaces sections 1-2 of [Install by hand](#install-by-hand), including the compaction hook. Still create the pending-decisions file as section 3 there says and add the optional dashboard bullet to CLAUDE.md if used. Sections 4-6 there remain the same. Avoid duplicate by-hand/plugin installations; disable the plugin with `claude plugin disable frantic@frantic` if keeping the by-hand copy.

Start a new session or run `/reload-plugins`. Names are `/frantic:code`, `/frantic:generic`, `/frantic:housekeeping`, `/frantic:task-list`, `/frantic:humanizer` and `frantic:spec-writer`, `frantic:implementer`, `frantic:reviewer`. Check `/` and `claude plugin details frantic`. Hooks need `cat`: the documented shell choices are `sh`, Git Bash, or PowerShell without Git Bash; verify the latter locally.

For releases, bump `.claude-plugin/plugin.json`'s version. Users run `claude plugin update frantic@frantic` or enable marketplace auto-update in `/plugin`. Plugin learnings live in the plugin's data folder and survive updates ([Learnings](#learnings)). Uninstall with `claude plugin uninstall frantic@frantic`, then `claude plugin marketplace remove frantic`.

Further setup: [Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces), [Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md).

## Sharing it

Share the clone URL; colleagues follow [install.md](install.md). Private clones use their existing git sign-in. For updates, pull and repeat the relevant copy steps, including replacing the CLAUDE.md block (install.md step 7). Project-level skills and agents can be committed, but each user still needs the user-level rules.

## The ledger

Before the first helper starts, the main thread creates `frantic-<session ID>.md` in the session scratchpad (else the OS temp dir). It holds one line per item: the pinned repo, the base commit, `git status --short` and any stash hash; whether Codex is usable; the ownership map; each helper's owner, tier, budget, status and IDs; interrogation verdicts; and the user's decisions and boundaries, verbatim. A generic run records `Folder:` in place of `Repo:` and, outside git, lists the output files and their state in place of the base, stash and status lines.

After compaction or resume, the main thread re-reads the ledger before acting and addresses helpers by its IDs. Every checkpoint copies it into `handoff-files/` beside the handoff. The line format is in [the housekeeping skill's ledger-format.md](../skills/housekeeping/ledger-format.md).

## Handoffs

Handoffs are written at user sign-off, at checkpoints while helpers run (the primary safety net, including light tasks) and after automatic compaction during a run, through the plugin's hook or the optional hook in [The user-level rules](#2-the-user-level-rules). Each lists the pinned repo, branch and state, work done and in progress, next steps, decisions and gotchas; the copied ledger wins where they differ. A generic run outside git names the working folder and lists each output file with its state (draft, verified, delivered) in place of branch, status and commits.

Handoffs and learnings use the session's start-folder project folder. If the pinned repo changed since the previous checkpoint, rename the old recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) before writing the new handoff. When the pinned repo differs, also copy the handoff into the repo's project folder. In both copies, record `Twin: <other handoff's full path>` on its own line. At session start, read the local handoff and check state with `git -C <pinned repo> status --short` and `git -C <pinned repo> branch --show-current`, using the repo path the handoff names, or the start folder if none. Then rename both the handoff and its recorded twin, if present, to `handoff-<date>.md` (add `-2`, `-3`, etc. before `.md` if taken) so neither remains live. The Codex port follows the same procedure under `~/.codex/frantic/`.

The procedure is in [the housekeeping skill](../skills/housekeeping/SKILL.md), and the format, including generic's outside-git variant, is in its [handoff-format.md](../skills/housekeeping/handoff-format.md).

## Learnings

The housekeeping skill's `learnings.md` holds mistakes the main thread made, why they happened and the rule that prevents them, limited to lessons that would apply in any repo. Project-specific lessons go in `~/.claude/projects/<project slug>/learnings.md`. The code and generic skills read both before the first helper brief of a session, and the file's header says when to add, promote and delete entries. A by-hand install keeps the global file at `~/.claude/skills/housekeeping/learnings.md`; preserve your entries when you reinstall.

A plugin install keeps it at `${CLAUDE_PLUGIN_DATA}/learnings.md` (`~/.claude/plugins/data/<id>/learnings.md`), which the skills create from the shipped `learnings.md` on first use. It survives plugin updates; `claude plugin uninstall` deletes it unless you pass `--keep-data`. Moving from a by-hand install: see [install.md](install.md#plugin-installs). This was checked against Claude Code's plugin docs only; plugin installs could not be tested live under our managed settings.

## The self-improvement review

At sign-off after at least two distinct incidents that day, the Claude-led kit's housekeeping skill can start a Codex critic. It proposes at most three evidence-based changes; Claude questions it once and keeps or rejects each. Only kept proposals get yes/no questions; rejected ones are FYI with reasons. The [full procedure](../skills/housekeeping/self-review.md) includes live repo opt-out checks: an opted-out, missing or unreadable repo in the digest scope skips the review. No usable Codex also skips it.

The digest contains handoffs, ledgers, dated learnings, commit subjects and content-free metrics. Metrics read transcripts locally but print no message/tool content. The [Codex port has its own native critic procedure](../codex/skills/housekeeping/references/self-review.md), without Claude transcript metrics.

## Metrics

To inspect metrics, from the clone (by-hand installs also have the script in `~/.claude/tools/`):

```sh
python -I tools/frantic_metrics.py <project-folder> --date YYYY-MM-DD --codex-home <codex-home>
```

The date defaults to local today; Codex home defaults to `~/.codex`. Claude stages have weighted shares; the `codex helpers` stage reports linked runs' raw tokens separately. The `unlinked codex` totals cell reports exec-run counts and raw tokens, with `-` in session columns, excluding runs linked from other project folders and non-exec sessions. Wall-clock minutes and rework rows (`failed or stopped helpers`, `respawned parts`) include linked Codex work. Unfinished turns count as failed/stopped even if still running; completed-but-denied work can be missed. Wall-clock includes idle time. Exact linking, token fields and limits are in [the metrics spec](specs/frantic-metrics.md).

## The CLAUDE.md snippet

The [snippet](../templates/CLAUDE.md.snippet) supplies always-on main-thread rules. [hooks/session-start.md](../hooks/session-start.md) is its plugin equivalent; keep both aligned when customising. The hook permits a CLAUDE.md override for the pending-decisions path; the snippet also has the optional dashboard line. Update installed blocks using [The user-level rules](#2-the-user-level-rules).

## Customising

Edit your clone and reinstall, preserving installed learnings. Model tiers and budgets live in code's SKILL.md, and generic uses the same tiers; role rules live in agent definitions; project conventions in the snippets. Keep Claude/Codex counterparts aligned. Spec-format changes also need matching templates and checker rules. Handoff-path changes need the skills, snippet, installed CLAUDE.md and session hook updated together.

## Uninstall

Remove the five installed Claude skill folders (`code`, `generic`, `housekeeping`, `task-list`, `humanizer`), the three agent files, the installed scripts in `~/.claude/tools/` (`check_specs.py`, `frantic_metrics.py`, `README.md`), the Frantic CLAUDE.md block and project conventions. Remove the optional compaction hook file and its settings entry. Remove pending decisions and project handoff files only if no longer wanted. For checker installations, remove its pre-commit line, script and tests.

For Codex, remove `~/.codex/skills/code/`, `~/.codex/skills/generic/`, `~/.codex/skills/housekeeping/`, `~/.codex/skills/humanizer/`, `~/.codex/agents/frantic_*.toml`, the same scripts in `~/.codex/tools/` and unwanted `~/.codex/frantic/` handoffs. Start a new session. Specs remain ordinary project files.

## Known limitations

- Helpers share the editing tree; avoid editing their owned files. Review and full-suite tests instead use the frozen commit's detached worktree, with dependencies recreated there.
- Git supplies recovery; `/rewind` is not a reliable undo for helper edits. Old helper IDs may not resume in a new session, so checkpoints copy the ledger into durable `handoff-files/`.
- Permission prompts can hold background helpers. Mid-turn corrections wait for tool boundaries; CLI Codex cannot receive messages while running.
- Model instructions do not guarantee compliance. Custom agent loading, sandbox observations and tool availability need checking for your client; see the references.
- The checker proves neither behaviour nor coverage. Symbolic-link tests skip where the OS cannot create links; skipped attack tests do not validate a security fix.
- UI verification needs browser tooling or manual reproduction steps. The kit provides no browser or dashboard.
