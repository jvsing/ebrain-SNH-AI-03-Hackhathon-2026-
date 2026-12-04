import sys
from pathlib import Path

import psycopg
import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "api"), str(TESTS / "cli")]

from api_world import environment  # noqa: E402
from cli_world import AuthWorld, api_server  # noqa: E402
from test_database import ADMIN, APP_PASSWORD, database_url, disposable_database, migrate  # noqa: E402

from ebrain.cli.storage import HOME_VARIABLE, CredentialStore  # noqa: E402


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    """No test ever touches the real session folder."""
    folder = tmp_path / "cli-home"
    monkeypatch.setenv(HOME_VARIABLE, str(folder))
    # nor the real agents' settings and session files
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex"))
    return folder


@pytest.fixture
def store(home):
    return CredentialStore(home)


@pytest.fixture
def world():
    with AuthWorld().serving() as serving:
        yield serving


@pytest.fixture
def api_without_database(world):
    with api_server(world, {"EBRAIN_ENV": "local"}) as address:
        yield address


@pytest.fixture(scope="session")
def cli_database():
    if not ADMIN:
        pytest.skip("EBRAIN_TEST_DB_URL not set")
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield name


@pytest.fixture
def api(world, cli_database):
    with api_server(world, environment(cli_database)) as address:
        yield address
