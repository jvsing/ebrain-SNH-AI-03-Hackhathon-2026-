import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Error, expect, sync_playwright

from scripts.dev_server import create_dev_app, disposable_settings

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = os.environ.get("EBRAIN_REQUIRE_UI") == "1"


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


@pytest.fixture(scope="session")
def ui_browser():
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
def ui_site(ui_database):
    with socket.socket() as address:
        address.bind(("127.0.0.1", 0))
        port = address.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        app = create_dev_app(ui_database, origin, port)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False))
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


@pytest.fixture
def ui_page(ui_site, ui_browser):
    context = ui_browser.new_context(viewport={"width": 1440, "height": 1000})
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
    expect(ui_page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    return ui_page
