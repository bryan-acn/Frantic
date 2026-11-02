"""Print content-free daily token metrics for a Claude Code project folder.

Usage: python -I frantic_metrics.py <project folder> [--date YYYY-MM-DD]
Columns are sessions, followed by totals; token shares use approximate weights.
"""
import argparse
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path
import re


STAGES = ("main thread", "spec writer", "implementer", "reviewer", "other helpers")
HELPER_STAGES = {"spec-writer": "spec writer", "implementer": "implementer", "reviewer": "reviewer"}
TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def local_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()


def read_entries(path):
    entries = []
    skipped = 0
    with path.open("rb") as transcript:
        for line in transcript:
            try:
                entry = json.loads(line)
                if not isinstance(entry, dict):
                    raise ValueError("not an object")
            except (ValueError, TypeError, UnicodeError):
                skipped += 1
                continue
            try:
                timestamp = local_timestamp(entry.get("timestamp"))
            except (ValueError, TypeError, OverflowError):
                timestamp = None
            entries.append((entry, timestamp))
    return entries, skipped


def content_blocks(entry):
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def agent_links(entries, selected_date=None):
    """Join Agent tool-use IDs to toolUseResult.agentId, as in the audit."""
    tool_types = {}
    for entry, timestamp in entries:
        if selected_date is not None and (timestamp is None or timestamp.date() != selected_date):
            continue
        for block in content_blocks(entry):
            arguments = block.get("input")
            if block.get("type") == "tool_use" and block.get("name") == "Agent" and isinstance(arguments, dict):
                tool_id = block.get("id")
                if isinstance(tool_id, str):
                    tool_types[tool_id] = arguments.get("subagent_type")
    agents = {}
    for entry, _ in entries:
        result = entry.get("toolUseResult")
        if entry.get("type") != "user" or not isinstance(result, dict):
            continue
        agent_id = result.get("agentId")
        if not isinstance(agent_id, str):
            continue
        for block in content_blocks(entry):
            tool_id = block.get("tool_use_id")
            if isinstance(tool_id, str) and tool_id in tool_types:
                agents[agent_id] = tool_types[tool_id]
    return agents


def token_usage(usage):
    if not isinstance(usage, dict):
        raise ValueError("missing usage")
    values = {}
    for field in TOKEN_FIELDS:
        value = usage.get(field, 0) or 0
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("invalid token count")
        values[field] = value
    creation = usage.get("cache_creation") or {}
    if not isinstance(creation, dict):
        raise ValueError("invalid cache creation")
    hour_tokens = creation.get("ephemeral_1h_input_tokens", 0) or 0
    if not isinstance(hour_tokens, int) or isinstance(hour_tokens, bool) or not 0 <= hour_tokens <= values["cache_creation_input_tokens"]:
        raise ValueError("invalid cache duration")
    return Counter({
        "output": values["output_tokens"],
        "fresh input": values["input_tokens"],
        "cache read": values["cache_read_input_tokens"],
        "cache write": values["cache_creation_input_tokens"],
        "hour write": hour_tokens,
    })


def api_calls(entries):
    """Keep the first usage per message.id, including repeats across content blocks."""
    calls = []
    seen = set()
    for entry, timestamp in entries:
        if entry.get("type") != "assistant" or timestamp is None:
            continue
        message = entry.get("message")
        try:
            if not isinstance(message, dict) or not isinstance(message.get("id"), str) or not message["id"]:
                raise ValueError("missing response ID")
            usage = token_usage(message.get("usage"))
        except ValueError:
            continue
        if message["id"] not in seen:
            seen.add(message["id"])
            calls.append((timestamp, message["id"], usage))
    return sorted(calls, key=lambda call: call[0])


def cold_resume_ids(entries, calls):
    """Match incoming helper messages after idle to their first API response."""
    response_ids = {message_id for _, message_id, _ in calls}
    seen = set()
    resumed = set()
    previous_timestamp = None
    pending_resume = False
    for entry, timestamp in sorted(
            ((entry, timestamp) for entry, timestamp in entries if timestamp is not None),
            key=lambda item: item[1]):
        entry_type = entry.get("type")
        if entry_type not in ("user", "assistant"):
            continue
        if entry_type == "user":
            is_tool_result = any(block.get("type") == "tool_result" for block in content_blocks(entry))
            if is_tool_result:
                pending_resume = False
            elif previous_timestamp is not None and (timestamp - previous_timestamp).total_seconds() > 300:
                pending_resume = True
        else:
            message = entry.get("message")
            message_id = message.get("id") if isinstance(message, dict) else None
            if isinstance(message_id, str) and message_id in response_ids and message_id not in seen:
                seen.add(message_id)
                if pending_resume:
                    resumed.add(message_id)
                pending_resume = False
        previous_timestamp = timestamp
    return resumed


def helper_metadata(transcript_path):
    metadata_path = transcript_path.with_suffix(".meta.json")
    try:
        metadata = json.loads(metadata_path.read_bytes())
    except (FileNotFoundError, ValueError, UnicodeError):
        return {}
    return metadata if isinstance(metadata, dict) else {}


def stage_for(agent_id, agents, metadata):
    """Nested helpers inherit their root helper's stage, matching stage.py."""
    visited = set()
    while agent_id not in visited:
        visited.add(agent_id)
        parent_id = metadata.get(agent_id, {}).get("parentAgentId")
        if not isinstance(parent_id, str) or not parent_id:
            break
        agent_id = parent_id
    agent_type = agents.get(agent_id) or metadata.get(agent_id, {}).get("agentType")
    if isinstance(agent_type, str):
        return HELPER_STAGES.get(agent_type.split(":")[-1], "other helpers")
    return "other helpers"


def session_metrics(session_path, selected_date):
    transcripts = [(None, session_path)]
    helper_folder = session_path.with_suffix("") / "subagents"
    transcripts.extend((path.stem.removeprefix("agent-"), path) for path in sorted(helper_folder.glob("*.jsonl")))
    loaded = []
    skipped = 0
    agents = {}
    metadata = {}
    direct_agents = {}
    spawned_today = {}
    nested_agents = {}
    active = False
    for agent_id, path in transcripts:
        entries, invalid_lines = read_entries(path)
        skipped += invalid_lines
        active = active or any(timestamp is not None and timestamp.date() == selected_date for _, timestamp in entries)
        linked_agents = agent_links(entries)
        agents.update(linked_agents)
        if agent_id is None:
            direct_agents = linked_agents
            spawned_today = agent_links(entries, selected_date)
        else:
            nested_agents.update(linked_agents)
        loaded.append((agent_id, entries))
        if agent_id is not None:
            metadata[agent_id] = helper_metadata(path)
    stages = {stage: Counter() for stage in STAGES}
    helpers = Counter()
    for agent_id in spawned_today:
        helpers[stage_for(agent_id, direct_agents, {})] += 1
    nested_helpers = 0
    seen = set()
    cold_resumes = Counter()
    for agent_id, entries in loaded:
        stage = "main thread" if agent_id is None else stage_for(agent_id, agents, metadata)
        if (agent_id is not None and agent_id not in direct_agents
                and (agent_id in nested_agents or metadata.get(agent_id, {}).get("parentAgentId"))
                and any(timestamp is not None and timestamp.date() == selected_date for _, timestamp in entries)):
            nested_helpers += 1
        calls = api_calls(entries)
        resumed = cold_resume_ids(entries, calls) if agent_id is not None else set()
        for timestamp, message_id, usage in calls:
            if message_id not in seen:
                seen.add(message_id)
                if timestamp.date() == selected_date:
                    stages[stage].update(usage)
                    if message_id in resumed:
                        cold_resumes["count"] += 1
                        cold_resumes["cache write"] += usage["cache write"]
    prefix = session_path.stem[:8]
    safe_prefix = prefix if re.fullmatch(r"[0-9a-fA-F]{8}", prefix) else "unknown"
    return {"id": safe_prefix, "active": active, "stages": stages, "helpers": helpers,
            "nested helpers": nested_helpers, "cold resumes": cold_resumes, "skipped": skipped}


def weighted_tokens(usage):
    return (usage["fresh input"] + 5 * usage["output"] + 0.1 * usage["cache read"]
            + 1.25 * usage["cache write"] + 0.75 * usage["hour write"])


def format_report(sessions, skipped):
    totals = {"stages": {stage: Counter() for stage in STAGES}, "helpers": Counter(),
              "nested helpers": 0, "cold resumes": Counter()}
    for session in sessions:
        for stage in STAGES:
            totals["stages"][stage].update(session["stages"][stage])
        totals["helpers"].update(session["helpers"])
        totals["nested helpers"] += session["nested helpers"]
        totals["cold resumes"].update(session["cold resumes"])
    columns = sessions + [totals]
    lines = [
        "Approximate weights relative to fresh input: output 5x; cache write 1.25x (5-minute TTL), 2x (1-hour TTL); cache read 0.1x.",
        "Token cells: output / fresh input / cache read / cache write / weighted share (%).",
        "stage | " + " | ".join([session["id"] for session in sessions] + ["totals"]),
    ]
    for stage in STAGES:
        cells = []
        for column in columns:
            usage = column["stages"][stage]
            weight = sum(weighted_tokens(value) for value in column["stages"].values())
            share = 100 * weighted_tokens(usage) / weight if weight else 0
            cells.append(f'{usage["output"]} / {usage["fresh input"]} / {usage["cache read"]} / {usage["cache write"]} / {share:.1f}')
        lines.append(stage + " | " + " | ".join(cells))
    for stage in STAGES[1:]:
        lines.append("helper count " + stage + " | " + " | ".join(str(column["helpers"][stage]) for column in columns))
    lines.append("nested helpers | " + " | ".join(str(column["nested helpers"]) for column in columns))
    lines.append("cold resumes (>5 minutes idle), count / cache write | " + " | ".join(
        f'{column["cold resumes"]["count"]} / {column["cold resumes"]["cache write"]}' for column in columns))
    lines.append(f"Skipped lines: {skipped}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_folder", type=Path)
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    arguments = parser.parse_args()
    if not arguments.project_folder.is_dir():
        parser.exit(1, "Project folder is unavailable.\n")
    sessions = []
    skipped = 0
    try:
        for path in sorted(arguments.project_folder.glob("*.jsonl")):
            session = session_metrics(path, arguments.date)
            skipped += session["skipped"]
            if session["active"]:
                sessions.append(session)
    except OSError:
        parser.exit(1, "Cannot read project transcripts.\n")
    print(format_report(sessions, skipped))


if __name__ == "__main__":
    main()
