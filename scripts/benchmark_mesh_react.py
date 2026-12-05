"""Compare the two Mesh hosts on one Chromium instance with identical synthetic graphs."""

import json
import statistics
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

from ebrain.spa import CSP
from scripts.benchmark_mesh_component import DIST, FRAMES, GPU, ROOT, serve

BUILD = ROOT / "frontend" / "dist-test"


@contextmanager
def serve_harness(graph_file: Path | None = None) -> Iterator[str]:
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path: str) -> str:
            route = path.partition("?")[0]
            if route == "/benchmark-graph.json" and graph_file:
                return str(graph_file)
            return super().translate_path("/harness.html" if route == "/" else path)

        def end_headers(self) -> None:
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *args: object) -> None:
            pass

    if not (BUILD / "harness.html").is_file():
        raise RuntimeError("Run npm run build:harness in frontend first")
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=BUILD)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join(timeout=5)


def main() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", args=GPU)
        for size in (100, 1000):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                directory = Path(folder)
                server, old = serve(directory, size)
                try:
                    with serve_harness(directory / "graph.json") as react:
                        for host, url in (("streamlit", old), ("react", f"{react}/?benchmark=1")):
                            context = browser.new_context(viewport={"width": 1400, "height": 900})
                            page = context.new_page()
                            page.goto(url)
                            page.locator(".mesh[data-state=ready]").wait_for(timeout=60_000)
                            page.mouse.move(2, 2)
                            page.wait_for_timeout(2500)
                            gaps = page.evaluate(FRAMES, 8000)
                            stats = {
                                "median_fps": round(1000 / statistics.median(gaps), 1),
                                "p95_ms": round(sorted(gaps)[int(0.95 * len(gaps))], 1),
                                "worst_ms": round(max(gaps), 1),
                                "frames_over_50ms": sum(gap > 50 for gap in gaps),
                            }
                            results.setdefault(size, {})[host] = stats
                            print(f"{size} nodes · {host} · {stats}", flush=True)
                            page.screenshot(path=str(DIST / f"comparison-{host}-{size}.png"))
                            context.close()
                finally:
                    server.terminate()
                    server.wait(timeout=20)
        browser.close()
    (DIST / "comparison.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
