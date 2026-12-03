"""Local secrets live outside the repository and outside synchronized folders. Nothing from them is printed.

Default: <home>/.ebrain/ (override with EBRAIN_SECRETS_DIR).
"""

import os
import re
from pathlib import Path

SECRETS_DIR = Path(os.environ.get("EBRAIN_SECRETS_DIR") or Path.home() / ".ebrain")
PATH = SECRETS_DIR / "ebrain.env"
SYNCHRONIZED = ("onedrive", "dropbox", "google drive", "icloud")


def require_private_location(directory: Path = SECRETS_DIR) -> None:
    lowered = str(directory.resolve()).lower()
    if any(name in lowered for name in SYNCHRONIZED):
        raise SystemExit("refusing to keep secrets in a synchronized folder; set EBRAIN_SECRETS_DIR elsewhere")
    if (Path(__file__).resolve().parents[1]) in directory.resolve().parents:
        raise SystemExit("refusing to keep secrets inside the repository")


def load() -> dict[str, str]:
    require_private_location()
    values: dict[str, str] = {}
    if not PATH.exists():
        raise SystemExit(f"{PATH} not found; copy .env.example there")
    for line in PATH.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip().strip('"').strip("'")
            if value:
                values[key.strip()] = value
    return values


def fill_empty(key: str, value: str) -> None:
    require_private_location()
    text = PATH.read_text(encoding="utf-8-sig")
    text, count = re.subn(rf"(?m)^{re.escape(key)}=[ \t]*$", lambda _: f"{key}={value}", text)
    if count != 1:
        raise SystemExit(f"{PATH.name} needs exactly one empty {key}= line")
    PATH.write_text(text, encoding="utf-8", newline="\n")
