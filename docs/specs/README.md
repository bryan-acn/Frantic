# Specs

What each part of this project is meant to do and why, written for whoever next refactors or fixes it. Each spec describes current behaviour as numbered, testable rules and maps every rule to the code that implements it. When behaviour changes, update the affected rules in the same change.

| Spec | Rules | Covers |
| --- | --- | --- |
| [frantic-metrics.md](frantic-metrics.md) | METRICS-1 to METRICS-19 | `skills/frantic/frantic_metrics.py`, the end-of-day token metrics |
| [spec-checker.md](spec-checker.md) | See [spec-checker.md](spec-checker.md) | `tools/check_specs.py`, the code-map reference lint |

Only these two scripts have specs so far; the skills, agent definitions and hooks are instruction documents and have none.

Format of each spec: Purpose; Behaviour (rules `<AREA>-<n>`); Interfaces; Errors and edge cases; Security and invariants; Decisions; Code map; Open questions, where the code and the intended behaviour may disagree.

- A rule is defined by a Behaviour list item that starts at column 0 with its bold ID, for example `- **SPEC-1** ...`.
- The Code map is one table with the header `| Rule | Code | Tests |` and exactly one row per rule, holding exactly one rule ID (no ranges or lists).
- The Code cell lists one or more backticked refs, each `path` or `path:symbol`, with the path relative to the repo root. Each ref is complete: a bare symbol doesn't inherit the previous ref's path. Notes go in parentheses.
- The Tests cell lists one or more backticked `<path>::<test name>` refs, or reads `manual: <reason>` when no automated test covers the rule. Paths are relative to the repo root and must exist with exact case. Python refs use `<path>/test_<file>.py::<test_name>` or `<path>/<file>_test.py::<test_name>` (or `...::<TestClass>::<test_name>`) in any folder, with an optional `[param]` suffix, and are checked against the Python syntax tree. For other languages, the last `::`-separated name must appear in the file in quotes, or, if it is a plain identifier, followed by `(` (for example `src/card.test.ts::renders the card` or `app/card_test.go::TestCard`). A plain mention in a comment does not count.
- At the integration freeze, no code map says "to be implemented". Approved spec edits stay uncommitted until that freeze commit, with completed code maps and integrated code. When briefs cite spec rules, record each cited spec's content hash with `git -C <repo> hash-object <spec file>` and each generated test-case file's hash with `git -C <repo> hash-object <test-case file>`; implementers recompute both before starting and before reporting, stopping and reporting missing or changed hashes. On the fast or light path, run the before-reporting hash check first, then fill authorised Code and Tests cells as the last edit. Report the checked hashes and that cells were filled afterwards; the post-fill spec hash differs by design. Regenerate derived artefacts immediately before spawning their consumers and after every spec edit, bind generated cases to current spec hashes, and send running helpers the new hashes.
- Check the specs with `python tools/check_specs.py` from the repo root.

Rule IDs are never reused. If a rule is removed, leave its number out rather than renumbering.
