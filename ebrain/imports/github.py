"""Reads the text of one public repository the signed-in user owns. No token, nothing written to disk."""

import hashlib
import io
import re
import tarfile
import time
from collections.abc import Iterator
from dataclasses import dataclass

import httpx

from ebrain.contracts import views as v
from ebrain.contracts.submission import MAX_CONTENT

API = "https://api.github.com"
DOWNLOADS = "https://codeload.github.com"
MAX_DOWNLOAD = 50_000_000
MAX_UNPACKED = 300_000_000
MAX_MEMBERS = 5000
MAX_FILES = 200
MAX_TEXT = 1_500_000
MAX_FILE_READ = 200_000
MAX_REPORTED = 40
REPOSITORY = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}", re.ASCII)
_TEXT = (".md", ".mdx", ".txt", ".rst")
_FOLDERS = {"docs", "doc", "adr", "decisions"}
_GENERATED = {"node_modules", "dist", "build", "vendor", "target", "out", ".git", "__pycache__", "coverage"}
_SECRET = re.compile(r"(^\.env)|secret|credential|(\.(pem|key|p12|pfx|jks)$)|(^id_(rsa|dsa|ecdsa|ed25519))", re.I)


class GitHubRefused(Exception):
    """A fixed, safe explanation for the user."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@dataclass(frozen=True)
class Repository:
    parts: list[v.ImportPartInput]
    skipped: list[str]


class _Stream(io.RawIOBase):
    def __init__(self, chunks: Iterator[bytes]) -> None:
        self.chunks, self.rest, self.received = chunks, b"", 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: memoryview) -> int:  # type: ignore[override]
        while not self.rest:
            chunk = next(self.chunks, None)
            if chunk is None:
                return 0
            self.received += len(chunk)
            if self.received > MAX_DOWNLOAD:
                raise GitHubRefused(413, "REPOSITORY_TOO_LARGE", "This repository is too large to import.")
            self.rest = chunk
        size = min(len(buffer), len(self.rest))
        buffer[:size], self.rest = self.rest[:size], self.rest[size:]
        return size


def _refuse(status: int) -> None:
    if status in (403, 429):
        raise GitHubRefused(429, "GITHUB_BUSY", "GitHub is busy. Try again in an hour.")
    if status in (404, 451):
        raise GitHubRefused(404, "REPOSITORY_NOT_FOUND", "Repository not found or not public.")
    if status != 200:
        raise GitHubRefused(503, "GITHUB_UNAVAILABLE", "GitHub did not answer. Try again later.")


def _metadata(http: httpx.Client, repository: str, pause: float) -> dict[str, object]:
    for attempt in range(3):
        try:
            response = http.get(f"{API}/repos/{repository}", headers={"Accept": "application/vnd.github+json"})
        except httpx.HTTPError:
            response = None
        if response is not None and response.status_code < 500:
            break
        time.sleep(pause * (attempt + 1))
    _refuse(response.status_code if response is not None else 503)
    assert response is not None
    try:
        return dict(response.json())
    except (ValueError, TypeError):
        raise GitHubRefused(503, "GITHUB_UNAVAILABLE", "GitHub did not answer. Try again later.") from None


def _why_not(path: str) -> str | None:
    """None keeps the file. An empty string drops it silently: it is ordinary source code."""
    *folders, name = path.split("/")
    if _GENERATED.intersection(f.lower() for f in folders):
        return ""
    if _SECRET.search(name):
        return "secret-like name"
    lower = name.lower()
    if lower.endswith((".ipynb", ".lock")) or lower in ("package-lock.json", "pnpm-lock.yaml"):
        return "notebook or lock file"
    wanted = lower.startswith(("readme", "changelog")) or (
        lower.endswith(_TEXT) and (not folders or folders[0].lower() in _FOLDERS)
    )
    return None if wanted else ""


def fetch(repository: str, login: str, *, http: httpx.Client | None = None, pause: float = 1.0) -> Repository:
    if not REPOSITORY.fullmatch(repository) or repository.split("/")[1] in (".", ".."):
        raise GitHubRefused(422, "INVALID_REPOSITORY", "Write the repository as owner/name.")
    own = http is None
    client = http or httpx.Client(timeout=10.0, follow_redirects=False, headers={"User-Agent": "ebrain-import"})
    try:
        found = _metadata(client, repository, pause)
        owner = found.get("owner")
        if found.get("private") is not False or not isinstance(owner, dict):
            raise GitHubRefused(404, "REPOSITORY_NOT_FOUND", "Repository not found or not public.")
        if str(owner.get("login", "")).casefold() != login.casefold():
            raise GitHubRefused(403, "NOT_YOUR_REPOSITORY", "You can import only repositories your account owns.")
        if found.get("fork"):
            raise GitHubRefused(422, "FORK_REFUSED", "Forks are not imported. Choose a repository you started.")
        branch = str(found.get("default_branch") or "")
        if not branch or not found.get("size"):
            return Repository([], ["The repository is empty."])
        with client.stream("GET", f"{DOWNLOADS}/{repository}/tar.gz/refs/heads/{branch}") as response:
            _refuse(response.status_code)
            return _unpack(repository, branch, _Stream(response.iter_bytes()))
    except (httpx.HTTPError, tarfile.TarError, EOFError, OSError):
        raise GitHubRefused(503, "GITHUB_UNAVAILABLE", "The download from GitHub failed. Try again later.") from None
    finally:
        if own:
            client.close()


def _unpack(repository: str, branch: str, stream: _Stream) -> Repository:
    """Member names are only labels: nothing is ever opened or written by path."""
    parts: list[v.ImportPartInput] = []
    skipped: list[str] = []
    kept_text = unpacked = 0
    with tarfile.open(fileobj=io.BufferedReader(stream), mode="r|gz") as archive:
        for count, member in enumerate(archive):
            unpacked += member.size
            if count >= MAX_MEMBERS or unpacked > MAX_UNPACKED:
                skipped.append("The rest of a very large repository.")
                break
            path = member.name.partition("/")[2]
            if not member.isfile() or not path:
                continue
            reason = _why_not(path)
            if reason is None and len(parts) >= MAX_FILES:
                reason = "over the file limit"
            if reason is None:
                source = archive.extractfile(member)
                raw = source.read(MAX_FILE_READ) if source else b""
                if b"\x00" in raw[:8192]:
                    reason = "binary"
                elif raw.startswith(b"version https://git-lfs"):
                    reason = "Git LFS pointer"
                else:
                    text = raw.decode("utf-8", errors="replace")[:MAX_CONTENT]
                    if not text.strip():
                        continue
                    if kept_text + len(text) > MAX_TEXT:
                        reason = "over the text limit"
                    else:
                        kept_text += len(text)
                        sha = str(archive.pax_headers.get("comment") or branch)[:40]
                        origin = f"github:{repository}@{sha}:{path}"
                        if len(origin) > 200:
                            origin = f"github:{repository}@{sha}:{hashlib.sha256(path.encode()).hexdigest()}"
                        parts.append(v.ImportPartInput(source_label=path[-200:], origin_ref=origin[:200], content=text))
            if reason and len(skipped) < MAX_REPORTED:
                skipped.append(f"{path[-150:]}: {reason}")
    return Repository(parts, skipped)
