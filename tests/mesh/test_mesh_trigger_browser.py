"""The component protocol in a real headless Chromium (section 3.4). Skipped where no browser is installed (CI).

A stand-in script replaces the Mesh frontend: it only fires the triggers and shows the data it is given. The
mount, the callbacks, `take_event` and the link check are the real ones. All data is synthetic.
"""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

sync_api = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "docs" / "contracts" / "examples" / "mvp-graph.sample.json"
MEMORY = "00000000-0000-0000-0000-000000000102"

PROBE_JS = f"""
export default function probe({{ data, parentElement, setTriggerValue }}) {{
  let box = parentElement.querySelector(".probe");
  if (!box) {{
    box = document.createElement("div");
    box.className = "probe";
    box.dataset.updates = "0";
    window.__mounts = (window.__mounts || 0) + 1;
    for (const name of ["ask", "bad-ask", "open", "close", "follow"]) {{
      const button = document.createElement("button");
      button.className = name;
      button.textContent = name;
      box.appendChild(button);
    }}
    parentElement.appendChild(box);
  }}
  box.dataset.updates = String(Number(box.dataset.updates) + 1);
  box.dataset.find = data.find === null ? "null" : data.find;
  const question = {{ question: "SYNTHETIC question", project: null, scope: {{}} }};
  const fire = (name, trigger, value) => {{
    box.querySelector("." + name).onclick = () => setTriggerValue(trigger, value);
  }};
  fire("ask", "find", question);
  fire("bad-ask", "find", {{ question: "x".repeat(501), project: null, scope: {{}} }});
  fire("open", "open", "{MEMORY}");
  fire("close", "close", "detail");
  fire("follow", "navigate", "/?memory={MEMORY}");
}}
"""

SCRIPT = f"""
import json
from pathlib import Path

import streamlit as st

from ebrain.web import mesh
from ebrain.web.mesh import component

component.component_js = lambda: {PROBE_JS!r}
payload = json.loads(Path({str(SAMPLE)!r}).read_text(encoding="utf-8"))
log = st.session_state.setdefault("log", [])
event = mesh.take_event()
if event is not None:
    value = event.value.question if event.kind == "find" else str(event.value)
    log.append(event.kind + " " + value)
find = {{"seq": len(log), "message": "SYNTHETIC"}} if log else None
followed = mesh.render_mesh(payload, find=find)
if followed:
    log.append("followed " + followed["memory"][0])
st.code("\\n".join(log) or "nothing yet", language=None)
"""


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except sync_api.Error as error:
            pytest.skip(f"Chromium is not available: {str(error).splitlines()[0]}")
        folder = tmp_path_factory.mktemp("trigger-site")
        (folder / "page.py").write_text(SCRIPT, encoding="utf-8")
        (folder / "trigger_site.py").write_text(
            "from pathlib import Path\nimport streamlit as st\napp = st.App(Path(__file__).parent / 'page.py')\n",
            encoding="utf-8",
        )
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "trigger_site:app", "--app-dir", str(folder), "--port", str(port)],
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
            opened = browser.new_page()
            errors: list[str] = []
            opened.on("pageerror", lambda error: errors.append(str(error)))
            opened.goto(url)
            opened.locator(".probe").wait_for(timeout=60000)
            yield opened
            assert errors == []
        finally:
            browser.close()
            server.terminate()
            server.wait(timeout=20)


def logged(page: Any, lines: list[str]) -> None:
    sync_api.expect(page.locator("[data-testid=stCode]")).to_have_text("\n".join(lines), timeout=30000)


def test_a_real_browser_trigger_reaches_the_callback_and_the_data_updates_in_place(page: Any) -> None:
    probe = page.locator(".probe")
    assert probe.get_attribute("data-find") == "null"
    lines: list[str] = []
    for button, line in (
        ("ask", "find SYNTHETIC question"),
        ("ask", "find SYNTHETIC question"),  # the same request again is a new event
        ("bad-ask", "invalid find"),
        ("open", f"open {MEMORY}"),
        ("close", "close detail"),
        ("follow", f"followed {MEMORY}"),
    ):
        page.locator(f"button.{button}").click()
        lines.append(line)
        logged(page, lines)
        if button != "follow":
            sync_api.expect(probe).to_have_attribute(
                "data-find", f'{{"seq": {len(lines)}, "message": "SYNTHETIC"}}', timeout=30000
            )
    assert page.evaluate("() => window.__mounts") == 1, "the component was created again for new data"
    assert int(probe.get_attribute("data-updates")) > 1
