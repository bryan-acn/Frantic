"""Pin the vendored humanizer skill to the hashes and edit patch in its PROVENANCE.md, and scan it for hidden characters."""

from pathlib import Path
import hashlib
import re
import shutil
import unicodedata

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_COPY = REPO_ROOT / "skills/humanizer"
CODEX_COPY = REPO_ROOT / "codex/skills/humanizer"
PROVENANCE_PATH = CLAUDE_COPY / "PROVENANCE.md"
UNPINNED = {"skills/humanizer/PROVENANCE.md"}
REMOVED_PHRASES = (
    "add a specific detail you know to be true",
    "you may add a reaction",
    "When you know the real source",
    "narrowest river",
    "New York Times interview",
    "considered a delicacy",
    "O(1) lookups",
    "Two vendors publish nothing",
    "request memoization",
    "heavy beat",
    "informal networking",
    "networking between sessions",
    "anything unconfirmed is flagged rather than guessed",
    "checking the merge flow for every account",
    "change its habits",
    "more predictable to users",
)
HASH_ROW = re.compile(r"^\| (\S+) \| ([0-9a-f]{64}) \|$", re.MULTILINE)
HUNK_HEADER = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
FORBIDDEN_RANGES = (
    (0x202A, 0x202E, "bidi control"),
    (0x2066, 0x2069, "bidi control"),
    (0x200B, 0x200F, "zero-width or direction mark"),
    (0x2060, 0x2060, "word joiner"),
    (0xFEFF, 0xFEFF, "zero-width no-break space"),
    (0xE0000, 0xE007F, "tag character"),
    (0xE000, 0xF8FF, "private use character"),
    (0xF0000, 0xFFFFD, "private use character"),
    (0x100000, 0x10FFFD, "private use character"),
)
ALLOWED_CONTROLS = {"\n", "\t"}
PLANTED_CHARACTERS = (
    "\u202a", "\u202e", "\u2066", "\u2069", "\u200b", "\u200f", "\u2060", "\ufeff",
    "\U000e0001", "\U000e0041", "\U000e007f", "\ue000", "\uf8ff",
    "\U000f0000", "\U000ffffd", "\U00100000", "\U0010fffd",
    "\x00", "\x1b", "\r", "\x7f", "\x85",
)


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unsafe_characters(text):
    findings = []
    for line_number, line in enumerate(text.split("\n"), 1):
        for character in line:
            code_point = ord(character)
            kind = next((name for low, high, name in FORBIDDEN_RANGES if low <= code_point <= high), None)
            if kind is None and unicodedata.category(character) == "Cc" and character not in ALLOWED_CONTROLS:
                kind = "control character"
            if kind:
                findings.append(f"line {line_number}: U+{code_point:04X} {kind}")
    return findings


def allowed_tools_lines(skill_text):
    lines = skill_text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return ["no frontmatter"]
    frontmatter = lines[1:lines.index("---", 1)]
    return [f"frontmatter line {number}: {line}" for number, line in enumerate(frontmatter, 2) if "allowed-tools" in line.lower()]


def unsafe_content_findings(copy_dirs):
    findings = []
    for copy_dir in copy_dirs:
        for path in sorted(path for path in copy_dir.rglob("*") if path.is_file()):
            try:
                text = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError as error:
                findings.append(f"{path}: not UTF-8 ({error})")
                continue
            findings.extend(f"{path}: {finding}" for finding in unsafe_characters(text))
            if path.name == "SKILL.md":
                findings.extend(f"{path}: {finding}" for finding in allowed_tools_lines(text))
    return findings


def copy_both_skill_copies(target_dir):
    copied_dirs = (target_dir / "claude/humanizer", target_dir / "codex/humanizer")
    for source_dir, copied_dir in zip((CLAUDE_COPY, CODEX_COPY), copied_dirs):
        shutil.copytree(source_dir, copied_dir)
    return copied_dirs


def provenance_hashes(section_title):
    provenance = PROVENANCE_PATH.read_text(encoding="utf-8")
    section = provenance.split(f"## {section_title}\n", 1)[1].split("\n## ", 1)[0]
    return dict(HASH_ROW.findall(section))


def apply_patch(source_bytes, patch_bytes, reverse=False):
    source_lines = source_bytes.splitlines(keepends=True)
    patch_lines = patch_bytes.splitlines(keepends=True)
    assert patch_lines[0].startswith(b"--- ") and patch_lines[1].startswith(b"+++ ")
    removed_marker, added_marker = (b"+", b"-") if reverse else (b"-", b"+")
    result_lines = []
    source_position = 0
    patch_index = 2
    while patch_index < len(patch_lines):
        header = HUNK_HEADER.match(patch_lines[patch_index])
        assert header, patch_lines[patch_index]
        old_start, old_count, new_start, new_count = (
            int(value) if value is not None else 1 for value in header.groups()
        )
        start, expected_source_count, expected_result_count = (
            (new_start, new_count, old_count) if reverse else (old_start, old_count, new_count)
        )
        hunk_begin = start - 1 if expected_source_count else start
        assert hunk_begin >= source_position
        result_lines.extend(source_lines[source_position:hunk_begin])
        source_position = hunk_begin
        source_count = result_count = 0
        patch_index += 1
        while patch_index < len(patch_lines) and not patch_lines[patch_index].startswith(b"@@"):
            marker, body = patch_lines[patch_index][:1], patch_lines[patch_index][1:]
            assert marker in (b" ", removed_marker, added_marker), patch_lines[patch_index]
            if marker in (b" ", removed_marker):
                assert source_lines[source_position] == body, f"patch does not match line {source_position + 1}"
                source_position += 1
                source_count += 1
            if marker in (b" ", added_marker):
                result_lines.append(body)
                result_count += 1
            patch_index += 1
        assert (source_count, result_count) == (expected_source_count, expected_result_count)
    result_lines.extend(source_lines[source_position:])
    return b"".join(result_lines)


def test_every_vendored_file_matches_its_provenance_hash():
    recorded_hashes = provenance_hashes("Vendored SHA-256")
    files_on_disk = {
        path.relative_to(REPO_ROOT).as_posix()
        for copy_dir in (CLAUDE_COPY, CODEX_COPY)
        for path in copy_dir.rglob("*")
        if path.is_file()
    }
    assert set(recorded_hashes) == files_on_disk - UNPINNED
    for relative_path, recorded_hash in recorded_hashes.items():
        assert sha256_of(REPO_ROOT / relative_path) == recorded_hash, relative_path


def test_claude_and_codex_copies_are_identical():
    for file_name in ("SKILL.md", "LICENSE"):
        assert (CLAUDE_COPY / file_name).read_bytes() == (CODEX_COPY / file_name).read_bytes(), file_name


def test_license_is_the_unchanged_upstream_file():
    assert sha256_of(CLAUDE_COPY / "LICENSE") == provenance_hashes("Upstream SHA-256")["LICENSE"]


def test_edit_patch_turns_upstream_skill_into_ours():
    our_skill = (CLAUDE_COPY / "SKILL.md").read_bytes()
    patch_bytes = (CLAUDE_COPY / "edits.patch").read_bytes()
    upstream_skill = apply_patch(our_skill, patch_bytes, reverse=True)
    assert hashlib.sha256(upstream_skill).hexdigest() == provenance_hashes("Upstream SHA-256")["SKILL.md"]
    assert apply_patch(upstream_skill, patch_bytes) == our_skill


def test_codex_pointer_names_the_pinned_commit():
    commit = re.search(r"^- Commit: ([0-9a-f]{40})", PROVENANCE_PATH.read_text(encoding="utf-8"), re.MULTILINE)[1]
    assert f"at commit {commit}," in (CODEX_COPY / "PROVENANCE.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("skill_path", (CLAUDE_COPY / "SKILL.md", CODEX_COPY / "SKILL.md"), ids=("claude", "codex"))
@pytest.mark.parametrize("removed_phrase", REMOVED_PHRASES)
def test_removed_phrases_stay_removed(skill_path, removed_phrase):
    assert removed_phrase not in skill_path.read_text(encoding="utf-8")


def test_no_file_in_either_copy_hides_characters_or_declares_allowed_tools():
    assert unsafe_content_findings((CLAUDE_COPY, CODEX_COPY)) == []


@pytest.mark.parametrize("planted_character", PLANTED_CHARACTERS, ids=lambda character: f"U+{ord(character):04X}")
@pytest.mark.parametrize("planted_file", ("claude/humanizer/SKILL.md", "codex/humanizer/agents/openai.yaml"))
def test_scan_flags_a_character_planted_in_a_copy(tmp_path, planted_character, planted_file):
    copied_dirs = copy_both_skill_copies(tmp_path)
    assert unsafe_content_findings(copied_dirs) == []
    target = tmp_path / planted_file
    original = target.read_bytes().decode("utf-8")
    middle = len(original) // 2
    target.write_bytes((original[:middle] + planted_character + original[middle:]).encode("utf-8"))
    findings = unsafe_content_findings(copied_dirs)
    assert len(findings) == 1 and findings[0].startswith(str(target)), findings
    assert f"U+{ord(planted_character):04X}" in findings[0]


def test_scan_accepts_tabs_line_feeds_and_ordinary_non_ascii():
    assert unsafe_characters("caf\u00e9\tna\u00efve \u2014 \u201cquoted\u201d\n\u00a9 2025\n") == []


@pytest.mark.parametrize("planted_line", ("allowed-tools: Bash", "  allowed-tools:", "Allowed-Tools: [Read]"))
def test_scan_flags_allowed_tools_in_skill_frontmatter(tmp_path, planted_line):
    copied_dirs = copy_both_skill_copies(tmp_path)
    target = copied_dirs[1] / "SKILL.md"
    target.write_bytes(target.read_bytes().replace(b"---\n", f"---\n{planted_line}\n".encode("utf-8"), 1))
    findings = unsafe_content_findings(copied_dirs)
    assert findings == [f"{target}: frontmatter line 2: {planted_line}"]
