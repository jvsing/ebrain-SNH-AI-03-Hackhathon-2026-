from urllib.parse import parse_qs, urlsplit

import pytest
from starlette.testclient import TestClient

from ebrain.runtime import build
from ebrain.server import create_app
from ebrain.settings import ConfigurationError, load
from ebrain.spa import CSP, ui_mode


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text('<meta name="ebrain-base" content="">', encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-safeHash123.js").write_text("export {}", encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("mode,base", [("streamlit", "/new"), ("react", "")])
def test_both_modes_serve_react_with_csp_and_do_not_shadow_server_routes(mode, base, dist):
    app = create_app(build(load({"APP_URL": "https://pilot.example"})), mode=mode, dist=dist)
    with TestClient(app, base_url="https://pilot.example") as client:
        html = client.get(f"{base}/records")
        assert html.status_code == 200 and f'content="{base}"' in html.text
        assert html.headers["cache-control"] == "no-store"
        assert html.headers["content-security-policy"] == CSP
        assert html.headers["x-content-type-options"] == "nosniff"
        assert "strict-transport-security" in html.headers
        asset = client.get("/ui-assets/assets/index-safeHash123.js")
        assert asset.status_code == 200 and "immutable" in asset.headers["cache-control"]
        assert client.get("/ui-assets/assets/bad.js").status_code == 404
        assert client.get("/ui-assets/assets/%2e%2e%2findex.html").status_code in (400, 404)
        health = client.get("/api/health")
        assert health.json()["status"] == "ok" and health.headers["cache-control"] == "no-store"
        assert client.get("/api/unknown").status_code == 404
        assert client.get("/connect.ps1").status_code == 200
        assert client.get("/connect.sh").status_code == 200
        assert client.get("/download/ebrain-0.1.0-py3-none-any.whl").status_code == 200
        assert client.get("/ebrain-auth/start", follow_redirects=False).status_code == 303
        assert client.get("/auth/web/start", follow_redirects=False).status_code == 303
        streamlit = client.get("/_stcore/health")
        if mode == "streamlit":
            assert streamlit.status_code == 200 and streamlit.text == "ok"
        else:
            assert streamlit.status_code == 404


def test_redirect_preserves_path_and_query_and_is_same_origin(dist):
    with TestClient(create_app(build(load({})), mode="react", dist=dist), follow_redirects=False) as client:
        redirect = client.get("/new/activity/history?q=Synthetic%20record&limit=5")
        url = urlsplit(redirect.headers["location"])
        assert redirect.status_code == 307 and url.path == "/activity/history"
        assert parse_qs(url.query) == {"q": ["Synthetic record"], "limit": ["5"]}
        assert not url.hostname
        assert client.get("/new/%2Fevil.example").headers["location"] == "/evil.example"


def test_missing_build_and_invalid_mode_are_safe(tmp_path):
    with TestClient(create_app(build(load({})), mode="react", dist=tmp_path)) as client:
        result = client.get("/")
        assert result.status_code == 503 and result.text == "The new website is not available."
        assert result.headers["cache-control"] == "no-store"
    assert ui_mode({}) == "streamlit"
    with pytest.raises(ConfigurationError, match="EBRAIN_UI"):
        ui_mode({"EBRAIN_UI": "invalid"})
