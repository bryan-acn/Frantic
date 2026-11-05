import importlib.util
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "frantic" / "frantic_metrics.py"
_spec = importlib.util.spec_from_file_location("frantic_metrics", SCRIPT)
frantic_metrics = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(frantic_metrics)
DAY = date(2026, 10, 20)
START = datetime(2026, 10, 20, 12).astimezone()
MARKER = "PRIVATE_MESSAGE_AND_TOOL_CONTENT"


@pytest.fixture
def tmp_path(tmp_path_factory):
    # Every project has its own projects parent; sibling scans cannot see another test.
    root = tmp_path_factory.mktemp("metrics")
    project = root / "projects" / "project"
    project.mkdir(parents=True)
    return project


def assistant(message_id, seconds=0, output=10, cache_write=0, hour_write=0, content=None):
    return {"type": "assistant", "timestamp": (START + timedelta(seconds=seconds)).isoformat(),
            "message": {"id": message_id, "content": content or [{"type": "text", "text": MARKER}],
                        "usage": {"input_tokens": 20, "output_tokens": output, "cache_read_input_tokens": 30,
                                  "cache_creation_input_tokens": cache_write,
                                  "cache_creation": {"ephemeral_1h_input_tokens": hour_write}}}}


def write_transcript(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes("".join(json.dumps(entry) + "\n" for entry in entries).encode("utf-8"))
    return path


def incoming(seconds, tool_result=False):
    return {"type": "user", "timestamp": (START + timedelta(seconds=seconds)).isoformat(),
            "message": {"role": "user", "content": [{"type": "tool_result", "content": MARKER}]
                        if tool_result else MARKER}}


def run_report(project, selected_date=DAY, codex_home=None):
    codex_home = codex_home or project.parent.parent / "codex"
    completed = subprocess.run([sys.executable, "-I", str(SCRIPT), str(project), "--date", selected_date.isoformat(),
                                "--codex-home", str(codex_home)],
                               capture_output=True, text=True, timeout=15)
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    return completed.stdout


def test_message_id_dedupe(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("response"), assistant("response")])
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"]["main thread"]["output"] == 10
    assert session["stages"]["main thread"]["fresh input"] == 20
    assert "10 / 20 / 30 / 0 / 100.0" in run_report(tmp_path)


@pytest.mark.parametrize("agent_type, stage", [("spec-writer", "spec writer"), ("frantic:spec-writer", "spec writer"),
                                                ("implementer", "implementer"), ("frantic:implementer", "implementer"),
                                                ("reviewer", "reviewer"), ("frantic:reviewer", "reviewer"),
                                                ("PRIVATE_TYPE", "other helpers")])
def test_agent_tool_result_stage_link(tmp_path, agent_type, stage):
    entries = [assistant("spawn", content=[{"type": "tool_use", "name": "Agent", "id": "tool-1",
                                           "input": {"subagent_type": agent_type, "prompt": MARKER}}]),
               {"type": "user", "timestamp": START.isoformat(), "toolUseResult": {"agentId": "helper"},
                "message": {"content": [{"type": "tool_result", "tool_use_id": "tool-1", "content": MARKER}]}}]
    path = write_transcript(tmp_path / "12345678-session.jsonl", entries)
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [assistant("helper-response", output=75)])
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"][stage]["output"] == 75
    assert session["helpers"][stage] == 1
    assert "PRIVATE_TYPE" not in run_report(tmp_path)


def test_nested_helper_inherits_root_stage(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [
        assistant("main", content=[{"type": "tool_use", "name": "Agent", "id": "spawn",
                                    "input": {"subagent_type": "frantic:reviewer"}}]),
        {"type": "user", "timestamp": START.isoformat(), "toolUseResult": {"agentId": "parent"},
         "message": {"content": [{"type": "tool_result", "tool_use_id": "spawn"}]}}])
    folder = tmp_path / "12345678-session" / "subagents"
    write_transcript(folder / "agent-parent.jsonl", [assistant("parent", output=25)])
    write_transcript(folder / "agent-child.jsonl", [assistant("child", output=50)])
    (folder / "agent-parent.meta.json").write_bytes(b'{"agentType":"frantic:reviewer"}')
    (folder / "agent-child.meta.json").write_bytes(b'{"agentType":"general-purpose","parentAgentId":"parent"}')
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"]["reviewer"]["output"] == 75
    assert session["helpers"]["reviewer"] == 1
    assert session["nested helpers"] == 1
    assert "helper count reviewer | 1 | 1" in run_report(tmp_path)
    assert "nested helpers | 1 | 1" in run_report(tmp_path)


@pytest.mark.parametrize("gap, count", [(299, 0), (300, 0), (301, 1)])
def test_cold_resume_boundary(tmp_path, gap, count):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [
        assistant("first"), incoming(gap), assistant("second", gap + 1, cache_write=123),
        assistant("second", gap + 2, cache_write=123)])
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["cold resumes"]["count"] == count
    assert session["cold resumes"]["cache write"] == 123 * count


def test_helper_long_tool_wait_is_not_cold_resume(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [
        assistant("first"), incoming(301, tool_result=True), assistant("second", 302, cache_write=123)])
    assert frantic_metrics.session_metrics(path, DAY)["cold resumes"]["count"] == 0


def test_main_thread_gap_is_not_cold_resume(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [
        assistant("first"), incoming(301), assistant("second", 302, cache_write=123)])
    assert frantic_metrics.session_metrics(path, DAY)["cold resumes"]["count"] == 0


def test_response_gap_without_incoming_message_is_not_cold_resume(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [
        assistant("first"), assistant("second", 301, cache_write=123)])
    assert frantic_metrics.session_metrics(path, DAY)["cold resumes"]["count"] == 0


def test_date_filter_and_previous_day_cold_resume(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("yesterday", -86400, output=900), assistant("today", output=15)])
    write_transcript(tmp_path / "87654321-old.jsonl", [assistant("old", -86400)])
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"]["main thread"]["output"] == 15
    assert session["cold resumes"]["count"] == 0
    output = run_report(tmp_path)
    assert "12345678" in output
    assert "87654321" not in output
    assert "900" not in output


def test_session_selected_by_helper_activity(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("old", -86400)])
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [assistant("today")])
    assert "12345678" in run_report(tmp_path)


def test_only_invalid_json_objects_are_skipped_and_counted(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("good"), {}, [],
        {"type": "assistant", "timestamp": START.isoformat(), "message": {"usage": {}}},
        {"type": "assistant", "timestamp": START.isoformat(), "message": {"id": "bad", "usage": {"input_tokens": "bad"}}}])
    with path.open("ab") as transcript:
        transcript.write(b'not json\n\xff\n')
    output = run_report(tmp_path)
    assert "Skipped lines: 3" in output
    assert "10 / 20 / 30 / 0 / 100.0" in output


def test_unused_entry_types_without_timestamps_are_ignored(tmp_path):
    entries = [assistant("good")]
    entries.extend({"type": entry_type, "content": MARKER} for entry_type in (
        "user", "system", "summary", "progress", "ai-title", "api-request-blob",
        "atis-latch", "file-history-snapshot", "last-prompt", "tools-used"))
    write_transcript(tmp_path / "12345678-session.jsonl", entries)
    output = run_report(tmp_path)
    assert "Skipped lines: 0" in output
    assert MARKER not in output


def test_no_content_leaks_and_report_stays_under_40_lines(tmp_path):
    for index in range(45):
        write_transcript(tmp_path / f"{index:08x}-session.jsonl", [assistant(f"response-{index}")])
    output = run_report(tmp_path)
    assert MARKER not in output
    assert "response-" not in output
    assert "session" not in output
    assert len(output.splitlines()) < 40
    assert "main thread" in output
    assert "totals" in output
    assert "Skipped lines: 0" in output


def test_cache_ttl_weights_and_session_shares(tmp_path):
    usage = frantic_metrics.token_usage(assistant("one", cache_write=100, hour_write=40)["message"]["usage"])
    assert frantic_metrics.weighted_tokens(usage) == 20 + 50 + 3 + 60 * 1.25 + 40 * 2
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("one", cache_write=100, hour_write=40)])
    report = run_report(tmp_path)
    assert "10 / 20 / 30 / 100 / 100.0" in report
    assert frantic_metrics.session_metrics(path, DAY)["skipped"] == 0


def test_empty_project(tmp_path):
    report = run_report(tmp_path)
    assert "main thread | 0 / 0 / 0 / 0 / 0.0" in report
    assert "cold resumes (>5 minutes idle), count / cache write | 0 / 0" in report


def test_default_date_is_local_today(tmp_path):
    entry = assistant("today")
    entry["timestamp"] = datetime.now().astimezone().isoformat()
    write_transcript(tmp_path / "12345678-session.jsonl", [entry])
    completed = subprocess.run([sys.executable, "-I", str(SCRIPT), str(tmp_path),
                                "--codex-home", str(tmp_path.parent.parent / "codex")],
                               capture_output=True, text=True, timeout=15)
    assert completed.returncode == 0
    assert "12345678" in completed.stdout
    assert "10 / 20 / 30 / 0 / 100.0" in completed.stdout


def test_shares_and_totals_include_helper_usage(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    write_transcript(tmp_path / "12345678-session" / "subagents" / "agent-helper.jsonl", [assistant("helper")])
    write_transcript(tmp_path / "87654321-session.jsonl", [assistant("another-main")])
    output = run_report(tmp_path)
    assert "main thread | 10 / 20 / 30 / 0 / 50.0 | 10 / 20 / 30 / 0 / 100.0 | 20 / 40 / 60 / 0 / 66.7" in output
    assert "other helpers | 10 / 20 / 30 / 0 / 50.0 | 0 / 0 / 0 / 0 / 0.0 | 10 / 20 / 30 / 0 / 33.3" in output


def test_timestamp_offset_uses_local_day():
    timestamp = START.astimezone().isoformat()
    utc_timestamp = START.astimezone(timezone.utc).isoformat()
    assert frantic_metrics.local_timestamp(timestamp).date() == DAY
    assert frantic_metrics.local_timestamp(utc_timestamp).date() == DAY


def codex_entry(kind, payload, seconds=0):
    return {"type": kind, "timestamp": (START + timedelta(seconds=seconds)).isoformat(), "payload": payload}


def codex_tokens(run_id, response_id="response", seconds=0, **changes):
    usage = {"input_tokens": 100, "cached_input_tokens": 30, "cache_write_input_tokens": 10, "output_tokens": 50}
    usage.update(changes)
    return codex_entry("token_usage_record", {"session_id": run_id, "thread_id": run_id,
                                              "response_id": response_id, "usage": usage}, seconds)


def write_codex(project, run_id, entries=(), seconds=0, parent=None, source="exec", thread_source="user"):
    metadata = {"id": run_id, "timestamp": (START + timedelta(seconds=seconds)).isoformat(),
                "source": source, "thread_source": thread_source, "cwd": MARKER}
    if parent:
        metadata.update(parent_thread_id=parent, session_id=parent)
    path = project.parent.parent / "codex" / "sessions" / "2020" / "01" / "01" / f"rollout-{run_id}.jsonl"
    return write_transcript(path, [codex_entry("session_meta", metadata, seconds), *entries])


def link_entry(run_id, seconds=0):
    entry = incoming(seconds, tool_result=True)
    entry["message"]["content"][0]["content"] = json.dumps({"thread_id": run_id})
    return entry


def report_cells(report, row):
    return next(line.split(" | ")[1:] for line in report.splitlines() if line.startswith(row + " | "))


def agent_call(tool_id, seconds=0, description="part", agent_type="implementer", name="Agent", command=None):
    arguments = {"description": description, "subagent_type": agent_type, "prompt": MARKER}
    if command is not None:
        arguments = {"command": command}
    return assistant("message-" + tool_id, seconds, content=[{"type": "tool_use", "name": name,
                                                            "id": tool_id, "input": arguments}])


def agent_result(tool_id, agent_id, seconds=0):
    entry = incoming(seconds, tool_result=True)
    entry["message"]["content"][0]["tool_use_id"] = tool_id
    entry["toolUseResult"] = {"agentId": agent_id}
    return entry


def test_codex_linked_raw_tokens_and_claude_shares(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("claude"), link_entry("run")])
    write_codex(tmp_path, "run", [codex_tokens("run")])
    report = run_report(tmp_path)
    assert report_cells(report, "main thread") == ["10 / 20 / 30 / 0 / 100.0"] * 2
    assert report_cells(report, "codex helpers") == ["50 / 60 / 30 / 10"] * 2
    assert report_cells(report, "helper count codex helpers") == ["1", "1"]
    assert report_cells(report, "unlinked codex") == ["-", "0 / 0 / 0 / 0 / 0"]


def test_codex_only_activity_selects_session_and_resumed_old_rollout(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("old-run", -86400)])
    write_codex(tmp_path, "old-run", [codex_tokens("old-run", seconds=120)], seconds=-86400)
    report = run_report(tmp_path)
    assert report_cells(report, "stage") == ["12345678", "totals"]
    assert report_cells(report, "main thread") == ["0 / 0 / 0 / 0 / 0.0"] * 2
    assert report_cells(report, "codex helpers") == ["50 / 60 / 30 / 10"] * 2
    assert report_cells(report, "helper count codex helpers") == ["0", "0"]


@pytest.mark.parametrize("text", ["run", '{"session_id":"run"}', '{"thread_id":"run-extra"}',
                                  '{"not_thread_id":"run"}', 'thread_id: run'])
def test_codex_near_matches_do_not_link(tmp_path, text):
    entry = incoming(0)
    entry["message"]["content"] = text
    write_transcript(tmp_path / "12345678-session.jsonl", [entry])
    write_codex(tmp_path, "run", [codex_tokens("run")])
    report = run_report(tmp_path)
    assert report_cells(report, "codex helpers") == ["0 / 0 / 0 / 0"] * 2
    assert report_cells(report, "unlinked codex") == ["-", "1 / 50 / 60 / 30 / 10"]


@pytest.mark.parametrize("first_seconds, expected", [(-60, "50 / 60 / 30 / 10"), (0, "50 / 60 / 30 / 10"),
                                                        (60, "0 / 0 / 0 / 0")])
def test_codex_duplicate_links_use_earliest_then_filename(tmp_path, first_seconds, expected):
    write_transcript(tmp_path / "11111111-first.jsonl", [link_entry("run", first_seconds)])
    write_transcript(tmp_path / "22222222-second.jsonl", [link_entry("run")])
    write_codex(tmp_path, "run", [codex_tokens("run")])
    cells = report_cells(run_report(tmp_path), "codex helpers")
    assert cells[0] == expected
    assert sorted(cells[:2]) == ["0 / 0 / 0 / 0", "50 / 60 / 30 / 10"]
    assert cells[2] == "50 / 60 / 30 / 10"


def test_codex_helper_transcript_link_and_subthread_tokens(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    write_transcript(tmp_path / "12345678-session/subagents/agent-helper.jsonl", [link_entry("run")])
    write_codex(tmp_path, "run", [codex_tokens("run")])
    write_codex(tmp_path, "child", [codex_tokens("child", "child-response")], parent="run", thread_source="subagent")
    write_codex(tmp_path, "guardian", [codex_tokens("run", "guardian-response")], parent="run", thread_source="guardian_review")
    write_codex(tmp_path, "old-child", [], seconds=-86400, parent="run", thread_source="subagent")
    report = run_report(tmp_path)
    assert report_cells(report, "codex helpers") == ["150 / 180 / 90 / 30"] * 2
    assert report_cells(report, "helper count codex helpers") == ["1", "1"]
    assert report_cells(report, "nested helpers") == ["1", "1"]


def test_codex_response_deduplication_and_day_filter(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    record = codex_tokens("run")
    write_codex(tmp_path, "run", [record, record, codex_tokens("run", "yesterday", -86400)])
    write_codex(tmp_path, "child", [record], parent="run", thread_source="subagent")
    assert report_cells(run_report(tmp_path), "codex helpers") == ["50 / 60 / 30 / 10"] * 2


@pytest.mark.parametrize("field, value", [("input_tokens", None), ("output_tokens", -1), ("output_tokens", True),
    ("cached_input_tokens", 101), ("cache_write_input_tokens", 71), ("input_tokens", "100"),
    ("cache_write_input_tokens", 0.0)])
def test_codex_invalid_usage_ignored_without_skips(tmp_path, field, value):
    record = codex_tokens("run", **{field: value})
    if value is None:
        del record["payload"]["usage"][field]
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    write_codex(tmp_path, "run", [record])
    report = run_report(tmp_path)
    assert report_cells(report, "codex helpers") == ["0 / 0 / 0 / 0"] * 2
    assert "Skipped lines: 0" in report


def test_codex_skipped_lines_and_missing_home(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main"), []])
    path = write_codex(tmp_path, "run", [[], {}, {"type": "token_usage_record"}])
    with path.open("ab") as stream:
        stream.write(b'not-json\nnull\n')
    assert "Skipped lines: 4" in run_report(tmp_path)
    assert "Skipped lines: 1" in run_report(tmp_path, codex_home=tmp_path / "missing")


def test_unreadable_codex_home_is_empty(tmp_path, monkeypatch):
    def unreadable(*arguments, **keywords):
        raise PermissionError("fixture")
    monkeypatch.setattr(Path, "rglob", unreadable)
    assert frantic_metrics.read_codex_sessions(tmp_path) == ([], 0)


def test_wall_clock_day_bounds_and_sum(tmp_path):
    write_transcript(tmp_path / "11111111-session.jsonl", [incoming(-86400), link_entry("run"), incoming(119)])
    write_transcript(tmp_path / "11111111-session/subagents/agent-child.jsonl", [incoming(150)])
    write_codex(tmp_path, "run", [codex_tokens("run", seconds=239)])
    write_transcript(tmp_path / "22222222-session.jsonl", [incoming(0), incoming(119), incoming(86400)])
    assert report_cells(run_report(tmp_path), "wall-clock minutes") == ["3", "1", "4"]


@pytest.mark.parametrize("skill", ["code-review", "plugin:security-review"])
def test_review_skill_and_descendants_excluded_from_nested(tmp_path, skill):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [agent_call("spawn", agent_type="reviewer"),
                                                               agent_result("spawn", "parent")])
    folder = tmp_path / "12345678-session/subagents"
    fork = incoming(1)
    fork["toolUseResult"] = {"status": "forked", "commandName": skill, "agentId": "review"}
    write_transcript(folder / "agent-parent.jsonl", [fork, agent_call("nested"), agent_result("nested", "regular")])
    for agent_id, parent in (("review", "parent"), ("descendant", "review"), ("regular", "parent")):
        write_transcript(folder / f"agent-{agent_id}.jsonl", [assistant(agent_id)])
        (folder / f"agent-{agent_id}.meta.json").write_bytes(json.dumps({"parentAgentId": parent}).encode())
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["nested helpers"] == 1
    assert session["stages"]["reviewer"]["output"] == 40


def test_claude_dedupe_across_transcripts_and_metadata_fallback(tmp_path):
    path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("shared")])
    folder = tmp_path / "12345678-session/subagents"
    write_transcript(folder / "agent-helper.jsonl", [assistant("shared"), assistant("unique")])
    (folder / "agent-helper.meta.json").write_bytes(b'{"agentType":"frantic:spec-writer"}')
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"]["main thread"]["output"] == 10
    assert session["stages"]["spec writer"]["output"] == 10
    metadata = {"first": {"parentAgentId": "second", "agentType": "implementer"},
                "second": {"parentAgentId": "first"}}
    assert frantic_metrics.stage_for("first", {}, metadata) == "implementer"


@pytest.mark.parametrize("field, value", [("output_tokens", False), ("input_tokens", None),
    ("cache_read_input_tokens", -1), ("cache_creation_input_tokens", 1.5)])
def test_claude_invalid_counts_add_no_tokens(tmp_path, field, value):
    entry = assistant("invalid")
    entry["message"]["usage"][field] = value
    write_transcript(tmp_path / "12345678-session.jsonl", [entry])
    report = run_report(tmp_path)
    assert report_cells(report, "main thread") == ["0 / 0 / 0 / 0 / 0.0"] * 2
    assert "Skipped lines: 0" in report


def test_claude_invalid_hour_cache_write(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("invalid", cache_write=1, hour_write=2)])
    assert report_cells(run_report(tmp_path), "main thread") == ["0 / 0 / 0 / 0 / 0.0"] * 2


def test_claude_failed_helpers_and_respawned_parts(tmp_path):
    entries = [agent_call("old", -86400), agent_result("old", "failed", -86400),
               agent_call("again"), agent_result("again", "new"),
               agent_call("different-type", agent_type="reviewer"),
               agent_call("different-part", description="other")]
    for seconds, agent_id, status in ((0, "failed", "failed"), (1, "failed", "stopped"),
                                     (2, "new", "killed"), (3, "nested", "failed"), (4, "new", "completed")):
        entry = incoming(seconds)
        entry["message"]["content"] = f"<task-notification><task-id>{agent_id}</task-id><status>{status}</status><summary>{MARKER}</summary></task-notification>"
        entries.append(entry)
    write_transcript(tmp_path / "12345678-session.jsonl", entries)
    report = run_report(tmp_path)
    assert report_cells(report, "failed or stopped helpers") == ["2", "2"]
    assert report_cells(report, "respawned parts") == ["1", "1"]
    assert report_cells(report, "helper count implementer") == ["1", "1"]


@pytest.mark.parametrize("events, expected", [
    ([("task_started", 0)], 1),
    ([("task_started", 0), ("turn_aborted", 1), ("task_complete", 2)], 1),
    ([("task_started", 0), ("task_complete", 86400)], 0),
    ([("task_started", -86400), ("turn_aborted", 0)], 0),
    ([("task_started", 0), ("task_complete", 1)], 0),
    ([("task_complete", -1), ("task_started", 0)], 1),
])
def test_codex_failed_or_unfinished_turns(tmp_path, events, expected):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    write_codex(tmp_path, "run", [codex_entry("event_msg", {"type": kind, "turn_id": "turn"}, seconds)
                                  for kind, seconds in events])
    assert report_cells(run_report(tmp_path), "failed or stopped helpers") == [str(expected)] * 2


@pytest.mark.parametrize("command, parts", [
    ('codex exec -o "/tmp/codex-part-report.md" "prompt"', ["part"]),
    (r'codex exec -o "C:\scratch pad\codex-part-report.md" "prompt"', ["part"]),
    ("codex exec -o '/tmp/codex-part-report.md' prompt", ["part"]),
    ('codex exec resume id -o "codex-part-report.md"', []),
    ('codex exec -o "codex-part-report-2.md"', []),
    ('codex exec -o "other-part-report.md"', []),
    ('codex -o "codex-part-report.md"', []),
    ('echo "codex exec -o codex-part-report.md"', []),
])
def test_fresh_codex_launch_shapes(command, parts):
    assert frantic_metrics.fresh_codex_parts(command) == parts


def test_codex_respawns_count_fresh_launches_only(tmp_path):
    commands = [('codex exec -o "C:/scratch/codex-part-report.md"', -86400),
                ('codex exec -o "/other/codex-part-report.md"', 0),
                ('codex exec resume id -o "codex-part-report.md"', 1),
                ('codex exec -o "codex-part-report-2.md"', 2),
                ('codex exec -o "codex-another-report.md"', 3),
                ('codex exec -o "codex-part-report.md"', 4)]
    entries = [agent_call(str(index), seconds, name="Bash", command=command)
               for index, (command, seconds) in enumerate(commands)]
    entries.append(entries[-1])
    write_transcript(tmp_path / "12345678-session.jsonl", entries)
    assert report_cells(run_report(tmp_path), "respawned parts") == ["2", "2"]


@pytest.mark.parametrize("helper_link", [False, True])
def test_unlinked_excludes_other_projects_and_non_exec_runs(tmp_path, helper_link):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main")])
    sibling = tmp_path.parent / "sibling"
    write_transcript(sibling / "other.jsonl", [] if helper_link else [link_entry("other-run")])
    if helper_link:
        write_transcript(sibling / "other/subagents/agent-other.jsonl", [link_entry("other-run")])
    write_codex(tmp_path, "other-run", [codex_tokens("other-run", "other-response")])
    write_codex(tmp_path, "interactive", [codex_tokens("interactive", "interactive-response")], source="vscode")
    write_codex(tmp_path, "unlinked", [codex_tokens("unlinked", "unlinked-response")])
    write_codex(tmp_path, "child", [codex_tokens("unlinked", "child-response")], parent="unlinked", thread_source="subagent")
    write_codex(tmp_path, "old", [codex_tokens("old", "old-response", -86400)], seconds=-86400)
    report = run_report(tmp_path)
    assert report_cells(report, "unlinked codex") == ["-", "1 / 100 / 120 / 60 / 20"]
    assert report_cells(report, "codex helpers") == ["0 / 0 / 0 / 0"] * 2
    assert report_cells(report, "nested helpers") == ["0", "0"]
    assert report_cells(report, "wall-clock minutes") == ["0", "0"]


def test_content_free_security_payloads_and_benign_numbers(tmp_path):
    linked_id = MARKER + "_LINKED_SESSION"
    unlinked_id = MARKER + "_UNLINKED_SESSION"
    entries = [assistant("private-response"), link_entry(linked_id),
               agent_call("tool", description=MARKER, agent_type=MARKER), agent_result("tool", MARKER + "_AGENT"),
               agent_call("bash", name="Bash", command=f'codex exec -o "codex-{MARKER}-report.md" "{MARKER}"')]
    notification = incoming(30)
    notification["message"]["content"] = f"<task-notification><task-id>{MARKER}_AGENT</task-id><status>failed</status><summary>{MARKER}</summary></task-notification>"
    entries.append(notification)
    write_transcript(tmp_path / f"12345678-{MARKER}.jsonl", entries)
    write_transcript(tmp_path / f"{MARKER}.jsonl", [assistant("unknown")])
    for run_id in (linked_id, unlinked_id):
        write_codex(tmp_path, run_id, [codex_tokens(run_id, run_id + "_RESPONSE"),
            codex_entry("response_item", {"content": MARKER}),
            codex_entry("event_msg", {"type": "task_started", "turn_id": MARKER + "_TURN"})])
        write_codex(tmp_path, run_id + "_THREAD", [codex_tokens(run_id, run_id + "_CHILD_RESPONSE")],
                    parent=run_id, thread_source="subagent")
    report = run_report(tmp_path)
    assert MARKER not in report
    assert "private-response" not in report and "tool" not in report
    assert report_cells(report, "stage") == ["12345678", "unknown", "totals"]
    assert report_cells(report, "codex helpers") == ["100 / 120 / 60 / 20", "0 / 0 / 0 / 0", "100 / 120 / 60 / 20"]
    assert report_cells(report, "unlinked codex") == ["-", "-", "1 / 100 / 120 / 60 / 20"]
    assert len(report.splitlines()) < 40


def test_report_row_order(tmp_path):
    report = run_report(tmp_path)
    rows = [line.split(" | ")[0] for line in report.splitlines()[2:]]
    assert rows == ["stage", *frantic_metrics.STAGES,
                    *("helper count " + stage for stage in frantic_metrics.STAGES[1:]),
                    "nested helpers", "cold resumes (>5 minutes idle), count / cache write",
                    "wall-clock minutes", "failed or stopped helpers", "respawned parts", "unlinked codex", "Skipped lines: 0"]


def test_default_codex_home_uses_fixture_home(tmp_path, monkeypatch, capsys):
    fixture_home = tmp_path.parent.parent / "home"
    fixture_home.mkdir()
    write_codex(tmp_path, "unlinked", [codex_tokens("unlinked")])
    (tmp_path.parent.parent / "codex").rename(fixture_home / ".codex")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fixture_home))
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path), "--date", DAY.isoformat()])
    frantic_metrics.main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert report_cells(captured.out, "unlinked codex") == ["1 / 50 / 60 / 30 / 10"]


def test_codex_tokens_can_link_by_thread_id_alone(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    record = codex_tokens("run")
    del record["payload"]["session_id"]
    write_codex(tmp_path, "run", [record])
    assert report_cells(run_report(tmp_path), "codex helpers") == ["50 / 60 / 30 / 10"] * 2


def test_explicit_codex_subthread_link(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("child")])
    write_codex(tmp_path, "run", [], seconds=-86400)
    record = codex_tokens("run")
    record["payload"]["thread_id"] = "child"
    write_codex(tmp_path, "child", [record], parent="run", thread_source="subagent")
    report = run_report(tmp_path)
    assert report_cells(report, "codex helpers") == ["50 / 60 / 30 / 10"] * 2
    assert report_cells(report, "helper count codex helpers") == ["0", "0"]


def test_invalid_codex_metadata_and_missing_response_ids_are_ignored(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    record = codex_tokens("run")
    record["payload"].pop("response_id")
    path = write_codex(tmp_path, "run", [record])
    write_transcript(path.parent / "invalid.jsonl", [codex_entry("session_meta", {"id": []}), {}, []])
    write_transcript(path.parent / "invalid-child.jsonl", [codex_entry("session_meta", {
        "id": "invalid-child", "parent_thread_id": "run", "session_id": [], "thread_source": "subagent"})])
    report = run_report(tmp_path)
    assert report_cells(report, "codex helpers") == ["0 / 0 / 0 / 0"] * 2
    assert "Skipped lines: 1" in report


def test_each_codex_run_counts_failure_once_after_resume(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    events = [("task_started", "first", 0), ("turn_aborted", "first", 1),
              ("task_started", "second", 2), ("turn_aborted", "second", 3),
              ("task_started", "third", 4), ("task_complete", "third", 5)]
    write_codex(tmp_path, "run", [codex_entry("event_msg", {"type": kind, "turn_id": turn_id}, seconds)
                                 for kind, turn_id, seconds in events])
    assert report_cells(run_report(tmp_path), "failed or stopped helpers") == ["1", "1"]


def test_unlinked_tokens_deduplicate_without_affecting_other_rows(tmp_path):
    record = codex_tokens("run")
    write_codex(tmp_path, "run", [record, record])
    write_codex(tmp_path, "child", [record], parent="run", thread_source="subagent")
    report = run_report(tmp_path)
    assert report_cells(report, "unlinked codex") == ["1 / 50 / 60 / 30 / 10"]
    assert report_cells(report, "helper count codex helpers") == ["0"]
    assert report_cells(report, "codex helpers") == ["0 / 0 / 0 / 0"]
    assert report_cells(report, "nested helpers") == ["0"]


def test_invalid_project_and_unreadable_transcripts(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path / "missing"), "--codex-home", str(tmp_path / "codex")])
    with pytest.raises(SystemExit) as error:
        frantic_metrics.main()
    assert error.value.code == 1
    assert capsys.readouterr().err == "Project folder is unavailable.\n"
    write_transcript(tmp_path / "12345678-session.jsonl", [])
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path), "--codex-home", str(tmp_path / "codex")])
    def unreadable(path):
        raise PermissionError("private path")
    monkeypatch.setattr(frantic_metrics, "read_entries", unreadable)
    with pytest.raises(SystemExit) as error:
        frantic_metrics.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == "Cannot read project transcripts.\n"


def test_project_resolve_loop_reports_one_read_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path), "--codex-home", str(tmp_path / "codex")])
    original_resolve = Path.resolve

    def resolve_with_loop(path, *arguments, **keywords):
        if path == tmp_path:
            raise RuntimeError(f"Symlink loop from {path}")
        return original_resolve(path, *arguments, **keywords)

    monkeypatch.setattr(Path, "resolve", resolve_with_loop)
    with pytest.raises(SystemExit) as error:
        frantic_metrics.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == "Cannot read project transcripts.\n"
    assert "Traceback" not in captured.err and str(tmp_path) not in captured.err


def run_report_in_process(project, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(project), "--date", DAY.isoformat(),
                                     "--codex-home", str(project.parent.parent / "codex")])
    assert frantic_metrics.main() is None
    captured = capsys.readouterr()
    assert captured.err == ""
    return captured.out


@pytest.mark.parametrize("shape, expected", [
    ("tool-result-string", 0), ("tool-result-list", 0), ("text-list", 0),
    ("human", 0), ("peer", 0), ("null-origin", 0), ("unknown-origin", 0),
    ("task-notification", 1), ("absent-origin", 1),
])
def test_failed_notification_requires_delivered_message_shape(tmp_path, shape, expected):
    text = "<task-notification><task-id>helper</task-id><status>failed</status></task-notification>"
    entry = incoming(1)
    entry["message"]["content"] = text
    if shape.startswith("tool-result"):
        content = text if shape == "tool-result-string" else [{"type": "text", "text": text}]
        entry["message"]["content"] = [{"type": "tool_result", "content": content}]
    elif shape == "text-list":
        entry["message"]["content"] = [{"type": "text", "text": text}]
    elif shape != "absent-origin":
        entry["origin"] = None if shape == "null-origin" else {"kind": shape}
    write_transcript(tmp_path / "12345678-session.jsonl", [agent_call("spawn"), agent_result("spawn", "helper"), entry, entry])
    assert report_cells(run_report(tmp_path), "failed or stopped helpers") == [str(expected)] * 2


def auxiliary_scan_fixture(project):
    write_transcript(project / "12345678-session.jsonl", [assistant("main"), link_entry("linked")])
    write_codex(project, "linked", [codex_tokens("linked", "linked-response")])
    write_codex(project, "unlinked", [codex_tokens("unlinked", "unlinked-response")])
    write_codex(project, "foreign", [codex_tokens("foreign", "foreign-response")])
    sibling = project.parent / "sibling"
    write_transcript(sibling / "other.jsonl", [link_entry("foreign")])
    return sibling


@pytest.mark.parametrize("location", ["foreign", "helper", "codex"])
@pytest.mark.parametrize("failure", ["directory", "open", "mid-read", "vanished"])
def test_unreadable_auxiliary_file_preserves_every_other_file(tmp_path, monkeypatch, capsys, location, failure):
    sibling = auxiliary_scan_fixture(tmp_path)
    baseline = run_report_in_process(tmp_path, monkeypatch, capsys)
    assert report_cells(baseline, "codex helpers") == ["50 / 60 / 30 / 10"] * 2
    assert report_cells(baseline, "helper count codex helpers") == ["1", "1"]
    assert report_cells(baseline, "unlinked codex") == ["-", "1 / 50 / 60 / 30 / 10"]
    bad_path = {"foreign": sibling / "x.jsonl", "helper": sibling / "other/subagents/agent-x.jsonl",
                "codex": tmp_path.parent.parent / "codex/sessions/2020/01/01/rollout-x.jsonl"}[location]
    bad_path.parent.mkdir(parents=True, exist_ok=True)
    if failure == "directory":
        bad_path.mkdir()
    else:
        # These partial lines must never link the unlinked run or add skipped-line counts.
        write_transcript(bad_path, [link_entry("unlinked"), [], [], codex_tokens("linked", "partial", output_tokens=999)])
        original_open = Path.open
        class BrokenTranscript:
            def __enter__(self):
                return self
            def __exit__(self, *arguments):
                return False
            def __iter__(self):
                with original_open(bad_path, "rb") as stream:
                    yield from stream
                raise PermissionError(13, "fixture read failed", str(bad_path))
        def failing_open(path, *arguments, **keywords):
            if path == bad_path:
                if failure == "mid-read":
                    return BrokenTranscript()
                error_type = FileNotFoundError if failure == "vanished" else PermissionError
                raise error_type(13, "fixture open failed", str(path))
            return original_open(path, *arguments, **keywords)
        monkeypatch.setattr(Path, "open", failing_open)
    report = run_report_in_process(tmp_path, monkeypatch, capsys)
    assert report == baseline.replace("Skipped lines: 0", "Skipped lines: 1")


@pytest.mark.parametrize("location", ["session", "helper", "codex"])
@pytest.mark.parametrize("timestamp", ["0001-01-01T00:00:00+14:00", "9999-12-31T23:59:59-14:00",
                                       "0001-01-01T00:00:00Z", "9999-12-31T23:59:59Z", "not-a-time"])
def test_out_of_range_top_level_timestamp_is_skipped(tmp_path, location, timestamp):
    session_path = write_transcript(tmp_path / "12345678-session.jsonl", [assistant("good"), link_entry("linked")])
    codex_path = write_codex(tmp_path, "linked", [codex_tokens("linked", "good-response")])
    baseline = run_report(tmp_path)
    entry = codex_tokens("linked", "bad-response", output_tokens=999) if location == "codex" else assistant("bad-response", output=999)
    entry["timestamp"] = timestamp
    entry["content"] = json.dumps({"thread_id": "must-not-link"})
    target = {"session": session_path, "helper": tmp_path / "12345678-session/subagents/agent-child.jsonl", "codex": codex_path}[location]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("ab") as stream:
        stream.write((json.dumps(entry) + "\n").encode())
    report = run_report(tmp_path)
    if timestamp == "not-a-time":
        expected_skipped = 0
    elif timestamp.endswith("Z") and os.name != "nt":
        try:
            frantic_metrics.local_timestamp(timestamp)
        except frantic_metrics.TimestampOutOfRange:
            expected_skipped = 1
        else:
            expected_skipped = 0
    else:
        expected_skipped = 1
    assert report == baseline.replace("Skipped lines: 0", f"Skipped lines: {expected_skipped}")


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize("both_timestamps", [False, True])
def test_codex_metadata_out_of_range_counts_once_and_keeps_valid_lines(tmp_path, linked, both_timestamps):
    write_transcript(tmp_path / "12345678-session.jsonl", [assistant("main"), *([link_entry("run")] if linked else [])])
    path = write_codex(tmp_path, "run", [codex_tokens("run")])
    entries = [json.loads(line) for line in path.read_bytes().splitlines()]
    entries[0]["payload"]["timestamp"] = "0001-01-01T00:00:00+14:00"
    if both_timestamps:
        entries[0]["timestamp"] = "9999-12-31T23:59:59-14:00"
    write_transcript(path, entries)
    report = run_report(tmp_path)
    assert "Skipped lines: 1" in report
    assert report_cells(report, "helper count codex helpers") == ["0", "0"]
    expected_tokens = "50 / 60 / 30 / 10" if linked and not both_timestamps else "0 / 0 / 0 / 0"
    assert report_cells(report, "codex helpers") == [expected_tokens] * 2
    if not linked:
        assert report_cells(report, "unlinked codex") == ["-", "0 / 0 / 0 / 0 / 0" if both_timestamps else "1 / 50 / 60 / 30 / 10"]


def test_foreign_timestamp_and_bad_lines_do_not_affect_links_or_skipped_count(tmp_path):
    sibling = auxiliary_scan_fixture(tmp_path)
    entries = [link_entry("foreign"), [], {"timestamp": "not-a-time"}]
    entries[0]["timestamp"] = "0001-01-01T00:00:00+14:00"
    write_transcript(sibling / "other.jsonl", entries)
    report = run_report(tmp_path)
    assert "Skipped lines: 0" in report
    assert report_cells(report, "unlinked codex") == ["-", "1 / 50 / 60 / 30 / 10"]


@pytest.mark.parametrize("location", ["session", "helper"])
def test_own_project_unreadable_transcript_still_fails(tmp_path, monkeypatch, capsys, location):
    auxiliary_scan_fixture(tmp_path)
    target = tmp_path / ("broken.jsonl" if location == "session" else "12345678-session/subagents/agent-broken.jsonl")
    target.mkdir(parents=True)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path), "--codex-home", str(tmp_path.parent.parent / "codex")])
    with pytest.raises(SystemExit) as error:
        frantic_metrics.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == "Cannot read project transcripts.\n"


def test_user_quoted_tool_calls_do_not_create_helpers_or_respawns(tmp_path):
    entries = [agent_call("real"), agent_result("real", "real-helper"),
               agent_call("real-bash", name="Bash", command='codex exec -o "codex-part-report.md"')]
    for tool_id, name, command in (("quoted-agent", "Agent", None),
                                  ("quoted-bash", "Bash", 'codex exec -o "codex-part-report.md"')):
        entry = agent_call(tool_id, name=name, command=command)
        entry["type"] = "user"
        entry["origin"] = {"kind": "human"}
        entries.extend([entry, agent_result(tool_id, "quoted-helper")])
    write_transcript(tmp_path / "12345678-session.jsonl", entries)
    report = run_report(tmp_path)
    assert report_cells(report, "helper count implementer") == ["1", "1"]
    assert report_cells(report, "respawned parts") == ["0", "0"]


def test_non_user_fork_record_does_not_hide_nested_helper(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [agent_call("spawn", agent_type="reviewer"),
                                                         agent_result("spawn", "parent")])
    quoted = assistant("quoted-fork")
    quoted["toolUseResult"] = {"status": "forked", "commandName": "code-review", "agentId": "child"}
    folder = tmp_path / "12345678-session/subagents"
    write_transcript(folder / "agent-parent.jsonl", [quoted])
    write_transcript(folder / "agent-child.jsonl", [assistant("child")])
    (folder / "agent-child.meta.json").write_bytes(b'{"parentAgentId":"parent"}')
    assert report_cells(run_report(tmp_path), "nested helpers") == ["1", "1"]


def test_unparseable_metadata_timestamp_does_not_count_as_out_of_range(tmp_path):
    write_transcript(tmp_path / "12345678-session.jsonl", [link_entry("run")])
    path = write_codex(tmp_path, "run", [codex_tokens("run")])
    entries = [json.loads(line) for line in path.read_bytes().splitlines()]
    entries[0]["timestamp"] = "not-a-time"
    entries[0]["payload"]["timestamp"] = "0001-01-01T00:00:00+14:00"
    write_transcript(path, entries)
    report = run_report(tmp_path)
    assert "Skipped lines: 0" in report
    assert report_cells(report, "helper count codex helpers") == ["0", "0"]
    assert report_cells(report, "codex helpers") == ["50 / 60 / 30 / 10"] * 2


@pytest.mark.parametrize("call_type,result_type,expected_stage,expected_count", [
    ("user", "user", "other helpers", 0),
    ("assistant", "assistant", "other helpers", 0),
    ("assistant", "user", "implementer", 1),
])
def test_agent_link_entry_types_control_stage_and_count(tmp_path, call_type, result_type, expected_stage, expected_count):
    call = agent_call("spawn")
    call["type"] = call_type
    result = agent_result("spawn", "helper")
    result["type"] = result_type
    path = write_transcript(tmp_path / "12345678-session.jsonl", [call, result])
    write_transcript(tmp_path / "12345678-session/subagents/agent-helper.jsonl", [assistant("helper", output=75)])
    session = frantic_metrics.session_metrics(path, DAY)
    assert session["stages"][expected_stage]["output"] == 75
    assert session["helpers"]["implementer"] == expected_count


@pytest.mark.parametrize("entry_type,expected", [("assistant", 2), ("user", 0)])
def test_review_fork_entry_type_controls_descendant_exclusion(tmp_path, entry_type, expected):
    write_transcript(tmp_path / "12345678-session.jsonl", [agent_call("spawn", agent_type="reviewer"),
                                                         agent_result("spawn", "parent")])
    fork = incoming(0)
    fork["type"] = entry_type
    fork["toolUseResult"] = {"status": "forked", "commandName": "code-review", "agentId": "child"}
    folder = tmp_path / "12345678-session/subagents"
    write_transcript(folder / "agent-parent.jsonl", [fork])
    for agent_id, parent in (("child", "parent"), ("descendant", "child")):
        write_transcript(folder / f"agent-{agent_id}.jsonl", [assistant(agent_id)])
        (folder / f"agent-{agent_id}.meta.json").write_bytes(json.dumps({"parentAgentId": parent}).encode())
    report = run_report(tmp_path)
    assert report_cells(report, "nested helpers") == [str(expected)] * 2
    assert report_cells(report, "reviewer")[0].startswith("20 / 40 / 60 / 0 /")


@pytest.mark.parametrize("entry_type,expected", [("user", 0), ("assistant", 1)])
def test_respawned_agent_call_requires_assistant_entry(tmp_path, entry_type, expected):
    second = agent_call("second", seconds=1)
    second["type"] = entry_type
    write_transcript(tmp_path / "12345678-session.jsonl", [agent_call("first"), second])
    assert report_cells(run_report(tmp_path), "respawned parts") == [str(expected)] * 2


@pytest.mark.parametrize("has_agent_call", [False, True])
@pytest.mark.parametrize("failure", ["directory", "permission", "mid-read", "missing"])
def test_unreadable_helper_metadata_is_absent_and_counted(tmp_path, monkeypatch, capsys, has_agent_call, failure):
    auxiliary_scan_fixture(tmp_path)
    session_path = tmp_path / "12345678-session.jsonl"
    if has_agent_call:
        with session_path.open("ab") as stream:
            for entry in (agent_call("spawn"), agent_result("spawn", "x")):
                stream.write((json.dumps(entry) + "\n").encode())
    helper_path = write_transcript(tmp_path / "12345678-session/subagents/agent-x.jsonl", [assistant("helper-x", output=75)])
    baseline = run_report_in_process(tmp_path, monkeypatch, capsys)
    metadata_path = helper_path.with_suffix(".meta.json")
    if failure == "directory":
        metadata_path.mkdir()
    elif failure != "missing":
        metadata_path.write_bytes(b'{"agentType":"reviewer"}')
        original_open = Path.open
        class UnreadableMetadata:
            def __enter__(self):
                return self
            def __exit__(self, *arguments):
                return False
            def read(self):
                # The underlying read consumed bytes before raising: no partial metadata is usable.
                with original_open(metadata_path, "rb") as stream:
                    stream.read(10)
                raise PermissionError(13, "fixture read error", str(metadata_path))
        def unreadable(path, *arguments, **keywords):
            if path == metadata_path:
                if failure == "mid-read":
                    return UnreadableMetadata()
                raise PermissionError(13, "fixture permission error", str(path))
            return original_open(path, *arguments, **keywords)
        monkeypatch.setattr(Path, "open", unreadable)
    report = run_report_in_process(tmp_path, monkeypatch, capsys)
    assert report == baseline.replace("Skipped lines: 0", "Skipped lines: " + ("0" if failure == "missing" else "1"))
    assert report_cells(report, "implementer" if has_agent_call else "other helpers")[0].startswith("75 / 20 / 30 / 0 /")
