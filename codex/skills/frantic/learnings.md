# Learnings

Mistakes the main thread made, why they happened, and the rule that prevents them. Read before writing the first helper brief of a session. Append an entry whenever a mistake is caught, whether by the user, a helper or yourself. Keep each entry to the four lines below.

This file holds only lessons that would still apply in a different repo, told without any one project's internals (no project names, rule IDs, function names or open-question IDs). A lesson that only applies to one repo, and the project-specific detail behind a general lesson, go in that project's `~/.codex/frantic/<project slug>/learnings.md` instead.

Promote a one-line fix immediately; otherwise promote when its root cause repeats. Delete promoted entries. Propose project rules for AGENTS.md; keep project details in the project file.

Entry format:

```
## <YYYY-MM-DD> <short title>
- What happened:
- Root cause:
- Rule:
- Caught by: user | helper | self
```

## 2026-10-29 Acceptance cases generated before the spec stopped changing
- What happened: test cases derived from the specs were generated, the specs kept changing for about another hour, and the implementers started against the stale cases. One noticed when some of its cases expected text the spec no longer had.
- Root cause: generated test inputs were treated as fixed once committed, and nothing tied them to the spec version they came from.
- Rule: regenerate derived artefacts (test cases, extracted tables) immediately before spawning the helpers that use them, and again after any spec edit, telling running helpers the new commit.
- Caught by: helper
