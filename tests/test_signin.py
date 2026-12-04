"""D-53: browser-bound, single-use sign-in."""

from urllib.parse import parse_qs, urlparse

import pytest
from fake_auth import FakeAuth
from starlette.applications import Starlette
from starlette.testclient import TestClient

from ebrain.auth.browser import HANDOFF_COOKIE, BrowserSignIn

APP = "https://ebrain.example"


@pytest.fixture
def setup():
    fake = FakeAuth()
    signin = BrowserSignIn(fake.client, APP)
    app = Starlette(routes=signin.routes())
    return fake, signin, lambda: TestClient(app, base_url=APP, follow_redirects=False)


def begin(client, query=""):
    response = client.get(f"/ebrain-auth/start{query}")
    authorize = parse_qs(urlparse(response.headers["location"]).query)
    callback = urlparse(authorize["redirect_to"][0])
    return response, authorize, f"{callback.path}?{callback.query}&code=synthetic-code"


def test_start_binds_this_browser_and_leaks_no_secret(setup):
    fake, _, browser = setup
    response, authorize, _ = begin(browser())
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("__Host-ebflow-")
    for attribute in ("httponly", "secure", "samesite=lax", "path=/", "max-age=300"):
        assert attribute in cookie.lower()
    secret = cookie.split("=", 1)[1].split(";", 1)[0]
    assert authorize["provider"] == ["github"] and authorize["code_challenge_method"] == ["s256"]
    assert secret not in response.headers["location"]


def test_the_starting_browser_completes_and_the_session_never_enters_a_url(setup):
    fake, signin, browser = setup
    client = browser()
    _, _, callback = begin(client)
    done = client.get(callback)
    assert done.headers["location"] == f"{APP}/"
    handoff = client.cookies.get(HANDOFF_COOKIE)
    token = signin.take_handoff(handoff)
    assert token and token not in done.headers["location"]
    assert signin.take_handoff(handoff) is None  # one time only


def test_a_copied_callback_creates_nothing_and_does_not_burn_the_flow(setup):
    fake, _, browser = setup
    owner = browser()
    _, _, callback = begin(owner)
    clean = browser()
    busy = browser()
    begin(busy)
    forged = browser()
    flow = callback.split("flow=")[1].split("&")[0]
    forged.cookies.set(f"__Host-ebflow-{flow}", "A" * 43, domain="ebrain.example")
    for thief in (clean, busy, forged):
        assert thief.get(callback).headers["location"] == f"{APP}/?signin=failed"
        assert thief.cookies.get(HANDOFF_COOKIE) is None
    assert not fake.verifiers  # no code was ever exchanged for them
    assert owner.get(callback).headers["location"] == f"{APP}/"


def test_a_flow_works_once_and_expires(setup):
    fake, signin, browser = setup
    client = browser()
    start, _, callback = begin(client)
    name, value = start.headers["set-cookie"].split(";")[0].split("=", 1)
    assert client.get(callback).headers["location"] == f"{APP}/"
    client.cookies.set(name, value, domain="ebrain.example")
    assert client.get(callback).headers["location"] == f"{APP}/?signin=failed"
    signin.flow_ttl = -1
    late = browser()
    _, _, callback = begin(late)
    assert late.get(callback).headers["location"] == f"{APP}/?signin=failed"


def test_an_ineligible_account_gets_no_session(setup):
    fake, _, browser = setup
    fake.identities = []
    client = browser()
    _, _, callback = begin(client)
    assert client.get(callback).headers["location"] == f"{APP}/?signin=not-eligible"
    assert client.cookies.get(HANDOFF_COOKIE) is None


RECORD = "00000000-0000-0000-0000-0000000000ab"


@pytest.mark.parametrize("kind", ["memory", "snapshot"])
def test_a_record_link_is_returned_to_after_sign_in_and_stays_on_the_server(setup, kind):
    _, _, browser = setup
    client = browser()
    start, _, callback = begin(client, f"?{kind}={RECORD}")
    assert RECORD not in start.headers["location"] + start.headers["set-cookie"]
    assert client.get(callback).headers["location"] == f"{APP}/?{kind}={RECORD}"


@pytest.mark.parametrize(
    "query",
    [
        "?memory=https://evil.example",
        "?memory=//evil.example",
        "?next=//evil.example",
        f"?next={RECORD}",
        f"?memory={RECORD}&next=//evil.example",
        f"?memory={RECORD}&snapshot={RECORD}",
        f"?memory={RECORD}&memory={RECORD}",
        f"?memory={RECORD.upper()}",
        f"?memory=%7B{RECORD}%7D",
        f"?memory=urn:uuid:{RECORD}",
        f"?memory={RECORD}%0d%0aSet-Cookie:x",
        "?memory=",
    ],
)
def test_anything_but_one_canonical_record_link_is_dropped(setup, query):
    _, _, browser = setup
    client = browser()
    _, _, callback = begin(client, query)
    assert client.get(callback).headers["location"] == f"{APP}/"


def test_a_return_address_cannot_be_added_at_the_callback(setup):
    _, _, browser = setup
    client = browser()
    _, _, callback = begin(client)
    assert client.get(f"{callback}&memory={RECORD}").headers["location"] == f"{APP}/"


def test_unconfigured_sign_in_says_so():
    signin = BrowserSignIn(None, APP)
    client = TestClient(Starlette(routes=signin.routes()), base_url=APP, follow_redirects=False)
    assert client.get("/ebrain-auth/start").headers["location"] == f"{APP}/?signin=unavailable"
