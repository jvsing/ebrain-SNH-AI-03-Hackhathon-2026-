"""The temporary gate for production testing: only listed accounts get or keep remote access."""

import secrets

import pytest
from remote_world import authorize, code_request, connect, consent, parameters, register, remote_site, rpc, sign_in

from ebrain.settings import Settings, load


@pytest.mark.parametrize("value", ["", " , ", "*,x", "not-a-user-id"])
def test_nobody_is_admitted_without_an_exact_entry(value):
    settings = load({"EBRAIN_REMOTE_ALLOW": value})
    assert not settings.remote_allows("00000000-0000-4000-8000-000000000001")


def refused_everywhere(http, tokens):
    assert rpc(http, tokens["access_token"], "tools/list").status_code == 401
    refresh = {
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
        "client_id": tokens["client_id"],
    }
    assert http.post("/token", data=refresh).status_code == 400


def test_consent_code_refresh_and_access_all_check_the_list(api_database, monkeypatch):
    from streamlit.runtime import Runtime

    monkeypatch.setattr(Runtime, "_instance", None)
    admitted = set()
    monkeypatch.setattr(Settings, "remote_allows", lambda self, user: str(user) in admitted)
    key = secrets.token_urlsafe(32)
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=key) as (http, service):
        user = service.user()
        client_id = register(http).json()["client_id"]
        url, verifier = authorize(http, client_id)
        sign_in(http, service, user)
        assert http.get(url).status_code == 403  # consent

        admitted.add(str(user.id))
        url, verifier = authorize(http, client_id)
        code = parameters(consent(http, url).headers["location"])["code"]
        admitted.clear()
        assert http.post("/token", data=code_request(client_id, code, verifier)).status_code == 400

        admitted.add(str(user.id))
        tokens = connect(http, service, user)
        assert rpc(http, tokens["access_token"], "tools/list").status_code == 200
        admitted.clear()
        refused_everywhere(http, tokens)
        admitted.add(str(user.id))  # removal denied access without destroying the connection
        assert rpc(http, tokens["access_token"], "tools/list").status_code == 200
