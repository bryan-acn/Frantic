# Specs

What each part of this project is meant to do and why, written for whoever next refactors or fixes it. Each spec describes current behaviour as numbered, testable rules and maps every rule to the code that implements it. When behaviour changes, update the affected rules in the same change.

| Spec | Rules | Covers |
| --- | --- | --- |
| [example-area.md](example-area.md) | GREET-1 to GREET-3 | The `greet` command |

Format of each spec: Purpose; Behaviour (rules `<AREA>-<n>`); Interfaces; Errors and edge cases; Security and invariants; Decisions; Code map; Open questions, where the code and the intended behaviour may disagree.

- A rule is defined by a Behaviour list item that starts at column 0 with its bold ID, for example `- **GREET-1** ...`.
- The Code map is one table with the header `| Rule | Code | Tests |` and exactly one row per rule, holding exactly one rule ID (no ranges or lists).
- The Code cell lists one or more backticked refs, each `path` or `path:symbol`, with the path relative to the repo root. Each ref is complete: a bare symbol doesn't inherit the previous ref's path. Notes go in parentheses.
- The Tests cell lists one or more backticked `<path>::<test name>` refs, or reads `manual: <reason>` when no automated test covers the rule. Paths are relative to the repo root and must exist with exact case. Python refs use `<path>::<test_name>` (or `<path>::<TestClass>::<test_name>`), with an optional `[param]` suffix; files must be named `test_*.py` or `*_test.py` in any folder (for example `tools/test_check_specs.py`). The syntax tree must contain the named top-level function starting with `test`, or that method directly in a top-level class starting with `Test`. For other languages, the last `::`-separated name must appear enclosed in matching single, double or backtick quotes, or, for a plain identifier, as a whole identifier followed by optional spaces/tabs and `(`. Quoted names and these call forms in comments still pass; bare mentions do not.
- At the integration freeze, no code map says "to be implemented". Approved spec edits stay uncommitted until that freeze commit, with completed code maps and integrated code. When briefs cite spec rules, record each cited spec's content hash with `git -C <repo> hash-object <spec file>` and each generated test-case file's hash with `git -C <repo> hash-object <test-case file>`; implementers recompute both before starting and before reporting, stopping and reporting missing or changed hashes. On the fast or light path, run the before-reporting hash check first, then fill authorised Code and Tests cells as the last edit. Report the checked hashes and that cells were filled afterwards; the post-fill spec hash differs by design. Regenerate derived artefacts immediately before spawning their consumers and after every spec edit, bind generated cases to current spec hashes, and send running helpers the new hashes.

When `docs/specs/` is missing, the checker prints `docs/specs not found; nothing to check.` to stderr, prints nothing to stdout and exits 0; with `--staged`, this applies to the index copy.

Rule IDs are never reused. If a rule is removed, leave its number out rather than renumbering.
