"""What the Connect page is told: tested tools, and a truthful state after the authorizing session is gone."""

import secrets

import pytest
from remote_world import CONNECTIONS, SESSION, connect, remote_site, rpc, sign_in

from ebrain.settings import ConfigurationError, load


def test_verified_tools_come_only_from_a_known_list():
    assert load({}).verified_tools == ()
    assert load({"EBRAIN_VERIFIED_TOOLS": " Claude, cursor-link ,"}).verified_tools == ("claude", "cursor-link")
    with pytest.raises(ConfigurationError):
        load({"EBRAIN_VERIFIED_TOOLS": "gemini"})


def test_a_lost_browser_session_shows_reconnect_and_never_admits_the_tool(api_database):
    key = secrets.token_urlsafe(32)
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=key, EBRAIN_VERIFIED_TOOLS="claude") as (http, service):
        user = service.user()
        token = connect(http, service, user, "Claude")["access_token"]
        config = http.get("/api/v1/client-config", params={"include_features": True}).json()
        assert config["features"]["verified_tools"] == ["claude"]
        assert [i["state"] for i in http.get(CONNECTIONS).json()["items"]] == ["connected"]
        csrf = http.get(SESSION).json()["csrf_token"]
        out = http.post(f"{SESSION}/logout", headers={"Origin": "https://pilot.example", "X-CSRF-Token": csrf})
        assert out.status_code == 200
        http.cookies.clear()
        sign_in(http, service, user)
        # A new browser session does not revive the old credential.
        assert [i["state"] for i in http.get(CONNECTIONS).json()["items"]] == ["reconnect"]
        assert rpc(http, token, "tools/list").status_code == 401
