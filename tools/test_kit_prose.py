"""Guard approved prose fixes and re-review decisions in both kits."""

import fnmatch
from pathlib import Path
import re

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("skills/code/SKILL.md", "codex/skills/code/SKILL.md")
IMPLEMENTERS = ("agents/implementer.md", "codex/agents/frantic_implementer.toml")
DENIAL_GUIDES = (*SKILLS, "skills/code/reference.md", "docs/code.md")
STARTUP_RULES = ("hooks/session-start.md", "templates/CLAUDE.md.snippet")
GENERIC_SKILLS = ("skills/generic/SKILL.md", "codex/skills/generic/SKILL.md")
HOUSEKEEPING_SKILLS = ("skills/housekeeping/SKILL.md", "codex/skills/housekeeping/SKILL.md")
HANDOFF_FORMATS = ("skills/housekeeping/handoff-format.md", "codex/skills/housekeeping/references/handoff-format.md")
SELF_REVIEWS = ("skills/housekeeping/self-review.md", "codex/skills/housekeeping/references/self-review.md")
WORKFLOW_SKILLS = (*SKILLS, *GENERIC_SKILLS)
BLANKET_ANSWER_RULE = (
    "- If a blanket answer covers items with differing recommendations, confirm its meaning in one line "
    "before acting against a recommendation."
)
TOOLS_DIR = REPO_ROOT / "tools"
AZURE_REPO_URL = "https://appsecbot@dev.azure.com/appsecbot/Automations/_git/Frantic"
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
def test_workflow_skills_use_start_folder_project_folder(relative_path):
    prose = read_prose(relative_path)
    assert "start-folder project folder" in prose
    assert "<start-folder slug>/learnings.md" in prose
    assert "regardless of the session's start folder" not in prose


@pytest.mark.parametrize("relative_path", HANDOFF_FORMATS)
def test_handoff_uses_start_folder_with_repo_copy(relative_path):
    prose = read_prose(relative_path)
    assert "<start-folder slug>/handoff.md" in prose
    assert "If the pinned repo differs, also copy the handoff" in prose
    assert "<repo slug>/handoff.md" in prose
    assert "pinned repo's absolute path, branch" in prose
    assert "regardless of the session's start folder" not in prose


@pytest.mark.parametrize("relative_path", (*HANDOFF_FORMATS, "docs/core.md"))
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


@pytest.mark.parametrize("relative_path", (*HANDOFF_FORMATS, *STARTUP_RULES, "docs/core.md"))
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


@pytest.mark.parametrize("relative_path", SELF_REVIEWS)
def test_critic_uses_start_folder(relative_path):
    prose = read_prose(relative_path)
    assert "session's start-folder project folder" in prose
    assert "Use the pinned repo's project folder" not in prose
    if relative_path == SELF_REVIEWS[0]:
        assert "Pass this transcript folder to `frantic_metrics.py`" in prose
        assert '<housekeeping dir>/../../tools/frantic_metrics.py" "<project folder>"' in prose
        assert not re.search(r"<housekeeping dir>/frantic_metrics\.py", prose)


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
    assert len(read_prose(SKILLS[0]).split()) <= 3210


def test_critic_timeouts_include_reporting_margin():
    prose = read_prose(SELF_REVIEWS[0])
    assert "30-minute budget" in prose
    assert "timeout 36m" in prose
    assert "Time budget: 15 minutes" in prose
    assert "timeout 20m" in prose
    assert "timeout 30m" not in prose
    assert "timeout 15m" not in prose


@pytest.mark.parametrize("relative_path", HOUSEKEEPING_SKILLS)
def test_checkpoints_exclude_clear_invitation(relative_path):
    prose = read_prose(relative_path)
    handoff = prose.split("## Handoff:", 1)[1]
    triggers = handoff.split("1. ", 1)[0]
    assert "steps 2 and 3" in triggers
    assert "steps 2, 3 and 5" not in handoff
    invitation = next(line for line in handoff.splitlines() if line.startswith("5. "))
    assert "at end of day, after step 1" in invitation.lower()
    assert "3. Tell the user the handoff path." in handoff


def test_compaction_hook_does_not_invite_clear():
    assert "/clear" not in read_prose("hooks/compaction-handoff.md")


@pytest.mark.parametrize("relative_path", (SKILLS[1], *HANDOFF_FORMATS, *STARTUP_RULES, "docs/core.md"))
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


@pytest.mark.parametrize("relative_path", HANDOFF_FORMATS)
def test_handoff_defers_to_ledger(relative_path):
    assert "the ledger wins where they differ" in read_prose(relative_path)


@pytest.mark.parametrize("relative_path", ("docs/code.md", "docs/specs/README.md"))
def test_checker_readmes_link_rules_without_fixed_ranges(relative_path):
    prose = read_prose(relative_path)
    assert not re.search(r"SPEC-1 (?:through|to) SPEC-\d+", prose)
    assert "spec-checker.md" in prose


def test_self_review_requires_usable_codex_and_conditional_dashboard():
    prose = read_prose(SELF_REVIEWS[0])
    assert "if none or missing, skip" in prose
    assert "ignoring a repo's opt-out" not in prose
    assert "the critic gets none of that repo's material" not in prose
    assert "only when the main-thread rules name a dashboard" in prose


@pytest.mark.parametrize("relative_path", (SKILLS[1], SELF_REVIEWS[1]))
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
    assert len(read_prose(SKILLS[1]).split()) <= 2970


SECURITY_SENSITIVE_AREAS = (
    "auth, input, paths, deserialisation, secrets, crypto, redirects, output encoding, command execution, "
    "permissions, vendored or third-party code or dependencies, or a security rule in "
)
SECOND_REVIEWER_SPAWNS = {
    SKILLS[0]: "CLAUDE.md, AGENTS.md or the spec), spawn a second `frantic:reviewer` in the same message at effort `high`, ",
    SKILLS[1]: "AGENTS.md or the spec), also spawn a second `frantic_reviewer` at `high`, ",
}


def numbered_step(prose, number):
    start = prose.index(f"\n{number}. ", prose.index("## 6. Integrate, freeze, review"))
    following = re.search(r"\n(?:\d+\. |## )", prose[start + 1:])
    return prose[start:start + 1 + following.start()]


@pytest.mark.parametrize("relative_path", SKILLS)
def test_security_sensitive_change_gets_a_second_security_only_reviewer(relative_path):
    prose = read_prose(relative_path)
    assert (
        "   - For a security-sensitive change (" + SECURITY_SENSITIVE_AREAS + SECOND_REVIEWER_SPAWNS[relative_path]
        + "its brief marked `Security only`, and mark the main brief `Security reviewer running`. "
        "Other changes keep one reviewer."
    ) in numbered_step(prose, 5)
    assert "(both reports when two ran)" in numbered_step(prose, 6)
    assert "by one reviewer with an unmarked brief, so it runs every check" in numbered_step(prose, 8)


@pytest.mark.parametrize("relative_path", ("agents/reviewer.md", "codex/agents/frantic_reviewer.toml"))
def test_reviewer_has_security_only_mode_and_main_review_skip(relative_path):
    prose = read_prose(relative_path)
    security_only_checks = (
        "`security-review` and the source-to-sink trace from check 2" if relative_path.endswith(".md") else "check 2"
    )
    assert (
        f"A brief marked `Security only` runs {security_only_checks} whatever the change, then checks 3 and 7, "
        "and nothing else. A brief marked `Security reviewer running` skips check 2, which the second reviewer owns. "
        "A brief with neither mark runs every check."
    ) in prose
    if relative_path.endswith(".md"):
        assert "If it reads another checkout, such as the shared one with an empty diff, review that range by hand and say so." in prose
        assert "3. Confirm each review that ran covered" in prose


def test_code_docs_describe_the_security_reviewer():
    assert "A security-sensitive change gets a second reviewer, run at the same time, that checks security only" in read_prose("docs/code.md")


@pytest.mark.parametrize(("relative_path", "word_budget"), ((GENERIC_SKILLS[0], 1165), (GENERIC_SKILLS[1], 1116)))
def test_generic_skill_stays_within_word_budget(relative_path, word_budget):
    assert len(read_prose(relative_path).split()) <= word_budget


@pytest.mark.parametrize("relative_path", (*SKILLS, *GENERIC_SKILLS))
def test_every_skill_takes_each_ask_as_its_own_feature(relative_path):
    assert FEATURE_SLICING_RULE in read_prose(relative_path)


@pytest.mark.parametrize(
    ("relative_path", "ledger_name"),
    (
        (GENERIC_SKILLS[0], "`frantic-${CLAUDE_SESSION_ID}.md`"),
        (GENERIC_SKILLS[1], "`frantic-<folder name>-<YYYYMMDD-HHMM>.md`"),
        (SKILLS[0], "`frantic-${CLAUDE_SESSION_ID}.md`"),
        (HOUSEKEEPING_SKILLS[0], "`frantic-${CLAUDE_SESSION_ID}.md`"),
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
def test_handoff_rules_route_to_housekeeping(relative_path):
    prose = read_prose(relative_path)
    assert "`frantic:housekeeping` (plugin) or `housekeeping` (installed by hand)" in prose
    assert "section 8 of" not in prose
    assert "whichever skill the" not in prose


@pytest.mark.parametrize("relative_path", HANDOFF_FORMATS)
def test_handoff_formats_carry_the_non_repo_variant(relative_path):
    assert "Outside a git repo, the handoff names the working folder" in read_prose(relative_path)


def test_self_review_opt_out_check_covers_non_git_folders():
    prose = read_prose(SELF_REVIEWS[0])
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
    for marker in ("small code tasks take", "`frantic:housekeeping`", "If a blanket answer covers items"):
        session_start_lines = [line for line in session_start if marker in line]
        assert session_start_lines, marker
        assert session_start_lines == [line for line in snippet if marker in line]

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
    for relative_path in (SKILLS[0], GENERIC_SKILLS[0], HOUSEKEEPING_SKILLS[0]):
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
        ("skills/code/SKILL.md", "${CLAUDE_SKILL_DIR}/../housekeeping/learnings.md"),
        ("skills/generic/SKILL.md", "${CLAUDE_SKILL_DIR}/../housekeeping/learnings.md"),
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
    prose = read_prose(SELF_REVIEWS[0])
    assert (
        "`<learnings file>` is the global learnings file housekeeping's SKILL.md names "
        "(the plugin data folder's `learnings.md` for a plugin install, else `<housekeeping dir>/learnings.md`)"
    ) in prose
    assert 'for f in "<learnings file>" "<project folder>/learnings.md"' in prose
    assert 'cat "<learnings file>"' in prose
    assert '"<housekeeping dir>/learnings.md"' not in prose
    assert "<skill dir>" not in prose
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
    assert "It has five skills:" in readme
    assert "- **humanizer**, which rewrites AI-sounding prose without changing what it says." in readme
    assert "| [docs/humanizer.md](docs/humanizer.md) |" in readme
    assert "frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/" in readme
    core = read_prose("docs/core.md")
    assert "| Humanizer skill | [skills/humanizer/](../skills/humanizer/) |" in core
    assert "The skills `code`, `generic`, `housekeeping`, `task-list` and `humanizer` go in `~/.claude/skills/`" in core
    assert "The skills `code`, `generic`, `housekeeping` and `humanizer` go in `~/.codex/skills/`" in core
    assert (
        "Remove the five installed Claude skill folders (`code`, `generic`, `housekeeping`, `task-list`, `humanizer`)"
    ) in core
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
        "cp -R frantic/skills/code frantic/skills/generic frantic/skills/housekeeping frantic/skills/task-list frantic/skills/humanizer ~/.claude/skills/",
        "cp -R frantic/codex/skills/code frantic/codex/skills/generic frantic/codex/skills/housekeeping frantic/codex/skills/humanizer ~/.codex/skills/",
        'Copy-Item -Recurse frantic\\skills\\code, frantic\\skills\\generic, frantic\\skills\\housekeeping, frantic\\skills\\task-list, frantic\\skills\\humanizer "$HOME\\.claude\\skills\\"',
        'Copy-Item -Recurse frantic\\codex\\skills\\code, frantic\\codex\\skills\\generic, frantic\\codex\\skills\\housekeeping, frantic\\codex\\skills\\humanizer "$HOME\\.codex\\skills\\"',
        "rm -rf ~/.claude/skills/frantic ~/.claude/skills/code ~/.claude/skills/generic ~/.claude/skills/housekeeping ~/.claude/skills/task-list ~/.claude/skills/humanizer",
        "rm -rf ~/.codex/skills/frantic ~/.codex/skills/code ~/.codex/skills/generic ~/.codex/skills/housekeeping ~/.codex/skills/humanizer",
        'foreach ($d in "frantic", "code", "generic", "housekeeping", "task-list", "humanizer") { if (Test-Path "$HOME\\.claude\\skills\\$d") { Remove-Item',
        'foreach ($d in "frantic", "code", "generic", "housekeeping", "humanizer") { if (Test-Path "$HOME\\.codex\\skills\\$d") { Remove-Item',
        "for d in frantic code generic housekeeping task-list humanizer; do [ -d ~/.claude/skills/$d ] && cp -R",
        "for d in frantic code generic housekeeping humanizer; do [ -d ~/.codex/skills/$d ] && cp -R",
        'foreach ($d in "frantic", "code", "generic", "housekeeping", "task-list", "humanizer") { if (Test-Path "$HOME\\.claude\\skills\\$d") { Copy-Item',
        'foreach ($d in "frantic", "code", "generic", "housekeeping", "humanizer") { if (Test-Path "$HOME\\.codex\\skills\\$d") { Copy-Item',
    ):
        assert install.count(install_line) == 1, install_line
    assert install.count('echo "Humanizer matches the clone"') == 2
    assert install.count('{ "Humanizer matches the clone" }') == 2


def code_blocks(prose, language):
    return re.findall(rf"```{language}\n(.*?)```", prose, re.S)


def test_install_dashboard_rule_keeps_the_users_whole_bullet():
    install = read_prose("docs/install.md")
    dashboard_rule = next(line for line in section(install, 4).splitlines() if line.startswith("- Dashboard bullet:"))
    assert "replace `<your watcher command>`" not in dashboard_rule
    assert "replace the whole new dashboard bullet with the user's old bullet, unchanged and byte for byte" in dashboard_rule
    assert "including any text after the watcher command" in dashboard_rule
    verify = section(install, 8)
    assert "\"<backup>/claude/CLAUDE.md\" | grep -vF '<your watcher command>'" in "".join(code_blocks(verify, "sh"))
    powershell_verify = "".join(code_blocks(verify, "powershell"))
    assert '$oldClaudeMd = "<backup>\\claude\\CLAUDE.md"' in powershell_verify
    assert "$newDashboard -cne $oldDashboard" in powershell_verify


def test_install_sh_merge_takes_every_saved_kit_learnings_file():
    install = read_prose("docs/install.md")
    merge_code = "".join(code_blocks(section(install, 6), "sh"))
    for side in ("claude", "codex"):
        saved_patterns = [
            pattern for pattern in re.findall(r"saved-learnings-[\w*?-]+\.md", merge_code) if f"-{side}-" in pattern
        ]
        assert saved_patterns, side
        for layout in ("frantic", "code", "housekeeping"):
            saved_name = f"saved-learnings-{side}-{layout}.md"
            assert any(fnmatch.fnmatchcase(saved_name, pattern) for pattern in saved_patterns), saved_name
    save_section = section(install, 3)
    assert save_section.count("belongs to the user's own housekeeping skill (step 2 backed it up)") == 2


def test_install_and_readme_name_the_azure_repo():
    install_clone = section(read_prose("docs/install.md"), 0)
    assert f"git clone {AZURE_REPO_URL} frantic" in install_clone
    assert "use that copy's URL instead" in install_clone
    readme = read_prose("README.md")
    assert f"claude plugin marketplace add {AZURE_REPO_URL}" in readme
    assert f"git clone {AZURE_REPO_URL} frantic" in readme
    for relative_path in ("README.md", "docs/core.md", "docs/install.md"):
        assert "<repo-url>" not in read_prose(relative_path), relative_path


def frontmatter(relative_path):
    prose = read_prose(relative_path)
    assert prose.startswith("---\n"), relative_path
    return prose.split("---\n", 2)[1]


def description(relative_path):
    description_line = next(
        line for line in frontmatter(relative_path).splitlines() if line.startswith("description: ")
    )
    value = description_line[len("description: "):]
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    return value


def section(prose, number):
    start = prose.index(f"\n## {number}.")
    following = prose.find("\n## ", start + 1)
    return prose[start:] if following < 0 else prose[start:following]


HOUSEKEEPING_DIR_PATH = re.compile(r"(?:<housekeeping dir>|\$\{CLAUDE_SKILL_DIR\}/\.\./housekeeping)/([^`\"\s)]+)")
CODEX_HOUSEKEEPING_PATH = re.compile(r"~/\.codex/skills/housekeeping/([^`\"\s)]*)")
RELATIVE_REFERENCES_PATH = re.compile(r"(?<![/\w.~])references/([^`\"\s)]+)")
AGENT_ROLES = ("spec-writer", "implementer", "reviewer")


def test_housekeeping_paths_resolve():
    for relative_path in HOUSEKEEPING_SKILLS:
        assert (REPO_ROOT / relative_path).is_file(), relative_path
    claude_housekeeping = REPO_ROOT / "skills" / "housekeeping"
    for skill_file in sorted((REPO_ROOT / "skills").rglob("*.md")):
        for referenced in HOUSEKEEPING_DIR_PATH.findall(skill_file.read_text(encoding="utf-8")):
            referenced = referenced.rstrip(".,;:")
            for expanded in ([referenced.replace("$f", role) for role in AGENT_ROLES] if "$f" in referenced else [referenced]):
                assert (claude_housekeeping / expanded).exists(), f"{skill_file.name}: {expanded}"
    for shared_path in (
        "../../tools/frantic_metrics.py",
        *(f"../../agents/{role}.md" for role in AGENT_ROLES),
        "../code/SKILL.md",
        "../code/reference.md",
        "../generic/SKILL.md",
    ):
        assert (claude_housekeeping / shared_path).is_file(), shared_path
    codex_housekeeping = REPO_ROOT / "codex" / "skills" / "housekeeping"
    for codex_file in sorted((REPO_ROOT / "codex").rglob("*")):
        if not codex_file.is_file() or codex_file.suffix not in (".md", ".toml", ".yaml"):
            continue
        prose = codex_file.read_text(encoding="utf-8")
        for referenced in CODEX_HOUSEKEEPING_PATH.findall(prose):
            assert (codex_housekeeping / referenced.rstrip(".,;:")).exists(), f"{codex_file.name}: {referenced}"
        if codex_housekeeping in codex_file.parents:
            for referenced in RELATIVE_REFERENCES_PATH.findall(prose):
                assert (codex_housekeeping / "references" / referenced.rstrip(".,;:")).is_file(), f"{codex_file.name}: {referenced}"


HOUSEKEEPING_SUPPORTING_FILES = (
    "skills/housekeeping/ledger-format.md",
    "skills/housekeeping/handoff-format.md",
    "skills/housekeeping/learnings.md",
    "skills/housekeeping/self-review.md",
    "codex/skills/housekeeping/references/ledger-format.md",
    "codex/skills/housekeeping/references/handoff-format.md",
    "codex/skills/housekeeping/references/self-review.md",
)


def test_housekeeping_supporting_files_have_no_substitution():
    found_files = {
        path.relative_to(REPO_ROOT).as_posix()
        for path in (
            *(REPO_ROOT / "skills" / "housekeeping").iterdir(),
            *(REPO_ROOT / "codex" / "skills" / "housekeeping" / "references").iterdir(),
        )
        if path.is_file() and path.name != "SKILL.md"
    }
    for relative_path in sorted(found_files | set(HOUSEKEEPING_SUPPORTING_FILES)):
        prose = read_prose(relative_path)
        assert "${" not in prose, relative_path
        assert "<skill dir>" not in prose, relative_path


def test_housekeeping_owns_sign_off_trigger():
    for relative_path in HOUSEKEEPING_SKILLS:
        housekeeping_description = description(relative_path)
        for trigger in ("off for the day", "signing off", "wrapping up", "checkpoint", "learning", "self-review"):
            assert trigger in housekeeping_description, (relative_path, trigger)
        assert "<" not in housekeeping_description and ">" not in housekeeping_description, relative_path
        header = frontmatter(relative_path)
        assert "disable-model-invocation: true" not in header, relative_path
        assert "user-invocable: false" not in header, relative_path
    assert len(description(HOUSEKEEPING_SKILLS[0])) < 1536
    assert 'argument-hint: "[sign-off]"' in frontmatter(HOUSEKEEPING_SKILLS[0])
    for relative_path in SKILLS:
        assert "off for the day" not in description(relative_path), relative_path


@pytest.mark.parametrize("relative_path", WORKFLOW_SKILLS)
def test_always_on_rules_stay_in_loaded_text(relative_path):
    prose = read_prose(relative_path)
    ledger_section = section(prose, 2)
    assert "After compaction or resume, re-read" in ledger_section
    assert "user decision" in ledger_section
    assert "verbatim" in ledger_section
    if relative_path == SKILLS[1]:
        assert "user decision immediately, verbatim" in ledger_section
    assert "Once helpers are spawned" in section(prose, 8)


def test_blanket_answer_rule_lives_only_in_main_thread_rules():
    blanket_lines = [
        [line for line in read_prose(path).splitlines() if line == BLANKET_ANSWER_RULE] for path in STARTUP_RULES
    ]
    assert blanket_lines[0] == blanket_lines[1] == [BLANKET_ANSWER_RULE]
    for folder in ("skills/code", "skills/generic", "skills/housekeeping", "codex/skills/generic", "codex/skills/housekeeping"):
        for path in sorted((REPO_ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in (".md", ".yaml"):
                assert "If a blanket answer covers items" not in path.read_text(encoding="utf-8"), path
    codex_code = read_prose(SKILLS[1])
    assert codex_code.count("If a blanket answer covers items") == 1
    main_thread_rules = codex_code.split("\n## 0.", 1)[1].split("\n## 1.", 1)[0]
    assert BLANKET_ANSWER_RULE in main_thread_rules


@pytest.mark.parametrize(("relative_path", "word_budget"), ((HOUSEKEEPING_SKILLS[0], 553), (HOUSEKEEPING_SKILLS[1], 396)))
def test_housekeeping_body_stays_a_routine(relative_path, word_budget):
    assert len(read_prose(relative_path).split()) <= word_budget


def test_session_start_rules_stay_within_word_budget():
    assert len(read_prose(STARTUP_RULES[0]).split()) <= 810


@pytest.mark.parametrize("relative_path", GENERIC_SKILLS)
def test_generic_reads_learnings_and_self_review_from_housekeeping(relative_path):
    prose = read_prose(relative_path)
    for old_pointer in (
        "../code/learnings.md",
        "../code/self-review.md",
        "~/.codex/skills/code/learnings.md",
        "references/limits.md",
    ):
        assert old_pointer not in prose, old_pointer


def test_moved_learnings_and_self_review_leave_no_copy_in_code():
    for relative_path in ("skills/code/learnings.md", "skills/code/self-review.md", "codex/skills/code/learnings.md"):
        assert not (REPO_ROOT / relative_path).exists(), relative_path


@pytest.mark.parametrize("relative_path", HOUSEKEEPING_SKILLS)
def test_housekeeping_has_learnings_only_trigger(relative_path):
    triggers = read_prose(relative_path).split("Triggers:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    assert (
        "- A request to record a learning: append it to the general or project learnings file as step 2 says, "
        "with no handoff."
    ) in triggers
