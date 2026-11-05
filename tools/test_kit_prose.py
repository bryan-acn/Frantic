"""Guard the five approved prose fixes in both versions of the kit."""

from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("skills/frantic/SKILL.md", "codex/skills/frantic/SKILL.md")
IMPLEMENTERS = ("agents/implementer.md", "codex/agents/frantic_implementer.toml")
DENIAL_GUIDES = (*SKILLS, "skills/frantic/reference.md", "README.md")


def read_prose(relative_path):
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


@pytest.mark.parametrize("relative_path", (*SKILLS, *IMPLEMENTERS, "README.md"))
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
    assert "command execution approval is not supported in exec mode" in prose
    assert "is a capability limit: hand the part to a Claude implementer" in prose
    assert "never rerun Codex with wider permissions" in prose
    assert "Claude Code permission prompt refused by the user or auto mode" in prose
    assert "is a refusal: never retry or re-dispatch; tell the user" in prose
    assert "a denied write alone does not establish incapability" not in prose.lower()
    assert "if unclear, treat it as refusal" not in prose.lower()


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


@pytest.mark.parametrize(
    "relative_path", ("hooks/session-start.md", "templates/CLAUDE.md.snippet")
)
def test_session_start_reads_its_own_handoff(relative_path):
    prose = read_prose(relative_path)
    assert "the slug is the session's start folder path" in prose
    assert "read it before anything else" in prose
    assert "read that repo's `handoff.md`" not in prose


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
