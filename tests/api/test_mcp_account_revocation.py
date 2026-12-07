"""Live account checks at the remote OAuth boundary, with the stand-in Supabase API."""

import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import httpx
import pytest
from remote_world import RESOURCE, authorize, code_request, connect, consent, parameters, register, remote_site, rpc

from ebrain.db import connections


def refresh(http, issued):
    return http.post(
        "/token",
        data={
            "grant_type": "refresh_token",
            "client_id": issued["client_id"],
            "refresh_token": issued["refresh_token"],
            "resource": RESOURCE,
        },
    )


@pytest.mark.parametrize(
    ("action", "first_request"),
    [("ban", "access"), ("ban", "refresh"), ("ban", "code"), ("delete", "refresh"), ("soft_delete", "access")],
)
def test_account_status_revokes_all_remote_credentials(api_database, action, first_request):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        owner, other = service.user(), service.user()
        unaffected = connect(http, service, other)
        first = connect(http, service, owner, "Codex")
        http.cookies.clear()
        second = connect(http, service, owner, "Claude")
        pending_id = register(http).json()["client_id"]
        consent_url, verifier = authorize(http, pending_id)
        code = parameters(consent(http, consent_url).headers["location"])["code"]

        user_id = str(owner.id)
        if action == "delete":
            response = httpx.Response(403, json={"error_code": "user_not_found"})
        elif action == "soft_delete":
            response = httpx.Response(200, json={"id": user_id, "deleted_at": "2026-01-01T00:00:00Z"})
        else:
            response = httpx.Response(200, json={"id": user_id, "banned_until": "2999-01-01T00:00:00Z"})
        service.auth.account_response[user_id] = response

        if first_request == "access":
            assert rpc(http, first["access_token"], "tools/list").status_code == 401
        elif first_request == "refresh":
            assert refresh(http, first).json()["error"] == "invalid_grant"
        else:
            assert http.post("/token", data=code_request(pending_id, code, verifier)).json()["error"] == "invalid_grant"
        assert service.rows(
            "select count(*) from ebrain.mcp_token where user_id=%s and revoked_at is null", owner.id
        ) == [(0,)]
        assert service.rows(
            "select count(*) from ebrain.mcp_grant where user_id=%s and revoked_at is null", owner.id
        ) == [(0,)]
        del service.auth.account_response[user_id]
        for issued in (first, second):
            assert rpc(http, issued["access_token"], "tools/list").status_code == 401
            assert refresh(http, issued).json()["error"] == "invalid_grant"
        assert http.post("/token", data=code_request(pending_id, code, verifier)).json()["error"] == "invalid_grant"
        assert rpc(http, unaffected["access_token"], "tools/list").status_code == 200


def test_account_outage_denies_without_revoking_then_recovers(api_database):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        user = service.user()
        issued = connect(http, service, user)
        service.auth.account_response[str(user.id)] = httpx.Response(503)
        assert rpc(http, issued["access_token"], "tools/list").status_code == 401
        assert refresh(http, issued).status_code == 503
        assert service.rows(
            "select count(*) from ebrain.mcp_token where user_id=%s and revoked_at is not null", user.id
        ) == [(0,)]
        del service.auth.account_response[str(user.id)]
        assert rpc(http, issued["access_token"], "tools/list").status_code == 200
        assert refresh(http, issued).status_code == 200


def test_remote_credentials_cannot_outlive_authorizing_process(api_database):
    key = secrets.token_urlsafe(32)
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=key) as (http, service):
        user = service.user()
        issued = connect(http, service, user)
        assert rpc(http, issued["access_token"], "tools/list").status_code == 200
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=key) as (http, service):
        assert rpc(http, issued["access_token"], "tools/list").status_code == 401
        assert refresh(http, issued).json()["error"] == "invalid_grant"
        assert service.rows(
            "select count(*) from ebrain.mcp_token where user_id=%s and revoked_at is null", user.id
        ) == [(0,)]


def test_confirmed_ban_wins_against_an_inflight_refresh(api_database, monkeypatch):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        user = service.user()
        issued = connect(http, service, user)
        checked, resume = Event(), Event()
        exchange = connections.exchange

        def paused_exchange(*args):
            checked.set()
            assert resume.wait(10)
            return exchange(*args)

        monkeypatch.setattr(connections, "exchange", paused_exchange)
        with ThreadPoolExecutor(max_workers=1) as pool:
            rotation = pool.submit(refresh, http, issued)
            try:
                assert checked.wait(10)
                service.auth.account_response[str(user.id)] = httpx.Response(
                    200, json={"id": str(user.id), "banned_until": "2999-01-01T00:00:00Z"}
                )
                assert rpc(http, issued["access_token"], "tools/list").status_code == 401
            finally:
                resume.set()
            assert rotation.result(timeout=10).json()["error"] == "invalid_grant"
