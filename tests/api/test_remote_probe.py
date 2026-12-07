"""The release probe drives the same OAuth flow a tool does."""

import secrets
import sys
from pathlib import Path

from remote_world import ORIGIN, consent, parameters, remote_site, sign_in

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from remote_probe import Probe  # noqa: E402


def test_probe_connects_calls_refreshes_and_revokes(api_database, monkeypatch):
    from streamlit.runtime import Runtime

    monkeypatch.setattr(Runtime, "_instance", None)
    with remote_site(api_database, EBRAIN_FINGERPRINT_KEY=secrets.token_urlsafe(32)) as (http, service):
        probe = Probe(http, ORIGIN)
        redirect = http.get(probe.start())
        sign_in(http, service, service.user())
        code = parameters(consent(http, redirect.headers["location"]).headers["location"])["code"]
        assert probe.finish(code) == 200
        assert probe.call()[0] == 200
        assert probe.refresh() == 200
        assert probe.call()[0] == 200
        assert probe.revoke() == 200
        assert probe.call()[0] == 401 and probe.refresh() == 400
