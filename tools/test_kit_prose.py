"""Guard approved prose fixes and re-review decisions in both kits."""

from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("skills/frantic/SKILL.md", "codex/skills/frantic/SKILL.md")
IMPLEMENTERS = ("agents/implementer.md", "codex/agents/frantic_implementer.toml")
DENIAL_GUIDES = (*SKILLS, "skills/frantic/reference.md", "README.md")
STARTUP_RULES = ("hooks/session-start.md", "templates/CLAUDE.md.snippet")


def read_prose(relative_path):
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "relative_path", (*SKILLS, *IMPLEMENTERS, "README.md", "templates/docs/specs/README.md")
)
def test_code_map_fill_follows_final_hash_check(relative_path):
    prose = read_prose(relative_path)
    assert "before-reporting hash check first, then fill" in prose
    assert "last edit" in prose
    assert "checked hashes" in prose
    assert "afterwards" in prose
    assert "post-fill spec hash differs by design" in prose


@pytest.mark.parametrize("relative_path", DENIAL_GUIDES)
def test_exec_denial_is_capability_limit_not_claude_refusal(relative_path):
    prose = read_prose(relative_path)
    if relative_path == SKILLS[0]:
        assert "See `reference.md` for exec-mode approval errors" in prose
    else:
        assert "command execution approval is not supported in exec mode" in prose
    assert "is a capability limit: hand the part to a Claude implementer" in prose
    assert "never rerun Codex with wider permissions" in prose
    assert "Claude Code permission prompt refused by the user or auto mode" in prose
    assert "is a refusal: never retry or re-dispatch; tell the user" in prose
    assert "a denied write alone does not establish incapability" not in prose.lower()
    assert "if unclear, treat it as refusal" not in prose.lower()


@pytest.mark.parametrize("relative_path", (*DENIAL_GUIDES, *IMPLEMENTERS))
def test_exec_denial_checks_assignment_before_capability(relative_path):
    prose = read_prose(relative_path)
    assert "write outside assigned files or a denied command the part does not need is a scope violation" in prose
    assert "report to the main thread; no hand-off, no retry" in prose
    assert "Denial for an assigned file the sandbox cannot reach" in prose
    assert "or a command the part needs is a capability limit:" in prose
    assert "is a capability limit:" in prose
    assert "hand the part to a Claude implementer" in prose
    assert "never rerun Codex with wider permissions" in prose
    if relative_path in IMPLEMENTERS:
        assert "report it for the main thread to hand the part" in prose
    assert "A denial inside `codex exec`" not in prose
    assert "A denial inside external `codex exec`" not in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_handoff_uses_start_folder_with_repo_copy(relative_path):
    prose = read_prose(relative_path)
    assert "<start-folder slug>/handoff.md" in prose
    assert "If the pinned repo differs, also copy the handoff" in prose
    assert "<repo slug>/handoff.md" in prose
    assert "pinned repo's absolute path, branch" in prose
    assert "start-folder project folder" in prose
    assert "<start-folder slug>/learnings.md" in prose
    assert "regardless of the session's start folder" not in prose


@pytest.mark.parametrize("relative_path", (*SKILLS, "README.md"))
def test_checkpoint_archives_old_twin_before_repo_change(relative_path):
    prose = read_prose(relative_path)
    assert "If the pinned repo changed since the previous checkpoint" in prose
    assert "rename the old recorded twin, if present, to `handoff-<date>.md` before writing the new handoff" in prose


@pytest.mark.parametrize("relative_path", IMPLEMENTERS)
def test_helper_refusals_report_to_main_thread_in_host_terms(relative_path):
    prose = read_prose(relative_path)
    assert "never retry or re-dispatch; report to the main thread" in prose
    assert "tell the user" not in prose
    if relative_path == IMPLEMENTERS[0]:
        assert "Claude Code permission prompt refused by the user or auto mode" in prose
        assert "Native approval refusals" not in prose
    else:
        assert "Native approval refusals" in prose
        assert "Claude Code permission prompt" not in prose


@pytest.mark.parametrize(
    "relative_path", ("hooks/session-start.md", "templates/CLAUDE.md.snippet")
)
def test_session_start_reads_its_own_handoff(relative_path):
    prose = read_prose(relative_path)
    assert "the slug is the session's start folder path" in prose
    assert "read it before anything else" in prose
    assert "read that repo's `handoff.md`" not in prose


@pytest.mark.parametrize("relative_path", (*SKILLS, *STARTUP_RULES, "README.md"))
def test_handoff_twins_record_reciprocal_paths_and_archive_together(relative_path):
    prose = read_prose(relative_path)
    assert "Twin: <other handoff's full path>" in prose
    assert "on its own line" in prose
    assert "each copy" in prose
    assert "rename both the handoff and its recorded twin" in prose
    assert "to `handoff-<date>.md`" in prose


@pytest.mark.parametrize("relative_path", (*STARTUP_RULES, SKILLS[1], "README.md"))
def test_startup_checks_the_repo_named_in_handoff(relative_path):
    prose = read_prose(relative_path)
    assert "git -C <pinned repo> status --short" in prose
    assert "git -C <pinned repo> branch --show-current" in prose
    assert "using the repo path the handoff names" in prose
    assert "using the repo path the handoff names, or the start folder if none" in prose
    assert "check its state claims cheaply (git status, branch)" not in prose
    assert "check its state claims cheaply (`git status`, branch)" not in prose


@pytest.mark.parametrize("relative_path", STARTUP_RULES)
def test_startup_defines_repo_for_delegated_commands(relative_path):
    prose = read_prose(relative_path)
    assert "`<repo>` means the pinned repo the handoff or ledger names" in prose
    assert "(the start folder if none)" in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_code_map_writer_exception_covers_fast_and_light_paths(relative_path):
    prose = read_prose(relative_path)
    fill_step = next(
        line for line in prose.splitlines() if line.startswith("2. Where specs apply")
    )
    assert "On the fast path (at most two rules, one implementer)" in fill_step
    assert "or section 3's light path (its limits apply)" in fill_step
    assert "without a writer, after the hash check" in fill_step
    assert "Rule changes still go to a writer and section 3's gate" in fill_step


@pytest.mark.parametrize(
    "relative_path",
    ("skills/frantic/self-review.md", "codex/skills/frantic/references/limits.md"),
)
def test_critic_uses_start_folder(relative_path):
    prose = read_prose(relative_path)
    assert "session's start-folder project folder" in prose
    assert "Use the pinned repo's project folder" not in prose
    if relative_path == "skills/frantic/self-review.md":
        assert "Pass this transcript folder to `frantic_metrics.py`" in prose
        assert 'frantic_metrics.py" "<project folder>"' in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_interrogation_includes_reviewer_questions(relative_path):
    prose = read_prose(relative_path)
    interrogation = next(line for line in prose.splitlines() if line.startswith("6. "))
    assert 'reviewer\'s "Questions for the implementer"' in interrogation
    assert "findings or decisions contradicting rules or the approved proposal" in interrogation


@pytest.mark.parametrize("relative_path", (*SKILLS, "skills/frantic/reference.md"))
def test_cli_timeout_includes_reporting_margin(relative_path):
    prose = read_prose(relative_path)
    assert "5 minutes, or 20% for budgets over 25 minutes" in prose
    assert "<stop-budget>" not in prose
    if relative_path == "skills/frantic/reference.md":
        assert prose.count("timeout <budget-plus-margin>m") == 2


def test_claude_skill_stays_within_word_budget():
    assert len(read_prose(SKILLS[0]).split()) <= 3716


def test_critic_timeouts_include_reporting_margin():
    prose = read_prose("skills/frantic/self-review.md")
    assert "30-minute budget" in prose
    assert "timeout 36m" in prose
    assert "Time budget: 15 minutes" in prose
    assert "timeout 20m" in prose
    assert "timeout 30m" not in prose
    assert "timeout 15m" not in prose
