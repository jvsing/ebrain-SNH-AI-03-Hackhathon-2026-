import os
import socket
import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from pathlib import Path

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from playwright.sync_api import Error, expect, sync_playwright
from streamlit.runtime import Runtime as StreamlitRuntime

from scripts.dev_server import BrowserAuth, create_dev_app, disposable_settings

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = os.environ.get("EBRAIN_REQUIRE_UI") == "1"
LOCAL_TLS = os.environ.get("EBRAIN_UI_TEST_TLS") == "1"


def unavailable(reason: str):
    if REQUIRED:
        pytest.fail(reason)
    pytest.skip(reason)


def pytest_sessionfinish(session):
    if not REQUIRED:
        return
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter and reporter.stats.get("skipped"):
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(scope="package")
def ui_browser():
    # Closed when this package is done: a sync Playwright left running would break the browser tests that follow it.
    with sync_playwright() as playwright:
        name = os.environ.get("EBRAIN_UI_BROWSER", "chromium")
        browser_type = getattr(playwright, name)
        launch_options = {"args": ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]}
        try:
            browser = browser_type.launch(**(launch_options if name == "chromium" else {}))
        except Error:
            unavailable(f"Playwright {name} is unavailable")
        else:
            yield browser
            browser.close()


@pytest.fixture(scope="session")
def ui_database():
    admin = os.environ.get("EBRAIN_TEST_DB_URL", "")
    if not admin:
        unavailable("EBRAIN_TEST_DB_URL is missing")
    if not (ROOT / "frontend" / "dist" / "index.html").is_file():
        unavailable("Build frontend/dist before running the browser tests")
    with disposable_settings(admin) as database:
        yield database


@pytest.fixture
def ui_auth():
    return BrowserAuth()


@pytest.fixture(scope="session")
def tls_options(tmp_path_factory):
    if not LOCAL_TLS:
        return {}
    folder = tmp_path_factory.mktemp("loopback-tls")
    key = rsa.generate_private_key(65537, 2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "E-BRAIN local integration test")])
    stamp = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(stamp - timedelta(minutes=5))
        .not_valid_after(stamp + timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]), critical=False)
        .sign(key, hashes.SHA256())
    )
    cert_path = folder / "test.crt"
    key_path = folder / "test.key"
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    return {"ssl_certfile": str(cert_path), "ssl_keyfile": str(key_path)}


def release_streamlit() -> None:
    """Streamlit keeps its one runtime per process registered after it stops, so an earlier test's app would
    refuse the next one. Production runs one app per process."""
    StreamlitRuntime._instance = None


@contextmanager
def serve_ui(ui_database, ui_auth, tls_options, mode="react", *, remote_mcp=False, imports=False):
    with socket.socket() as address:
        address.bind(("127.0.0.1", 0))
        port = address.getsockname()[1]
        scheme = "https" if tls_options else "http"
        origin = f"{scheme}://127.0.0.1:{port}"
        if mode == "streamlit":
            release_streamlit()
        app = create_dev_app(ui_database, origin, port, fake=ui_auth, mode=mode, remote_mcp=remote_mcp, imports=imports)
        server = uvicorn.Server(
            uvicorn.Config(
                app, host="127.0.0.1", port=port, access_log=False, timeout_graceful_shutdown=3, **tls_options
            )
        )
        thread = threading.Thread(target=server.run, kwargs={"sockets": [address]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started, "The local React test service did not start"
            yield origin
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), "The local React test service did not shut down"
            if mode == "streamlit":
                release_streamlit()


@pytest.fixture
def ui_site(ui_database, ui_auth, tls_options):
    with serve_ui(ui_database, ui_auth, tls_options) as site:
        yield site


@pytest.fixture
def ui_preview_site(ui_database, ui_auth, tls_options):
    with serve_ui(ui_database, ui_auth, tls_options, mode="streamlit") as site:
        yield site


@pytest.fixture
def ui_page(ui_site, ui_browser):
    context = ui_browser.new_context(viewport={"width": 1440, "height": 1000}, ignore_https_errors=LOCAL_TLS)
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture
def signed_in(ui_site, ui_page):
    ui_page.goto(ui_site)
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_role("heading", name="Home", exact=True)).to_be_visible(timeout=20_000)
    return ui_page
