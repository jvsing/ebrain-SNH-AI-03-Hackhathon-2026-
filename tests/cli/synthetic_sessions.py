"""SYNTHETIC session files in the shape Claude Code and Codex write them. No real conversation is used."""

import json
from datetime import UTC, datetime, timedelta

NOW = datetime.now(UTC)


def stamp(minutes_ago):
    return (NOW - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")


def person(text, ago, cwd, **extra):
    message = {"role": "user", "content": [{"type": "text", "text": text}]}
    return {
        "type": "user",
        "timestamp": stamp(ago),
        "cwd": str(cwd),
        "origin": {"kind": "human"},
        "message": message,
    } | extra


def answer(text, ago):
    message = {"role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": text}]}
    return {"type": "assistant", "timestamp": stamp(ago), "message": message}


def tool(name, call, ago, result, *, failed=False):
    """A tool call of the agent and what came back."""
    use = {"type": "tool_use", "id": call, "name": name, "input": {}}
    back = {"type": "tool_result", "tool_use_id": call, "content": [{"type": "text", "text": result}]}
    if failed:
        back["is_error"] = True
    return [
        {"type": "assistant", "timestamp": stamp(ago), "message": {"stop_reason": "tool_use", "content": [use]}},
        {"type": "user", "timestamp": stamp(ago), "message": {"role": "user", "content": [back]}},
    ]


def committed(dry_run=False):
    session = None if dry_run else "0c9d3e6e-0000-4000-8000-000000000001"
    return json.dumps({"data_notice": "x", "result": {"session_id": session, "dry_run": dry_run}})


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def claude(root, session, rows):
    return write(root / "claude" / "projects" / "synthetic-folder" / f"{session}.jsonl", rows)


def codex(root, session, cwd, items, **meta):
    rows = [{"type": "session_meta", "timestamp": stamp(60), "payload": {"id": session, "cwd": str(cwd)} | meta}]
    for kind, value, ago in items:
        if kind == "answer":
            content = [{"type": "output_text", "text": value}]
            payload = {"type": "message", "role": "assistant", "phase": "final_answer", "content": content}
            rows.append({"type": "response_item", "timestamp": stamp(ago), "payload": payload})
            continue
        if kind == "person":
            item = {"type": "UserMessage", "content": [{"type": "text", "text": value}]}
        else:
            result = {"content": [{"type": "text", "text": value}], "isError": False}
            item = {"type": "McpToolCall", "server": "ebrain", "tool": kind, "result": result}
        rows.append({"type": "event_msg", "timestamp": stamp(ago), "payload": {"type": "item_completed", "item": item}})
    return write(root / "codex" / "sessions" / "2026" / "12" / "04" / f"rollout-synthetic-{session}.jsonl", rows)
