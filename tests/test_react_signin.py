from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fake_auth import FakeAuth, github_identity
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.testclient import TestClient

from ebrain.api.app import create_api
from ebrain.auth.web_session import ABSOLUTE_TTL, CALLBACK_PATH, COOKIE, FLOW_TTL, IDLE_TTL, START_PATH, WebSessions
from ebrain.db.access import Identity
from ebrain.runtime import build
from ebrain.settings import load

ORIGIN = "https://pilot.example"
SESSION = "/api/v1/session"


@pytest.fixture
def site(monkeypatch):
    auth = FakeAuth()
    now = [0.0]
    runtime = build(load({"APP_URL": ORIGIN}), auth.client)
    sessions = WebSessions(auth.client, ORIGIN, "/new", clock=lambda: now[0])
    app = Starlette(routes=[*sessions.routes(), Mount("/api", app=create_api(runtime, sessions))])
    monkeypatch.setattr("ebrain.api.app.Database.identity", lambda _, caller: Identity(None, None))
    with TestClient(app, base_url=ORIGIN, follow_redirects=False) as client:
        yield client, auth, now


def start(client, query=""):
    response = client.get(f"{START_PATH}{query}")
    redirect = parse_qs(urlsplit(response.headers["location"]).query)["redirect_to"][0]
    return f"{redirect}&code=synthetic-one-time-code"


def logged_in(client):
    assert client.get(start(client)).status_code == 303
    session = client.get(SESSION)
    assert session.status_code == 200
    return session.json()["csrf_token"]


def csrf(token):
    return {"Origin": ORIGIN, "X-CSRF-Token": token, "Sec-Fetch-Site": "same-origin"}


def test_pkce_cookie_is_bound_single_use_and_rotated(site, caplog):
    client, auth, _ = site
    target = uuid4()
    callback = start(client, f"?memory={target}")
    with TestClient(client.app, base_url=ORIGIN, follow_redirects=False) as unbound:
        assert unbound.get(callback).headers["location"] == "/new/sign-in?error=failed"
    signed_in = client.get(callback)
    assert signed_in.headers["location"] == f"/new/records/memory/{target}"
    assert signed_in.headers["cache-control"] == "no-store"
    assert signed_in.headers["referrer-policy"] == "no-referrer"
    flags = [entry.split("; ")[1:] for entry in signed_in.headers.get_list("set-cookie") if entry.startswith(COOKIE)]
    assert flags == [["HttpOnly", f"Max-Age={ABSOLUTE_TTL}", "Path=/", "SameSite=lax", "Secure"]]
    assert client.get(callback).headers["location"] == "/new/sign-in?error=failed"
    cookie = client.cookies.get(COOKIE)
    logged_in(client)
    rotated = client.cookies.get(COOKIE) != cookie
    assert rotated
    assert len(auth.verifiers) == 2
    session = client.get(SESSION)
    assert set(session.json()) == {"me", "csrf_token", "expires_at", "idle_expires_at"}
    leaked = cookie in session.text or cookie in caplog.text or "synthetic-one-time-code" in caplog.text
    assert not leaked


@pytest.mark.parametrize(
    "query", ["?next=//example.test", "?memory=bad", "?memory={id}&memory={id}", "?snapshot={id}&x=1"]
)
def test_pkce_return_target_rejects_everything_except_one_canonical_record(site, query):
    client, _, _ = site
    assert client.get(start(client, query.format(id=uuid4()))).headers["location"] == "/new/"


def test_pkce_forged_expired_and_ineligible_callbacks_fail_closed(site):
    client, auth, now = site
    forged = f"{CALLBACK_PATH}?flow={'0' * 22}&code=synthetic"
    assert client.get(forged).headers["location"] == "/new/sign-in?error=failed"
    expired = start(client)
    now[0] += FLOW_TTL
    assert client.get(expired).headers["location"] == "/new/sign-in?error=failed"
    auth.identities = [github_identity(email_verified=False)]
    assert client.get(start(client)).headers["location"] == "/new/sign-in?error=not-eligible"
    auth.fail_with = "network"
    assert client.get(start(client)).headers["location"] == "/new/sign-in?error=unavailable"
    assert client.get(SESSION).status_code == 401


def test_callback_query_cannot_override_the_stored_return_target(site):
    client, _, _ = site
    target = uuid4()
    callback = start(client, f"?snapshot={target}")
    response = client.get(f"{callback}&next=//outside.example&memory={uuid4()}")
    assert response.headers["location"] == f"/new/records/snapshot/{target}"


@pytest.mark.parametrize(
    "header, value",
    [
        ("Origin", "https://other.example"),
        ("Origin", None),
        ("X-CSRF-Token", "wrong"),
        ("X-CSRF-Token", None),
        ("Sec-Fetch-Site", "cross-site"),
        ("Sec-Fetch-Site", "same-site"),
    ],
)
def test_cookies_reject_each_invalid_csrf_header(site, header, value):
    client, _, _ = site
    headers = csrf(logged_in(client))
    if value is None:
        del headers[header]
    else:
        headers[header] = value
    response = client.post(f"{SESSION}/logout", headers=headers)
    assert (response.status_code, response.json()["code"]) == (403, "CSRF_REJECTED")
    assert "access-control-allow-origin" not in response.headers
    assert client.get(SESSION).status_code == 200


def test_csrf_body_type_and_other_session_token_are_rejected_and_bearer_ignores_cookie(site):
    client, auth, _ = site
    first = logged_in(client)
    second = logged_in(client)
    response = client.post(f"{SESSION}/logout", headers=csrf(first))
    assert (response.status_code, response.json()["code"]) == (403, "CSRF_REJECTED")
    response = client.post(f"{SESSION}/logout", headers=csrf(second), content=b"synthetic")
    assert (response.status_code, response.json()["code"]) == (403, "CSRF_REJECTED")
    assert client.get("/api/v1/setup", headers={"Authorization": "Basic invalid"}).status_code == 401
    headers = {"Authorization": f"Bearer {auth.token()}"}
    assert client.get("/api/v1/setup", headers=headers).status_code == 200
    response = client.post("/api/v1/me/notice", headers=headers, json={"version": "old"})
    assert response.status_code == 409 and response.json()["code"] == "NOTICE_ACKNOWLEDGMENT_REQUIRED"


def test_parallel_cookie_requests_refresh_once_and_check_each_principal_live(site):
    client, auth, now = site
    logged_in(client)
    now[0] = 550
    auth.requests.clear()
    with ThreadPoolExecutor(max_workers=8) as threads:
        statuses = list(threads.map(lambda _: client.get("/api/v1/setup").status_code, range(8)))
    assert statuses == [200] * 8
    assert auth.refreshes == 1
    assert auth.requests.count(("GET", "/auth/v1/user")) == 8


def test_auth_unavailable_preserves_session_but_a_refused_refresh_ends_it(site):
    client, auth, now = site
    logged_in(client)
    auth.fail_with = "network"
    assert client.get(SESSION).status_code == 503
    auth.fail_with = None
    assert client.get(SESSION).status_code == 200
    now[0] = 550
    auth.refresh_status = 400
    assert client.get(SESSION).status_code == 401
    auth.refresh_status = 200
    assert client.get(SESSION).status_code == 401


def test_a_new_process_does_not_recognise_a_pre_restart_cookie(site):
    client, auth, _ = site
    logged_in(client)
    runtime = build(load({"APP_URL": ORIGIN}), auth.client)
    app = Starlette(routes=[Mount("/api", app=create_api(runtime))])
    with TestClient(app, base_url=ORIGIN) as restarted:
        restarted.cookies.update(client.cookies)
        assert restarted.get(SESSION).status_code == 401


def test_background_requests_do_not_extend_idle_and_absolute_expiry_cannot_move(site):
    client, _, now = site
    logged_in(client)
    now[0] = IDLE_TTL - 1
    assert client.get(SESSION, headers={"X-EBrain-Background": "1"}).status_code == 200
    now[0] = IDLE_TTL
    assert client.get(SESSION).status_code == 401
    logged_in(client)
    issued = now[0]
    for day in range(1, 8):
        now[0] = issued + day * IDLE_TTL - day
        assert client.get(SESSION).status_code == 200
    now[0] = issued + ABSOLUTE_TTL
    assert client.get(SESSION).status_code == 401


@pytest.mark.parametrize("refused", ["banned", "deleted", "ineligible"])
def test_live_refusals_destroy_cookie_sessions(site, refused):
    client, auth, _ = site
    logged_in(client)
    if refused == "banned":
        auth.user_extra["banned_until"] = "2999-12-05T00:00:00Z"
    elif refused == "deleted":
        auth.user_status = 404
    else:
        auth.identities = []
    assert client.get(SESSION).status_code == (403 if refused == "ineligible" else 401)
    auth.user_extra.clear()
    auth.user_status = 200
    auth.identities = [github_identity()]
    assert client.get(SESSION).status_code == 401


@pytest.mark.parametrize("scope", ["local", "global"])
@pytest.mark.parametrize("result", ["confirmed", "still-active", "unavailable", "provider-refused"])
def test_logout_clears_the_local_scope_and_only_reports_confirmed_with_provider_refusal(site, scope, result):
    client, auth, _ = site
    with TestClient(client.app, base_url=ORIGIN, follow_redirects=False) as other:
        logged_in(other)
        token = logged_in(client)
        bearer = {"Authorization": f"Bearer {auth.token()}"}
        if result == "unavailable":
            auth.fail_with = "network"
            assert client.get(SESSION).status_code == 503
        auth.revoke_on_logout = result == "confirmed"
        if result == "provider-refused":
            auth.logout_status = 403
        path = SESSION + ("/logout" if scope == "local" else "/logout-all")
        assert client.post(path, headers=csrf(token)).json() == {"confirmed": result == "confirmed"}
        auth.fail_with = None
        assert client.get(SESSION).status_code == 401
        assert other.get(SESSION).status_code == (200 if scope == "local" else 401)
        expected = 401 if scope == "global" and result == "confirmed" else 200
        assert client.get("/api/v1/setup", headers=bearer).status_code == expected
