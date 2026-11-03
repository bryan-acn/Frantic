# Specs

What each part of this project is meant to do and why, written for whoever next refactors or fixes it. Each spec describes current behaviour as numbered, testable rules and maps every rule to the code that implements it. When behaviour changes, update the affected rules in the same change.

| Spec | Rules | Covers |
| --- | --- | --- |
| [example-area.md](example-area.md) | GREET-1 to GREET-3 | The `greet` command |

Format of each spec: Purpose; Behaviour (rules `<AREA>-<n>`); Interfaces; Errors and edge cases; Security and invariants; Decisions; Code map; Open questions, where the code and the intended behaviour may disagree.

- A rule is defined by a Behaviour list item that starts at column 0 with its bold ID, for example `- **GREET-1** ...`.
- The Code map is one table with the header `| Rule | Code | Tests |` and exactly one row per rule, holding exactly one rule ID (no ranges or lists).
- The Code cell lists one or more backticked refs, each `path` or `path:symbol`, with the path relative to the repo root. Each ref is complete: a bare symbol doesn't inherit the previous ref's path. Notes go in parentheses.
- The Tests cell lists one or more backticked `<path>::<test name>` refs, or reads `manual: <reason>` when no automated test covers the rule. Paths are relative to the repo root and must exist with exact case. Python refs use `tests/<file>.py::<test_name>` (or `tests/<file>.py::<TestClass>::<test_name>`), with an optional `[param]` suffix, and are checked against the Python syntax tree. For other languages, the last `::`-separated name must appear in the file as a whole identifier, or as a verbatim substring if it is not a plain identifier (for example `src/card.test.ts::renders the card`). A name appearing only in a comment also passes for non-Python files.
- A committed code map never says "(to be implemented)": a spec written ahead of its code is committed together with that code.

Rule IDs are never reused. If a rule is removed, leave its number out rather than renumbering.
