"""Guard approved prose fixes and re-review decisions in both kits."""

from pathlib import Path
import re

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("skills/code/SKILL.md", "codex/skills/code/SKILL.md")
IMPLEMENTERS = ("agents/implementer.md", "codex/agents/frantic_implementer.toml")
DENIAL_GUIDES = (*SKILLS, "skills/code/reference.md", "docs/code.md")
STARTUP_RULES = ("hooks/session-start.md", "templates/CLAUDE.md.snippet")
GENERIC_SKILLS = ("skills/generic/SKILL.md", "codex/skills/generic/SKILL.md")
TOOLS_DIR = REPO_ROOT / "tools"
FEATURE_SLICING_RULE = (
    "Take every new ask as its own feature: slice changes so each ships, reviews and backs out on its own; "
    "bundle only parts that touch the same lines; tell the user the split in one line and nudge once when a change grows."
)


def read_prose(relative_path):
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "relative_path", (*SKILLS, *IMPLEMENTERS, "docs/code.md", "templates/docs/specs/README.md")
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


@pytest.mark.parametrize("relative_path", (*DENIAL_GUIDES, IMPLEMENTERS[1]))
def test_exec_denial_checks_assignment_before_capability(relative_path):
    prose = read_prose(relative_path)
    assert "write outside assigned files or a denied command the part does not need is a scope violation" in prose
    expected_recipient = "report to the main thread" if relative_path == IMPLEMENTERS[1] else "tell the user"
    assert f"{expected_recipient}; no hand-off, no retry, never escalate" in prose
    assert "Inside `codex exec`, denial for an assigned file the sandbox cannot reach" in prose
    assert "or a command the part needs is a capability limit:" in prose
    assert "is a capability limit:" in prose
    assert "hand the part to a Claude implementer" in prose
    assert "never rerun Codex with wider permissions" in prose
    if relative_path in IMPLEMENTERS:
        assert "report it for the main thread to hand the part" in prose
    assert "Inside `codex exec`, a denied write" in prose
    assert "Apply the same scope check to native sandbox denials" not in prose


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


@pytest.mark.parametrize("relative_path", (*SKILLS, "docs/core.md"))
def test_checkpoint_archives_old_twin_before_repo_change(relative_path):
    prose = read_prose(relative_path)
    assert "If the pinned repo changed since the previous checkpoint" in prose
    assert "rename the old recorded twin, if present, to `handoff-<date>.md`" in prose
    assert "before writing the new handoff" in prose


@pytest.mark.parametrize("relative_path", IMPLEMENTERS)
def test_helper_refusals_report_to_main_thread_in_host_terms(relative_path):
    prose = read_prose(relative_path)
    assert "never retry or re-dispatch; report to the main thread" in prose
    assert "tell the user" not in prose
    if relative_path == IMPLEMENTERS[0]:
        assert "capability limit" not in prose
        assert "scope violation" not in prose
        assert "codex exec" not in prose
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


@pytest.mark.parametrize("relative_path", (*SKILLS, *STARTUP_RULES, "docs/core.md"))
def test_handoff_twins_record_reciprocal_paths_and_archive_together(relative_path):
    prose = read_prose(relative_path)
    assert "Twin: <other handoff's full path>" in prose
    assert "on its own line" in prose
    assert "both copies" in prose
    assert "rename both the handoff and its recorded twin" in prose
    assert "to `handoff-<date>.md`" in prose


@pytest.mark.parametrize("relative_path", (*STARTUP_RULES, SKILLS[1], "docs/core.md"))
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
    ("skills/code/self-review.md", "codex/skills/code/references/limits.md"),
)
def test_critic_uses_start_folder(relative_path):
    prose = read_prose(relative_path)
    assert "session's start-folder project folder" in prose
    assert "Use the pinned repo's project folder" not in prose
    if relative_path == "skills/code/self-review.md":
        assert "Pass this transcript folder to `frantic_metrics.py`" in prose
        assert '<skill dir>/../../tools/frantic_metrics.py" "<project folder>"' in prose
        assert not re.search(r"<skill dir>/frantic_metrics\.py", prose)


@pytest.mark.parametrize("relative_path", SKILLS)
def test_interrogation_includes_reviewer_questions(relative_path):
    prose = read_prose(relative_path)
    interrogation = next(line for line in prose.splitlines() if line.startswith("6. "))
    assert 'reviewer\'s "Questions for the implementer"' in interrogation
    assert "findings or decisions contradicting rules or the approved proposal" in interrogation


@pytest.mark.parametrize("relative_path", (*SKILLS, "skills/code/reference.md"))
def test_cli_timeout_includes_reporting_margin(relative_path):
    prose = read_prose(relative_path)
    assert "5 minutes, or 20% for budgets over 25 minutes" in prose
    assert "<stop-budget>" not in prose
    if relative_path == "skills/code/reference.md":
        assert prose.count("timeout <budget-plus-margin>m") == 2


def test_claude_skill_stays_within_word_budget():
    assert len(read_prose(SKILLS[0]).split()) <= 3742


def test_critic_timeouts_include_reporting_margin():
    prose = read_prose("skills/code/self-review.md")
    assert "30-minute budget" in prose
    assert "timeout 36m" in prose
    assert "Time budget: 15 minutes" in prose
    assert "timeout 20m" in prose
    assert "timeout 30m" not in prose
    assert "timeout 15m" not in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_checkpoints_exclude_clear_invitation(relative_path):
    prose = read_prose(relative_path)
    handoff = prose.split("## 8. Handoff:", 1)[1]
    triggers = handoff.split("1. ", 1)[0]
    assert "steps 2 and 3" in triggers
    assert "steps 2, 3 and 5" not in handoff
    invitation = next(line for line in handoff.splitlines() if line.startswith("5. "))
    assert "at end of day, after step 1" in invitation.lower()
    assert "3. Tell the user the handoff path." in handoff


def test_compaction_hook_does_not_invite_clear():
    assert "/clear" not in read_prose("hooks/compaction-handoff.md")


@pytest.mark.parametrize("relative_path", (*SKILLS, *STARTUP_RULES, "docs/core.md"))
def test_each_handoff_archive_avoids_collisions(relative_path):
    archive_lines = [
        line for line in read_prose(relative_path).splitlines()
        if "`handoff-<date>.md`" in line
    ]
    assert archive_lines
    for line in archive_lines:
        assert line.count("`handoff-<date>.md`") == line.count(
            "(add `-2`, `-3`, etc. before `.md` if taken)"
        )


@pytest.mark.parametrize("relative_path", SKILLS)
def test_backfilled_rules_review_frozen_commit(relative_path):
    prose = read_prose(relative_path)
    assert "Section 6's frozen-commit review checks every backfilled rule" in prose
    assert "against code before proceeding" not in prose
    assert "before the normal spec-first flow applies" not in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_repeated_fixes_respect_ownership(relative_path):
    prose = read_prose(relative_path)
    assert "grep/fix instances in assigned files and report others for forwarding to their owners" in prose
    assert "grep/fix every instance" not in prose


@pytest.mark.parametrize("relative_path", SKILLS)
def test_handoff_defers_to_ledger(relative_path):
    assert "the ledger wins where they differ" in read_prose(relative_path)


@pytest.mark.parametrize("relative_path", ("docs/code.md", "docs/specs/README.md"))
def test_checker_readmes_link_rules_without_fixed_ranges(relative_path):
    prose = read_prose(relative_path)
    assert not re.search(r"SPEC-1 (?:through|to) SPEC-\d+", prose)
    assert "spec-checker.md" in prose


def test_self_review_requires_usable_codex_and_conditional_dashboard():
    prose = read_prose("skills/code/self-review.md")
    assert "if none or missing, skip" in prose
    assert "ignoring a repo's opt-out" not in prose
    assert "the critic gets none of that repo's material" not in prose
    assert "only when the main-thread rules name a dashboard" in prose


@pytest.mark.parametrize("relative_path", (SKILLS[1], "codex/skills/code/references/limits.md"))
def test_native_read_only_is_not_enforced_by_agent_file(relative_path):
    prose = read_prose(relative_path)
    assert "read-only is enforced only for a run using `-s read-only`; otherwise it is a brief instruction" in prose.lower()
    assert "Spawn a read-only critic" not in prose


def test_missing_codex_review_reports_unreviewed():
    for relative_path in (SKILLS[1], "docs/core.md"):
        prose = read_prose(relative_path)
        assert "review skill missing" in prose
        assert "why review did not run" in prose
        assert "run unreviewed" in prose
    assert "main thread runs the Claude reviewer" not in read_prose("codex/agents/frantic_reviewer.toml")


def test_reviewer_effort_precedence_is_explicitly_assumed():
    assert "the Agent call's effort replaces the definition's; assumed, not verified in docs" in read_prose(SKILLS[0])


def test_codex_skill_stays_within_word_budget():
    assert len(read_prose(SKILLS[1]).split()) <= 3394


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_skill_stays_within_word_budget(relative_path):
    assert len(read_prose(relative_path).split()) <= 1200


@pytest.mark.parametrize("relative_path", (*SKILLS, *GENERIC_SKILLS))
def test_every_skill_takes_each_ask_as_its_own_feature(relative_path):
    assert FEATURE_SLICING_RULE in read_prose(relative_path)


@pytest.mark.parametrize(
    ("relative_path", "ledger_name"),
    (
        (GENERIC_SKILLS[0], "`frantic-${CLAUDE_SESSION_ID}.md`"),
        (GENERIC_SKILLS[1], "`frantic-<folder name>-<YYYYMMDD-HHMM>.md`"),
    ),
)
def test_generic_ledger_keeps_frantic_prefix(relative_path, ledger_name):
    assert ledger_name in read_prose(relative_path)


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_never_assumes(relative_path):
    prose = read_prose(relative_path)
    assert "Never assume. If a request has more than one reasonable reading" in prose
    assert "ask the user before briefing anyone" in prose
    assert "never fill one with your own assumption" in prose


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_cites_a_source_for_every_claim(relative_path):
    prose = read_prose(relative_path)
    assert "Cite a source for every factual claim" in prose
    assert "Mark a claim without one as unsourced" in prose
    assert '"Not found" is a valid answer; never fill a gap with a plausible guess' in prose


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_uses_a_fresh_verifier(relative_path):
    prose = read_prose(relative_path)
    assert "a fresh verifier, not told the conclusion, checks every load-bearing claim" in prose
    assert "no claim, figure or quoted wording changed" in prose
    assert "One fix round" in prose


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_writing_ends_with_reader_test_and_check_questions(relative_path):
    prose = read_prose(relative_path)
    assert "Reader test: a fresh helper with none of the context reads the draft cold" in prose
    assert 'End with 2-3 "check these" questions, each tied to one specific claim' in prose



def test_generic_codex_brief_has_no_definition_and_skips_git_check_outside_repos():
    prose = read_prose(GENERIC_SKILLS[0])
    assert "A Codex brief carries no implementer definition" in prose
    assert "Add `--skip-git-repo-check` to the command when the pinned folder isn't a git repo" in prose
    assert "the timeout with its reporting margin, the `-o` report and the session-ID grep" in prose
    assert "as code's `reference.md`, Codex helpers, says, under the same brief rules" not in prose


@pytest.mark.parametrize("relative_path", ("hooks/compaction-handoff.md", *STARTUP_RULES))
def test_handoff_rules_name_generic_non_repo_variant(relative_path):
    prose = read_prose(relative_path)
    assert "when the ledger has a `Folder:` line (a generic run), the non-repo handoff variant" in prose
    assert "section 8 of `frantic:generic` (plugin) or `generic` (installed by hand) also applies" in prose
    assert "whichever skill the" not in prose


def test_self_review_opt_out_check_covers_non_git_folders():
    prose = read_prose("skills/code/self-review.md")
    assert (
        "For a generic run in a non-git folder (a ledger `Folder:` line), the Codex opt-out check reads "
        "that folder's CLAUDE.md and AGENTS.md exactly as it does a repo's."
    ) in prose
    assert "line per cleared repo (none for a non-git folder)" in prose


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_verifier_runs_at_main_model(relative_path):
    assert "The verifier runs at the main model with no `model` override, like code's reviewer." in read_prose(relative_path)


@pytest.mark.parametrize("relative_path", STARTUP_RULES)
def test_small_tasks_route_by_kind(relative_path):
    prose = read_prose(relative_path)
    assert (
        "small code tasks take the code skill's light path; small non-code tasks go to one generic helper, "
        "with the verifier still running when claims are load-bearing."
    ) in prose
    assert "a small task takes the code skill's light path" not in prose


def test_startup_rules_share_handoff_and_small_task_lines():
    session_start, snippet = (read_prose(path).splitlines() for path in STARTUP_RULES)
    for marker in ("small code tasks take", "the non-repo handoff variant"):
        assert [line for line in session_start if marker in line] == [line for line in snippet if marker in line]

MAIN_THREAD_GOALS = (
    "Goals, in order: accuracy, even at higher wall-clock or token cost; the main thread stays unblocked; "
    "small, exact context; wall-clock speed over token cost."
)


def test_main_thread_goals_live_in_startup_rules_not_claude_skills():
    for relative_path in STARTUP_RULES:
        assert read_prose(relative_path).count(MAIN_THREAD_GOALS) == 1, relative_path
    goals_lines = [
        [line for line in read_prose(path).splitlines() if MAIN_THREAD_GOALS in line] for path in STARTUP_RULES
    ]
    assert goals_lines[0] == goals_lines[1] == ["- " + MAIN_THREAD_GOALS]
    for relative_path in (SKILLS[0], GENERIC_SKILLS[0]):
        assert "Goals, in order" not in read_prose(relative_path), relative_path


def test_tools_readme_lists_every_script_and_only_existing_ones():
    listed = set(re.findall(r"^- `([^`]+)`:", read_prose("tools/README.md"), flags=re.MULTILINE))
    scripts = {
        path.name for path in TOOLS_DIR.iterdir()
        if path.is_file() and path.name != "README.md" and not path.name.startswith("test_")
    }
    assert listed
    assert listed <= scripts, f"listed but missing: {sorted(listed - scripts)}"
    assert scripts <= listed, f"not listed: {sorted(scripts - listed)}"


@pytest.mark.parametrize(
    ("relative_path", "shipped_learnings"),
    (
        ("skills/code/SKILL.md", "${CLAUDE_SKILL_DIR}/learnings.md"),
        ("skills/generic/SKILL.md", "${CLAUDE_SKILL_DIR}/../code/learnings.md"),
    ),
)
def test_claude_skills_keep_plugin_learnings_in_data_folder(relative_path, shipped_learnings):
    learnings_line = next(
        line for line in read_prose(relative_path).splitlines()
        if line.startswith("- Before the first helper brief of a session")
    )
    hand_install_check = f"If `${{CLAUDE_PLUGIN_DATA}}` still starts with `$` (by-hand install), the global file is `{shipped_learnings}`"
    seed_copy = f"create its folder and copy `{shipped_learnings}` there"
    assert hand_install_check in learnings_line
    assert "else it is `${CLAUDE_PLUGIN_DATA}/learnings.md`: if missing, " + seed_copy in learnings_line
    assert learnings_line.index(hand_install_check) < learnings_line.index("copy `")
    assert "Append global lessons there" in learnings_line


def test_self_review_uses_plugin_learnings_file():
    prose = read_prose("skills/code/self-review.md")
    assert (
        "`<learnings file>` is the global learnings file the loaded skill's SKILL.md names "
        "(the plugin data folder's `learnings.md` for a plugin install, else `<skill dir>/learnings.md`)"
    ) in prose
    assert 'for f in "<learnings file>" "<project folder>/learnings.md"' in prose
    assert 'cat "<learnings file>"' in prose
    assert '"<skill dir>/learnings.md"' not in prose
    assert "learnings.md in your working folder" not in prose


def test_no_doc_says_plugin_learnings_are_lost_on_update():
    doc_paths = ("README.md", *(path.relative_to(REPO_ROOT).as_posix() for path in (REPO_ROOT / "docs").glob("*.md")))
    for relative_path in doc_paths:
        prose = read_prose(relative_path)
        assert not re.search(r"(do not|don't|does not|doesn't) survive (plugin )?updates", prose), relative_path
        assert "A fix is planned" not in prose, relative_path
    for relative_path in ("docs/core.md", "docs/install.md"):
        prose = read_prose(relative_path)
        assert "${CLAUDE_PLUGIN_DATA}/learnings.md" in prose
        assert "--keep-data" in prose
        assert "checked against Claude Code's plugin docs only" in prose


def humanizer_rule_line(relative_path):
    rule_lines = [line for line in read_prose(relative_path).splitlines() if line.startswith("- Humanizer ")]
    assert len(rule_lines) == 1, relative_path
    return rule_lines[0]


HUMANIZER_NEVER_CHANGES = "must never change facts, numbers, rule IDs, code, commands, paths or quoted text"
HUMANIZER_EXCLUSIONS = ("chat replies", "helper briefs", "numbered spec rules", "handoffs", "the ledger", "learnings.md")
CODEX_HELPER_HUMANIZER_PATH = "Codex helpers read `${CLAUDE_SKILL_DIR}/../humanizer/SKILL.md` by absolute path."
CLAUDE_SKILL_HUMANIZER_LINES = {
    SKILLS[0]: (
        "- Humanizer (main-thread rules): prose in the change is humanized before the tree is frozen for review. "
        + CODEX_HELPER_HUMANIZER_PATH
    ),
    GENERIC_SKILLS[0]: (
        "- Humanizer (main-thread rules) runs before section 6's checks; a wordsmithing request goes straight to "
        "humanizer, then section 6's writing check. " + CODEX_HELPER_HUMANIZER_PATH
    ),
}


def test_main_thread_rules_carry_the_humanizer_rule_once_and_identically():
    rule_lines = [humanizer_rule_line(relative_path) for relative_path in STARTUP_RULES]
    assert rule_lines[0] == rule_lines[1]
    rule_line = rule_lines[0]
    assert rule_line.startswith("- Humanizer covers prose written to a file or sent")
    assert "(docs, READMEs, PR descriptions, commit bodies, deliverables, spec prose around numbered rules)" in rule_line
    assert HUMANIZER_NEVER_CHANGES in rule_line
    assert "Whoever writes such prose applies it as the last step" in rule_line
    assert "the main thread names it in every brief for such prose" in rule_line
    assert "Claude helpers invoke `frantic:humanizer` (plugin) or `humanizer` (by hand)" in rule_line
    assert "${CLAUDE_SKILL_DIR}" not in rule_line


@pytest.mark.parametrize("relative_path", (*STARTUP_RULES, SKILLS[1], GENERIC_SKILLS[1]))
def test_humanizer_exclusions_include_handoffs_ledger_and_learnings(relative_path):
    exclusions = humanizer_rule_line(relative_path).split("; never ", 1)[1].split(". It must never", 1)[0]
    for excluded_item in HUMANIZER_EXCLUSIONS:
        assert excluded_item in exclusions, excluded_item


@pytest.mark.parametrize("relative_path", tuple(CLAUDE_SKILL_HUMANIZER_LINES))
def test_claude_skills_keep_only_their_own_humanizer_line(relative_path):
    prose = read_prose(relative_path)
    assert humanizer_rule_line(relative_path) == CLAUDE_SKILL_HUMANIZER_LINES[relative_path]
    for long_rule_part in (HUMANIZER_NEVER_CHANGES, "never on chat replies", "frantic:humanizer", "Humanizer runs last"):
        assert long_rule_part not in prose, long_rule_part


def test_codex_code_skill_carries_the_full_humanizer_rule_without_pointing_at_generic():
    rule_line = humanizer_rule_line(SKILLS[1])
    assert rule_line.startswith("- Humanizer runs last on prose written to a file or sent")
    assert "generic/SKILL.md" not in rule_line
    assert HUMANIZER_NEVER_CHANGES in rule_line
    assert "the writer reads `~/.codex/skills/humanizer/SKILL.md` and follows it." in rule_line


def test_codex_generic_humanizes_before_verifier_and_routes_wordsmithing():
    rule_line = humanizer_rule_line(GENERIC_SKILLS[1])
    assert rule_line.startswith("- Humanizer runs last, before section 6's checks, on prose written to a file or sent")
    assert "(docs, READMEs, PR descriptions, commit bodies, deliverables, spec prose around numbered rules)" in rule_line
    assert "never on chat replies, helper briefs, numbered spec rules, handoffs, the ledger or learnings.md" in rule_line
    assert HUMANIZER_NEVER_CHANGES in rule_line
    assert "the writer reads `~/.codex/skills/humanizer/SKILL.md` and follows it." in rule_line
    assert rule_line.endswith("A wordsmithing request goes straight to humanizer, then section 6's writing check.")


def test_readme_and_docs_list_humanizer():
    readme = read_prose("README.md")
    assert "It has four skills:" in readme
    assert "- **humanizer**, which rewrites AI-sounding prose without changing what it says." in readme
    assert "| [docs/humanizer.md](docs/humanizer.md) |" in readme
    assert "frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/" in readme
    core = read_prose("docs/core.md")
    assert "| Humanizer skill | [skills/humanizer/](../skills/humanizer/) |" in core
    assert "The skills `code`, `generic`, `task-list` and `humanizer` go in `~/.claude/skills/`" in core
    assert "The skills `code`, `generic` and `humanizer` go in `~/.codex/skills/`" in core
    assert "Remove the four installed Claude skill folders (`code`, `generic`, `task-list`, `humanizer`)" in core
    assert "`~/.codex/skills/humanizer/`" in core
    humanizer_doc = read_prose("docs/humanizer.md")
    for required in (
        "b48c832f0f809c1b5658edbb838c2521b72f2413",
        "edits.patch",
        "PROVENANCE.md",
        "tools/test_humanizer_vendor.py",
        "core.hooksPath=/dev/null",
        "Never execute anything from the clone",
        "MIT-licensed, Copyright (c) 2025 Siqi Chen",
        "must never change facts, numbers, rule IDs, code, commands, paths or quoted text",
    ):
        assert required in humanizer_doc, required


def test_install_copies_humanizer_in_both_shells():
    install = read_prose("docs/install.md")
    for install_line in (
        "cp -R frantic/skills/code frantic/skills/generic frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/",
        "cp -R frantic/codex/skills/code frantic/codex/skills/generic frantic/codex/skills/humanizer ~/.codex/skills/",
        'Copy-Item -Recurse frantic\\skills\\code, frantic\\skills\\generic, frantic\\skills\\task-list, frantic\\skills\\humanizer "$HOME\\.claude\\skills\\"',
        'Copy-Item -Recurse frantic\\codex\\skills\\code, frantic\\codex\\skills\\generic, frantic\\codex\\skills\\humanizer "$HOME\\.codex\\skills\\"',
        "rm -rf ~/.claude/skills/frantic ~/.claude/skills/code ~/.claude/skills/generic ~/.claude/skills/task-list ~/.claude/skills/humanizer",
        "rm -rf ~/.codex/skills/frantic ~/.codex/skills/code ~/.codex/skills/generic ~/.codex/skills/humanizer",
        'foreach ($d in "frantic", "code", "generic", "task-list", "humanizer") { if (Test-Path "$HOME\\.claude\\skills\\$d") { Remove-Item',
        'foreach ($d in "frantic", "code", "generic", "humanizer") { if (Test-Path "$HOME\\.codex\\skills\\$d") { Remove-Item',
        "for d in frantic code generic task-list humanizer; do [ -d ~/.claude/skills/$d ] && cp -R",
        "for d in frantic code generic humanizer; do [ -d ~/.codex/skills/$d ] && cp -R",
        'foreach ($d in "frantic", "code", "generic", "task-list", "humanizer") { if (Test-Path "$HOME\\.claude\\skills\\$d") { Copy-Item',
        'foreach ($d in "frantic", "code", "generic", "humanizer") { if (Test-Path "$HOME\\.codex\\skills\\$d") { Copy-Item',
    ):
        assert install.count(install_line) == 1, install_line
    assert install.count('echo "Humanizer matches the clone"') == 2
    assert install.count('{ "Humanizer matches the clone" }') == 2
