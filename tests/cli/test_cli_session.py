"""Storage protection, refresh-token rotation and concurrent processes."""

import os
import stat
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cli_world import stored_session

from ebrain.cli import instructions, storage
from ebrain.cli.connection import Connection
from ebrain.cli.errors import CliError, LoginRequired, Unavailable
from ebrain.contracts import views as v

ROOT = Path(__file__).resolve().parents[2]
SERVER = "http://127.0.0.1:9"  # never called by these tests
WINDOWS = sys.platform == "win32"


def test_the_session_is_protected_at_rest(world, store, home):
    saved = stored_session(store, world, SERVER)
    path = store.path("claude-code")
    assert store.load("claude-code") == saved
    assert saved.access_token not in repr(saved) and saved.refresh_token not in repr(saved)
    assert sorted(p.name for p in home.iterdir()) == ["claude-code.credential", "claude-code.lock"]
    content = path.read_bytes()
    if WINDOWS:  # DPAPI: nothing readable on disk, and one agent's file does not open as another's
        for text in (saved.access_token, saved.refresh_token, "synthetic-dev", "refresh_token"):
            assert text.encode() not in content
        store.path("codex").write_bytes(content)
        with pytest.raises(CliError, match="cannot be read"):
            store.load("codex")
    else:
        assert stat.S_IMODE(path.stat().st_mode) == 0o600 and stat.S_IMODE(home.stat().st_mode) == 0o700
        path.chmod(0o644)
        with pytest.raises(CliError, match="open to other users"):
            store.load("claude-code")


def test_a_damaged_file_is_reported_without_its_content(store, home):
    store.prepare()
    store.path("codex").write_bytes(b"synthetic-garbage")
    os.chmod(store.path("codex"), 0o600)
    with pytest.raises(CliError, match="ebrain logout") as refused:
        store.load("codex")
    assert "garbage" not in str(refused.value)


@pytest.mark.parametrize("folder", ["OneDrive - Synthetic", "Dropbox", "iCloud Drive", "repository"])
def test_synchronized_folders_and_repositories_are_refused(world, tmp_path, folder):
    base = tmp_path / folder
    if folder == "repository":
        (base / ".git").mkdir(parents=True)
    unsafe = storage.CredentialStore(base / "sessions")
    with pytest.raises(CliError, match="Refusing"):
        stored_session(unsafe, world, SERVER)
    assert not (base / "sessions").exists()


def test_the_default_folder_is_outside_the_repository():
    folder = storage.default_home({})
    assert folder == Path.home() / ".ebrain" / "cli" and ROOT not in folder.parents
    with pytest.raises(CliError, match="absolute"):
        storage.default_home({storage.HOME_VARIABLE: "relative/folder"})


def test_an_expiring_token_is_refreshed_and_the_rotated_one_is_kept(world, store):
    old = stored_session(store, world, SERVER, expires_in=5)
    new = Connection(store, "claude-code").credential()
    assert new.refresh_token != old.refresh_token and new.access_token != old.access_token
    assert store.load("claude-code") == new and world.count("grant_type=refresh_token") == 1
    assert Connection(store, "claude-code").credential() == new  # still valid: not refreshed again
    assert world.count("grant_type=refresh_token") == 1 and len(world.active()) == 1


def test_concurrent_threads_spend_a_refresh_token_once(world, store):
    stored_session(store, world, SERVER, expires_in=-1)
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(lambda _: Connection(store, "claude-code").credential(), range(16)))
    assert len({c.refresh_token for c in found}) == 1
    assert world.count("grant_type=refresh_token") == 1 and len(world.active()) == 1


def test_concurrent_processes_spend_a_refresh_token_once(world, store, home):
    stored_session(store, world, SERVER, expires_in=-1)
    script = (
        "from ebrain.cli.connection import Connection\n"
        "from ebrain.cli.storage import CredentialStore\n"
        "Connection(CredentialStore(), 'claude-code').credential()\n"
    )
    env = dict(os.environ, PYTHONPATH=str(ROOT), **{storage.HOME_VARIABLE: str(home)})
    processes = [subprocess.Popen([sys.executable, "-c", script], env=env, cwd=home) for _ in range(5)]
    assert [p.wait(60) for p in processes] == [0] * 5
    assert world.count("grant_type=refresh_token") == 1 and len(world.active()) == 1


def test_an_unreachable_sign_in_service_discards_nothing(world, store):
    saved = stored_session(store, world, SERVER, expires_in=-1)
    world.down = True
    with pytest.raises(Unavailable):
        Connection(store, "claude-code").credential()
    assert store.load("claude-code") == saved
    world.down = False
    assert Connection(store, "claude-code").credential().refresh_token != saved.refresh_token


def test_a_token_the_api_refuses_is_refreshed_once_then_reported(world, api_without_database, store):
    stored_session(store, world, api_without_database)
    world.revoke_all()  # the stored token still looks valid; only the server knows
    with pytest.raises(LoginRequired, match="Log in again") as refused:
        Connection(store, "claude-code").call("GET", "/v1/me", v.Me)
    assert world.count("grant_type=refresh_token") == 1
    assert not [s for s in world.secrets if s in str(refused.value)]


def test_setup_prints_lines_for_both_agents():
    python = r"C:\Synthetic Folder\venv\Scripts\python.exe"
    text = instructions.configuration("https://ebrain.example.com", {}, python=python, windows=True)
    assert f'& "{python}" -P -m ebrain.cli login --server https://ebrain.example.com --agent claude-code' in text
    assert f'claude mcp add --scope user ebrain -- "{python}" -P -m ebrain.cli mcp --agent claude-code' in text
    block = text.split("config.toml in your Codex folder (~/.codex/config.toml):")[1].split("Check with")[0]
    server = tomllib.loads(block)["mcp_servers"]["ebrain"]
    assert server["command"] == python
    assert server["args"] == ["-P", "-m", "ebrain.cli", "mcp", "--agent", "codex"]
    assert server["tool_timeout_sec"] > 100


def test_setup_carries_a_chosen_session_folder_into_both_agents():
    env = {storage.HOME_VARIABLE: "/synthetic/folder"}
    text = instructions.configuration(None, env, python="/venv/bin/python", windows=False)
    assert "--env EBRAIN_CLI_HOME=/synthetic/folder --" in text and instructions.PLACEHOLDER in text
    assert 'env = { EBRAIN_CLI_HOME = "/synthetic/folder" }' in text


def test_the_installable_package_pins_what_the_server_pins():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    server = {
        line.split("#")[0].strip()
        for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    assert set(project["dependencies"]) <= server and "mcp==2.3.0" in server
    assert project["scripts"]["ebrain"] == "ebrain.cli.main:main"
