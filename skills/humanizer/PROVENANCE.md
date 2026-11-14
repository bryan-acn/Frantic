# Provenance

- Upstream: https://github.com/blader/humanizer
- Commit: b48c832f0f809c1b5658edbb838c2521b72f2413 (release 4.0.0)
- License: MIT, Copyright (c) 2025 Siqi Chen. `LICENSE` is the upstream file, unchanged.

Only `SKILL.md` and `LICENSE` were taken, read from the commit as bytes from a reviewed clone; nothing in the clone was run. All other upstream files were dropped. Its `AGENTS.md` tells agents to run commands.

`edits.patch` is the unified diff from the upstream `SKILL.md` to ours. It removes the lines that tell the model to add facts or reactions of its own, removes the examples whose rewrites state facts the original did not, and adds a line under "When not to act" that keeps uncertainty, verification and training-data or version caveats, which pattern 23 would otherwise remove.

`codex/skills/humanizer/` holds the same `SKILL.md` and `LICENSE`; this file covers both copies. `tools/test_humanizer_vendor.py` fails if any hash below stops matching its file.

## Upstream SHA-256

| File | SHA-256 |
|---|---|
| SKILL.md | 804a119e924ac30295b298213e0b71b3e38b2667b8ef4fb7b69e9246369b9045 |
| LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |

## Vendored SHA-256

| File | SHA-256 |
|---|---|
| skills/humanizer/SKILL.md | cd2dffd529b8e8453eaebffdbf7ce36c1df3b328d894945bf40eaba9bbbf8f5f |
| skills/humanizer/LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |
| skills/humanizer/edits.patch | d9d2d060dd19ebfc03c86a87aa007b28b023d7db1fc23cf7d472c51d28124f9b |
| codex/skills/humanizer/SKILL.md | cd2dffd529b8e8453eaebffdbf7ce36c1df3b328d894945bf40eaba9bbbf8f5f |
| codex/skills/humanizer/LICENSE | 4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96 |
