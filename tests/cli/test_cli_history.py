"""Restoring earlier sessions: preview, approval, bounded parts and exact evidence. All data is synthetic."""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import synthetic_sessions as s
from test_mcp_server import call, ok, signed_in, talk

from ebrain.cli import capture, connect, history, hook
from ebrain.cli.connection import Connection
from ebrain.cli.errors import CliError
from ebrain.contracts import views as v

BOTH = ["claude-code", "codex"]


def old_and_new(tmp_path, project):
    s.claude(tmp_path, "dddd-old", [s.person("SYNTHETIC ancient talk", 60 * 24 * 40, project)])
    rows = [s.person("We selected SYNTHETIC store S17 for orders.", 60 * 24 * 3, project), s.answer("Noted.", 4000)]
    s.claude(tmp_path, "dddd-new", rows)
    s.codex(tmp_path, "eeee-1", project, [("person", "SYNTHETIC region is R2.", 60 * 24 * 2)], thread_source="user")
    s.write(tmp_path / "codex" / "sessions" / "rollout-broken.jsonl", [{"type": "unknown"}])


def run(store, *, days=14, approval, answer="yes", project=None):
    said, asked = [], []

    def ask(prompt):
        asked.append(prompt)
        return answer

    made = connect.restore(
        store.home, days=days, project=project, agents=BOTH, approval=approval, say=said.append, ask=ask
    )
    return made, "\n".join(said), asked


def test_a_preview_shows_the_period_and_changes_nothing(store, tmp_path):
    old_and_new(tmp_path, tmp_path / "synthetic-shop")
    made, said, asked = run(store, approval=False)
    assert not made and not asked and history.manifest(store.home) == {}
    assert "Total: 2 sessions" in said and "synthetic-shop" in said and "your own agent allowance" in said
    assert "1 files were skipped" in said and "Nothing has been sent" in said
    assert "Total: 3 sessions" in run(store, days=50, approval=False)[1]


def test_nothing_is_approved_without_a_typed_yes(store, tmp_path):
    old_and_new(tmp_path, tmp_path / "synthetic-shop")
    made, _, asked = run(store, approval=True, answer="y")
    assert not made and asked == [connect.RESTORE_ASK] and history.next_part(store.home)["status"] == "nothing_approved"


def test_a_period_is_required(store):
    with pytest.raises(CliError, match="Choose a period"):
        run(store, days=None, approval=False)


def test_parts_come_oldest_first_and_stop_at_what_was_approved(store, tmp_path):
    old_and_new(tmp_path, tmp_path / "synthetic-shop")
    run(store, approval=True)
    later = s.person("SYNTHETIC said after approval", 0, tmp_path / "synthetic-shop")
    later["timestamp"] = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
    later = json.dumps(later)
    with (tmp_path / "claude" / "projects" / "synthetic-folder" / "dddd-new.jsonl").open("a") as stream:
        print(later, file=stream)
    part = history.next_part(store.home)
    assert part["part_id"] == "claude-code:dddd-new#0" and part["sessions_left"] == 2
    assert "ancient" not in str(part) and "after approval" not in str(part)
    with pytest.raises(CliError, match="not in the approved restore"):
        history.submission(store.home, "claude-code:dddd-old#0", [])


def test_a_session_file_that_is_gone_is_reported_not_guessed(store, tmp_path):
    s.claude(tmp_path, "dddd-1", [s.person("SYNTHETIC", 30, tmp_path)])
    run(store, approval=True)
    (tmp_path / "claude" / "projects" / "synthetic-folder" / "dddd-1.jsonl").unlink()
    assert history.next_part(store.home) == {"status": "finished", "approved": 1, "complete": 0, "missing": 1}


# through the bridge, with the real API, database and engine


def test_an_agent_restores_knowledge_with_exact_evidence_once(world, api, store, tmp_path):
    signed_in(world, api, store, "claude-code")
    project = tmp_path / f"synthetic-restore-{tmp_path.name[-12:]}"
    project.mkdir()
    quote = "We selected SYNTHETIC store S17 for orders."
    path = s.claude(tmp_path, "dddd-9", [s.person(quote, 60 * 24 * 3, project), s.answer("Noted.", 4000)])
    # the same session was already saved at its end: restoring it adds knowledge, not a second copy
    capture._remember(store.home, "claude-code", {"enabled": True, "since": "2000-01-01T00:00:00+00:00"})
    ended = {"session_id": "dddd-9", "transcript_path": str(path)}
    assert hook.note(store.home, "claude-code", ended) and capture.flush(store, "claude-code", settle=0) == (1, 0)
    run(store, approval=True, project=project.name)

    async def conversation(client):
        failed, text = await call(client, "restore_history")
        assert not failed, text
        part = json.loads(text)
        claim = {
            "evidence_ref": "m1",
            "excerpt": quote,
            "subject": "Order store",
            "predicate": "technology",
            "value": "SYNTHETIC S17",
        }
        preview = await ok(client, "save_history", part_id=part["part_id"], candidates=[claim], dry_run=True)
        saved = await ok(client, "save_history", part_id=part["part_id"], candidates=[claim])
        _, after = await call(client, "restore_history")
        again = await ok(client, "save_history", part_id=part["part_id"], candidates=[claim])
        return preview, saved, json.loads(after), again

    preview, saved, after, again = talk("claude-code", store.home, conversation)
    assert preview["result"]["dry_run"] and saved["result"]["decisions"][0]["action"] == "ACCEPT"
    assert after["status"] == "finished" and after["complete"] == 1
    assert again["result"]["session_id"] == saved["result"]["session_id"]
    connection = Connection(store, "claude-code")
    context, _ = connection.call("GET", "/v1/context", v.ContextPack, params={"project": project.name})
    assert [m.value for m in context.items] == ["SYNTHETIC S17"]
    sessions, _ = connection.call("GET", "/v1/sessions", v.SessionList, params={"project": project.name})
    (listed,) = sessions.items
    assert listed.agent_kind == "CLAUDE_CODE" and listed.submitted_at > datetime.now(UTC) - timedelta(hours=1)
    assert listed.evidence_count <= 3  # the two messages, and at most the one that gained a candidate again


def test_local_history_ends_normally_on_a_server_without_import(world, api, store, tmp_path):
    """The Phase 1 and 2 release: the bridge asks the server for imports, gets none and reports the local result."""
    signed_in(world, api, store, "claude-code")

    async def conversation(client):
        failed, text = await call(client, "restore_history")
        assert not failed, text
        assert json.loads(text)["status"] != "part"
        failed, text = await call(client, "save_history", part_id=f"srv:{uuid4()}", candidates=[])
        assert failed, text

    talk("claude-code", store.home, conversation)
