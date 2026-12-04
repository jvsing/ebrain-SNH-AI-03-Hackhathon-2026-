"""The entry script: notice before sign-in, a live-session check on every run, sign-out, eligibility."""

from pathlib import Path

import httpx
import pytest
from fake_auth import FakeAuth
from streamlit.testing.v1 import AppTest
from web_fakes import MEMORY_ID, all_text, me, memory, problem

from ebrain.runtime import build
from ebrain.settings import load

SCRIPT = Path(__file__).resolve().parents[2] / "ebrain" / "web" / "streamlit_app.py"


@pytest.fixture
def auth(monkeypatch):
    fake = FakeAuth()
    built = build(load({}), auth=fake.client)
    fake.handoffs = []  # AppTest has no browser cookies; the cookie handoff itself is tested in test_signin.py
    monkeypatch.setattr(built.signin, "take_handoff", lambda secret: fake.handoffs.pop() if fake.handoffs else None)
    monkeypatch.setattr("ebrain.runtime.runtime", lambda: built)
    return fake


def start(signed_in=True, query=None, **state):
    at = AppTest.from_file(str(SCRIPT), default_timeout=30)
    if signed_in:
        at.session_state["token"] = "synthetic-old-token"
    for key, value in state.items():
        at.session_state[key] = value
    if query:
        at.query_params.update(query)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def labels(at):
    return [b.label for b in at.button]


def has(state, key):
    return key in state


def test_the_notice_is_shown_before_sign_in_and_nothing_private_is_requested(api, auth):
    at = start(signed_in=False)
    shown = all_text(at)
    assert "Pilot notice." in shown and 'href="/ebrain-auth/start"' in shown
    assert "Signed in as" not in shown and "Sign out" not in labels(at)
    assert [r.url.path for r in api.requests] == ["/api/ready"]
    assert "authorization" not in api.requests[0].headers


@pytest.mark.parametrize(
    ("outcome", "text"),
    [("failed", "Sign-in failed"), ("not-eligible", "This account cannot use the pilot"), ("other", "Pilot notice.")],
)
def test_sign_in_outcomes_are_reported(api, auth, outcome, text):
    assert text in all_text(start(signed_in=False, query={"signin": outcome}))


@pytest.mark.parametrize(
    ("status", "code", "text"),
    [
        (401, "UNAUTHENTICATED", "Your session is no longer active"),
        (403, "ACCOUNT_NOT_ELIGIBLE", "This account cannot use the pilot"),
    ],
)
def test_a_refused_session_loses_the_token_and_everything_it_showed(api, auth, status, code, text):
    api.on("GET", "/v1/me", problem(status, code))
    at = start(ask_result="SYNTHETIC leftover", source_session="SYNTHETIC leftover")
    assert text in all_text(at) and "Signed in as" not in all_text(at)
    for key in ("token", "ask_result", "source_session"):
        assert not has(at.session_state, key)


@pytest.mark.parametrize(
    "answer",
    [problem(503, "AUTH_UNAVAILABLE"), httpx.ConnectError, httpx.Response(200, json={"github_login": "x"})],
)
def test_an_unconfirmed_session_shows_nothing_but_retry(api, auth, answer):
    api.on("GET", "/v1/me", answer)
    at = start(query={"memory": str(MEMORY_ID)})
    assert "could not be confirmed" in all_text(at) and labels(at) == ["Retry"]
    assert "Signed in as" not in all_text(at) and has(at.session_state, "token")
    assert [r.url.path for r in api.requests] == ["/api/v1/me"]


def test_the_session_is_checked_again_on_every_run(api, auth):
    api.on("GET", "/v1/me", me())
    at = start()
    assert "Signed in as synthetic-dev" in all_text(at)
    api.on("GET", "/v1/me", problem(401, "UNAUTHENTICATED"))
    next(b for b in at.button if b.label == "Check session again").click().run()
    assert "Your session is no longer active" in all_text(at) and "Signed in as" not in all_text(at)


def test_sign_out_ends_the_session_at_the_auth_server_and_clears_the_page(api, auth):
    api.on("GET", "/v1/me", me())
    at = start()

    def after_sign_out(request):
        signed_out = ("POST", "/auth/v1/logout") in auth.requests
        return problem(401, "UNAUTHENTICATED") if signed_out else httpx.Response(200, json=me())

    api.on("GET", "/v1/me", after_sign_out)
    next(b for b in at.button if b.label == "Sign out").click().run()
    assert ("POST", "/auth/v1/logout") in auth.requests
    assert "Signed out. The old session is now refused (HTTP 401)." in all_text(at)
    assert not has(at.session_state, "token") and "Signed in as" not in all_text(at)


def test_an_unconfirmed_sign_out_is_said_so(api, auth):
    api.on("GET", "/v1/me", me())
    at = start()
    auth.fail_with = "network"
    next(b for b in at.button if b.label == "Sign out").click().run()
    assert "could not be confirmed with the server" in all_text(at) and not has(at.session_state, "token")


def test_before_acknowledgment_only_the_notice_is_open(api, auth):
    api.on("GET", "/v1/me", me(acknowledged=False))
    api.on("GET", "/v1/notice", {"version": "synthetic-1", "text": "SYNTHETIC notice text"})
    at = start(query={"memory": str(MEMORY_ID)})
    assert "SYNTHETIC notice text" in all_text(at) and "Signed in as synthetic-dev" in all_text(at)
    assert {r.url.path for r in api.requests} == {"/api/v1/me", "/api/v1/notice"}
    assert at.button(key="notice_ack").disabled
    at.checkbox[0].check().run()
    at.button(key="notice_ack").click().run()
    assert api.bodies("POST", "/v1/me/notice") == [{"version": "synthetic-1"}]  # once, not retried
    assert "Not available yet" in all_text(at)  # the missing operation is not reported as success


def test_a_server_without_the_notice_operation_opens_nothing(api, auth):
    api.on("GET", "/v1/me", me(acknowledged=False))
    at = start()
    assert "Not available yet" in all_text(at)
    assert not [c for c in at.checkbox] and "Acknowledge and continue" not in labels(at)


def test_a_record_link_opens_the_evidence_page_for_a_live_session(api, auth):
    api.on("GET", "/v1/me", me())
    detail = {"memory": memory(), "versions": [], "evidence": [], "relations": []}
    api.on("GET", f"/v1/memories/{MEMORY_ID}", detail)
    at = start(query={"memory": str(MEMORY_ID)})
    assert api.calls("GET", f"/v1/memories/{MEMORY_ID}")
    assert "SYNTHETIC server · python version" in all_text(at)


def test_a_signed_out_record_link_shows_how_to_return_and_asks_for_nothing(api, auth):
    at = start(signed_in=False, query={"memory": str(MEMORY_ID)})
    shown = all_text(at)
    assert f"?memory={MEMORY_ID}" in shown and f'href="/ebrain-auth/start?memory={MEMORY_ID}"' in shown
    assert [r.url.path for r in api.requests] == ["/api/ready"]


def test_a_record_link_survives_the_notice_acknowledgment(api, auth):
    api.on("GET", "/v1/me", me(acknowledged=False))
    api.on("GET", "/v1/notice", {"version": "synthetic-1", "text": "SYNTHETIC notice text"})
    detail = {"memory": memory(), "versions": [], "evidence": [], "relations": []}
    api.on("GET", f"/v1/memories/{MEMORY_ID}", detail)

    def acknowledge(request):
        api.on("GET", "/v1/me", me())
        return httpx.Response(200, json=me())

    api.on("POST", "/v1/me/notice", acknowledge)
    at = start(query={"memory": str(MEMORY_ID)})
    assert not api.calls("GET", f"/v1/memories/{MEMORY_ID}")
    at.checkbox[0].check().run()
    at.button(key="notice_ack").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert api.calls("GET", f"/v1/memories/{MEMORY_ID}")


def test_a_memory_not_in_effect_is_never_labelled_current(api, auth):
    api.on("GET", "/v1/me", me())
    detail = {"memory": memory() | {"in_effect": False}, "versions": [], "evidence": [], "relations": []}
    api.on("GET", f"/v1/memories/{MEMORY_ID}", detail)
    shown = all_text(start(query={"memory": str(MEMORY_ID)}))
    assert "Accepted · not in effect now" in shown and "Accepted · current" not in shown


def test_a_new_sign_in_starts_with_nothing_from_before(api, auth):
    api.on("GET", "/v1/me", me())
    auth.handoffs.append("synthetic-new-token")
    at = start(ask_result="SYNTHETIC leftover", flash="Signed out.")
    assert at.session_state["token"] == "synthetic-new-token"
    assert not has(at.session_state, "ask_result") and not has(at.session_state, "flash")
    assert api.requests[0].headers["authorization"] == "Bearer synthetic-new-token"


def test_a_session_refused_by_a_page_call_lands_on_sign_in(api, auth):
    api.on("GET", "/v1/me", me())
    api.on("GET", "/v1/memories", problem(401, "UNAUTHENTICATED"))
    at = start()
    shown = all_text(at)
    assert "Your session is no longer active" in shown and "Pilot notice." in shown and "Signed in as" not in shown
    assert not has(at.session_state, "token") and len(api.calls("GET", "/v1/memories")) == 1
