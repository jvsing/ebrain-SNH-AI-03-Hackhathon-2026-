"""S00: one process serves the web page, its WebSocket, the sign-in routes and the API."""

import base64
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    port = free_port()
    log = tmp_path_factory.mktemp("server") / "server.log"
    output = log.open("w", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SUPABASE_", "DATABASE_", "APP_URL", "RENDER_"))}
    env |= {"PORT": str(port)}
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "ebrain.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
        ],
        cwd=ROOT,
        env=env,
        stdout=output,
        stderr=subprocess.STDOUT,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(240):
            try:
                if httpx.get(base + "/api/health", timeout=2).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.5)
        else:
            pytest.fail("server did not start")
        yield base, port, log
    finally:
        process.terminate()
        process.wait(timeout=30)
        output.close()


def test_page_api_and_signin_share_one_origin(server):
    base, _, _ = server
    page = httpx.get(base + "/")
    assert page.status_code == 200 and "streamlit" in page.text.lower()
    assert page.headers["x-content-type-options"] == "nosniff"
    assert httpx.get(base + "/_stcore/health").status_code == 200
    assert httpx.get(base + "/api/ready").status_code == 503  # nothing configured: honestly not ready
    start = httpx.get(base + "/ebrain-auth/start", follow_redirects=False)
    assert start.status_code == 303 and start.headers["location"].endswith("signin=unavailable")
    assert httpx.get(base + "/api/openapi.json").status_code == 404


def test_websocket_upgrade_reaches_streamlit(server):
    _, port, _ = server
    nonce = base64.b64encode(os.urandom(16)).decode()  # generated per run
    request = (
        "GET /_stcore/stream HTTP/1.1\r\n"
        f"Host: 127.0.0.1:{port}\r\nOrigin: http://127.0.0.1:{port}\r\n"
        "Upgrade: websocket\r\nConnection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {nonce}\r\nSec-WebSocket-Version: 13\r\n"
        "Sec-WebSocket-Protocol: streamlit\r\n\r\n"
    )
    with socket.create_connection(("127.0.0.1", port), timeout=20) as connection:
        connection.sendall(request.encode())
        assert connection.recv(200).startswith(b"HTTP/1.1 101")


def test_request_lines_and_sign_in_codes_never_reach_the_log(server):
    base, _, log = server
    httpx.get(base + "/ebrain-auth/callback?flow=abcdefghijklmnop&code=SENTINEL-ONE-TIME-CODE", follow_redirects=False)
    httpx.get(base + "/api/health?probe=SENTINEL-QUERY")
    time.sleep(1)
    written = log.read_text(encoding="utf-8", errors="replace")
    assert "SENTINEL" not in written and "ebrain-auth" not in written, written[-2000:]
