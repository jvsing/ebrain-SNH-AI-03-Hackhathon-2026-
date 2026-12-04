"""Memory Mesh in a real headless Chromium with software WebGL. Skipped where no browser is installed (CI)."""

import io
import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

sync_api = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "docs" / "contracts" / "examples" / "mvp-graph.sample.json"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
M102 = "memory:00000000-0000-0000-0000-000000000102"
HOSTILE = '</script><script>window.__pwned=1</script><img src=x onerror="window.__pwned=2">'

SCRIPT = f"""
import json
from pathlib import Path

import streamlit as st

from ebrain.web.mesh import render_mesh

payload = json.loads(Path({str(SAMPLE)!r}).read_text(encoding="utf-8"))
if "hostile" in st.query_params:
    payload["nodes"][0]["label"] = {HOSTILE!r}
    payload["nodes"][2]["open_path"] = "//evil.example/steal"
render_mesh(payload, height=420)
"""

# The real navigation of a signed-in user, with the Mesh on its own address, against a scripted API.
APP_SCRIPT = f"""
import json
import sys
from pathlib import Path

sys.path.insert(0, {str(ROOT / "tests" / "web")!r})

from web_fakes import FakeApi, me, memory

import ebrain.web.client as client
from ebrain.contracts import views
from ebrain.web.ui import shell

fake = FakeApi()
fake.on("GET", "/v1/graph", json.loads(Path({str(SAMPLE)!r}).read_text(encoding="utf-8")))
detail = {{"memory": memory(), "versions": [], "evidence": [], "relations": []}}
fake.on("GET", "/v1/memories/{M102.split(":")[1]}", detail)
client.default_http = fake.http
shell.run(client.ApiClient("http://synthetic.invalid/api", "synthetic-token"), views.Me(**me()))
"""


@pytest.fixture(scope="module")
def browser() -> Iterator[Any]:
    with sync_api.sync_playwright() as playwright:
        try:
            instance = playwright.chromium.launch(args=ARGS)
        except sync_api.Error as error:
            pytest.skip(f"Chromium is not available: {str(error).splitlines()[0]}")
        yield instance
        instance.close()


@contextmanager
def serve(folder: Path, script: str) -> Iterator[str]:
    (folder / "page.py").write_text(script, encoding="utf-8")
    (folder / "mesh_site.py").write_text(
        "from pathlib import Path\nimport streamlit as st\napp = st.App(Path(__file__).parent / 'page.py')\n",
        encoding="utf-8",
    )
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "mesh_site:app", "--app-dir", str(folder), "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(120):
            try:
                if httpx.get(f"{url}/_stcore/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert server.poll() is None, "the test server stopped"
            time.sleep(0.5)
        else:
            pytest.fail("the test server did not start")
        yield url
    finally:
        server.terminate()
        server.wait(timeout=20)


@pytest.fixture(scope="module")
def site(browser: Any, tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    with serve(tmp_path_factory.mktemp("mesh-site"), SCRIPT) as url:
        yield url


@pytest.fixture(scope="module")
def app_site(browser: Any, tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    with serve(tmp_path_factory.mktemp("app-site"), APP_SCRIPT) as url:
        yield url


def open_mesh(browser: Any, url: str) -> tuple[Any, list[str], list[str]]:
    # Reduced motion starts the mesh without auto-rotation, so positions hold still.
    context = browser.new_context(viewport={"width": 1000, "height": 800}, reduced_motion="reduce")
    requests: list[str] = []
    errors: list[str] = []
    context.on("request", lambda request: requests.append(request.url))
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("websocket", lambda ws: requests.append(ws.url))
    page.goto(url)
    page.locator(".mesh[data-state=ready]").wait_for(timeout=60000)
    time.sleep(1)
    return page, requests, errors


def position(page: Any, node_id: str) -> tuple[float, float]:
    point = page.evaluate(
        "id => document.querySelector('[data-testid^=stBidiComponent]').shadowRoot.__ebrainMesh.screenPosition(id)",
        node_id,
    )
    box = page.locator(".stage").bounding_box()
    return box["x"] + 1 + point["x"], box["y"] + 1 + point["y"]


def assert_local_only(requests: list[str], url: str) -> None:
    local = (url, url.replace("http", "ws", 1), f"blob:{url}", "data:")
    assert [r for r in requests if not r.startswith(local)] == []


@pytest.mark.skip("replaced in T-06")
def test_sample_graph_is_drawn_and_can_be_explored(browser: Any, site: str) -> None:
    image_module = pytest.importorskip("PIL.Image")
    page, requests, errors = open_mesh(browser, site)
    try:
        assert page.get_by_text("SYNTHETIC DEMONSTRATION DATA", exact=True).is_visible()
        assert page.locator("button.rotate").inner_text() == "Auto-rotate: OFF"

        # The WebGL layer itself, with the label overlay hidden, is not blank.
        hide = "v => { document.querySelector('[data-testid^=stBidiComponent]').shadowRoot"
        hide += ".querySelector('.overlay').style.visibility = v }"
        page.evaluate(hide, "hidden")
        shot = image_module.open(io.BytesIO(page.locator(".canvas-host").screenshot(timeout=60000))).convert("L")
        page.evaluate(hide, "")
        assert sum(shot.histogram()[40:]) > 800

        point = position(page, M102)
        page.mouse.move(*point)
        page.wait_for_function(
            "id => document.querySelector('[data-testid^=stBidiComponent]').shadowRoot"
            ".querySelector('.mesh').dataset.hover === id",
            arg=M102,
        )
        page.mouse.down()
        page.mouse.up()
        page.locator(".inspector h3.title", has_text="python version: 3.12").wait_for()
        inspector = page.locator(".inspector").inner_text()
        for text in ("Accepted", "Medium", "SYNTHETIC deployment log", "SYNTHETIC: runtime upgrade", "SUPERSEDES"):
            assert text in inspector
        assert page.locator("a.evidence-link").get_attribute("href") == "/?memory=" + M102.split(":")[1]

        page.locator("button.clear").click()
        before = position(page, M102)
        box = page.locator(".stage").bounding_box()
        x, y = box["x"] + box["width"] * 0.9, box["y"] + 40
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x - 200, y + 80, steps=8)
        page.mouse.up()
        time.sleep(1)
        rotated = position(page, M102)
        assert abs(rotated[0] - before[0]) + abs(rotated[1] - before[1]) > 10

        assert errors == []
        assert_local_only(requests, site)
    finally:
        page.context.close()


@pytest.mark.skip("replaced in T-06")
def test_hostile_labels_stay_text(browser: Any, site: str) -> None:
    page, requests, errors = open_mesh(browser, site + "/?hostile=1")
    try:
        dialogs: list[str] = []
        page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
        page.mouse.move(*position(page, "subject:server-a"))
        time.sleep(0.5)
        page.locator(".find-input").fill("</script>")
        page.locator("button.result").first.click()
        assert page.locator(".inspector h3.title").inner_text() == HOSTILE
        page.locator(".find-input").fill("python version: 3.12")
        page.locator("button.result").first.click()
        assert page.locator("a.evidence-link").count() == 0
        assert "was rejected" in page.locator(".inspector").inner_text()
        time.sleep(0.5)
        assert page.evaluate("() => window.__pwned ?? null") is None
        assert page.locator(".mesh img, .mesh script").count() == 0
        assert dialogs == [] and errors == []
        assert_local_only(requests, site)
    finally:
        page.context.close()


@pytest.mark.skip("replaced in T-06")
def test_evidence_link_keeps_the_session(browser: Any, app_site: str) -> None:
    page, _, errors = open_mesh(browser, app_site + "/mesh")
    try:
        documents: list[str] = []
        page.on("request", lambda r: documents.append(r.url) if r.resource_type == "document" else None)
        page.evaluate("() => { window.__same_document = true }")
        for _ in range(2):  # the second round proves the reported link is not replayed or stuck
            page.locator(".find-input").fill("python version: 3.12")
            page.locator("button.result").first.click()
            page.locator("a.evidence-link").click()
            page.wait_for_url(f"{app_site}/evidence?memory={M102.split(':')[1]}", timeout=30000)
            page.get_by_role("heading", name="Memory record").wait_for(timeout=30000)
            page.locator('[data-testid="stSidebarNavLink"]', has_text="Memory Mesh").click()
            page.locator(".mesh[data-state=ready]").wait_for(timeout=60000)
            time.sleep(1)
            assert page.url == f"{app_site}/mesh"
        assert page.evaluate("() => window.__same_document === true"), "the page was reloaded"
        assert documents == [] and errors == []
    finally:
        page.context.close()
