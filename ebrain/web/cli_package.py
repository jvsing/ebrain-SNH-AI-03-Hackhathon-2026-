"""A wheel holding only the command-line tool and MCP bridge, for people without the repository (owner, 4 Dec).

It is assembled in memory from the listed source files of the running application. No server, engine, database
or web code is listed, and nothing is read from the environment or the database. The same files give the same
bytes. tests/web/test_cli_package.py holds the list to exactly what the command-line tool imports.
"""

import base64
import hashlib
import io
import zipfile
from functools import cache
from pathlib import Path

import ebrain
from ebrain import __version__

FILES = (
    "ebrain/__init__.py",
    "ebrain/auth/__init__.py",
    "ebrain/auth/supabase.py",
    "ebrain/cli/__init__.py",
    "ebrain/cli/__main__.py",
    "ebrain/cli/account.py",
    "ebrain/cli/capture.py",
    "ebrain/cli/connect.py",
    "ebrain/cli/connection.py",
    "ebrain/cli/dpapi.py",
    "ebrain/cli/errors.py",
    "ebrain/cli/history.py",
    "ebrain/cli/hook.py",
    "ebrain/cli/instructions.py",
    "ebrain/cli/loopback.py",
    "ebrain/cli/main.py",
    "ebrain/cli/remote.py",
    "ebrain/cli/state.py",
    "ebrain/cli/storage.py",
    "ebrain/cli/transcripts.py",
    "ebrain/contracts/__init__.py",
    "ebrain/contracts/submission.py",
    "ebrain/contracts/views.py",
    "ebrain/contracts/vocabulary.py",
    "ebrain/mcp/__init__.py",
    "ebrain/mcp/server.py",
    "ebrain/mcp/tools.py",
    "ebrain/settings.py",
)
# The same pins as pyproject.toml, which is not part of the server image.
REQUIREMENTS = (
    "cryptography==51.0.0",
    "httpx==0.29.0",
    "mcp==2.3.0",
    "pydantic==2.14.4",
    "PyJWT[crypto]==2.15.1",
)
FILE_NAME = f"ebrain-{__version__}-py3-none-any.whl"
_INFO = f"ebrain-{__version__}.dist-info"
_STAMP = (2026, 1, 1, 0, 0, 0)


def _metadata() -> dict[str, bytes]:
    lines = ["Metadata-Version: 2.1", "Name: ebrain", f"Version: {__version__}", "Requires-Python: >=3.12"]
    lines += [f"Requires-Dist: {requirement}" for requirement in REQUIREMENTS]
    wheel = ["Wheel-Version: 1.0", "Generator: ebrain", "Root-Is-Purelib: true", "Tag: py3-none-any"]
    return {
        f"{_INFO}/METADATA": ("\n".join(lines) + "\n").encode(),
        f"{_INFO}/WHEEL": ("\n".join(wheel) + "\n").encode(),
        f"{_INFO}/entry_points.txt": b"[console_scripts]\nebrain = ebrain.cli.main:main\n",
    }


def _record_line(name: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"{name},sha256={digest},{len(data)}"


@cache
def build() -> bytes:
    """The wheel's bytes. Raises `OSError` if a listed file is missing: a partial package is never offered."""
    root = Path(ebrain.__file__).resolve().parent.parent
    members = {name: (root / name).read_bytes().replace(b"\r\n", b"\n") for name in FILES}
    members |= _metadata()
    record = [_record_line(name, data) for name, data in members.items()]
    members[f"{_INFO}/RECORD"] = ("\n".join([*record, f"{_INFO}/RECORD,,"]) + "\n").encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in members.items():
            entry = zipfile.ZipInfo(name, date_time=_STAMP)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, data)
    return output.getvalue()
