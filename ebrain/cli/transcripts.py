"""Reads the session files Claude Code and Codex keep on this computer, for consented capture and restore.

Only what the person typed and the agent's final answers are taken. Tool calls, tool output (including
everything E-BRAIN returned), reasoning, injected editor context and subagent threads are left out. The
formats are the agents' own and can change: a line that is not understood is skipped, never guessed at.
"""

import json
import os
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from ebrain.contracts.submission import MAX_CONTENT, MAX_EVIDENCE, EvidenceInput, SessionInput
from ebrain.contracts.vocabulary import SourceKind

from .storage import AGENTS

NAMES = {"claude-code": "Claude Code", "codex": "Codex"}
BATCH_CHARS = 60_000  # one request
_INJECTED = re.compile(
    r"<(ide_opened_file|ide_selection|system-reminder|browser_instruction|task-notification|local-command-caveat"
    r"|local-command-stdout|command-name|command-message|command-args|environment_context|external_ide_context"
    r")\b[^>]*>.*?</\1>",
    re.DOTALL,
)
_IDE_REQUEST = "## My request for Codex:"
_READS = {"get_context", "ask", "get_evidence", "restore_history"}
_SAVES = {"submit", "save_history"}


@dataclass(frozen=True)
class Message:
    mine: bool  # typed by the person, otherwise the agent's final answer
    text: str
    at: datetime
    echo: bool = False  # the answer was written after reading E-BRAIN: it never corroborates


@dataclass
class Transcript:
    agent: str
    session_id: str
    path: Path
    cwd: str = ""
    messages: list[Message] = field(default_factory=list)
    saved_after: int = 0  # messages before this position were already covered by a successful save

    @property
    def project(self) -> str:
        return project_of(self.cwd)

    @property
    def unsaved(self) -> list[Message]:
        """What no successful save covers: from the first thing typed after the last one."""
        rest = self.messages[self.saved_after :]
        if not self.saved_after:
            return rest
        for position, message in enumerate(rest):
            if message.mine:
                return rest[position:]
        return []


def project_of(cwd: str) -> str:
    """The repository's name (from its origin address, else its folder), else the folder's name."""
    if not cwd:
        return "general"
    start = Path(cwd)
    for folder in (start, *start.parents):
        git = folder / ".git"
        if not git.exists():
            continue
        try:
            text = (git / "config").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return folder.name[:200] or "general"
        found = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', text)
        name = re.split(r"[/:\\]", found.group(1).rstrip("/"))[-1].removesuffix(".git") if found else ""
        return (name or folder.name)[:200] or "general"
    return start.name[:200] or "general"


def folder(agent: str, env: Mapping[str, str] = os.environ) -> Path:
    if agent == "claude-code":
        return Path(env.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return Path(env.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"


def files(agent: str, env: Mapping[str, str] = os.environ) -> list[Path]:
    root = folder(agent, env)
    pattern = "*/*.jsonl" if agent == "claude-code" else "**/rollout-*.jsonl"
    return sorted(root.glob(pattern)) if root.is_dir() else []


def _rows(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                row = json.loads(line)
            except ValueError:
                continue  # a half-written last line, or something unknown
            if isinstance(row, dict):
                yield row


def _when(row: Mapping[str, Any]) -> datetime | None:
    try:
        found = datetime.fromisoformat(str(row.get("timestamp", "")).replace("Z", "+00:00"))
    except ValueError:
        return None
    return found if found.tzinfo else None


def _typed(text: str) -> str:
    """The person's own words, without what an editor or the agent program added around them."""
    text = _INJECTED.sub("", text)
    if _IDE_REQUEST in text:
        text = text.split(_IDE_REQUEST, 1)[1]
    return text.strip()


def _texts(content: Any) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(
        str(part.get("text", "")) for part in content if isinstance(part, dict) and part.get("type") == "text"
    )


def _persisted(text: str) -> bool:
    """True for the bridge's own answer to a save that the server committed."""
    try:
        result = json.loads(text)["result"]
        return result["dry_run"] is False and bool(result["session_id"])
    except (ValueError, KeyError, TypeError):
        return False


def _claude(path: Path) -> Transcript:
    made = Transcript("claude-code", path.stem, path)
    answer: Message | None = None
    saving: set[str] = set()
    read = False

    def close() -> None:
        nonlocal answer
        if answer:
            made.messages.append(answer)
        answer = None

    for row in _rows(path):
        message = row.get("message")
        if row.get("isSidechain") or not isinstance(message, dict):
            continue
        made.cwd = made.cwd or str(row.get("cwd") or "")
        content = message.get("content")
        parts = [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []
        at = _when(row)
        if row.get("type") == "assistant":
            for part in parts:
                if part.get("type") == "tool_use" and str(part.get("name", "")).startswith("mcp__ebrain__"):
                    tool = str(part["name"]).removeprefix("mcp__ebrain__")
                    read = read or tool in _READS
                    if tool in _SAVES:
                        saving.add(str(part.get("id")))
            text = _texts(content).strip()
            if text and at and message.get("stop_reason") == "end_turn" and not row.get("isApiErrorMessage"):
                answer = Message(False, text, at, read)
            continue
        if row.get("type") != "user":
            continue
        results = [p for p in parts if p.get("type") == "tool_result"]
        for part in results:
            if part.get("tool_use_id") in saving and not part.get("is_error"):
                if _persisted(_texts(part.get("content"))):
                    made.saved_after = len(made.messages)
        if results or any(row.get(flag) for flag in ("isMeta", "isCompactSummary", "isVisibleInTranscriptOnly")):
            continue
        origin = row.get("origin")
        if isinstance(origin, dict) and origin.get("kind") != "human":
            continue
        text = _typed(_texts(content))
        if text and at:
            close()
            read = False
            made.messages.append(Message(True, text, at))
    close()
    return made


def _codex(path: Path) -> Transcript | None:
    made = Transcript("codex", "", path)
    read = False
    for row in _rows(path):
        payload = row.get("payload")
        if not isinstance(payload, dict):
            continue
        if row.get("type") == "session_meta":
            if payload.get("thread_source") not in (None, "user") or isinstance(payload.get("source"), dict):
                return None  # a subagent or reviewer thread, not the person's conversation
            made.session_id = made.session_id or str(payload.get("id") or payload.get("session_id") or "")
            made.cwd = made.cwd or str(payload.get("cwd") or "")
            continue
        at = _when(row)
        item = payload.get("item")
        if row.get("type") == "event_msg" and payload.get("type") == "item_completed" and isinstance(item, dict):
            if item.get("type") == "UserMessage":
                text = _typed(_texts(item.get("content")))
                if text and at:
                    read = False
                    made.messages.append(Message(True, text, at))
            elif item.get("type") == "McpToolCall" and item.get("server") == "ebrain":
                tool, result = item.get("tool"), item.get("result")
                read = read or tool in _READS
                if tool in _SAVES and isinstance(result, dict) and not result.get("isError"):
                    if _persisted(_texts(result.get("content"))):
                        made.saved_after = len(made.messages)
        elif row.get("type") == "response_item" and payload.get("type") == "message":
            if payload.get("role") == "assistant" and payload.get("phase") == "final_answer" and at:
                content = payload.get("content")
                text = "\n".join(
                    str(p.get("text", "")) for p in content or [] if isinstance(p, dict) and p.get("text")
                ).strip()
                if text:
                    made.messages.append(Message(False, text, at, read))
    return made if made.session_id else None


def read(agent: str, path: Path) -> Transcript | None:
    """None when the file cannot be read or is not the person's own conversation."""
    try:
        return _claude(path) if agent == "claude-code" else _codex(path)
    except OSError:
        return None


def evidence(agent: str, messages: list[Message]) -> list[EvidenceInput]:
    """One item per message, long ones in pieces. Every label says the original agent and date."""
    made: list[EvidenceInput] = []
    for message in messages:
        pieces = [message.text[i : i + MAX_CONTENT] for i in range(0, len(message.text), MAX_CONTENT)]
        who = "what you typed" if message.mine else "final answer"
        for piece in pieces:
            made.append(
                EvidenceInput(
                    ref=f"m{len(made) + 1}",
                    source_kind=SourceKind.USER_STATEMENT if message.mine else SourceKind.AGENT_OBSERVATION,
                    source_label=f"{NAMES[agent]} session, {message.at.date().isoformat()}: {who}",
                    content=piece,
                    is_ebrain_echo=message.echo,
                )
            )
    return made


def session(agent: str, session_id: str, project: str, title: str) -> SessionInput:
    """One record per local session, under the agent that held it: capture and restore never store it twice."""
    return SessionInput(
        agent_kind=AGENTS[agent], external_session_id=f"local:{session_id}"[:200], title=title, project=project
    )


def batches(items: list[EvidenceInput], limit: int = BATCH_CHARS) -> list[list[EvidenceInput]]:
    made: list[list[EvidenceInput]] = []
    size = 0
    for item in items:
        if not made or len(made[-1]) >= MAX_EVIDENCE or size + len(item.content) > limit:
            made.append([])
            size = 0
        made[-1].append(item)
        size += len(item.content)
    return made
