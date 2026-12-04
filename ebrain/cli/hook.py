"""The session-end hook: `python -P -m ebrain.cli.hook <agent> --home <folder>`.

The agent gives a session-end hook very little time, so this only notes which session ended and starts a
separate worker. It reads no transcript, prints nothing and always succeeds: it must never get in the way
of the agent. Standard library only.
"""

import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from . import state

PREFERENCE = "capture.json"
QUEUE = "capture-queue"


def enabled(home: Path, agent: str) -> bool:
    found = state.load(home / PREFERENCE).get(agent)
    return isinstance(found, dict) and found.get("enabled") is True


def start_worker(home: Path, agent: str) -> None:
    command = [sys.executable, "-P", "-m", "ebrain.cli", "capture", "flush", "--agent", agent, "--quiet"]
    quiet = subprocess.DEVNULL
    env = {**os.environ, state.HOME_VARIABLE: str(home)}
    if sys.platform != "win32":
        subprocess.Popen(command, stdin=quiet, stdout=quiet, stderr=quiet, env=env, start_new_session=True)  # noqa: S603
        return
    flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    for extra in (subprocess.CREATE_BREAKAWAY_FROM_JOB, 0):  # outlive the agent where Windows allows it
        try:
            subprocess.Popen(command, stdin=quiet, stdout=quiet, stderr=quiet, env=env, creationflags=flags | extra)  # noqa: S603
            return
        except OSError:
            if not extra:
                raise


def note(home: Path, agent: str, event: object) -> bool:
    """Queues the one session the agent named. Nothing is chosen by guessing."""
    if not enabled(home, agent) or not isinstance(event, dict):
        return False
    session, path = event.get("session_id"), event.get("transcript_path")
    if not isinstance(session, str) or not isinstance(path, str) or not session or not path:
        return False
    name = f"{agent}-{hashlib.sha256(session.encode()).hexdigest()[:32]}.json"
    job = {"agent": agent, "session_id": session, "path": path, "queued_at": datetime.now(UTC).isoformat()}
    state.save(home / QUEUE / name, job)
    return True


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        agent = arguments[0]
        home = Path(arguments[arguments.index("--home") + 1]) if "--home" in arguments else state.home()
        if note(home, agent, json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))):
            start_worker(home, agent)
    except Exception:  # noqa: BLE001, S110 - whatever goes wrong, the agent is not disturbed
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
