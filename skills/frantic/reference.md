# Frantic reference

Read only when a topic below comes up. Facts per code.claude.com/docs as of 2026-10; verify if behaviour differs.

## Worktrees (`isolation: "worktree"`)

- Ask before using them. Use only when parts must edit the same files at once and the project works in a fresh checkout.
- They branch from the default branch unless `worktree.baseRef` is `"head"` (local HEAD, committed state only). Uncommitted changes never carry over.
- Gitignored files (venvs, node_modules, .env) are copied only if `.worktreeinclude` lists them. `worktree.symlinkDirectories` can share large directories (Windows behaviour not documented; verify).
- A worktree helper's changes sit on a separate branch. It commits locally there (never pushes) or writes a patch file, so the work can be merged back. This replaces the "no commit" rule for that helper only.
- A worktree subagent loads instruction files from the main conversation, not from the worktree.

## Scale-out

More than ~8 parts, or one change repeated across many files: offer a dynamic workflow (no mid-run user input) or `/batch` (each unit publishes its change). Ask first; both conflict with steering mid-run or "commit only when asked".

## Limits

- 20 concurrent subagents by default (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`); nesting 3 layers (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`).
- Monitor: on Windows it needs Git Bash; each watch ends after 5 min by default (30 max), so restart it if still needed. Background shell commands have no time limit in local sessions. `/loop` fires only while the session is idle.
- `CLAUDE_CODE_EFFORT_LEVEL`, if set, overrides per-call `effort`. `CLAUDE_CODE_SUBAGENT_MODEL`, if set, overrides the inherited model.

## Not used

- Agent teams: experimental. With teams enabled, a spawn with `name` becomes a teammate, which can't run background subagents and isn't restored by `/resume`. Address helpers by agent ID.
- Forks for helpers: they inherit the whole conversation, including half-sent instructions.
- Skill `allowed-tools` (grant clears on the user's next message) and `context: fork` (the orchestrator must stay where mid-turn messages arrive).
