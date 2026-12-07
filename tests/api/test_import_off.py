"""The Phase 1 and 2 release: remote MCP on, Import off. Nothing of Import may be reachable."""

import secrets
from uuid import uuid4

from remote_world import call, connect, remote_site, rpc


def test_import_is_unreachable_by_api_and_remote_tools_while_off(api_database, monkeypatch):
    from streamlit.runtime import Runtime

    monkeypatch.setattr(Runtime, "_instance", None)
    key = secrets.token_urlsafe(32)
    with remote_site(api_database, EBRAIN_IMPORT="off", EBRAIN_FINGERPRINT_KEY=key) as (http, service):
        user = service.user()
        token = connect(http, service, user, "Claude")["access_token"]
        bearer = {"Authorization": f"Bearer {user.token}"}
        schema = http.app.openapi() if hasattr(http.app, "openapi") else {}
        assert not [path for path in schema.get("paths", {}) if "import" in path]
        one = f"/api/v1/imports/{uuid4()}"
        for method, path in [
            ("GET", "/api/v1/imports"),
            ("POST", "/api/v1/imports"),
            ("POST", "/api/v1/imports/next-part"),
            ("POST", f"/api/v1/imports/parts/{uuid4()}/extraction"),
            ("GET", one),
            *[("POST", f"{one}/{action}") for action in ("parts", "ready", "preview", "save", "undo", "discard")],
        ]:
            assert http.request(method, path, json={}, headers=bearer).status_code in (404, 405), (method, path)
        assert "pending_import" not in call(http, token, "get_context")
        assert call(http, token, "restore_history") == {"status": "nothing_pending"}
        refused = call(http, token, "save_history", {"part_id": f"srv:{uuid4()}", "candidates": []})
        assert "no import part available" in refused
        assert len(rpc(http, token, "tools/list").json()["result"]["tools"]) == 6
