"""Find through Ask and the opened record in a real browser: the mounted component, the real page and the real API
on a disposable PostgreSQL (T-07 F1, F2, F4, F6, F9; T-08; T-09). Skipped without a browser or without
EBRAIN_TEST_DB_URL. All data is synthetic.
"""

import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "api"), str(TESTS / "mesh")]

from test_database import ADMIN, APP_PASSWORD, database_url, disposable_database, migrate  # noqa: E402
from test_mesh_browser import Mesh, browser, serve, sync_api  # noqa: E402, F401

pytestmark = pytest.mark.skipif(not ADMIN, reason="EBRAIN_TEST_DB_URL not set")
SENTINEL = "zanzibar-quartz-7781"
HOSTILE = "SYNTHETIC </script><img src=x onerror=window.__pwned=1> hostile note about the printer"
SWITCH = "Why did we switch from SQLite to PostgreSQL?"
FORGET = "Test only: forget the newer record"


def script(database: str) -> str:
    """The signed-in app opened on the Mesh, talking to the real API in the same process."""
    return f"""
import sys

sys.path[:0] = [{str(TESTS)!r}, {str(TESTS / "api")!r}, {str(TESTS / "web")!r}]

import streamlit as st
from api_world import Service, claim
from starlette.testclient import TestClient
from web_fakes import me

import ebrain.web.client as client
from ebrain.contracts import views
from ebrain.web.ui import shell


@st.cache_resource
def world():
    service = Service({database!r})
    user = service.user()
    user.say("SYNTHETIC: the shop app database is SQLite.", claim("app", "database", "SQLite"), project="shop")
    newer = user.say(
        "SYNTHETIC log: the shop app database moved to PostgreSQL after {SENTINEL} write locks.",
        claim("app", "database", "PostgreSQL", change_hint="SUPERSEDES"),
        project="shop",
        kind="LOG",
    )
    user.say("SYNTHETIC: alpha uses a redis cache.", claim("service", "cache engine", "redis"), project="alpha")
    user.say("SYNTHETIC: beta uses a memcached cache.", claim("service", "cache engine", "memcached"), project="beta")
    user.say({HOSTILE!r}, claim("printer", "location", "second floor"), project="office")
    return service, user, newer["decisions"][0]["memory_id"]


service, user, newer = world()
client.default_http = lambda: TestClient(service.app)
if st.sidebar.button({FORGET!r}):
    user.forget("MEMORY", newer)
shell.run(client.ApiClient("http://testserver/api", user.token), views.Me(**me()), landing="mesh")
"""


@pytest.fixture(scope="module")
def database() -> Iterator[str]:
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield name


@pytest.fixture
def site(browser: Any, database: str, tmp_path: Path) -> Iterator[str]:  # noqa: F811
    with serve(tmp_path, script(database)) as url:
        yield url


def panel(mesh: Mesh) -> str:
    return str(mesh.page.locator(".panel").inner_text())


def everything(mesh: Mesh) -> str:
    return str(
        mesh.page.evaluate("() => document.querySelector('[data-testid^=stBidiComponent]').shadowRoot.textContent")
    )


def ask(mesh: Mesh, question: str) -> None:
    mesh.find(question)
    mesh.page.locator(".find-input").press("Enter")
    mesh.page.locator(".panel .footer, .panel .search-message").first.wait_for(timeout=30000)


def test_a_search_answers_with_quotes_the_record_has_history_and_forget_leaves_nothing(
    browser: Any,  # noqa: F811
    site: str,
) -> None:
    mesh = Mesh(browser, site, width=1400)
    page = mesh.page
    assert "It does not reason." in page.locator(".find-hint").inner_text()
    ask(mesh, SWITCH)
    shown = panel(mesh)
    for text in (
        "PostgreSQL",
        SENTINEL,
        "Replaced: app · database: SQLite (Historical)",
        "confidence",
        "This is keyword search",
        "It does not reason or write explanations",
        "ask your coding agent",
    ):
        assert text in shown, text
    assert mesh.data("search") == "answered" and page.locator("button.focus").is_visible()
    assert page.locator("a.snapshot-link").get_attribute("href").startswith("/?snapshot=")

    page.locator("button.answer-title", has_text="database: PostgreSQL").click()
    page.locator(".panel .history .version").first.wait_for(timeout=30000)
    opened = panel(mesh)
    for text in ("In effect", "Valid", "Known", SENTINEL, "Replaced: app · database: SQLite (Historical)"):
        assert text in opened, text
    page.locator("button.lens-open").click()
    mesh.page.wait_for_function(
        "() => document.querySelector('[data-testid^=stBidiComponent]').shadowRoot"
        ".querySelector('.mesh').dataset.lens !== ''"
    )
    page.locator("button.lens-back").click()
    mesh.until("lens", "")
    page.locator("button.to-results").click()
    assert "Open the stored snapshot" in panel(mesh)
    page.locator("button.panel-close").click()
    mesh.until("search", "")
    time.sleep(2)  # the close and the cleared selection reach the page; nothing may bring the answer back
    assert page.locator(".panel").is_hidden()

    ask(mesh, "qqqq xyzzy nothing")
    assert "Nothing stored matched this question." in panel(mesh)
    assert page.locator(".panel .answer").count() == 0

    ask(mesh, SWITCH)
    assert SENTINEL in panel(mesh)
    time.sleep(2)
    page.get_by_role("button", name=FORGET).click()
    page.locator(".panel .search-message", has_text="Search again").wait_for(timeout=30000)
    time.sleep(2)
    assert SENTINEL not in everything(mesh)
    assert page.locator(".panel .answer").count() == 0
    mesh.close(site)


def test_context_choices_hostile_quotes_and_the_answer_link(browser: Any, site: str) -> None:  # noqa: F811
    mesh = Mesh(browser, site, width=1400)
    page = mesh.page
    ask(mesh, "cache engine")
    choices = page.locator(".panel .needs-context button.choice")
    assert choices.count() >= 2, panel(mesh)
    choices.filter(has_text="alpha").first.click()
    page.wait_for_function(
        "() => { const p = document.querySelector('[data-testid^=stBidiComponent]').shadowRoot.querySelector('.panel');"
        "return p.querySelector('.footer') && !p.querySelector('.needs-context') }",
        timeout=30000,
    )
    assert "redis" in panel(mesh) and "memcached" not in panel(mesh)

    ask(mesh, "printer location")
    page.locator(".panel .answer blockquote", has_text="onerror").first.wait_for(timeout=30000)
    assert page.evaluate("() => window.__pwned ?? null") is None
    page.evaluate("() => { window.__same_document = true }")
    page.locator("a.answer-link").first.click()
    page.wait_for_url(f"{site}/evidence?memory=*", timeout=30000)
    assert page.evaluate("() => window.__same_document === true"), "the page was reloaded"
    mesh.close(site)
