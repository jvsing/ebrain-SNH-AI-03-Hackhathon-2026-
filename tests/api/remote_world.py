"""Synthetic browser and MCP clients for the same disposable PostgreSQL test service."""

import re
import secrets
from contextlib import contextmanager
from urllib.parse import parse_qs, urlsplit

from api_world import Service, environment
from starlette.testclient import TestClient

from ebrain.auth.supabase import pkce_pair
from ebrain.runtime import build
from ebrain.server import create_app
from ebrain.settings import load

ORIGIN = "https://pilot.example"
RESOURCE = f"{ORIGIN}/mcp"
REDIRECT = "http://127.0.0.1:18888/callback"
SESSION = "/api/v1/session"
CONNECTIONS = "/api/v1/connections"
MCP_HEADERS = {"Accept": "application/json, text/event-stream"}
TOOL_NAMES = {"get_context", "ask", "get_evidence", "submit", "restore_history", "save_history"}


def parameters(url):
    return {key: items[0] for key, items in parse_qs(urlsplit(url).query).items()}


@contextmanager
def remote_site(name, *, mode="react", **options):
    options = {"EBRAIN_REMOTE_ALLOW": "*"} | options
    service = Service(name, EBRAIN_REMOTE_MCP="on", **options)
    settings = load(environment(name, APP_URL=ORIGIN, EBRAIN_REMOTE_MCP="on", **options))
    with TestClient(create_app(build(settings, service.auth.client), mode=mode), base_url=ORIGIN) as client:
        client.follow_redirects = False
        yield client, service


def register(http, name="Obscure Tool 🦉", **values):
    return http.post(
        "/register",
        json={
            "client_name": name,
            "redirect_uris": [REDIRECT],
            "grant_types": ["authorization_code", "refresh_token"],
            "token_endpoint_auth_method": "none",
        }
        | values,
    )


def authorize(http, client_id, **values):
    verifier, challenge = pkce_pair()
    response = http.get(
        "/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scope": "ebrain",
            "resource": RESOURCE,
            "state": "synthetic-state",
        }
        | values,
    )
    assert response.status_code == 302, response.status_code
    return response.headers["location"], verifier


def sign_in(http, service, user, start="/auth/web/start"):
    service.auth.user_id = str(user.id)
    begin = http.get(start)
    assert begin.status_code == 303
    callback = parameters(begin.headers["location"])["redirect_to"]
    finished = http.get(callback + "&code=synthetic-one-time-code")
    assert finished.status_code == 303
    return finished.headers["location"]


def consent(http, url, *, decision="allow", csrf=None, origin=ORIGIN):
    if csrf is None:
        page = http.get(url)
        assert page.status_code == 200, page.status_code
        csrf = re.search(r'name="csrf" value="([^"]+)"', page.text)[1]
    return http.post(
        url, data={"req": parameters(url)["req"], "decision": decision, "csrf": csrf}, headers={"Origin": origin}
    )


def code_request(client_id, code, verifier):
    return {
        "client_id": client_id,
        "code": code,
        "redirect_uri": REDIRECT,
        "code_verifier": verifier,
        "grant_type": "authorization_code",
        "resource": RESOURCE,
    }


def connect(http, service, user, name="Obscure Tool 🦉"):
    result = register(http, name)
    assert result.status_code == 201, result.status_code
    client_id = result.json()["client_id"]
    url, verifier = authorize(http, client_id)
    current = http.get(SESSION)
    if current.status_code != 200 or current.json()["me"]["user_id"] != str(user.id):
        http.cookies.clear()  # Use another browser session without replacing the previous one.
        sign_in(http, service, user)
    decision = consent(http, url)
    assert decision.status_code == 303, decision.status_code
    code = parameters(decision.headers["location"])["code"]
    token = http.post("/token", data=code_request(client_id, code, verifier))
    assert token.status_code == 200, token.status_code
    return token.json() | {"client_id": client_id}


def rpc(http, token, method, params=None):
    headers = MCP_HEADERS | ({"Authorization": f"Bearer {token}"} if token else {})
    return http.post(
        "/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}, headers=headers
    )


def call(http, token, name, arguments=None):
    import json

    result = rpc(http, token, "tools/call", {"name": name, "arguments": arguments or {}})
    assert result.status_code == 200, result.status_code
    envelope = result.json()["result"]
    raw = envelope["content"][0]["text"]
    return raw if envelope.get("isError") else json.loads(raw)


def submission(project, *, subject="Synthetic remote compiler", external=None):
    text = f"{subject} uses release amber."
    return {
        "session": {"project": project, "external_session_id": external or secrets.token_hex(12)},
        "evidence": [{"ref": "e", "source_kind": "DOCUMENT", "source_label": "Synthetic record", "content": text}],
        "candidates": [
            {"subject": subject, "predicate": "release", "value": "amber", "evidence_ref": "e", "excerpt": text}
        ],
    }
