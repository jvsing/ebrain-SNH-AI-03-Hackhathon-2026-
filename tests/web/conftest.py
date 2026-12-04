import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "web")]

from web_fakes import FakeApi, page_script  # noqa: E402


@pytest.fixture
def api(monkeypatch):
    fake = FakeApi()
    monkeypatch.setattr("ebrain.web.client.default_http", fake.http)
    return fake


@pytest.fixture
def open_page(api):
    def run(page, **state):
        at = AppTest.from_function(page_script, args=(page,), default_timeout=30)
        for key, value in state.items():
            at.session_state[key] = value
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        return at

    return run
