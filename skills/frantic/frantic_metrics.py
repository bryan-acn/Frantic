"""Print content-free daily token metrics for a Claude Code project folder.

Usage: python -I frantic_metrics.py <project folder> [--date YYYY-MM-DD] [--codex-home <folder>]
Columns are sessions, followed by totals; token shares use approximate weights.
"""
import argparse
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path
import re
import shlex


CLAUDE_STAGES = ("main thread", "spec writer", "implementer", "reviewer", "other helpers")
STAGES = CLAUDE_STAGES + ("codex helpers",)
HELPER_STAGES = {"spec-writer": "spec writer", "implementer": "implementer", "reviewer": "reviewer"}
TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


class TimestampOutOfRange(ValueError):
    """An ISO timestamp parsed but cannot be converted to local time."""


def local_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    try:
        return parsed.astimezone()
    except (OSError, OverflowError, ValueError) as error:
        raise TimestampOutOfRange from error


def read_entries(path, *, parse_timestamps=True):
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
            if not parse_timestamps:
                entries.append((entry, None))
                continue
            try:
                timestamp = local_timestamp(entry.get("timestamp"))
            except TimestampOutOfRange:
                skipped += 1
                continue
            except (ValueError, TypeError):
                timestamp = None
            entries.append((entry, timestamp))
    return entries, skipped


def content_blocks(entry):
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def agent_links(entries, selected_date=None):
    """Join Agent tool-use IDs to toolUseResult.agentId."""
    tool_types = {}
    for entry, timestamp in entries:
        if entry.get("type") != "assistant":
            continue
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
        value = usage.get(field, 0)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("invalid token count")
        values[field] = value
    creation = usage.get("cache_creation", {})
    if not isinstance(creation, dict):
        raise ValueError("invalid cache creation")
    hour_tokens = creation.get("ephemeral_1h_input_tokens", 0)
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
        return {}, 0
    except OSError:
        return {}, 1
    return (metadata if isinstance(metadata, dict) else {}), 0


def stage_for(agent_id, agents, metadata):
    """Nested helpers inherit their root helper's stage."""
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


def task_notification_text(entry):
    if entry.get("type") != "user":
        return ""
    if "origin" in entry:
        origin = entry["origin"]
        if not isinstance(origin, dict) or origin.get("kind") != "task-notification":
            return ""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return content if isinstance(content, str) else ""


def thread_ids(value):
    """Read exact thread_id pairs, including grep output inside tool results."""
    found = set()
    if isinstance(value, dict):
        if isinstance(value.get("thread_id"), str):
            found.add(value["thread_id"])
        for item in value.values():
            found.update(thread_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.update(thread_ids(item))
    elif isinstance(value, str):
        for match in re.finditer(r'"thread_id"\s*:\s*("(?:[^"\\]|\\.)*")', value):
            try:
                found.add(json.loads(match.group(1)))
            except ValueError:
                continue
    return found


def reaches_review_skill(agent_id, metadata, review_agents):
    visited = set()
    while isinstance(agent_id, str) and agent_id not in visited:
        if agent_id in review_agents:
            return True
        visited.add(agent_id)
        agent_id = metadata.get(agent_id, {}).get("parentAgentId")
    return False


def fresh_codex_parts(command):
    """Extract report part names from fresh Codex exec commands only."""
    if not isinstance(command, str):
        return []
    try:
        lexer = shlex.shlex(command, posix=False, punctuation_chars=";&|")
        lexer.whitespace_split = True
        words = [word.strip("\"'") for word in lexer]
    except ValueError:
        return []
    parts = []
    for index, word in enumerate(words):
        if re.split(r"[/\\]", word)[-1] not in ("codex", "codex.exe"):
            continue
        end = next((position for position in range(index + 1, len(words))
                    if words[position] and set(words[position]) <= set(";&|")), len(words))
        arguments = words[index + 1:end]
        if "exec" not in arguments:
            continue
        exec_index = arguments.index("exec")
        if exec_index + 1 < len(arguments) and arguments[exec_index + 1] == "resume":
            continue
        for position, argument in enumerate(arguments[:-1]):
            if argument == "-o":
                file_name = re.split(r"[/\\]", arguments[position + 1])[-1]
                report = re.fullmatch(r"codex-(.+)-report\.md", file_name)
                if report:
                    parts.append(report.group(1))
    return parts


def claude_rework(entries, direct_agents, selected_date):
    failed = set()
    agent_parts = set()
    codex_parts = set()
    seen_tool_ids = set()
    respawns = 0
    ordered = sorted(entries, key=lambda item: item[1].timestamp() if item[1] is not None else float("inf"))
    for entry, timestamp in ordered:
        today = timestamp is not None and timestamp.date() == selected_date
        if today:
            for notification in re.findall(r"<task-notification>(.*?)</task-notification>", task_notification_text(entry), re.DOTALL):
                task = re.search(r"<task-id>(.*?)</task-id>", notification, re.DOTALL)
                status = re.search(r"<status>(failed|killed|stopped)</status>", notification)
                if task and status and task.group(1) in direct_agents:
                    failed.add(task.group(1))
        if entry.get("type") != "assistant":
            continue
        for block in content_blocks(entry):
            if block.get("type") != "tool_use":
                continue
            tool_id = block.get("id")
            if isinstance(tool_id, str):
                if tool_id in seen_tool_ids:
                    continue
                seen_tool_ids.add(tool_id)
            arguments = block.get("input")
            if not isinstance(arguments, dict):
                continue
            if block.get("name") == "Agent":
                description, agent_type = arguments.get("description"), arguments.get("subagent_type")
                if isinstance(description, str) and isinstance(agent_type, str):
                    part = (description, agent_type)
                    respawns += int(today and part in agent_parts)
                    agent_parts.add(part)
            elif block.get("name") == "Bash":
                for part in fresh_codex_parts(arguments.get("command")):
                    respawns += int(today and part in codex_parts)
                    codex_parts.add(part)
    return len(failed), respawns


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
    review_agents = set()
    links = {}
    timestamps = []
    main_entries = []
    active = False
    for agent_id, path in transcripts:
        entries, invalid_lines = read_entries(path)
        skipped += invalid_lines
        active = active or any(timestamp is not None and timestamp.date() == selected_date for _, timestamp in entries)
        for entry, timestamp in entries:
            if timestamp is not None and timestamp.date() == selected_date:
                timestamps.append(timestamp)
            for thread_id in thread_ids(entry):
                first_seen = timestamp.timestamp() if timestamp is not None else float("inf")
                links[thread_id] = min(links.get(thread_id, float("inf")), first_seen)
            result = entry.get("toolUseResult")
            if (entry.get("type") == "user" and isinstance(result, dict) and result.get("status") == "forked"
                    and isinstance(result.get("commandName"), str)
                    and result["commandName"].split(":")[-1] in ("code-review", "security-review")
                    and isinstance(result.get("agentId"), str)):
                review_agents.add(result["agentId"])
        linked_agents = agent_links(entries)
        agents.update(linked_agents)
        if agent_id is None:
            main_entries = entries
            direct_agents = linked_agents
            spawned_today = agent_links(entries, selected_date)
        else:
            nested_agents.update(linked_agents)
        loaded.append((agent_id, entries))
        if agent_id is not None:
            metadata[agent_id], unreadable_metadata = helper_metadata(path)
            skipped += unreadable_metadata
    stages = {stage: Counter() for stage in STAGES}
    helpers = Counter()
    for agent_id in spawned_today:
        helpers[stage_for(agent_id, agents, metadata)] += 1
    nested_helpers = 0
    seen = set()
    cold_resumes = Counter()
    for agent_id, entries in loaded:
        stage = "main thread" if agent_id is None else stage_for(agent_id, agents, metadata)
        if (agent_id is not None
                and (agent_id in nested_agents or metadata.get(agent_id, {}).get("parentAgentId"))
                and not reaches_review_skill(agent_id, metadata, review_agents)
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
    failed, respawns = claude_rework(main_entries, direct_agents, selected_date)
    return {"id": safe_prefix, "active": active, "stages": stages, "helpers": helpers,
            "nested helpers": nested_helpers, "cold resumes": cold_resumes, "skipped": skipped,
            "name": session_path.name, "links": links, "timestamps": timestamps,
            "failed or stopped helpers": failed, "respawned parts": respawns}


def read_codex_sessions(codex_home):
    sessions = []
    skipped = 0
    try:
        paths = sorted((codex_home / "sessions").rglob("*.jsonl"))
    except OSError:
        return [], 0
    for path in paths:
        try:
            entries, invalid_lines = read_entries(path)
        except OSError:
            skipped += 1
            continue
        skipped += invalid_lines
        for entry, timestamp in entries:
            if (timestamp is not None and entry.get("type") == "session_meta"
                    and isinstance(entry.get("payload"), dict)):
                try:
                    local_timestamp(entry["payload"].get("timestamp"))
                except TimestampOutOfRange:
                    skipped += 1
                    entry["payload"]["timestamp"] = None
                except (ValueError, TypeError):
                    pass
        metadata = next((entry.get("payload") for entry, _ in entries
                         if entry.get("type") == "session_meta"), None)
        if isinstance(metadata, dict) and isinstance(metadata.get("id"), str):
            sessions.append({"metadata": metadata, "entries": entries})
    return sessions, skipped


def codex_token_usage(entry):
    payload = entry.get("payload")
    if not isinstance(payload, dict) or not isinstance(payload.get("response_id"), str) or not payload["response_id"]:
        return None
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        return None
    fields = ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens")
    if any(type(usage.get(field)) is not int or usage[field] < 0 for field in fields):
        return None
    fresh = usage["input_tokens"] - usage["cached_input_tokens"] - usage["cache_write_input_tokens"]
    if fresh < 0:
        return None
    return Counter({"output": usage["output_tokens"], "fresh input": fresh,
                    "cache read": usage["cached_input_tokens"], "cache write": usage["cache_write_input_tokens"]})


def failed_codex_run(entries, selected_date):
    started = set()
    ended = set()
    aborted = set()
    for entry, timestamp in entries:
        payload = entry.get("payload")
        if entry.get("type") != "event_msg" or not isinstance(payload, dict):
            continue
        turn_id = payload.get("turn_id")
        if not isinstance(turn_id, str):
            continue
        event_type = payload.get("type")
        if event_type == "task_started" and timestamp is not None and timestamp.date() == selected_date:
            started.add(turn_id)
        elif event_type in ("task_complete", "turn_aborted") and turn_id in started:
            ended.add(turn_id)
            if event_type == "turn_aborted":
                aborted.add(turn_id)
    return bool(started - ended or started & aborted)


def other_project_links(project_folder):
    links = set()
    skipped = 0
    for folder in project_folder.parent.iterdir():
        if not folder.is_dir() or folder == project_folder:
            continue
        for session_path in folder.glob("*.jsonl"):
            paths = [session_path, *session_path.with_suffix("").glob("subagents/*.jsonl")]
            for path in paths:
                try:
                    entries, _ = read_entries(path, parse_timestamps=False)
                except OSError:
                    skipped += 1
                    continue
                for entry, _ in entries:
                    links.update(thread_ids(entry))
    return links, skipped


def add_codex_metrics(sessions, codex_sessions, selected_date, foreign_links):
    owners = {}
    for session in sessions:
        for thread_id, timestamp in session["links"].items():
            candidate = (timestamp, session["name"])
            if thread_id not in owners or candidate < owners[thread_id][0]:
                owners[thread_id] = (candidate, session)
    runs = {session["metadata"]["id"]: session for session in codex_sessions
            if not session["metadata"].get("parent_thread_id")}
    roots = {}
    for session in codex_sessions:
        metadata = session["metadata"]
        root_id = metadata.get("session_id") if metadata.get("parent_thread_id") else metadata["id"]
        roots[metadata["id"]] = root_id if isinstance(root_id, str) else None
    unlinked_runs = {run_id for run_id, run in runs.items()
                     if run_id not in owners and run_id not in foreign_links
                     and run["metadata"].get("source") == "exec"
                     and any(timestamp is not None and timestamp.date() == selected_date
                             for _, timestamp in run["entries"])}
    unlinked = Counter({"runs": len(unlinked_runs)})
    for run_id, run in runs.items():
        if run_id not in owners:
            continue
        owner = owners[run_id][1]
        try:
            started = local_timestamp(run["metadata"].get("timestamp"))
        except (ValueError, TypeError, OverflowError):
            started = None
        if started is not None and started.date() == selected_date:
            owner["helpers"]["codex helpers"] += 1
        owner["failed or stopped helpers"] += int(failed_codex_run(run["entries"], selected_date))
    seen_responses = set()
    for codex_session in codex_sessions:
        metadata = codex_session["metadata"]
        root_id = roots[metadata["id"]]
        if (metadata.get("parent_thread_id") and metadata.get("thread_source") == "subagent"
                and root_id in owners
                and any(timestamp is not None and timestamp.date() == selected_date
                        for _, timestamp in codex_session["entries"])):
            owners[root_id][1]["nested helpers"] += 1
        for entry, timestamp in codex_session["entries"]:
            if entry.get("type") != "token_usage_record" or timestamp is None or timestamp.date() != selected_date:
                continue
            payload = entry.get("payload")
            if not isinstance(payload, dict):
                continue
            record_root = next((roots.get(payload.get(field)) for field in ("session_id", "thread_id")
                                if isinstance(payload.get(field), str) and roots.get(payload[field]) in runs), None)
            linked_ids = {payload[field] for field in ("session_id", "thread_id")
                          if isinstance(payload.get(field), str) and payload[field] in roots}
            linked_ids.update(roots[thread_id] for thread_id in tuple(linked_ids))
            candidates = [owners[thread_id] for thread_id in linked_ids if thread_id in owners]
            owner = min(candidates, key=lambda candidate: candidate[0])[1] if candidates else None
            if owner is not None:
                owner["active"] = True
                owner["timestamps"].append(timestamp)
            usage = codex_token_usage(entry)
            if usage is None or payload["response_id"] in seen_responses:
                continue
            seen_responses.add(payload["response_id"])
            if owner is not None:
                owner["stages"]["codex helpers"].update(usage)
            elif record_root in unlinked_runs:
                unlinked.update(usage)
    return unlinked


def weighted_tokens(usage):
    return (usage["fresh input"] + 5 * usage["output"] + 0.1 * usage["cache read"]
            + 1.25 * usage["cache write"] + 0.75 * usage["hour write"])


def format_report(sessions, skipped, unlinked=None):
    unlinked = unlinked or Counter()
    totals = {"stages": {stage: Counter() for stage in STAGES}, "helpers": Counter(),
              "nested helpers": 0, "cold resumes": Counter(), "wall-clock minutes": 0,
              "failed or stopped helpers": 0, "respawned parts": 0}
    for session in sessions:
        timestamps = session["timestamps"]
        session["wall-clock minutes"] = int((max(timestamps) - min(timestamps)).total_seconds() // 60) if timestamps else 0
        for stage in STAGES:
            totals["stages"][stage].update(session["stages"][stage])
        totals["helpers"].update(session["helpers"])
        totals["nested helpers"] += session["nested helpers"]
        totals["cold resumes"].update(session["cold resumes"])
        for row in ("wall-clock minutes", "failed or stopped helpers", "respawned parts"):
            totals[row] += session[row]
    columns = sessions + [totals]
    lines = [
        "Approximate Claude weights relative to fresh input: output 5x; cache write 1.25x (5-minute TTL), 2x (1-hour TTL); cache read 0.1x.",
        "Token cells: output / fresh input / cache read / cache write / weighted share (%); codex helpers: raw tokens, no share.",
        "stage | " + " | ".join([session["id"] for session in sessions] + ["totals"]),
    ]
    for stage in STAGES:
        cells = []
        for column in columns:
            usage = column["stages"][stage]
            weight = sum(weighted_tokens(column["stages"][name]) for name in CLAUDE_STAGES)
            share = 100 * weighted_tokens(usage) / weight if weight else 0
            cell = f'{usage["output"]} / {usage["fresh input"]} / {usage["cache read"]} / {usage["cache write"]}'
            cells.append(cell if stage == "codex helpers" else f"{cell} / {share:.1f}")
        lines.append(stage + " | " + " | ".join(cells))
    for stage in STAGES[1:]:
        lines.append("helper count " + stage + " | " + " | ".join(str(column["helpers"][stage]) for column in columns))
    lines.append("nested helpers | " + " | ".join(str(column["nested helpers"]) for column in columns))
    lines.append("cold resumes (>5 minutes idle), count / cache write | " + " | ".join(
        f'{column["cold resumes"]["count"]} / {column["cold resumes"]["cache write"]}' for column in columns))
    for row in ("wall-clock minutes", "failed or stopped helpers", "respawned parts"):
        lines.append(row + " | " + " | ".join(str(column[row]) for column in columns))
    unlinked_cell = " / ".join(str(unlinked[field]) for field in ("runs", "output", "fresh input", "cache read", "cache write"))
    lines.append("unlinked codex | " + " | ".join(["-"] * len(sessions) + [unlinked_cell]))
    lines.append(f"Skipped lines: {skipped}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_folder", type=Path)
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--codex-home", type=Path, default=Path.home() / ".codex")
    arguments = parser.parse_args()
    if not arguments.project_folder.is_dir():
        parser.exit(1, "Project folder is unavailable.\n")
    sessions = []
    skipped = 0
    try:
        for path in sorted(arguments.project_folder.glob("*.jsonl")):
            session = session_metrics(path, arguments.date)
            skipped += session["skipped"]
            sessions.append(session)
        foreign_links, unreadable_files = other_project_links(arguments.project_folder.resolve())
        skipped += unreadable_files
    except (OSError, RuntimeError):
        parser.exit(1, "Cannot read project transcripts.\n")
    codex_sessions, codex_skipped = read_codex_sessions(arguments.codex_home)
    unlinked = add_codex_metrics(sessions, codex_sessions, arguments.date, foreign_links)
    print(format_report([session for session in sessions if session["active"]], skipped + codex_skipped, unlinked))


if __name__ == "__main__":
    main()
