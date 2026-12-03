"""Writes deploy/hosted-setup.local.sql (git-ignored) for one paste into the Supabase SQL Editor.

It contains the walking-skeleton migration (0001: the restricted role and a readiness record) and the
password VERIFIER of that role. The password itself is generated into .env and printed nowhere.
"""

import base64
import hashlib
import hmac
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envfile  # noqa: E402
from render_sql import render  # noqa: E402

TARGET = Path(__file__).resolve().parents[1] / "deploy" / "hosted-setup.local.sql"


def verifier(password: str, salt: bytes | None = None, rounds: int = 4096) -> str:
    """PostgreSQL SCRAM-SHA-256 verifier."""
    salt = salt or secrets.token_bytes(16)
    salted = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    stored = hashlib.sha256(hmac.digest(salted, b"Client Key", "sha256")).digest()
    server = hmac.digest(salted, b"Server Key", "sha256")

    def b64(raw: bytes) -> str:
        return base64.b64encode(raw).decode()

    return f"SCRAM-SHA-256${rounds}:{b64(salt)}${b64(stored)}:{b64(server)}"


def build(password: str, revisions: str = "base:0001") -> str:
    return render(revisions) + f"\nalter role ebrain_app password '{verifier(password)}';\n"


def main() -> None:
    password = envfile.load().get("DATABASE_PASSWORD")
    if not password:
        password = secrets.token_hex(32)
        envfile.fill_empty("DATABASE_PASSWORD", password)
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(build(password), encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET.relative_to(TARGET.parents[1])} (git-ignored). Nothing secret was printed.")


if __name__ == "__main__":
    main()
