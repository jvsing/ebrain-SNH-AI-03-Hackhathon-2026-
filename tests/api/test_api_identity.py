"""S01: notice, the one Personal workspace, refusals and safe errors; and the contract surface."""

import uuid

import pytest
from api_world import Service, claim
from starlette.testclient import TestClient

from ebrain.api.app import create_api
from ebrain.api.notice import NOTICE_VERSION
from ebrain.contracts.api import contract_app
from ebrain.runtime import build
from ebrain.settings import load

ANY = "00000000-0000-0000-0000-000000000001"
SUBMISSION = {
    "session": {"agent_kind": "WEB", "external_session_id": "synthetic-session"},
    "evidence": [{"ref": "e", "source_kind": "LOG", "source_label": "SYNTHETIC", "content": "SYNTHETIC text"}],
    "idempotency_key": "synthetic-key-0001",
}
FORGET = {"target_kind": "MEMORY", "target_id": ANY}
MEMORY_OPERATIONS = [
    ("POST", "/v1/submissions", SUBMISSION),
    ("POST", "/v1/submissions", SUBMISSION | {"dry_run": True}),
    ("GET", "/v1/memories", None),
    ("GET", f"/v1/memories/{ANY}", None),
    ("POST", "/v1/ask", {"question": "SYNTHETIC question"}),
    ("GET", "/v1/context", None),
    ("GET", f"/v1/evidence/{ANY}", None),
    ("GET", "/v1/conflicts", None),
    ("GET", "/v1/sessions", None),
    ("GET", f"/v1/sessions/{ANY}", None),
    ("POST", "/v1/forget/preview", FORGET),
    ("POST", "/v1/forget/confirm", FORGET | {"expected_revision": 0, "confirm": True}),
    ("GET", "/v1/graph", None),
    ("POST", "/v1/demo/load", None),
]


def surface(document, prefix=""):
    found = {}
    for path, methods in document["paths"].items():
        for method, operation in methods.items():
            body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
            answer = operation["responses"].get("200", {}).get("content", {}).get("application/json", {}).get("schema")
            parameters = sorted(
                (p["name"], p["in"], p["required"], repr(sorted(p["schema"].items())))
                for p in operation.get("parameters", [])
            )
            found[(prefix + path, method)] = (operation["operationId"], parameters, body, answer)
    return found


def test_the_service_offers_exactly_the_contract_operations():
    served = surface(create_api(build(load({"EBRAIN_REMOTE_MCP": "on", "EBRAIN_IMPORT": "on"}))).openapi(), "/api")
    assert served == surface(contract_app().openapi())


def test_nothing_is_provisioned_or_served_before_the_notice_is_acknowledged(service):
    user = service.user(acknowledged=False)
    assert user.get("/v1/me")["notice_acknowledged"] is False and user.get("/v1/me")["workspace_id"] is None
    for method, path, body in MEMORY_OPERATIONS:
        response = user.call(method, path, json=body)
        assert (response.status_code, response.json()["code"]) == (409, "NOTICE_ACKNOWLEDGMENT_REQUIRED"), path
    assert service.rows("select count(*) from ebrain.user_profile where user_id = %s", user.id) == [(0,)]


def test_acknowledging_the_current_notice_creates_one_workspace_once(service):
    user = service.user(acknowledged=False)
    notice = service.http.get("/api/v1/notice").json()  # public
    assert notice["version"] == NOTICE_VERSION and "26 Dec 2026" in notice["text"]
    stale = user.call("POST", "/v1/me/notice", json={"version": "an-older-version"})
    assert (stale.status_code, stale.json()["code"]) == (409, "NOTICE_ACKNOWLEDGMENT_REQUIRED")
    first = user.ok("POST", "/v1/me/notice", json={"version": NOTICE_VERSION})
    again = user.ok("POST", "/v1/me/notice", json={"version": NOTICE_VERSION})
    assert first == again == user.get("/v1/me")
    assert first["notice_acknowledged"] and first["workspace_id"] and first["user_id"] == str(user.id)
    assert service.rows("select count(*) from ebrain.workspace where owner_user_id = %s", user.id) == [(1,)]
    audited = "select action from ebrain.audit_event where actor_user_id = %s"
    assert service.rows(audited, user.id) == [("NOTICE_ACKNOWLEDGED",)]
    assert user.get("/v1/memories")["items"] == []


def test_a_new_notice_version_closes_memory_until_acknowledged(service):
    user = service.user()
    with_old = "update ebrain.user_profile set notice_version = 'older' where user_id = %s returning 1"
    assert service.rows(with_old, user.id)
    assert user.get("/v1/me")["notice_acknowledged"] is False
    assert user.call("GET", "/v1/memories").status_code == 409


def test_without_a_fingerprint_key_nothing_is_submitted_or_forgotten(api_database):
    service = Service(api_database, EBRAIN_FINGERPRINT_KEY=None)
    user = service.user()
    refused = [
        ("/v1/submissions", SUBMISSION),
        ("/v1/submissions", SUBMISSION | {"dry_run": True}),
        ("/v1/forget/preview", FORGET),
        ("/v1/forget/confirm", FORGET | {"expected_revision": 0, "confirm": True}),
        ("/v1/demo/load", None),
    ]
    for path, body in refused:
        response = user.call("POST", path, json=body)
        assert (response.status_code, response.json()["code"]) == (503, "NOT_CONFIGURED"), path
    assert user.get("/v1/memories")["items"] == []
    assert user.get("/v1/sessions")["items"] == []


def test_errors_are_problems_and_never_echo_input_or_internals(service):
    user = service.user()
    for path in (f"/v1/memories/{uuid.uuid4()}", f"/v1/sessions/{uuid.uuid4()}", f"/v1/evidence/{uuid.uuid4()}"):
        response = user.call("GET", path)
        assert response.status_code == 404 and response.json()["code"] == "NOT_FOUND"
        assert response.headers["content-type"].startswith("application/problem+json")
    sentinel = "SENTINEL-input"
    invalid = [
        ("POST", "/v1/ask", {"json": {"question": sentinel, "workspace_id": ANY}}),
        ("POST", "/v1/ask", {"json": {"question": sentinel + "\u0000"}}),
        ("POST", "/v1/ask", {"json": {"question": sentinel, "valid_at": "2026-01-01T00:00:00"}}),
        ("POST", "/v1/submissions", {"content": b"{" + sentinel.encode()}),
        ("POST", "/v1/submissions", {"json": SUBMISSION | {"owner_user_id": ANY}}),
        ("GET", "/v1/memories", {"params": {"valid_at": "0001-01-01T00:00:00Z"}}),
        ("GET", "/v1/memories", {"params": {"q": "a\u0000b"}}),
        ("GET", f"/v1/memories/{sentinel}", {}),
    ]
    for method, path, kwargs in invalid:
        response = user.call(method, path, **kwargs)
        assert response.status_code == 422, (path, response.text)
        assert response.json()["code"] == "INVALID_REQUEST" and sentinel not in response.text
    for path, size in (("/v1/ask", 20_000), ("/v1/submissions", 4_000_000)):
        large = user.call("POST", path, content=b"x" * size)
        assert (large.status_code, large.json()["code"]) == (413, "BODY_TOO_LARGE")
    chunked = user.call("POST", "/v1/ask", content=iter([b"x" * 10_000, b"x" * 10_000]))
    assert chunked.status_code == 413
    assert service.http.get("/api/v1/no-such-operation").json() == {"detail": "Not Found"}


def test_an_unreachable_database_is_a_safe_503(api_database):
    service = Service(api_database, DATABASE_URL="postgresql://ebrain_app@127.0.0.1:1/none")
    user = service.user(acknowledged=False)
    for method, path in (("GET", "/v1/me"), ("GET", "/v1/memories")):
        response = user.call(method, path)
        assert (response.status_code, response.json()["code"]) == (503, "DATABASE_UNAVAILABLE")
        assert "127.0.0.1" not in response.text and "select" not in response.text.lower()


def test_an_unexpected_failure_is_a_fixed_500_and_logs_no_content(service, monkeypatch, caplog):
    user = service.user()
    user.say("SYNTHETIC: the queue is orders.", claim("queue", "name", "orders"))

    def broken(*args, **kwargs):
        raise RuntimeError("SENTINEL-content select * from ebrain.claim")

    monkeypatch.setattr("ebrain.api.present.conflicts", broken)
    client = TestClient(service.app, raise_server_exceptions=True)
    response = client.get("/api/v1/conflicts", headers={"Authorization": f"Bearer {user.token}"})
    assert (response.status_code, response.json()["code"]) == (500, "INTERNAL_ERROR")
    assert "SENTINEL" not in response.text and "SENTINEL" not in caplog.text
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("header", [None, "Bearer not-a-token"])
def test_memory_needs_a_live_session(service, header):
    for method, path, body in MEMORY_OPERATIONS:
        response = service.http.request(
            method, "/api" + path, json=body, headers={"Authorization": header} if header else {}
        )
        assert response.status_code == 401, path
