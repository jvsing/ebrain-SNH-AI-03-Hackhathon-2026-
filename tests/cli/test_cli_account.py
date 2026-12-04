"""login, logout and whoami against the real API and a stand-in authentication server."""

import httpx
import pytest
from cli_world import PUBLISHABLE, api_server, browser, stored_session
from fake_auth import github_identity

from ebrain.api.notice import NOTICE_VERSION
from ebrain.cli import account, remote
from ebrain.cli.errors import CliError

# without a database: everything that must happen before, or instead of, storing a session


@pytest.mark.parametrize("answer", ["no", "", "y", EOFError()])
def test_without_acknowledgment_nothing_starts(world, api_without_database, store, home, answer):
    said, opened = [], []

    def ask(prompt):
        if isinstance(answer, BaseException):
            raise answer
        return answer

    with pytest.raises(CliError, match="not acknowledged"):
        account.login(store, "claude-code", api_without_database, say=said.append, ask=ask, open_browser=opened.append)
    assert any("26 Dec 2026" in line for line in said)  # the notice was shown
    assert not opened and not world.requests and not list(home.glob("*.credential"))


def test_an_account_that_is_not_eligible_leaves_no_session(world, api_without_database, store, home):
    world.identities = [github_identity(), github_identity()]
    with pytest.raises(CliError, match="nothing was stored"):
        account.login(
            store, "codex", api_without_database, say=lambda line: None, ask=lambda p: "yes", open_browser=browser()
        )
    assert not world.active() and world.count("/logout") == 1 and not list(home.glob("*.credential"))


def test_when_the_acknowledgment_cannot_be_recorded_the_new_session_is_ended(world, api_without_database, store, home):
    with pytest.raises(CliError, match="nothing was stored"):
        account.login(
            store, "codex", api_without_database, say=lambda line: None, ask=lambda p: "yes", open_browser=browser()
        )
    assert not world.active() and not list(home.glob("*.credential"))


def test_a_sign_in_that_never_returns_stores_nothing(world, api_without_database, store, home):
    with pytest.raises(CliError, match="timed out"):
        account.login(
            store,
            "codex",
            api_without_database,
            say=lambda line: None,
            ask=lambda p: "yes",
            open_browser=lambda url: True,
            timeout=0.3,
        )
    assert not world.requests and not list(home.glob("*.credential"))


def test_client_configuration_is_public_values_only(world, api_without_database):
    response = httpx.get(api_without_database + "/api/v1/client-config", trust_env=False)
    assert response.json() == {"supabase_url": world.url, "publishable_key": PUBLISHABLE}


@pytest.mark.parametrize("key", ["sb_secret_synthetic", "not-a-publishable-key"])
def test_a_key_that_is_not_publishable_is_never_answered(world, key):
    with api_server(world, {"EBRAIN_ENV": "local"}, publishable=key) as address:
        response = httpx.get(address + "/api/v1/client-config", trust_env=False)
        assert response.status_code == 503 and key not in response.text
        with pytest.raises(CliError):
            remote.client_config(address)


def test_an_unconfigured_server_offers_no_client_configuration():
    from starlette.testclient import TestClient

    from ebrain.api.app import create_api
    from ebrain.runtime import build
    from ebrain.settings import load

    response = TestClient(create_api(build(load({})))).get("/v1/client-config")
    assert (response.status_code, response.json()["code"]) == (503, "NOT_CONFIGURED")


@pytest.mark.parametrize(
    "address",
    [
        "http://ebrain.example.com",
        "http://127.0.0.1.example.com",
        "http://127.0.0.1@ebrain.example.com",
        "https://user:word@ebrain.example.com",
        "https://ebrain.example.com/path",
        "https://ebrain.example.com?x=1",
        "ftp://ebrain.example.com",
        "ebrain.example.com",
    ],
)
def test_only_https_or_this_computer_is_accepted_as_a_server(address):
    with pytest.raises(CliError):
        remote.normalize_server(address)


def test_accepted_server_addresses():
    assert remote.normalize_server("https://ebrain.example.com/") == "https://ebrain.example.com"
    assert remote.normalize_server("http://127.0.0.1:8000") == "http://127.0.0.1:8000"
    assert remote.normalize_server("http://localhost:8000") == "http://localhost:8000"


def test_a_remote_server_cannot_send_the_sign_in_over_plain_http(monkeypatch):
    body = {"supabase_url": "http://127.0.0.1:1", "publishable_key": PUBLISHABLE}
    monkeypatch.setattr(remote, "send", lambda *a, **k: httpx.Response(200, json=body))
    with pytest.raises(CliError, match="without https"):
        remote.client_config("https://ebrain.example.com")


# with the database: the whole flow


def sign_in(store, agent, server, said, pages=None, port=None):
    kwargs = {} if port is None else {"port": port}
    account.login(store, agent, server, say=said.append, ask=lambda p: "yes", open_browser=browser(pages), **kwargs)


def test_each_agent_connection_gets_its_own_session_and_nothing_secret_is_printed(world, api, store, capsys):
    said, pages = [], []
    sign_in(store, "claude-code", api, said, pages)  # on the registered port, twice in a row
    sign_in(store, "codex", api, said, pages)
    first, second = store.load("claude-code"), store.load("codex")
    assert first.refresh_token != second.refresh_token and len(world.active()) == 2
    assert [p.status_code for p in pages] == [200, 200]
    assert str(pages[0].url).startswith("http://127.0.0.1:53682/callback?code=")
    me = httpx.get(api + "/api/v1/me", headers={"Authorization": f"Bearer {first.access_token}"}, trust_env=False)
    assert me.json()["notice_acknowledged"] is True
    assert account.whoami(store, ["claude-code", "codex"], say=said.append)
    captured = capsys.readouterr()
    printed = "\n".join(said) + captured.out + captured.err
    assert "synthetic-dev" in printed and NOTICE_VERSION in printed
    assert not [s for s in world.secrets if s in printed]
    addresses = " ".join(target for _, target in world.requests)
    assert not [s for s in world.secrets if s in addresses]  # no verifier, code or token in any address


def test_signing_in_again_ends_the_replaced_session(world, api, store):
    sign_in(store, "codex", api, [], port=0)
    sign_in(store, "codex", api, [], port=0)
    assert len(world.active()) == 1


def test_logout_ends_only_this_connection(world, api, store, home):
    sign_in(store, "claude-code", api, [], port=0)
    sign_in(store, "codex", api, [], port=0)
    held = store.load("claude-code")
    said = []
    account.logout(store, "claude-code", say=said.append)
    assert "ended and removed" in said[-1] and store.load("claude-code") is None
    assert len(world.active()) == 1 and account.whoami(store, ["codex"], say=said.append)
    old = httpx.get(api + "/api/v1/me", headers={"Authorization": f"Bearer {held.access_token}"}, trust_env=False)
    assert old.status_code == 401


def test_logout_with_an_expired_token_still_ends_the_session(world, api, store):
    stored_session(store, world, api, expires_in=-10)
    account.logout(store, "claude-code", say=lambda line: None)
    assert not world.active() and store.load("claude-code") is None


def test_logout_that_cannot_be_confirmed_keeps_the_session_unless_forced(world, api_without_database, store):
    stored_session(store, world, api_without_database)
    world.down = True
    with pytest.raises(CliError, match="kept"):
        account.logout(store, "claude-code", say=lambda line: None)
    assert store.load("claude-code") is not None
    said = []
    account.logout(store, "claude-code", force=True, say=said.append)
    assert "NOT confirmed" in said[-1] and store.load("claude-code") is None


@pytest.mark.parametrize("end", ["revoked", "banned"])
def test_a_revoked_or_banned_session_says_to_log_in_again(world, api, store, end):
    sign_in(store, "codex", api, [], port=0)
    if end == "revoked":
        world.revoke_all()
    else:
        world.banned = True
    said = []
    assert not account.whoami(store, ["codex"], say=said.append)
    assert "Log in again: ebrain login --server" in said[-1] and "--agent codex" in said[-1]
    assert not [s for s in world.secrets if s in said[-1]]
    account.logout(store, "codex", say=said.append)  # a dead session can always be removed
    assert store.load("codex") is None


def test_not_signed_in(world, api_without_database, store):
    said = []
    assert not account.whoami(store, ["claude-code", "codex"], say=said.append)
    assert said == ["claude-code: not signed in", "codex: not signed in"]
