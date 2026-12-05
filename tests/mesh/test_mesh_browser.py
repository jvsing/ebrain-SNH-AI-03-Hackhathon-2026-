"""Memory Mesh in a real headless Chromium (software rendering). Skipped where no browser is installed (CI)."""

import io
import math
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
EXAMPLES = ROOT / "docs" / "contracts" / "examples"
SAMPLE = EXAMPLES / "mesh-v2-graph.sample.json"
V1_SAMPLE = EXAMPLES / "mvp-graph.sample.json"
HOSTILE = '</script><script>window.__pwned=1</script><img src=x onerror="window.__pwned=2">'


def memory(number: int) -> str:
    return f"memory:00000000-0000-0000-0000-000000000{number}"


M101, M102, M103, M105, M107 = (memory(n) for n in (101, 102, 103, 105, 107))
E202 = "evidence:00000000-0000-0000-0000-000000000202"
CODEX = "source:codex"
STREAMLIT_HOST = "[data-testid^=stBidiComponent]"

# The component alone, on a synthetic source-grouped payload. "Next data" changes the payload step by step.
SCRIPT = f"""
import json
from pathlib import Path

import streamlit as st

from ebrain.web.mesh import render_mesh

source = {str(V1_SAMPLE)!r} if "v1" in st.query_params else {str(SAMPLE)!r}
payload = json.loads(Path(source).read_text(encoding="utf-8"))
step = st.session_state.get("step", 0)
if st.button("Next data"):
    step = st.session_state["step"] = step + 1
nodes = {{node["id"]: node for node in payload["nodes"]}}
if "hostile" in st.query_params:
    nodes[{M103!r}]["label"] = {HOSTILE!r}
    nodes[{M102!r}]["open_path"] = "//evil.example/steal"
    next(c for c in payload["clusters"] if c["id"] == {CODEX!r})["label"] = {HOSTILE!r}
if step >= 1:
    added = dict(nodes[{M105!r}], id={M107!r}, label="SYNTHETIC added: yes", status="ACCEPTED")
    payload["nodes"].append(added)
    payload["revision"] += 1
if step >= 2:
    nodes[{M102!r}].update(cluster_id="source:shared|project:synthetic-shop", sources=["source:claude-code", {CODEX!r}])
    payload["revision"] += 1
if step >= 3:
    payload["nodes"] = [n for n in payload["nodes"] if n["id"] != {M102!r}]
    payload["edges"] = [e for e in payload["edges"] if {M102!r} not in (e["source"], e["target"])]
    payload["revision"] += 1
render_mesh(payload, height=520)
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
            instance = playwright.chromium.launch()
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


class Mesh:
    """One open mesh page, with everything it requested and every error it raised."""

    def __init__(
        self,
        browser: Any,
        url: str,
        width: int = 1280,
        motion: str = "reduce",
        init: str | None = None,
        host: str = STREAMLIT_HOST,
    ):
        # Reduced motion starts the mesh without auto-rotation and makes every transition immediate.
        self.context = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion=motion)
        self.shadow = f"document.querySelector({host!r}).shadowRoot"
        self.requests: list[str] = []
        self.errors: list[str] = []
        self.dialogs: list[str] = []
        self.context.on("request", lambda request: self.requests.append(request.url))
        if init:
            self.context.add_init_script(init)
        page = self.page = self.context.new_page()
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on("console", lambda m: self.errors.append(m.text) if "Memory Mesh" in m.text else None)
        page.on("websocket", lambda ws: self.requests.append(ws.url))
        page.on("dialog", lambda dialog: (self.dialogs.append(dialog.message), dialog.dismiss()))
        page.goto(url)
        page.locator(".mesh[data-state]:not([data-state=starting])").wait_for(timeout=60000)
        time.sleep(1)

    def ask(self, expression: str) -> Any:
        """Evaluates with `m`, the mounted component's test handle."""
        return self.page.evaluate(f"() => {{ const m = {self.shadow}.__ebrainMesh; return ({expression}); }}")

    def settle(self) -> None:
        """Waits for drawn frames: levels, brightness and the level attribute change on a frame, not on a click."""
        self.page.evaluate(
            "() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => "
            "requestAnimationFrame(done))))"
        )

    def data(self, name: str) -> str:
        return str(self.page.locator(".mesh").get_attribute(f"data-{name}") or "")

    def until(self, name: str, value: str) -> None:
        self.page.wait_for_function(
            f"([n, v]) => ({self.shadow}.querySelector('.mesh').dataset[n] ?? '') === v",
            arg=[name, value],
            timeout=15000,
        )

    def at(self, record: str) -> tuple[float, float]:
        point = self.ask(f"m.screenPosition('{record}')")
        box = self.page.locator("canvas.scene").bounding_box()
        return box["x"] + point["x"], box["y"] + point["y"]

    def zoom(self, value: float) -> None:
        self.page.locator(".zoom-slider").fill(str(round(1000 * math.log10(value / 0.8))))

    def find(self, words: str) -> None:
        self.page.locator(".find-input").fill(words)

    def choose(self, words: str) -> None:
        self.find(words)
        self.page.locator("button.result").first.click()

    def title(self) -> str:
        return str(self.page.locator(".panel h3.title").inner_text())

    def next_data(self) -> None:
        self.page.get_by_role("button", name="Next data").click()

    def close(self, url: str) -> None:
        try:
            assert self.errors == [] and self.dialogs == []
            local = (url, url.replace("http", "ws", 1), f"blob:{url}", "data:")
            assert [r for r in self.requests if not r.startswith(local)] == []
        finally:
            self.context.close()


def test_the_universe_is_drawn_and_a_pointed_cluster_lights(
    browser: Any, site: str, host: str = STREAMLIT_HOST
) -> None:
    image_module = pytest.importorskip("PIL.Image")
    mesh = Mesh(browser, site, host=host)
    page = mesh.page
    assert mesh.data("state") == "ready" and mesh.data("level") == "1"
    assert page.get_by_text("SYNTHETIC DEMONSTRATION DATA", exact=True).is_visible()
    assert page.locator("button.rotate").inner_text() == "Auto-rotate: OFF"
    assert page.locator("button.coming-soon").is_disabled() and page.locator("button.focus").is_hidden()
    assert page.locator(".panel").is_hidden()

    shot = image_module.open(io.BytesIO(page.locator("canvas.scene").screenshot())).convert("L")
    assert sum(shot.histogram()[60:]) > 600  # hubs, records, lines and names, not a blank stage

    page.mouse.move(*mesh.at(CODEX))
    mesh.until("hover", CODEX)
    time.sleep(0.2)
    mesh.settle()
    assert mesh.ask(f"m.alphaOf('{M105}')") == 1
    assert mesh.ask(f"m.alphaOf('{M101}')") == pytest.approx(0.35)
    mesh.close(site)


def test_levels_follow_zoom_with_hysteresis(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, host=host)
    for zoom, level in ((1.85, "2"), (1.7, "2"), (1.6, "1"), (3.3, "3"), (3.0, "3"), (2.9, "2"), (1.0, "1")):
        mesh.zoom(zoom)
        time.sleep(0.25)
        mesh.settle()
        assert mesh.data("level") == level, zoom
    mesh.page.mouse.move(*mesh.at(CODEX))
    mesh.page.mouse.down()
    mesh.page.mouse.up()  # a click on a source flies to it and names its collections
    mesh.until("level", "2")
    assert mesh.data("selected") == CODEX
    assert mesh.page.locator("button.row.collection").count() == 1
    assert "Codex" in mesh.page.locator(".path-line").inner_text()
    mesh.close(site)


def test_positions_survive_a_reload_and_new_data(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, host=host)
    records = [M101, M102, M103, M105, E202, CODEX, "source:shared|project:synthetic-shop"]
    read = f"{records!r}.map((id) => m.worldPosition(id))"
    first = mesh.ask(read)
    mesh.page.reload()
    mesh.page.locator(".mesh[data-state=ready]").wait_for(timeout=60000)
    time.sleep(1)
    assert mesh.ask(read) == first and all(first)

    mesh.ask("(m.__marker = 7)")
    assert mesh.ask(f"m.worldPosition('{M107}')") is None
    mesh.next_data()
    mesh.page.wait_for_function(f"() => {mesh.shadow}.__ebrainMesh.worldPosition('{M107}') !== null", timeout=15000)
    assert mesh.ask("m.__marker") == 7, "the component was rebuilt instead of updated"
    assert mesh.ask(read) == first
    mesh.close(site)


def test_a_memory_that_changes_cluster_glides_there(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, motion="no-preference", host=host)
    mesh.next_data()
    mesh.page.wait_for_function(f"() => {mesh.shadow}.__ebrainMesh.worldPosition('{M107}') !== null", timeout=15000)
    time.sleep(0.5)
    before = mesh.ask(f"m.worldPosition('{M102}')")
    mesh.page.evaluate(
        f"""() => {{ window.__path = []; const step = () => {{
          window.__path.push({mesh.shadow}.__ebrainMesh.worldPosition('{M102}'));
          if (window.__path.length < 600) requestAnimationFrame(step); }}; requestAnimationFrame(step); }}"""
    )
    mesh.next_data()
    mesh.page.wait_for_function("() => window.__path.length >= 600", timeout=60000)
    path = mesh.page.evaluate("() => window.__path")
    after = path[-1]
    assert math.dist(before, after) > 50
    between = [p for p in path if math.dist(p, before) > 1 and math.dist(p, after) > 1]
    assert len(between) >= 3, "it jumped instead of gliding"
    whole = math.dist(before, after)
    assert all(math.dist(before, p) + math.dist(p, after) - whole < 0.01 for p in between)
    mesh.close(site)


def test_a_removed_record_loses_its_panel_at_once(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, host=host)
    mesh.choose("python version: 3.12")
    assert mesh.data("selected") == M102 and "python version: 3.12" in mesh.title()
    mesh.page.locator("button.lens-open").click()
    mesh.until("lens", M102)
    for _ in range(3):
        mesh.next_data()
        time.sleep(1)
    mesh.until("lens", "")
    mesh.until("selected", "")
    assert mesh.page.locator(".panel").is_hidden()
    assert "3.12" not in mesh.page.evaluate(f"() => {mesh.shadow}.querySelector('.mesh').textContent")
    assert mesh.ask(f"m.worldPosition('{M102}')") is None
    mesh.close(site)


def test_the_panel_the_evidence_view_and_focus(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, host=host)
    page = mesh.page
    mesh.choose("python version: 3.12")
    panel = page.locator(".panel").inner_text()
    for text in (
        "Accepted",
        "Medium",
        "Claude Code",
        "Replaced: server a · python version: 3.11",
        "Depends on:",
        "SYNTHETIC deployment log",
        "SYNTHETIC: runtime upgrade",
    ):
        assert text in panel, text
    assert page.locator("a.evidence-link").get_attribute("href") == "/?memory=" + M102.split(":")[1]
    assert mesh.data("lens") == "", "one selection must not open the evidence view"
    mesh.until("level", "3")

    before = mesh.ask("m.snapshot()")
    page.mouse.click(*mesh.at(M102))  # clicking the selected memory again opens its evidence view
    mesh.until("lens", M102)
    time.sleep(0.5)
    mesh.settle()
    centre, proof, older = (mesh.ask(f"m.screenPosition('{r}')") for r in (M102, E202, M101))
    assert proof["y"] > centre["y"] + 80, "evidence sits below the memory"
    assert older["x"] < centre["x"] - 80, "the earlier value sits to the left"
    assert mesh.ask(f"m.alphaOf('{M105}')") == pytest.approx(0.12)
    page.mouse.click(*mesh.at(M101))
    mesh.until("lens", M101)
    assert "3.11" in mesh.title()
    page.keyboard.press("Escape")
    mesh.until("lens", "")
    assert mesh.ask("m.snapshot()") == before

    mesh.choose("python version: 3.12")
    page.locator("button.lens-open").click()
    mesh.until("lens", M102)
    page.keyboard.press("Escape")
    mesh.until("lens", "")
    page.keyboard.press("Enter")
    mesh.until("lens", M102)
    page.locator("button.lens-back").click()
    mesh.until("lens", "")

    saved = mesh.ask("m.snapshot()")
    page.locator("button.focus").click()
    mesh.until("focus", "on")
    time.sleep(0.5)
    mesh.settle()
    assert mesh.ask(f"m.alphaOf('{M105}')") == pytest.approx(0.08)
    assert mesh.ask(f"[m.alphaOf('{M101}'), m.alphaOf('{M103}'), m.alphaOf('{E202}')]") == [1, 1, 1]
    assert mesh.ask("m.snapshot()") != saved
    page.keyboard.press("f")
    mesh.until("focus", "")
    assert mesh.ask("m.snapshot()") == saved and mesh.data("selected") == M102
    page.locator("button.focus").click()
    page.keyboard.press("Escape")
    mesh.until("focus", "")
    assert mesh.ask("m.snapshot()") == saved
    page.keyboard.press("Escape")
    mesh.until("selected", "")
    mesh.close(site)


def test_find_in_view(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, host=host)
    page = mesh.page
    mesh.find("codex disputed")
    assert page.locator("button.result").count() == 2
    mesh.find("shared postgresql")
    assert "database: PostgreSQL" in page.locator("button.result").first.inner_text()
    page.locator("button.result").first.click()
    mesh.until("selected", M103)
    assert "Shared (Claude Code, Codex)" in page.locator(".panel").inner_text()
    mesh.find("no such thing anywhere")
    assert "No match in this view" in page.locator(".find-results").inner_text()
    page.locator(".find-input").press("Escape")
    assert page.locator(".find-input").input_value() == "" and page.locator(".find-results").is_hidden()
    mesh.close(site)


def test_hostile_text_stays_text(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site + "/?hostile=1", host=host)
    page = mesh.page
    mesh.page.mouse.move(*mesh.at(CODEX))
    mesh.choose("</script> shared")
    assert HOSTILE in mesh.title()
    page.locator("button.lens-open").click()
    time.sleep(0.5)
    page.locator("button.lens-back").click()
    mesh.choose("python version: 3.12")
    assert page.locator("a.evidence-link").count() == 0
    assert "was rejected" in page.locator(".panel").inner_text()
    time.sleep(0.5)
    assert page.evaluate("() => window.__pwned ?? null") is None
    assert page.locator(".mesh img, .mesh script").count() == 0
    mesh.close(site)


def test_a_project_grouped_payload_still_draws(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site + "/?v1=1", host=host)
    assert mesh.data("state") == "ready"
    mesh.choose("python version: 3.12")
    assert "python version: 3.12" in mesh.title()
    mesh.close(site)


def test_without_a_canvas_the_records_stay_reachable(browser: Any, site: str, host: str = STREAMLIT_HOST) -> None:
    mesh = Mesh(browser, site, init="HTMLCanvasElement.prototype.getContext = () => null;", host=host)
    assert mesh.data("state") == "no-canvas"
    assert "No substitute picture is shown" in mesh.page.locator(".unavailable").inner_text()
    mesh.choose("python version: 3.12")
    assert "python version: 3.12" in mesh.title()
    mesh.errors = [e for e in mesh.errors if "could not start" not in e]
    mesh.close(site)


def test_the_page_gives_the_stage_the_width_and_the_evidence_link_keeps_the_session(
    browser: Any, app_site: str
) -> None:
    mesh = Mesh(browser, app_site + "/mesh", width=1400)
    page = mesh.page
    assert page.locator(".stage").bounding_box()["width"] >= 900
    documents: list[str] = []
    page.on("request", lambda r: documents.append(r.url) if r.resource_type == "document" else None)
    page.evaluate("() => { window.__same_document = true }")
    for _ in range(2):  # the second round proves the reported link is not replayed or stuck
        mesh.choose("python version: 3.12")
        page.locator("a.evidence-link").click()
        page.wait_for_url(f"{app_site}/evidence?memory={M102.split(':')[1]}", timeout=30000)
        page.get_by_role("heading", name="Memory record").wait_for(timeout=30000)
        page.locator('[data-testid="stSidebarNavLink"]', has_text="Memory Mesh").click()
        page.locator(".mesh[data-state=ready]").wait_for(timeout=60000)
        time.sleep(1)
        assert page.url == f"{app_site}/mesh"
    assert page.evaluate("() => window.__same_document === true"), "the page was reloaded"
    assert documents == []
    mesh.close(app_site)
