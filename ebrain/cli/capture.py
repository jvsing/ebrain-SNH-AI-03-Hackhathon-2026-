"""Opt-in capture of sessions that ended with something unsaved. Off unless the person turns it on.

For Claude Code only: Codex runs a hook only after its own trust step, and that path is not verified, so no
Codex hook is installed. When a session ends, the hook queues it. The worker here reads exactly that session
file, takes what was typed and the final answers since capture was turned on and since the last successful
save, and submits them as evidence with no candidates: nothing becomes a memory. No AI model is called.
"""

import hashlib
import json
import os
import shutil
import sys
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ebrain.contracts import views as v
from ebrain.contracts.submission import Submission

from . import state, transcripts
from .connection import Connection
from .errors import CliError, Unavailable
from .hook import PREFERENCE, QUEUE
from .storage import CredentialStore

MARK = "ebrain.cli.hook"
STATUS = "capture-status.json"
ATTEMPTS = 5  # for a refusal that will not get better; an unreachable server is retried without limit
SETTLE = 2.0  # seconds for the agent to finish writing its file
SUPPORTED = ("claude-code",)


def preference(home: Path, agent: str) -> dict[str, Any]:
    found = state.load(home / PREFERENCE).get(agent)
    return found if isinstance(found, dict) else {}


def _remember(home: Path, agent: str, value: Mapping[str, Any]) -> None:
    all_of_them = state.load(home / PREFERENCE)
    all_of_them[agent] = dict(value)
    state.save(home / PREFERENCE, all_of_them)


def hook_file(env: Mapping[str, str] = os.environ) -> Path:
    return Path(env.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "settings.json"


def _entry(python: str, home: Path) -> dict[str, Any]:
    """Run directly, with no shell in between."""
    arguments = ["-P", "-m", MARK, "claude-code", "--home", str(home)]
    return {"hooks": [{"type": "command", "command": python, "args": arguments, "timeout": 20}]}


def edit_hooks(entry: Mapping[str, Any] | None, env: Mapping[str, str] = os.environ) -> Path:
    """Adds, replaces or removes E-BRAIN's session-end hook and keeps everything else.

    Claude Code has no command for registering a hook, so this edits its settings file: only when it can be
    read as it is, with a copy kept beside it, and replaced in one step.
    """
    path = hook_file(env)
    try:
        text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
        settings = json.loads(text) if text.strip() else {}
        hooks = settings.get("hooks", {})
        ended = hooks.get("SessionEnd", [])
        if not isinstance(ended, list):
            raise ValueError
        kept = [group for group in ended if MARK not in json.dumps(group)]
    except (OSError, ValueError, AttributeError):
        raise CliError(f"{path} could not be read safely, so it was not changed.") from None
    if entry is None and len(kept) == len(ended):
        return path
    if entry is not None:
        kept.append(dict(entry))
    if kept:
        hooks["SessionEnd"] = kept
    else:
        hooks.pop("SessionEnd", None)
    if hooks:
        settings["hooks"] = hooks
    else:
        settings.pop("hooks", None)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copyfile(path, path.with_name(path.name + ".bak-ebrain"))
    state.save(path, settings)
    return path


def enable(home: Path, agent: str, python: str = sys.executable, env: Mapping[str, str] = os.environ) -> Path:
    """Only what happens from now on is ever captured; turning it on again does not move the start back."""
    if agent not in SUPPORTED:
        raise CliError("Automatic capture is not available for this agent yet.")
    path = edit_hooks(_entry(python, home), env)
    before = preference(home, agent)
    since = before.get("since") if before.get("enabled") is True else None
    _remember(home, agent, {"enabled": True, "since": since or datetime.now(UTC).isoformat()})
    return path


def disable(home: Path, agent: str, env: Mapping[str, str] = os.environ) -> None:
    """Off first, so nothing waiting is sent even if the hook cannot be removed."""
    _remember(home, agent, {"enabled": False})
    for job in _jobs(home, agent):
        job.unlink(missing_ok=True)
    if agent in SUPPORTED:
        edit_hooks(None, env)


def _jobs(home: Path, agent: str) -> list[Path]:
    return sorted((home / QUEUE).glob(f"{agent}-*.json"))


def waiting(home: Path, agent: str) -> int:
    return len(_jobs(home, agent))


def last(home: Path, agent: str) -> str | None:
    found = state.load(home / STATUS).get(agent)
    return str(found) if found else None


def _record(home: Path, agent: str, text: str) -> None:
    found = state.load(home / STATUS)
    found[agent] = f"{datetime.now(UTC).isoformat(timespec='seconds')} {text}"
    state.save(home / STATUS, found)


def submissions(agent: str, transcript: transcripts.Transcript, since: datetime) -> list[Submission]:
    """Evidence only. The same content from the same session gets the same key, so a retry is stored once."""
    messages = [m for m in transcript.unsaved if m.at >= since]
    if not any(m.mine for m in messages):
        return []
    session = transcripts.session(agent, transcript.session_id, transcript.project, "Session saved at its end")
    made = []
    for batch in transcripts.batches(transcripts.evidence(agent, messages)):
        draft = Submission(session=session, evidence=batch, candidates=[], idempotency_key="not-yet-derived")
        content = json.dumps(draft.model_dump(mode="json", exclude={"idempotency_key"}), sort_keys=True)
        key = "capture-" + hashlib.sha256(content.encode()).hexdigest()[:48]
        made.append(draft.model_copy(update={"idempotency_key": key}))
    return made


def _attributed(agent: str, job: Mapping[str, Any], env: Mapping[str, str]) -> transcripts.Transcript | None:
    """The file named by the agent, inside the agent's own session folder, for that very session."""
    session, path = str(job.get("session_id", "")), Path(str(job.get("path", "")))
    try:
        path = path.resolve(strict=True)
        inside = path.is_relative_to(transcripts.folder(agent, env).resolve())
    except OSError:
        return None
    if not inside or path.suffix != ".jsonl" or not session or session not in path.name:
        return None
    found = transcripts.read(agent, path)
    return found if found and found.session_id == session else None


def flush(
    store: CredentialStore, agent: str, *, env: Mapping[str, str] = os.environ, settle: float = SETTLE
) -> tuple[int, int]:
    """(sessions stored as evidence, sessions still waiting)."""
    home = store.home
    jobs = _jobs(home, agent)
    if not jobs:
        return 0, 0
    time.sleep(settle)
    connection = Connection(store, agent)
    stored = 0
    for path in jobs:
        chosen = preference(home, agent)  # read again each time: turning capture off stops it at once
        if chosen.get("enabled") is not True:
            path.unlink(missing_ok=True)
            continue
        job = state.load(path)
        transcript = _attributed(agent, job, env)
        if transcript is None:
            _record(home, agent, "A session could not be identified for certain, so nothing was sent.")
            path.unlink(missing_ok=True)
            continue
        try:
            ready = submissions(agent, transcript, datetime.fromisoformat(str(chosen.get("since"))))
            if not ready:
                path.unlink(missing_ok=True)
                continue
            for submission in ready:
                connection.call("POST", "/v1/submissions", v.SubmissionResult, body=submission)
        except Unavailable:
            _record(home, agent, "The server could not be reached. The session is waiting to be sent.")
            break
        except (CliError, ValueError) as problem:
            tries = int(job.get("attempts", 0)) + 1
            why = str(problem) if isinstance(problem, CliError) else type(problem).__name__
            _record(home, agent, f"A session was not sent ({why[:200]}).")
            if tries >= ATTEMPTS:
                path.unlink(missing_ok=True)
            elif path.exists():
                state.save(path, {**job, "attempts": tries})
            continue
        stored += 1
        count = sum(len(s.evidence) for s in ready)
        _record(home, agent, f"Captured a session of project {transcript.project}: {count} messages, no memory.")
        path.unlink(missing_ok=True)
    return stored, waiting(home, agent)
