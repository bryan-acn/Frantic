"""Pin the vendored humanizer skill to the hashes and edit patch in its PROVENANCE.md."""

from pathlib import Path
import hashlib
import re

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_COPY = REPO_ROOT / "skills/humanizer"
CODEX_COPY = REPO_ROOT / "codex/skills/humanizer"
PROVENANCE_PATH = CLAUDE_COPY / "PROVENANCE.md"
NOT_VENDORED = {"skills/humanizer/PROVENANCE.md", "codex/skills/humanizer/PROVENANCE.md", "codex/skills/humanizer/agents/openai.yaml"}
REMOVED_PHRASES = (
    "add a specific detail you know to be true",
    "you may add a reaction",
    "When you know the real source",
    "narrowest river",
    "New York Times interview",
    "considered a delicacy",
    "O(1) lookups",
    "Two vendors publish nothing",
)
HASH_ROW = re.compile(r"^\| (\S+) \| ([0-9a-f]{64}) \|$", re.MULTILINE)
HUNK_HEADER = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    assert set(recorded_hashes) == files_on_disk - NOT_VENDORED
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
