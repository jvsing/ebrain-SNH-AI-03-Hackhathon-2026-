"""Small JSON files beside the stored sessions: capture preference, capture queue and restore progress.

Standard library only, so that the session-end hook starts quickly. No secret and no conversation text is
kept here.
"""

import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

HOME_VARIABLE = "EBRAIN_CLI_HOME"


def home(env: Mapping[str, str] = os.environ) -> Path:
    set_to = env.get(HOME_VARIABLE, "").strip()
    return Path(set_to) if set_to else Path.home() / ".ebrain" / "cli"


def load(path: Path) -> dict[str, Any]:
    """An unreadable or damaged file counts as empty: for a preference, that means off."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def save(path: Path, data: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
