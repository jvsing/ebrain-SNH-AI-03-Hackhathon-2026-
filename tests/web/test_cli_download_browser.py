"""The download on the Agent setup page in a real browser. Skipped where no browser is installed (CI)."""

import sys
from pathlib import Path
from typing import Any

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS / "mesh"), str(TESTS / "web")]

from test_mesh_browser import browser, serve  # noqa: E402, F401

from ebrain.web import cli_package  # noqa: E402

SCRIPT = f"""
import sys

sys.path.insert(0, {str(TESTS / "web")!r})

from web_fakes import FakeApi, me

import ebrain.web.client as client
from ebrain.contracts import views
from ebrain.web.ui import shell

client.default_http = FakeApi().http
shell.run(client.ApiClient("http://synthetic.invalid/api", "synthetic-token"), views.Me(**me()), landing="agents")
"""


def test_the_download_saves_the_package_and_keeps_the_session(browser: Any, tmp_path: Path) -> None:  # noqa: F811
    with serve(tmp_path, SCRIPT) as url:
        context = browser.new_context(accept_downloads=True, viewport={"width": 1200, "height": 900})
        try:
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            page.get_by_text("Paste one command", exact=False).first.wait_for(timeout=60000)
            page.locator("code", has_text="/connect.ps1 | iex").first.wait_for(timeout=30000)
            button = page.get_by_role("button", name="Download the command-line tool")
            assert not button.is_visible(), "installing by hand is folded away"
            page.get_by_text("Install by hand instead").click()
            button.wait_for(timeout=60000)
            page.evaluate("() => { window.__same_document = true }")
            with page.expect_download(timeout=60000) as caught:
                button.click()
            assert caught.value.suggested_filename == cli_package.FILE_NAME
            saved = tmp_path / "saved.whl"
            caught.value.save_as(saved)
            assert saved.read_bytes() == cli_package.build()
            page.wait_for_timeout(1000)
            assert page.evaluate("() => window.__same_document === true"), "the page was reloaded"
            assert button.is_visible() and errors == []
        finally:
            context.close()
