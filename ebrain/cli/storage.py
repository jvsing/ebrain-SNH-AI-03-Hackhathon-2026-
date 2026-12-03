"""Where each agent connection keeps its own session (D-62).

One file per agent connection, outside any repository and any synchronized folder. On Windows the content
is encrypted with DPAPI for the current Windows user; elsewhere it is a 0600 file in a 0700 directory.
Writes are atomic, and a lock file per agent serialises processes: refresh tokens rotate, and two
processes must never spend the same one.
"""

import os
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ebrain.contracts.vocabulary import AgentKind

from .errors import CliError

if sys.platform == "win32":
    import msvcrt

    from . import dpapi
else:
    import fcntl

AGENTS = {"claude-code": AgentKind.CLAUDE_CODE, "codex": AgentKind.CODEX}
HOME_VARIABLE = "EBRAIN_CLI_HOME"
SYNCHRONIZED = ("onedrive", "dropbox", "google drive", "googledrive", "icloud", "mobile documents", "cloudstorage")
LOCK_WAIT = 150.0  # longer than one slow refresh
_RETRIES = 40  # Windows refuses to replace a file for the instant another process is reading it


class Credential(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    agent: str
    server: str
    supabase_url: str
    publishable_key: str
    access_token: str = Field(repr=False)
    refresh_token: str = Field(repr=False)
    expires_at: int
    github_login: str


def default_home(env: Mapping[str, str] | None = None) -> Path:
    chosen = (env if env is not None else os.environ).get(HOME_VARIABLE, "").strip()
    if not chosen:
        return Path.home() / ".ebrain" / "cli"
    if not Path(chosen).is_absolute():
        raise CliError(f"{HOME_VARIABLE} must be an absolute path.")
    return Path(chosen)


def require_private_location(directory: Path) -> None:
    resolved = directory.resolve()
    if any(name in part.lower() for part in resolved.parts for name in SYNCHRONIZED):
        raise CliError(f"Refusing to keep a session in a synchronized folder. Set {HOME_VARIABLE} elsewhere.")
    if any((folder / ".git").exists() for folder in (resolved, *resolved.parents)):
        raise CliError(f"Refusing to keep a session inside a Git repository. Set {HOME_VARIABLE} elsewhere.")


class CredentialStore:
    def __init__(self, home: Path | None = None) -> None:
        self.home = home or default_home()

    def path(self, agent: str) -> Path:
        if agent not in AGENTS:
            raise CliError("Unknown agent connection. Use claude-code or codex.")
        return self.home / f"{agent}.credential"

    def prepare(self) -> None:
        """Creates the private directory, or refuses before anything secret exists."""
        require_private_location(self.home)
        try:
            self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
            if sys.platform != "win32":
                os.chmod(self.home, 0o700)
        except OSError as exc:
            raise CliError(f"Cannot prepare {self.home}: {type(exc).__name__}.") from None

    @contextmanager
    def locked(self, agent: str, wait: float = LOCK_WAIT) -> Iterator[None]:
        """Exclusive between processes and between threads, per agent connection."""
        self.path(agent)  # validates the name
        self.prepare()
        handle = os.open(self.home / f"{agent}.lock", os.O_RDWR | os.O_CREAT, 0o600)
        try:
            deadline = time.monotonic() + wait
            while True:
                try:
                    if sys.platform == "win32":
                        os.lseek(handle, 0, os.SEEK_SET)
                        msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
                    else:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        raise CliError("Another E-BRAIN process is using this session. Try again.") from None
                    time.sleep(0.05)
            try:
                yield
            finally:
                if sys.platform == "win32":
                    os.lseek(handle, 0, os.SEEK_SET)
                    msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle, fcntl.LOCK_UN)
        finally:
            os.close(handle)

    def load(self, agent: str) -> Credential | None:
        path = self.path(agent)
        require_private_location(self.home)
        unreadable = f"The stored session for {agent} cannot be read. Run: ebrain logout --agent {agent}"
        try:
            content = self._read(path)
            if sys.platform == "win32":
                content = dpapi.unprotect(content, _purpose(agent))
            credential = Credential.model_validate_json(content)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            raise CliError(unreadable) from None
        if credential.agent != agent:
            raise CliError(unreadable)
        return credential

    def _read(self, path: Path) -> bytes:
        if sys.platform == "win32":
            for attempt in range(_RETRIES):
                try:
                    return path.read_bytes()
                except PermissionError:
                    if attempt == _RETRIES - 1:
                        raise
                    time.sleep(0.025)
        else:
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as file:
                for status in (os.stat(self.home), os.fstat(file.fileno())):
                    if status.st_mode & 0o077 or status.st_uid != os.getuid():
                        raise CliError(
                            f"{path} or its folder is open to other users. Run: chmod 700 {self.home}; chmod 600 {path}"
                        )
                return file.read()
        raise OSError("unreadable")

    def save(self, credential: Credential) -> None:
        """Atomic: a reader sees the old session or the new one, never a part. Call under `locked`."""
        path = self.path(credential.agent)
        self.prepare()
        content = credential.model_dump_json().encode()
        if sys.platform == "win32":
            content = dpapi.protect(content, _purpose(credential.agent))
        handle, temporary = tempfile.mkstemp(dir=self.home, prefix=".new-")  # created 0600
        try:
            with os.fdopen(handle, "wb") as file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())
            for attempt in range(_RETRIES):
                try:
                    os.replace(temporary, path)
                    break
                except PermissionError:
                    if attempt == _RETRIES - 1:
                        raise
                    time.sleep(0.025)
        finally:
            Path(temporary).unlink(missing_ok=True)

    def delete(self, agent: str) -> None:
        self.path(agent).unlink(missing_ok=True)


def _purpose(agent: str) -> bytes:
    return f"ebrain-cli/v1/{agent}".encode()  # one agent's file does not open as another's
