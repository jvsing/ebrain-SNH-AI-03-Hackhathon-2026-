"""Frame rate and screenshots of the Mesh component mounted in Streamlit, with synthetic payloads.

Uses this computer's GPU in headless Chromium. Needs Node (for the seeded generator of the prototype).
Writes `prototypes/mesh-v2/dist/component-*.png` and `component-figures.json`.
"""

# ruff: noqa: E501  (long lines are JavaScript evaluated in the page)

import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

import httpx
from playwright.sync_api import sync_playwright

from ebrain.contracts.graph import GraphPayload

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "prototypes" / "mesh-v2" / "dist"
SYNTHETIC_JS = ROOT / "prototypes" / "mesh-v2" / "synthetic.js"
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]
SIZES = (100, 1000, 5000)
FRAMES = """(ms) => new Promise((done) => { const gaps = []; let last = 0; const start = performance.now();
  const step = (now) => { if (last) gaps.push(now - last); last = now; if (now - start < ms) requestAnimationFrame(step); else done(gaps); };
  requestAnimationFrame(step); })"""


def payload(size: int, folder: Path) -> dict[str, Any]:
    probe = folder / "generate.js"
    probe.write_text(
        SYNTHETIC_JS.read_text(encoding="utf-8")
        + f"\nprocess.stdout.write(JSON.stringify(EBrainSynthetic.generate({size})));\n",
        encoding="utf-8",
    )
    done = subprocess.run(["node", str(probe)], capture_output=True, encoding="utf-8", check=True, timeout=60)
    graph = json.loads(done.stdout)
    identifier = lambda text: str(uuid.uuid5(uuid.NAMESPACE_URL, text))  # noqa: E731
    for node in graph["nodes"]:
        if node["kind"] == "MEMORY":
            node["memory_id"] = identifier(node["id"])
            node["open_path"] = f"/?memory={node['memory_id']}"
    for edge in graph["edges"]:
        edge["evidence_ids"] = [identifier(text) for text in edge["evidence_ids"]]
    graph["generated_at"] = "2026-12-04T09:00:00Z"
    return GraphPayload.model_validate(graph).model_dump(mode="json")


def serve(folder: Path, size: int) -> tuple[subprocess.Popen[bytes], str]:
    (folder / "graph.json").write_text(json.dumps(payload(size, folder)), encoding="utf-8")
    (folder / "page.py").write_text(
        "import json\nfrom pathlib import Path\nimport streamlit as st\nfrom ebrain.web.mesh import render_mesh\n"
        "st.set_page_config(layout='wide')\n"
        "render_mesh(json.loads((Path(__file__).parent / 'graph.json').read_text(encoding='utf-8')), height=640)\n",
        encoding="utf-8",
    )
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
    for _ in range(120):
        try:
            if httpx.get(f"{url}/_stcore/health", timeout=1).status_code == 200:
                return server, url
        except httpx.HTTPError:
            time.sleep(0.5)
    server.terminate()
    raise RuntimeError("the benchmark server did not start")


def main() -> int:
    figures: dict[str, Any] = {}
    DIST.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", args=GPU)
        for size in SIZES:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                server, url = serve(Path(folder), size)
                try:
                    page = browser.new_context(viewport={"width": 1400, "height": 860}).new_page()
                    errors: list[str] = []
                    page.on("pageerror", lambda error, found=errors: found.append(str(error)))
                    page.goto(url)
                    page.locator(".mesh[data-state=ready]").wait_for(timeout=60000)
                    page.mouse.move(2, 2)
                    page.wait_for_timeout(2500)
                    gaps = page.evaluate(FRAMES, 8000)
                    figures[str(size)] = {
                        "median_fps": round(1000 / statistics.median(gaps), 1),
                        "p95_ms": round(sorted(gaps)[int(0.95 * len(gaps))], 1),
                        "worst_ms": round(max(gaps), 1),
                        "frames_over_50ms": sum(gap > 50 for gap in gaps),
                        "page_errors": errors,
                    }
                    print(size, "nodes:", figures[str(size)])
                    page.screenshot(path=str(DIST / f"component-{size}.png"))
                    page.context.close()
                finally:
                    server.terminate()
                    server.wait(timeout=20)
        browser.close()
    (DIST / "component-figures.json").write_text(json.dumps(figures, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
