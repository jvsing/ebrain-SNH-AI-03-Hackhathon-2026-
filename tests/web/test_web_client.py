"""The web's HTTP client: honest outcomes, no partial data, writes sent once."""

from datetime import date

import httpx
import pytest
from web_fakes import MEMORY_ID, me, memory, memory_list, problem

from ebrain.contracts import views as v
from ebrain.contracts.vocabulary import ForgetTargetKind
from ebrain.web import client, logic
from ebrain.web.client import ApiClient, Kind


def caller():
    return ApiClient("http://synthetic.invalid/api", "synthetic-token")


@pytest.mark.parametrize(
    ("response", "kind"),
    [
        (httpx.Response(404, json={"detail": "Not Found"}), Kind.NOT_AVAILABLE),
        (problem(404, "NOT_FOUND"), Kind.NOT_FOUND),
        (httpx.Response(405, json={"detail": "Method Not Allowed"}), Kind.NOT_AVAILABLE),
        (problem(401, "UNAUTHENTICATED"), Kind.SIGNED_OUT),
        (problem(403, "ACCOUNT_NOT_ELIGIBLE"), Kind.NOT_ELIGIBLE),
        (problem(409, "NOTICE_ACKNOWLEDGMENT_REQUIRED"), Kind.NOTICE_REQUIRED),
        (problem(409, "REVISION_CONFLICT"), Kind.STALE),
        (httpx.Response(422, json={"detail": []}), Kind.INVALID),
        (problem(429, "RATE_LIMITED"), Kind.BUSY),
        (problem(503, "AUTH_UNAVAILABLE"), Kind.UNAVAILABLE),
        (problem(500, "INTERNAL_ERROR"), Kind.FAILED),
        (httpx.Response(200, text="<html>not the contract</html>"), Kind.BAD_RESPONSE),
        (httpx.Response(200, json={**me(), "invented": 1}), Kind.BAD_RESPONSE),
        (httpx.Response(302, headers={"location": "http://elsewhere.invalid/"}), Kind.FAILED),
    ],
)
def test_every_answer_has_a_named_state_and_no_partial_value(api, response, kind):
    api.on("GET", "/v1/me", response)
    outcome = caller().me()
    assert outcome.kind is kind and outcome.value is None and not outcome.ok
    assert len(api.requests) == 1  # no retry, no followed redirect


@pytest.mark.parametrize(
    ("error", "kind", "uncertain"),
    [(httpx.ConnectError, Kind.NOT_SENT, False), (httpx.ReadTimeout, Kind.NO_ANSWER, True)],
)
def test_a_write_is_sent_once_and_never_called_successful_without_an_answer(api, error, kind, uncertain):
    api.on("POST", "/v1/forget/confirm", error)
    request = v.ForgetConfirm(
        target_kind=ForgetTargetKind.MEMORY, target_id=MEMORY_ID, expected_revision=1, confirm=True
    )
    outcome = caller().forget_confirm(request)
    assert outcome.kind is kind and outcome.uncertain_write is uncertain and not outcome.ok
    assert len(api.requests) == 1


def test_the_bearer_token_is_sent_to_the_api_only_and_never_represented(api):
    api.on("GET", "/v1/memories", memory_list(memory()))
    api.on("GET", "/v1/notice", {"version": "synthetic-1", "text": "SYNTHETIC"})
    found = caller().memories(valid_at=logic.clock(date(2026, 11, 18), None), project="a&b")
    assert found.ok
    request = api.requests[0]
    assert request.headers["authorization"] == "Bearer synthetic-token"
    assert request.url.params["valid_at"] == "2026-11-18T00:00:00+05:30" and request.url.params["project"] == "a&b"
    assert "synthetic-token" not in repr(caller())


def test_readiness_is_read_even_when_the_service_says_not_ready(api):
    api.on("GET", "/ready", {"sign_in": "ok", "database": "unavailable", "schema_baseline": None}, status=503)
    outcome = caller().ready()
    assert outcome.ok and outcome.value.database == "unavailable"


def test_no_environment_proxy_can_receive_the_token():
    with client.default_http() as http:
        assert http.trust_env is False and not http.follow_redirects
