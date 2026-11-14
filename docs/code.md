# The code skill

The code skill runs coding work: code, tests, specs and a code repo's docs. A spec writer turns your request into numbered rules, parallel helpers implement them with one owner per file, and a reviewer checks the committed result against the spec before it comes back to you. The procedure is in [SKILL.md](../skills/code/SKILL.md) ([Codex version](../codex/skills/code/SKILL.md)); worktrees, CLI commands and platform limits are in [reference.md](../skills/code/reference.md).

Invoke it as `/code` (installed by hand) or `/frantic:code` (plugin). The main-thread rules load it before any helper edits code, so you rarely type it. Shared pieces, such as install, the ledger, handoffs and self-improvement, are in [core.md](core.md) and the [housekeeping skill](../skills/housekeeping/SKILL.md).

## The workflow

You describe the change; the skill plans it, farms it out and brings it back reviewed, while the main conversation stays free for you to keep talking. Accuracy comes first, ahead of speed and token cost.

- Before any code, a spec writer turns your request into numbered rules. Anything users or security would notice waits for your yes, and a vague request comes back to you as a question.
- The change is split into parts that run in the background, and every file has one owner, so helpers never overwrite each other. You can add or correct instructions mid-run.
- When the Codex CLI is available, implementation and mechanical edits go to Codex; Claude keeps the spec, the review and the final check.
- Prose written to a file or sent, such as docs, READMEs, PR descriptions and commit bodies, gets a last [humanizer](humanizer.md) pass under the main-thread rules; the code skill adds only its own step, that for files in the change the pass comes before the tree is frozen for review, and its Codex version carries a copy of the rule.
- The finished change is committed locally and checked against the spec, with the full test suite run on the same snapshot. A security fix counts as done only when tests with real attack payloads pass.
- Progress is checkpointed during a run, and an end-of-day handoff lets the next session pick up where you left off ([core.md, Handoffs](core.md#handoffs)).
- Everything waiting on you goes to one pending-decisions list, which the [task-list skill](task-list.md) shows on request.

## The lifecycle

The skill covers spec approval, ownership, helpers, freeze, review and handoff; follow [sections 1-7](../skills/code/SKILL.md#1-main-thread) for the lifecycle; checkpoints and handoffs are in the [housekeeping skill](../skills/housekeeping/SKILL.md). The [light path](../skills/code/SKILL.md#3-spec-then-split) retains checks, frozen review and checkpoints. Worktrees, CLI commands and platform limits live in [reference.md](../skills/code/reference.md).

## When it's worth it

Use code for independent parts touching separate files, longer work you want to steer, or changes needing durable behaviour rules. Small code tasks use the checkpointed [light path in section 3](../skills/code/SKILL.md#3-spec-then-split).

### When it isn't

Trivial edits can stay in the main thread with a focused check. Explore unclear target behaviour before starting implementation. The skill costs more tokens than a single thread, and its baseline and review workflow requires git. Research and writing that changes no code goes to the [generic skill](generic.md) instead, which does not need git.

## The agents

The [spec writer](../agents/spec-writer.md) owns specs, the [implementer](../agents/implementer.md) owns its assigned files, and the [reviewer](../agents/reviewer.md) reads and tests the frozen commit. Role definitions carry naming, ownership, validation and report rules. Claude review uses `code-review` and, where needed, `security-review`. A security-sensitive change gets a second reviewer, run at the same time, that checks security only; the main reviewer then skips `security-review`, and every other change has one reviewer. Native Codex review uses the dependency in [core.md, The Codex-side port](core.md#8-the-codex-side-port-optional).

## Codex

### Two ways to use it

With Claude leading, the skill checks once per session for `codex` on PATH, then the newest OpenAI VS Code extension's binary. It requires `codex login status` to exit 0 and print `Logged in`. A repo can opt out in CLAUDE.md or AGENTS.md; otherwise usable Codex receives implementation, mechanical edits, integration fix-ups and read-only scouting. Without it, Claude handles those parts.

Claude keeps specification, approval, coordination, integration, review and final validation. Parts touching project security rules or invariants, protected paths, files outside the repo, or Claude-only tools stay with Claude. Delegation sends repo contents to OpenAI under your Codex sign-in.

For Codex as the main thread, follow [core.md, The Codex-side port](core.md#8-the-codex-side-port-optional). Its native helpers inherit sandbox and approval settings. Its turn stays open while results are pending; follow-up messages steer the work. See the [port's runtime differences](../codex/skills/code/SKILL.md).

### Model tiers

The Claude-led kit maps light work, standard implementation and deep debugging to model/effort tiers in [SKILL.md section 4](../skills/code/SKILL.md#4-spawn). The generic skill uses the same tiers. The spec writer, reviewer and security-invariant parts inherit the main model. The reviewer normally uses high effort, with medium for the documented lower-risk cases.

Every CLI helper passes its model explicitly. The recorded Codex names are dated 2026-11-02; refresh them using the [reference instructions](../skills/code/reference.md#codex-helpers). The native Codex port keeps the inherited model because spawn overrides remain unverified. Never use `ultra` for CLI helpers: the reference records that it delegates further, violating their no-subagents rule.

### Safety and reports

Editing CLI helpers use `workspace-write`; scouts use `read-only`. Do not widen permissions with `--approve-for-me`, `--dangerously-*`, `danger-full-access` or `--add-dir`. Inside `codex exec`, a denied write outside assigned files or a denied command the part does not need is a scope violation: tell the user; no hand-off, no retry, never escalate. Inside `codex exec`, denial for an assigned file the sandbox cannot reach or a command the part needs is a capability limit: hand the part to a Claude implementer; never rerun Codex with wider permissions. This includes "command execution approval is not supported in exec mode" for a needed command. A Claude Code permission prompt refused by the user or auto mode is a refusal: never retry or re-dispatch; tell the user.

Read the `-o` report, the JSONL `thread_id` match, and, on nonzero exit, the last roughly 20 stderr lines. Exit 0 can still accompany a denied write.

The CLI run's `timeout` budget is its stop, including time to report. On Windows, TaskStop ends only the shell and leaves Codex running. Git Bash timeout stopped Codex and its child command in the 2026-11-05 test; expiry can leave partial edits and no report. Wait for exit before resuming with corrections and check those edits. An earlier emergency stop requires the user to end that run's `codex.exe` in elevated Task Manager. Commands and evidence are in [reference.md](../skills/code/reference.md#codex-helpers).

### What's unverified

The reference records Windows tests with codex-cli 0.164.0-alpha and the later timeout test. Re-check after upgrades. Outstanding checks include binary locations on other platforms, logged-out status, unavailable-model errors, report writing under `read-only`, and resume folder/sandbox overrides. Native custom-agent loading and effort overrides also vary by version; briefs explicitly tell helpers to read their role file.

## The AGENTS.md snippet

The [project snippet](../templates/AGENTS.md.snippet) covers spec-first work, YAGNI, regression tests that fail without the fix, searching for repeated defects and reviewer commands. Fill in your own test commands and security areas. Install it with [step 4](core.md#4-the-project-level-rules-per-repo).

## Spec format

Specs live in `docs/specs/<area>.md`, with stable numbered rules and a Code map linking each rule to code and tests. The [template README](../templates/docs/specs/README.md) defines the sections and syntax; [example-area.md](../templates/docs/specs/example-area.md) shows them. Retired rule IDs are never reused.

Briefs bind cited specs and generated test-case files by content hash using `git -C <repo> hash-object <file>`. Approved spec edits remain uncommitted until freeze. Implementers verify hashes before starting and reporting; on the fast or light path, run the before-reporting hash check first, then fill authorised code-map cells as the last edit. Report the checked hashes and that the cells were filled afterwards; the post-fill spec hash differs by design. Refresh derived cases after spec edits. See [section 4](../skills/code/SKILL.md#4-spawn).

## Spec checker

The checker validates references and format, not behaviour or coverage. It uses the standard library, makes no network calls and never executes cited files. It lives in [tools/check_specs.py](../tools/check_specs.py); each repo that uses it keeps its own copy, installed with [step 6](core.md#6-the-spec-checker-optional-per-repo). After installation, run from the project root:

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

See [spec-checker rules](specs/spec-checker.md) for exact rules and compatibility examples, including non-Python definitions that now need parentheses or quoted names.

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
