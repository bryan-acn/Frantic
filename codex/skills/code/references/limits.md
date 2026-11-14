# Frantic reference (Codex)

Read only when a topic below comes up. Facts per the Codex subagents docs (developers.openai.com/codex/subagents) as of 2026-10; verify if behaviour differs.

## Agents config (`[agents]` in config.toml)

- `agents.enabled` (default true) turns subagents on.
- `agents.max_concurrent_threads_per_session` caps open helper threads, not counting the main one (legacy alias `agents.max_threads`). Unset means Codex picks the default.
- `agents.default_subagent_model` and `agents.default_subagent_reasoning_effort` set spawn defaults; explicit spawn values win.
- No documented nesting-depth key. Helpers don't spawn their own helpers anyway.

## Custom agent files

- One agent per TOML file in `~/.codex/agents/` (personal) or `.codex/agents/` (project). Required: `name`, `description`, `developer_instructions`. `name` is what counts, not the filename.
- Optional: `model`, `model_reasoning_effort`, `model_reasoning_summary`, `model_verbosity`, `features.*` switches (e.g. `features.shell_tool = false`), `skills.*`.
- Can't be overridden per agent: `sandbox_mode`, `approval_policy`, `model_provider`, `mcp_servers`.
- Known bug reports (openai/codex #15250, #26363, #26868, #14579): some CLI versions ignore custom agent files on spawn and start a generic agent with the parent's model. That's why every brief tells the helper to read its agent file first. If reasoning effort matters (the reviewer's `high`), also ask for it in the spawn request.

## Worktrees

- Section 6's detached worktree for testing/reviewing a frozen commit needs no separate approval; it does not move the shared tree. For editing helpers, ask first and use only when parts must edit the same files at once and the project works in a fresh checkout.
- Uncommitted changes don't carry over to a new worktree; gitignored files (venvs, node_modules, .env) aren't there either.
- A worktree helper commits locally on its own branch (never pushes) or writes a patch file, so the work can be merged back. That replaces the "no commit" rule for that helper only.

## Scale-out

More than ~8 parts, or one change repeated across many files: offer a scripted batch (`codex exec` per unit, each writing a patch) instead of one helper per unit. Ask first; it rules out steering mid-run.

## Not used

- Helpers spawned with the whole conversation: they inherit half-sent instructions. Briefs carry only what the part needs.

Never write a `$<skill-name>` token in a helper brief unless the helper should run that skill: Codex attaches the named skill (observed 2026-11-05: a brief that only mentioned `$review-agent` loaded it, and its "Do not modify files" rule blocked an editing part). Name a skill without the `$` when it is only text.
