"""Two of one person's tools on one import: one holds it at a time, and a stopped tool loses nothing."""

import secrets

import psycopg
from remote_world import call, connect, remote_site
from test_database import database_url


def test_remote_tools_process_an_import_one_at_a_time(api_database, monkeypatch):
    from streamlit.runtime import Runtime

    monkeypatch.setattr(Runtime, "_instance", None)
    with remote_site(api_database, EBRAIN_IMPORT="on", EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (
        http,
        service,
    ):
        user = service.user()
        claude = connect(http, service, user, "Claude")["access_token"]
        cursor = connect(http, service, user, "Cursor")["access_token"]
        bearer = {"Authorization": f"Bearer {user.token}"}
        body = {"kind": "CHATGPT", "label": "c.json", "project": "Shop", "parser_version": "chatgpt-1"}
        job = http.post("/api/v1/imports", json=body, headers=bearer).json()["id"]
        parts = [{"source_label": f"chat {n}", "content": f"User: Shop fact number {n} stands."} for n in (1, 2)]
        http.post(f"/api/v1/imports/{job}/parts", json={"parts": parts}, headers=bearer)
        http.post(f"/api/v1/imports/{job}/ready", headers=bearer)
        assert "import waiting" in call(http, claude, "get_context")["pending_import"]
        first = call(http, claude, "restore_history")
        assert first["progress"] == "part 1 of 2"
        assert call(http, claude, "restore_history")["part_id"] == first["part_id"]
        assert call(http, cursor, "restore_history")["status"] == "already_being_processed"
        refused = call(http, cursor, "save_history", {"part_id": first["part_id"], "candidates": []})
        assert "not assigned to you" in refused
        done = call(http, claude, "save_history", {"part_id": first["part_id"], "candidates": []})
        assert done["result"]["status"] == "saved"
        # Claude stops here; Cursor continues with the next part, never the finished one.
        second = call(http, cursor, "restore_history")
        assert second["progress"] == "part 2 of 2"
        with psycopg.connect(database_url(api_database)) as db:
            db.execute(
                "update ebrain.import_part set leased_until = now() - interval '1 second' where job_id = %s", (job,)
            )
        taken = call(http, claude, "restore_history")
        assert taken["part_id"] == second["part_id"]
        call(http, claude, "save_history", {"part_id": taken["part_id"], "candidates": []})
        assert call(http, claude, "restore_history")["status"] == "finished"
        assert http.get("/api/v1/imports", headers=bearer).json()["items"][0]["status"] == "READY"
        assert http.get("/api/v1/memories", headers=bearer).json()["items"] == []
