import importlib.util
import json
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


def run_report(project, selected_date=DAY):
    completed = subprocess.run([sys.executable, "-I", str(SCRIPT), str(project), "--date", selected_date.isoformat()],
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
    completed = subprocess.run([sys.executable, "-I", str(SCRIPT), str(tmp_path)],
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
