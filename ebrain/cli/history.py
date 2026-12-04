"""Restoring knowledge from sessions that already exist on this computer, only after approval.

`preview` reads local files and sends nothing. `approve` records the exact sessions and period the person
accepted. The connected agent then takes one bounded part at a time, proposes candidates, and E-BRAIN
decides as for any other submission. The bridge builds the evidence from the local file itself, so quotes
stay exact and nothing outside the approval can be sent.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from ebrain.contracts.submission import CandidateClaim, EvidenceInput, Submission

from . import state, transcripts
from .errors import CliError

MANIFEST = "history.json"
PART_CHARS = 12_000  # what one step asks the agent to read
MAX_DAYS = 3650


@dataclass(frozen=True)
class Found:
    agent: str
    session_id: str
    path: Path
    project: str
    started: datetime
    messages: int
    characters: int


@dataclass(frozen=True)
class Preview:
    since: datetime
    until: datetime
    sessions: list[Found]
    unreadable: int


def start_of(days: int | None, since: str | None, now: datetime) -> datetime:
    if since:
        try:
            found = datetime.fromisoformat(since)
        except ValueError:
            raise CliError("--since needs a date like 2026-11-01.") from None
        return found if found.tzinfo else found.astimezone()
    if days is None or not 1 <= days <= MAX_DAYS:
        raise CliError("Choose a period: --days 7, 14, 30, 50 or another number, or --since 2026-11-01.")
    return now - timedelta(days=days)


def _messages(found: transcripts.Transcript, since: datetime, until: datetime) -> list[transcripts.Message]:
    return [m for m in found.unsaved if since <= m.at <= until]


def preview(
    since: datetime,
    until: datetime,
    *,
    agents: Sequence[str],
    project: str | None = None,
    env: Mapping[str, str] | None = None,
) -> Preview:
    """Reads local files only."""
    sessions: list[Found] = []
    unreadable = 0
    for agent in agents:
        for path in transcripts.files(agent, env) if env is not None else transcripts.files(agent):
            try:
                if path.stat().st_mtime < since.timestamp():
                    continue
            except OSError:
                unreadable += 1
                continue
            found = transcripts.read(agent, path)
            if found is None:
                unreadable += 1
                continue
            chosen = _messages(found, since, until)
            if not any(m.mine for m in chosen) or (project and found.project.lower() != project.lower()):
                continue
            size = sum(len(m.text) for m in chosen)
            sessions.append(Found(agent, found.session_id, path, found.project, chosen[0].at, len(chosen), size))
    return Preview(since, until, sorted(sessions, key=lambda s: s.started), unreadable)


def _parts(agent: str, messages: list[transcripts.Message]) -> list[list[EvidenceInput]]:
    return transcripts.batches(transcripts.evidence(agent, messages), PART_CHARS)


def describe(found: Preview) -> str:
    if not found.sessions:
        extra = f" {found.unreadable} files could not be read as your own sessions." if found.unreadable else ""
        return "No sessions with unsaved messages were found in this period on this computer." + extra
    lines = [f"Sessions since {found.since.date().isoformat()} (oldest first):"]
    for item in found.sessions:
        lines.append(
            f"  {item.started.date().isoformat()}  {transcripts.NAMES[item.agent]:<11}  {item.project:<28.28}  "
            f"{item.messages:>4} messages  {item.characters:>8} characters"
        )
    total = sum(item.characters for item in found.sessions)
    lines.append(
        f"Total: {len(found.sessions)} sessions, {total} characters, about {max(1, total // 4):,} tokens for "
        "your agent to read, plus what it writes. This uses your own agent allowance."
    )
    if found.unreadable:
        lines.append(f"{found.unreadable} files were skipped: unreadable, or not your own conversation.")
    lines.append("Only what you typed and the agent's final answers are included. Nothing has been sent.")
    return "\n".join(lines)


def approve(home: Path, found: Preview) -> int:
    """Records exactly what was shown. Sessions already restored keep their progress."""
    before = {s["key"]: s for s in manifest(home).get("sessions", [])}
    entries = []
    for item in found.sessions:
        key = f"{item.agent}:{item.session_id}"
        old = before.get(key, {})
        entries.append(
            {
                "key": key,
                "agent": item.agent,
                "session_id": item.session_id,
                "path": str(item.path),
                "project": item.project,
                "since": found.since.isoformat(),
                "until": found.until.isoformat(),
                "done": old.get("done", []) if old.get("since") == found.since.isoformat() else [],
            }
        )
    state.save(home / MANIFEST, {"approved_at": datetime.now(UTC).isoformat(), "sessions": entries})
    return len(entries)


def manifest(home: Path) -> dict[str, Any]:
    found = state.load(home / MANIFEST)
    return found if isinstance(found.get("sessions"), list) else {}


def clear(home: Path) -> None:
    (home / MANIFEST).unlink(missing_ok=True)


def progress(home: Path) -> dict[str, int]:
    entries = manifest(home).get("sessions", [])
    return {
        "approved": len(entries),
        "complete": sum(1 for e in entries if e.get("complete")),
        "missing": sum(1 for e in entries if e.get("missing")),
    }


def _load(entry: Mapping[str, Any]) -> list[list[EvidenceInput]] | None:
    found = transcripts.read(str(entry["agent"]), Path(str(entry["path"])))
    if found is None or found.session_id != entry["session_id"]:
        return None
    since, until = datetime.fromisoformat(entry["since"]), datetime.fromisoformat(entry["until"])
    return _parts(found.agent, _messages(found, since, until)) or None


def _mark(home: Path, key: str, **changes: Any) -> None:
    found = manifest(home)
    for entry in found.get("sessions", []):
        if entry["key"] == key:
            entry.update(changes)
    state.save(home / MANIFEST, found)


def next_part(home: Path) -> dict[str, Any]:
    """The next approved part, oldest session first."""
    entries = manifest(home).get("sessions", [])
    if not entries:
        return {
            "status": "nothing_approved",
            "next_step": "Ask the user to choose and approve a period: ebrain history approve --days 14",
        }
    for entry in entries:
        if entry.get("complete") or entry.get("missing"):
            continue
        parts = _load(entry)
        if parts is None:
            _mark(home, entry["key"], missing=True)
            continue
        number = next((n for n in range(len(parts)) if n not in entry["done"]), None)
        if number is None:
            _mark(home, entry["key"], complete=True)
            continue
        return {
            "status": "part",
            "part_id": f"{entry['key']}#{number}",
            "part": f"{number + 1} of {len(parts)}",
            "project": entry["project"],
            "sessions_left": sum(1 for e in entries if not (e.get("complete") or e.get("missing"))),
            "evidence": [
                json.loads(e.model_dump_json(include={"ref", "source_label", "content"})) for e in parts[number]
            ],
            "next_step": "save_history with this part_id, then restore_history again.",
        }
    return {"status": "finished", **progress(home)}


def submission(home: Path, part_id: str, candidates: list[CandidateClaim]) -> Submission:
    key, _, number = part_id.rpartition("#")
    entry = next((e for e in manifest(home).get("sessions", []) if e["key"] == key), None)
    parts = _load(entry) if entry else None
    if entry is None or parts is None or not number.isdigit() or int(number) >= len(parts):
        raise CliError("That part is not in the approved restore. Call restore_history for the current one.")
    evidence = parts[int(number)]
    return Submission(
        session=transcripts.session(entry["agent"], entry["session_id"], entry["project"], "Restored earlier session"),
        evidence=evidence,
        candidates=candidates,
        idempotency_key="not-yet-derived",
    )


def saved(home: Path, part_id: str) -> None:
    key, _, number = part_id.rpartition("#")
    entry = next((e for e in manifest(home).get("sessions", []) if e["key"] == key), None)
    if entry and int(number) not in entry["done"]:
        _mark(home, key, done=[*entry["done"], int(number)])
