# Learnings

Mistakes the main thread made, why they happened, and the rule that prevents them. Read before writing the first helper brief of a session. Append an entry whenever a mistake is caught, whether by the user, a helper or yourself. Keep each entry to the four lines below.

This file holds only lessons that would still apply in a different repo, told without any one project's internals (no project names, rule IDs, function names or open-question IDs). A lesson that only applies to one repo, and the project-specific detail behind a general lesson, go in that project's `~/.claude/projects/<project slug>/learnings.md` instead.

When a lesson's fix is a one-line rule, promote it at once into the matching section of a SKILL.md (code's, generic's, housekeeping's or several) or the agent definition it binds; otherwise promote it when its root cause shows up twice. A project lesson becomes a proposed rule for the repo's AGENTS.md or CLAUDE.md instead (helpers, Codex included, never read the project file). Delete an entry once it is promoted.

Entry format:

```
## <YYYY-MM-DD> <short title>
- What happened:
- Root cause:
- Rule:
- Caught by: user | helper | self
```
