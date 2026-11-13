# Tools

Reusable scripts for the kit's skills. Check this list before writing an ad-hoc command. One line of usage per script; `test_*.py` files are their tests.

- `check_specs.py`: from the project root, `python path/to/tools/check_specs.py [--staged]` checks that `docs/specs/` follows the spec format and that its code maps resolve; prints one line per problem and exits 1, or prints nothing and exits 0.
- `frantic_metrics.py`: `python -I path/to/tools/frantic_metrics.py <project folder> [--date YYYY-MM-DD] [--codex-home <folder>]` prints content-free daily token metrics for one Claude Code project folder; the self-review digest runs it.
