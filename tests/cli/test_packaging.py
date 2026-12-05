"""Dependency declarations agree: the package, the server requirements, the lock files and the image."""

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PIN = re.compile(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?==([A-Za-z0-9_.+!-]+)")


def pins(text: str) -> dict[str, str]:
    found = (PIN.match(line) for line in text.splitlines())
    return {match[1].lower().replace("_", "-"): match[2] for match in found if match}


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_the_package_and_the_server_pin_the_same_versions() -> None:
    project = tomllib.loads(read("pyproject.toml"))["project"]["dependencies"]
    client, server = pins("\n".join(project)), pins(read("requirements.txt"))
    assert len(client) == len(project), "every client dependency is pinned"
    assert client.items() <= server.items()


@pytest.mark.parametrize(
    ("source", "lock"), [("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock")]
)
def test_the_lock_holds_every_pin_with_its_hash(source: str, lock: str) -> None:
    wanted, locked = pins(read(source)), pins(read(lock))
    assert wanted.items() <= locked.items(), f"run python scripts/lock.py after changing {source}"
    assert read(lock).count("--hash=sha256:") >= len(locked)


def test_the_development_lock_does_not_drift_from_the_server_lock() -> None:
    assert pins(read("requirements.lock")).items() <= pins(read("requirements-dev.lock")).items()


def test_the_image_and_the_checks_install_the_locked_versions() -> None:
    assert "pip install --require-hashes -r requirements.lock" in read("Dockerfile")
    assert "!requirements.lock" in read(".dockerignore").splitlines()
    assert "pip install --require-hashes -r requirements-dev.lock" in read(".github/workflows/ci.yml")
