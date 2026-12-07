"""D-54 live sessions, D-59 one verified GitHub identity, and fail-closed behaviour."""

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fake_auth import FakeAuth, github_identity
from starlette.testclient import TestClient

from ebrain.api.app import create_api
from ebrain.auth.supabase import AuthUnavailable, NotEligible, Unauthenticated
from ebrain.runtime import build
from ebrain.settings import load


@pytest.fixture
def fake():
    return FakeAuth()


def test_a_live_session_on_one_verified_github_identity_is_admitted(fake):
    principal = fake.client.principal(fake.token())
    assert str(principal.user_id) == fake.user_id and principal.github_login == "synthetic-dev"
    assert ("GET", "/auth/v1/user") in fake.requests  # a signature alone never admits


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": int(time.time()) - 5},
        {"iss": "https://other.example/auth/v1"},
        {"aud": "anon"},
        {"exp": None},
        {"amr": [{"method": "password", "timestamp": 1}]},
        {"amr": []},
        {"sub": "00000000-0000-0000-0000-000000000000"},
    ],
)
def test_bad_tokens_are_refused(fake, overrides):
    with pytest.raises(Unauthenticated):
        fake.client.principal(fake.token(**overrides))


@pytest.mark.parametrize("algorithm", ["HS256", "none"])
def test_symmetric_and_unsigned_tokens_are_refused(fake, algorithm):
    claims = jwt.decode(fake.token(), options={"verify_signature": False})
    forged = jwt.encode(claims, "x" * 40 if algorithm == "HS256" else None, algorithm=algorithm)
    with pytest.raises(Unauthenticated):
        fake.client.principal(forged)


def test_a_token_signed_by_another_key_is_refused(fake):
    claims = jwt.decode(fake.token(), options={"verify_signature": False})
    forged = jwt.encode(claims, ec.generate_private_key(ec.SECP256R1()), algorithm="ES256")
    with pytest.raises(Unauthenticated):
        fake.client.principal(forged)


@pytest.mark.parametrize("status", [401, 403, 404])
def test_signed_out_or_deleted_sessions_are_refused(fake, status):
    fake.user_status = status
    with pytest.raises(Unauthenticated):
        fake.client.principal(fake.token())


def test_a_banned_account_is_refused_although_the_server_answers_200(fake):
    fake.user_extra = {"banned_until": "2999-01-01T00:00:00Z"}
    with pytest.raises(Unauthenticated):
        fake.client.principal(fake.token())


def test_a_past_ban_does_not_refuse(fake):
    fake.user_extra = {"banned_until": "2000-01-01T00:00:00Z"}
    fake.client.principal(fake.token())


@pytest.mark.parametrize(
    "identities",
    [
        [],
        [github_identity(email_verified=False)],
        [github_identity(email_verified="true")],
        [github_identity(user_name=None)],
        [github_identity(), github_identity()],
        [github_identity(), {"provider": "google", "identity_data": {"email_verified": True}}],
        [{"provider": "google", "identity_data": {"user_name": "x", "email_verified": True}}],
        [{"provider": "email", "identity_data": {"user_name": "x", "email_verified": True}}],
    ],
)
def test_only_exactly_one_verified_github_identity_is_eligible(fake, identities):
    fake.identities = identities
    with pytest.raises(NotEligible):
        fake.client.principal(fake.token())


@pytest.mark.parametrize("failure", ["network", 500, 503, 429])
def test_unconfirmable_sessions_fail_closed(fake, failure):
    fake.fail_with = failure
    with pytest.raises(AuthUnavailable):
        fake.client.principal(fake.token())


def api(fake):
    runtime = build(load({}), auth=fake.client)
    return TestClient(create_api(runtime))


def test_api_answers_match_the_contract(fake):
    client = api(fake)
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/v1/me").status_code == 401
    headers = {"Authorization": f"Bearer {fake.token()}"}
    response = client.get("/v1/me", headers=headers)  # no database here: nothing is claimed about the account
    assert (response.status_code, response.json()["code"]) == (503, "DATABASE_UNAVAILABLE")
    for change, status, code in [
        ({"identities": []}, 403, "ACCOUNT_NOT_ELIGIBLE"),
        ({"user_status": 401}, 401, "UNAUTHENTICATED"),
        ({"fail_with": 500}, 503, "AUTH_UNAVAILABLE"),
    ]:
        other = FakeAuth()
        for name, value in change.items():
            setattr(other, name, value)
        response = api(other).get("/v1/me", headers={"Authorization": f"Bearer {other.token()}"})
        assert (response.status_code, response.json()["code"]) == (status, code)
        assert response.headers["content-type"].startswith("application/problem+json")


def test_without_configuration_nothing_is_admitted():
    client = TestClient(create_api(build(load({}))))
    assert client.get("/v1/me", headers={"Authorization": "Bearer x"}).status_code == 503
    ready = client.get("/ready")
    assert ready.status_code == 503 and ready.json() == {
        "sign_in": "not_configured",
        "database": "not_configured",
        "schema_baseline": None,
        "storage": "unavailable",
    }
