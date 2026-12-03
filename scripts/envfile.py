"""Reads and edits the git-ignored .env without printing anything from it."""

import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / ".env"


def load() -> dict[str, str]:
    values: dict[str, str] = {}
    if not PATH.exists():
        raise SystemExit(".env not found; copy .env.example to .env")
    for line in PATH.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip().strip('"').strip("'")
            if value:
                values[key.strip()] = value
    return values


def fill_empty(key: str, value: str) -> None:
    text = PATH.read_text(encoding="utf-8-sig")
    text, count = re.subn(rf"(?m)^{re.escape(key)}=[ \t]*$", lambda _: f"{key}={value}", text)
    if count != 1:
        raise SystemExit(f".env needs exactly one empty {key}= line")
    PATH.write_text(text, encoding="utf-8", newline="\n")
