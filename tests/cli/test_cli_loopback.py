"""The one-time local listener: loopback only, bound to one browser, single use."""

from urllib.parse import urlencode

import httpx
import pytest

from ebrain.cli import loopback
from ebrain.cli.errors import CliError


def authorize(redirect):
    return "https://synthetic.supabase.co/auth/v1/authorize?" + urlencode({"redirect_to": redirect})


def get(url, cookie=None, **headers):
    if cookie:
        headers["Cookie"] = cookie
    with httpx.Client(trust_env=False) as client:
        return client.get(url, headers=headers)


def started(listener):
    """The browser's first step: returns the cookie it now holds."""
    response = get(listener.start_url)
    assert response.status_code == 303
    return response.headers["set-cookie"].split(";")[0], response


def test_the_redirect_is_exactly_the_registered_loopback_address():
    with loopback.Loopback(authorize) as listener:
        assert listener.redirect_uri == "http://127.0.0.1:53682/callback"
        assert listener.address == ("127.0.0.1", 53682)  # never every interface
        _, response = started(listener)
        assert response.headers["location"] == authorize("http://127.0.0.1:53682/callback")
        flags = response.headers["set-cookie"]
        assert "HttpOnly" in flags and "SameSite=Lax" in flags and "Path=/callback" in flags
        assert response.headers["cache-control"] == "no-store"


def test_the_state_is_required_used_once_and_a_replay_is_refused():
    with loopback.Loopback(authorize, port=0) as listener:
        callback = listener.redirect_uri + "?code=synthetic-code"
        assert get(callback).status_code == 400  # no flow was started
        cookie, _ = started(listener)
        assert get(listener.start_url).status_code == 400  # the start address works once
        assert get(callback).status_code == 400  # another browser has no state
        assert get(callback, cookie="ebrain-cli-flow=forged").status_code == 400
        assert get(callback, cookie, Host="attacker.example").status_code == 400
        good = get(callback, f"other=1; {cookie}")
        assert good.status_code == 200 and "synthetic-code" not in good.text
        replay = get(listener.redirect_uri + "?code=another-code", cookie)
        assert replay.status_code == 400
        assert listener.wait(5) == "synthetic-code"


def test_a_guessed_start_address_and_other_paths_get_nothing():
    with loopback.Loopback(authorize, port=0) as listener:
        wrong = get(listener.start_url[:-4] + "AAAA")
        assert wrong.status_code == 400 and "set-cookie" not in wrong.headers
        assert get(f"http://127.0.0.1:{listener.port}/").status_code == 404
        started(listener)


def test_a_provider_error_stores_nothing_and_names_only_a_plain_reason():
    with loopback.Loopback(authorize, port=0) as listener:
        cookie, _ = started(listener)
        get(listener.redirect_uri + "?error=access_denied&error_description=<script>", cookie)
        with pytest.raises(CliError, match=r"access_denied") as refused:
            listener.wait(5)
        assert "script" not in str(refused.value)


def test_the_wait_is_short_and_ends():
    with loopback.Loopback(authorize, port=0) as listener:
        with pytest.raises(CliError, match="timed out"):
            listener.wait(0.3)
    assert loopback.TIMEOUT <= 300


def test_a_busy_port_is_reported_not_shared():
    with loopback.Loopback(authorize, port=0) as first:
        with pytest.raises(CliError, match="in use"):
            loopback.Loopback(authorize, port=first.port)
