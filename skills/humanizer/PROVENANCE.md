# Provenance

- Upstream: https://github.com/blader/humanizer
- Commit: b48c832f0f809c1b5658edbb838c2521b72f2413 (release 4.0.0)
- License: MIT, Copyright (c) 2025 Siqi Chen. `LICENSE` is the upstream file, unchanged.

Only `SKILL.md` and `LICENSE` were taken, read from the commit as bytes from a reviewed clone; nothing in the clone was run. All other upstream files were dropped. Its `AGENTS.md` tells agents to run commands.

`edits.patch` is the unified diff from the upstream `SKILL.md` to ours. It removes the lines that tell the model to add facts or reactions of its own, removes the examples whose rewrites state facts the original did not, and adds a line under "When not to act" that keeps uncertainty, verification and training-data or version caveats, which pattern 23 would otherwise remove. Because of invented facts, it also deletes pattern 4's Next.js example, whose rewrite names cache layers the original never mentions, and trims details the original did not state from five other rewrites (the "heavy" beat in pattern 1, "informal" networking "between sessions" in pattern 6, the account-by-account check in pattern 26, and in pattern 3 the organization being ready "to change its habits" and symmetric layouts feeling "more predictable to users"). Because of a caveat clash, it drops "anything unconfirmed is flagged rather than guessed" from pattern 25's watch list, since the added line keeps such verification notes.

`codex/skills/humanizer/` holds the same `SKILL.md` and `LICENSE`; this file covers both copies. The vendored table also pins the kit's own Codex files, `PROVENANCE.md` and `agents/openai.yaml`, so every file in both copies except this one has a recorded hash. `tools/test_humanizer_vendor.py` fails if any hash below stops matching its file, or if any file in either copy holds an invisible or control character or `SKILL.md` declares `allowed-tools`.

## Upstream SHA-256

| File | SHA-256 |
|---|---|
| SKILL.md | 804a119e924ac30295b298213e0b71b3e38b2667b8ef4fb7b69e9246369b9045 |
| LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |

## Vendored SHA-256

| File | SHA-256 |
|---|---|
| skills/humanizer/SKILL.md | 4ab3137f9fbe14d1fe7689f73655e3ec985b85ef42f8ffaeecf1f4b23f5416cc |
| skills/humanizer/LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |
| skills/humanizer/edits.patch | ca47b803a43cd7144f58b83f9110009918b51df8897479b8ac3f8797552aa8f4 |
| codex/skills/humanizer/SKILL.md | 4ab3137f9fbe14d1fe7689f73655e3ec985b85ef42f8ffaeecf1f4b23f5416cc |
| codex/skills/humanizer/LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |
| codex/skills/humanizer/PROVENANCE.md | 35d7bb12ba3658f64f4d58c69e08c3b95be7af6cb525af573cec96714178862e |
| codex/skills/humanizer/agents/openai.yaml | ca88688938be60cbd651d4551cc3e110e2c2dadf570ccf40139cb6a91df5b8d2 |
