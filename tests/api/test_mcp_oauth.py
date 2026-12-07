import base64
import secrets
from concurrent.futures import ThreadPoolExecutor

import pytest
from remote_world import (
    CONNECTIONS,
    ORIGIN,
    REDIRECT,
    RESOURCE,
    authorize,
    code_request,
    connect,
    consent,
    parameters,
    register,
    remote_site,
    rpc,
    sign_in,
)

from ebrain.db.connections import digest


@pytest.mark.parametrize("method", ["none", "client_secret_post", "client_secret_basic"])
def test_full_consent_pkce_and_rotation(api_database, method):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        user = service.user()
        registered = register(http, token_endpoint_auth_method=method)
        assert registered.status_code == 201
        info = registered.json()
        client_id, secret = info["client_id"], info.get("client_secret")
        if secret:
            assert service.rows(
                "select info->>'client_secret', secret_hash from ebrain.mcp_client where client_id=%s", client_id
            ) == [(None, digest(secret))]
        open_consent, verifier = authorize(http, client_id, scope="ebrain offline_access")
        first = http.get(open_consent)
        assert first.status_code == 303
        assert sign_in(http, service, user, first.headers["location"]) == open_consent.replace(ORIGIN, "")
        assert f"synthetic-{str(user.id)[:8]}" in http.get(open_consent).text
        assert user.get("/v1/connections")["items"] == []
        assert consent(http, open_consent, csrf="different").status_code == 403
        assert consent(http, open_consent, origin="https://example.net").status_code == 403
        allowed = consent(http, open_consent)
        assert allowed.status_code == 303
        result = parameters(allowed.headers["location"])
        assert result["state"] == "synthetic-state"
        assert http.get(open_consent).status_code == 400
        assert user.get("/v1/connections")["items"] == []

        def post(path, form, *, valid=True):
            if not secret:
                return http.post(path, data=form)
            value = secret if valid else "different"
            if method == "client_secret_basic":
                encoded = base64.b64encode(f"{client_id}:{value}".encode()).decode()
                return http.post(
                    path,
                    data={k: v for k, v in form.items() if k != "client_id"},
                    headers={"Authorization": f"Basic {encoded}"},
                )
            return http.post(path, data=form | {"client_secret": value})

        payload = code_request(client_id, result["code"], verifier)
        if secret:
            assert post("/token", payload, valid=False).status_code == 401
        assert post("/token", payload | {"code_verifier": "x" * 43}).json()["error"] == "invalid_grant"
        assert post("/token", payload | {"resource": "https://example.com/other"}).json()["error"] == "invalid_target"
        token = post("/token", payload)
        assert token.status_code == 200
        assert token.json()["scope"] == "ebrain offline_access"
        assert post("/token", payload).json()["error"] == "invalid_grant"
        access, refresh = token.json()["access_token"], token.json()["refresh_token"]
        assert service.rows(
            "select kind,token_hash from ebrain.mcp_token where client_id=%s order by kind", client_id
        ) == [
            ("ACCESS", digest(access)),
            ("CODE", digest(result["code"])),
            ("REFRESH", digest(refresh)),
        ]
        assert rpc(http, access, "tools/list").status_code == 200

        data = {"client_id": client_id, "grant_type": "refresh_token", "refresh_token": refresh, "resource": RESOURCE}
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda _: post("/token", data), range(2)))
        assert sorted(response.status_code for response in responses) == [200, 400]
        new = next(response.json() for response in responses if response.status_code == 200)
        assert new["refresh_token"] != refresh
        assert new["scope"] == "ebrain offline_access"
        assert post("/token", data).json()["error"] == "invalid_grant"
        assert post("/revoke", {"client_id": client_id, "token": new["refresh_token"]}).status_code == 200
        revoked = rpc(http, new["access_token"], "tools/list")
        assert revoked.status_code == 401
        assert f"{ORIGIN}/.well-known/oauth-protected-resource/mcp" in revoked.headers["WWW-Authenticate"]


def test_registration_limits_and_safe_consent(api_database):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        for uri in [
            "http://example.org/cb",
            "file:///tmp/local",
            "https://user:pass@example.org/cb",
            "https://example.org/cb#x",
        ]:
            assert register(http, redirect_uris=[uri]).json()["error"] == "invalid_redirect_uri"
        registration = register(http, "<script>&\x00Example")
        assert registration.status_code == 201
        client_id = registration.json()["client_id"]
        for _ in range(9):
            assert register(http).status_code == 201
        assert register(http).status_code == 429
        assert register(http, headers={"X-Forwarded-For": "203.0.113.25"}).status_code == 429
        path, _ = authorize(http, client_id)
        user = service.user(acknowledged=False)
        sign_in(http, service, user)
        assert "accept the pilot notice" in http.get(path).text
        assert consent(http, path, csrf=http.get("/api/v1/session").json()["csrf_token"]).status_code == 409
        assert not service.rows("select token_hash from ebrain.mcp_token where client_id=%s", client_id)
        owner = service.user()
        sign_in(http, service, owner)
        path, _ = authorize(http, client_id)
        html = http.get(path).text
        assert "Other: scriptExample" in html and "<script>" not in html
        abort = consent(http, path, decision="cancel")
        assert parameters(abort.headers["location"]) == {"state": "synthetic-state", "error": "access_denied"}
        assert service.rows("select id from ebrain.mcp_grant where client_id=%s", client_id) == []
        assert service.rows("select token_hash from ebrain.mcp_token where client_id=%s", client_id) == []
        mismatch = http.get("/authorize", params={"client_id": client_id, "redirect_uri": REDIRECT + "-different"})
        assert mismatch.status_code == 400


def test_connections_merge_disconnect_and_logout_all(api_database):
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        a, b = service.user(), service.user()
        first = connect(http, service, a, "Codex")
        second = connect(http, service, a, "Codex")
        b_token = connect(http, service, b, "Codex")["access_token"]
        owned = a.get("/v1/connections")["items"]
        other = b.get("/v1/connections")["items"]
        assert len(owned) == len(other) == 1 and owned[0]["id"] != other[0]["id"]
        path = f"/v1/connections/{owned[0]['id']}"
        assert b.call("DELETE", path).status_code == 404
        assert http.delete("/api" + path).status_code == 403
        assert a.call("DELETE", path).status_code == 204
        assert a.get("/v1/connections")["items"][0]["state"] == "disconnected"
        for entry in (first, second):
            assert rpc(http, entry["access_token"], "tools/list").status_code == 401
        assert rpc(http, b_token, "tools/list").status_code == 200
        fresh = connect(http, service, a, "Cursor")
        csrf = http.get("/api/v1/session").json()["csrf_token"]
        headers = {"Origin": ORIGIN, "X-CSRF-Token": csrf}
        assert http.post("/api/v1/session/logout", headers=headers).status_code == 200
        assert rpc(http, fresh["access_token"], "tools/list").status_code == 401
        fresh = connect(http, service, a, "Cursor")
        headers["X-CSRF-Token"] = http.get("/api/v1/session").json()["csrf_token"]
        assert http.post("/api/v1/session/logout-all", headers=headers).status_code == 200
        assert rpc(http, fresh["access_token"], "tools/list").status_code == 401
        assert rpc(http, b_token, "tools/list").status_code == 200
        assert http.get(CONNECTIONS).status_code == 401
