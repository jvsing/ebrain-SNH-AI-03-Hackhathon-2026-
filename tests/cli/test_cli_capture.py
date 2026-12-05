"""Session capture: opt-in, the exact session only, evidence with no memory. All data is synthetic."""

import io
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta

import pytest
import synthetic_sessions as s
from cli_world import stored_session
from test_mcp_server import ROOT, ok, signed_in, talk

from ebrain.cli import capture, connect, hook, transcripts
from ebrain.cli.connection import Connection
from ebrain.cli.errors import CliError
from ebrain.contracts import views as v

LONG_AGO = datetime.now(UTC) - timedelta(days=1)


def turn_on(store, agent="claude-code", since=LONG_AGO):
    capture.enable(store.home, agent, "/synthetic/python")
    capture._remember(store.home, agent, {"enabled": True, "since": since.isoformat()})


def texts(path, agent="claude-code", since=LONG_AGO):
    made = capture.submissions(agent, transcripts.read(agent, path), since)
    return [e.content for one in made for e in one.evidence]


# what is taken from a session file


def test_only_what_was_typed_and_final_answers_are_taken(tmp_path):
    rows = [
        s.person("<ide_opened_file>SYNTHETIC editor file</ide_opened_file>\nWe chose SYNTHETIC queue Q.", 30, tmp_path),
        *s.tool("Bash", "b1", 29, "SYNTHETIC tool output with SYNTHETIC-KEY"),
        *s.tool("mcp__ebrain__get_context", "g1", 28, "SYNTHETIC recalled memory"),
        s.answer("Noted, SYNTHETIC queue Q.", 27),
        s.person("SYNTHETIC injected note", 26, tmp_path, isMeta=True),
        s.person(
            "<task-notification>SYNTHETIC</task-notification>", 25, tmp_path, origin={"kind": "task-notification"}
        ),
        s.person("SYNTHETIC side thread", 24, tmp_path, isSidechain=True),
    ]
    path = s.claude(tmp_path, "aaaa-1", rows)
    assert texts(path) == ["We chose SYNTHETIC queue Q.", "Noted, SYNTHETIC queue Q."]
    made = capture.submissions("claude-code", transcripts.read("claude-code", path), LONG_AGO)[0]
    assert made.candidates == [] and made.session.external_session_id == "local:aaaa-1"
    assert [e.is_ebrain_echo for e in made.evidence] == [False, True]  # written after reading E-BRAIN


@pytest.mark.parametrize(
    ("result", "failed", "covered"),
    [(s.committed(), False, True), (s.committed(dry_run=True), False, False), ("The server said no", True, False)],
)
def test_only_a_committed_save_covers_what_was_said_before(tmp_path, result, failed, covered):
    rows = [
        s.person("Save SYNTHETIC decision.", 30, tmp_path),
        *s.tool("mcp__ebrain__submit", "s1", 29, result, failed=failed),
        s.answer("SYNTHETIC reply.", 28),
    ]
    path = s.claude(tmp_path, "aaaa-2", rows)
    assert texts(path) == ([] if covered else ["Save SYNTHETIC decision.", "SYNTHETIC reply."])


def test_what_follows_a_save_is_still_captured(tmp_path):
    rows = [
        s.person("Save SYNTHETIC decision.", 30, tmp_path),
        *s.tool("mcp__ebrain__submit", "s1", 29, s.committed()),
        s.answer("Saved.", 28),
        s.person("Also SYNTHETIC second decision.", 27, tmp_path),
        s.answer("Understood.", 26),
    ]
    assert texts(s.claude(tmp_path, "aaaa-3", rows)) == ["Also SYNTHETIC second decision.", "Understood."]


def test_nothing_before_capture_was_turned_on_is_taken(tmp_path):
    rows = [s.person("SYNTHETIC old talk", 600, tmp_path), s.person("SYNTHETIC new talk", 5, tmp_path)]
    path = s.claude(tmp_path, "aaaa-4", rows)
    assert texts(path, since=datetime.now(UTC) - timedelta(minutes=60)) == ["SYNTHETIC new talk"]


def test_codex_sessions_are_read_and_reviewer_threads_are_not(tmp_path):
    items = [
        ("person", "# Context from my IDE setup:\nSYNTHETIC\n## My request for Codex:\nUse SYNTHETIC port 9.", 20),
        ("submit", s.committed(), 19),
        ("answer", "Saved.", 18),
        ("person", "And SYNTHETIC port 10 for tests.", 17),
        ("answer", "Fine.", 16),
    ]
    path = s.codex(tmp_path, "bbbb-1", tmp_path, items, thread_source="user", source="exec")
    assert texts(path, "codex") == ["And SYNTHETIC port 10 for tests.", "Fine."]
    review = s.codex(tmp_path, "bbbb-2", tmp_path, items, thread_source="guardian_review")
    assert transcripts.read("codex", review) is None


def test_the_project_is_the_repository_name(tmp_path):
    repo = tmp_path / "local-folder"
    (repo / ".git").mkdir(parents=True)
    (repo / "src").mkdir()
    (repo / ".git" / "config").write_text('[remote "origin"]\n\turl = https://example.invalid/x/synthetic-shop.git\n')
    assert transcripts.project_of(str(repo / "src")) == "synthetic-shop"
    assert transcripts.project_of(str(tmp_path / "plain")) == "plain"


# the preference and the hook


def hooks_of(path):
    return json.loads(path.read_text(encoding="utf-8")).get("hooks", {}).get("SessionEnd", [])


def test_turning_capture_on_and_off_keeps_the_rest_of_the_settings(store):
    path = capture.hook_file()
    path.parent.mkdir(parents=True)
    other = {"hooks": [{"type": "command", "command": "synthetic-other"}]}
    path.write_text(json.dumps({"model": "synthetic", "hooks": {"SessionEnd": [other], "Stop": [other]}}))
    capture.enable(store.home, "claude-code", "/synthetic/python")
    first = capture.preference(store.home, "claude-code")["since"]
    capture.enable(store.home, "claude-code", "/synthetic/python")
    assert capture.preference(store.home, "claude-code")["since"] == first  # the start does not move
    assert len(hooks_of(path)) == 2 and capture.MARK in json.dumps(hooks_of(path)[1])
    capture.disable(store.home, "claude-code")
    assert json.loads(path.read_text()) == {"model": "synthetic", "hooks": {"SessionEnd": [other], "Stop": [other]}}


def test_a_settings_file_that_cannot_be_read_is_left_alone(store):
    path = capture.hook_file()
    path.parent.mkdir(parents=True)
    path.write_text("{ not json")
    with pytest.raises(CliError, match="not changed"):
        capture.enable(store.home, "claude-code", "/synthetic/python")
    assert path.read_text() == "{ not json" and capture.preference(store.home, "claude-code") == {}


def test_connect_asks_once_and_the_default_is_off(store):
    asked = []

    def ask(prompt):
        asked.append(prompt)
        return ""

    for _ in range(2):
        connect._offer_capture(store.home, ["claude-code"], "/synthetic/python", os.environ, lambda _: None, ask, None)
    assert asked == [connect.CAPTURE_ASK]
    assert capture.preference(store.home, "claude-code") == {"enabled": False}
    assert not capture.hook_file().exists()


def event(path, session):
    return {"session_id": session, "transcript_path": str(path), "cwd": ".", "reason": "other"}


def test_with_capture_off_nothing_is_queued_or_read(store, tmp_path, monkeypatch):
    monkeypatch.setattr(transcripts, "read", lambda *_: pytest.fail("a session file was read"))
    path = s.claude(tmp_path, "aaaa-5", [s.person("SYNTHETIC", 5, tmp_path)])
    assert not hook.note(store.home, "claude-code", event(path, "aaaa-5"))
    assert capture.flush(store, "claude-code", settle=0) == (0, 0)


@pytest.mark.parametrize("session", ["aaaa-other", ""])
def test_a_file_that_is_not_certainly_that_session_is_not_sent(store, tmp_path, session):
    turn_on(store)
    path = s.claude(tmp_path, "aaaa-6", [s.person("SYNTHETIC", 5, tmp_path)])
    assert capture._attributed("claude-code", {"session_id": session, "path": str(path)}, os.environ) is None
    outside = s.write(tmp_path / "elsewhere" / "aaaa-6.jsonl", [s.person("SYNTHETIC", 5, tmp_path)])
    assert capture._attributed("claude-code", {"session_id": "aaaa-6", "path": str(outside)}, os.environ) is None


def test_the_hook_never_fails(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"not json")))
    assert hook.main(["claude-code"]) == 0 and hook.main([]) == 0


def test_an_unreachable_server_keeps_the_session_waiting(world, store, tmp_path):

    stored_session(store, world, "http://127.0.0.1:1")
    turn_on(store)
    path = s.claude(tmp_path, "aaaa-7", [s.person("SYNTHETIC", 5, tmp_path)])
    assert hook.note(store.home, "claude-code", event(path, "aaaa-7"))
    assert capture.flush(store, "claude-code", settle=0) == (0, 1)
    assert "waiting" in capture.last(store.home, "claude-code")


def test_no_codex_hook_is_installed(store):
    with pytest.raises(CliError, match="not available"):
        capture.enable(store.home, "codex", "/synthetic/python")
    said = []
    connect._offer_capture(store.home, ["codex"], "/synthetic/python", os.environ, said.append, None, None)
    assert "not available for Codex" in said[0] and capture.preference(store.home, "codex") == {}


# with the real API, database and engine


def sessions_of(store, project):
    listed, _ = Connection(store, "claude-code").call("GET", "/v1/sessions", v.SessionList, params={"project": project})
    return listed.items


def test_a_captured_session_is_evidence_once_and_never_a_memory(world, api, store, tmp_path):
    signed_in(world, api, store, "claude-code")
    turn_on(store)
    project = tmp_path / f"synthetic-capture-{tmp_path.name[-12:]}"
    project.mkdir()
    rows = [s.person("We use SYNTHETIC cache C.", 9, project), s.answer("Noted.", 8)]
    path = s.claude(tmp_path, "cccc-1", rows)
    for _ in range(2):  # the same end reported twice
        assert hook.note(store.home, "claude-code", event(path, "cccc-1"))
        assert capture.flush(store, "claude-code", settle=0) == (1, 0)
    (listed,) = sessions_of(store, project.name)
    assert listed.evidence_count == 2 and listed.title == "Session saved at its end"
    context, _ = Connection(store, "claude-code").call(
        "GET", "/v1/context", v.ContextPack, params={"project": project.name}
    )
    assert context.items == [] and context.disputed_or_review == 0


def test_the_hook_starts_a_worker_that_sends_the_session(world, api, store, tmp_path):
    signed_in(world, api, store, "claude-code")
    turn_on(store)
    project = tmp_path / f"synthetic-hook-{tmp_path.name[-12:]}"
    project.mkdir()
    path = s.claude(tmp_path, "cccc-2", [s.person("We use SYNTHETIC broker B.", 9, project)])
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    done = subprocess.run(
        [sys.executable, "-m", "ebrain.cli.hook", "claude-code", "--home", str(store.home)],
        input=json.dumps(event(path, "cccc-2")).encode(),
        capture_output=True,
        env=env,
        cwd=str(tmp_path),
        timeout=20,
    )
    assert done.returncode == 0 and done.stdout == b""
    for _ in range(60):
        if not capture.waiting(store.home, "claude-code"):
            break
        time.sleep(0.5)
    assert capture.waiting(store.home, "claude-code") == 0
    assert [x.evidence_count for x in sessions_of(store, project.name)] == [1]


def test_an_empty_project_is_explained(world, api, store):
    signed_in(world, api, store, "claude-code")

    async def conversation(client):
        return await ok(client, "get_context", project="synthetic-never-used")

    note = talk("claude-code", store.home, conversation)["note"]
    assert "Nothing accepted is stored" in note
