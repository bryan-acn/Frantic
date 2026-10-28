# Greeting

## Purpose

Say hello to the user by name on the command line.

## Behaviour

- **GREET-1** `greet <name>` prints `Hello, <name>!` and exits 0.
- **GREET-2** `greet` with no name, or a name of only whitespace, prints `Hello, world!` and exits 0.
- **GREET-3** A name longer than 100 characters prints `name too long` to stderr and exits 2, printing nothing to stdout.

## Interfaces

- CLI: `greet [name]`
- Function: `greeting_for(name) -> str` returns the line GREET-1 or GREET-2 prints.

## Errors and edge cases

- Leading and trailing whitespace in the name is stripped before GREET-1 applies.
- The 100-character limit (GREET-3) counts characters after stripping.

## Security and invariants

- The name is printed as given, never passed to a shell (see CLAUDE.md, "Invariants").

## Decisions

- 2026-10-27: "world" as the default name, in the user's words: "just say hello world if there's no name".

## Code map

| Rule | Code | Tests |
| --- | --- | --- |
| GREET-1 | `src/greet.py:greeting_for` | `tests/test_greet.py::test_greets_by_name` |
| GREET-2 | `src/greet.py:greeting_for` | `tests/test_greet.py::test_default_name`; `tests/test_greet.py::test_whitespace_name` |
| GREET-3 | `src/greet.py:main` | `tests/test_greet.py::test_name_too_long` |

## Open questions

- None yet.
