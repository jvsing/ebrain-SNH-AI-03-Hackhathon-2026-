from datetime import datetime

from ebrain.setup_info import setup_info


def test_setup_uses_the_shared_commands_and_is_readable_before_acknowledgment(service):
    caller = service.user(acknowledged=False)
    assert caller.get("/v1/setup") == setup_info("http://127.0.0.1:8000").model_dump(mode="json")
    response = caller.call("GET", "/v1/agents/status")
    assert (response.status_code, response.json()["code"]) == (409, "NOTICE_ACKNOWLEDGMENT_REQUIRED")


def test_agent_status_uses_latest_nonforgotten_observation_and_only_this_users_sessions(service, monkeypatch):
    alice, bob = service.user(), service.user()
    alice.say("SYNTHETIC initial session receipt.", session="same")
    first = alice.get("/v1/agents/status")["items"][0]
    receipt = alice.say("SYNTHETIC later evidence in the same session.", session="same")
    session = alice.get(f"/v1/sessions/{receipt['session_id']}")
    newest = max(session["evidence"], key=lambda evidence: evidence["observed_at"])
    web = bob.body("SYNTHETIC web submission.")
    web["session"]["agent_kind"] = "WEB"
    bob.ok("POST", "/v1/submissions", json=web)

    def no_workspace_load(*args):
        raise AssertionError("Agent status must not load a workspace's records")

    with monkeypatch.context() as patch:
        patch.setattr("ebrain.api.app.store.load_state", no_workspace_load)
        status = alice.get("/v1/agents/status")
        datetime.fromisoformat(status["server_time"])
        assert status["items"] == [
            {"agent_kind": "CLAUDE_CODE", "session_count": 1, "last_received_at": newest["observed_at"]},
            {"agent_kind": "CODEX", "session_count": 0, "last_received_at": None},
        ]
        assert newest["observed_at"] > first["last_received_at"]
        assert [agent["session_count"] for agent in bob.get("/v1/agents/status")["items"]] == [0, 0]
    alice.forget("EVIDENCE", newest["evidence_id"])
    assert alice.get("/v1/agents/status")["items"][0] == first
    alice.forget("SESSION", receipt["session_id"])
    assert alice.get("/v1/agents/status")["items"][0]["session_count"] == 0
