"""The tool cards, in a real browser. Connections are answered by the test; no vendor tool is involved."""

from uuid import uuid4

from playwright.sync_api import expect

from .conftest import serve_ui


def _connection(label, state):
    return {
        "id": str(uuid4()),
        "label": label,
        "state": state,
        "created_at": "2026-12-07T10:00:00Z",
        "last_used_at": None,
        "last_write_at": None,
    }


def test_tool_cards_follow_the_connection_to_working_and_gemini_stays_unavailable(
    ui_browser, ui_database, ui_auth, tls_options
):
    with serve_ui(ui_database, ui_auth, tls_options, remote_mcp=True) as site:
        context = ui_browser.new_context(viewport={"width": 1440, "height": 1000}, ignore_https_errors=True)
        try:
            page = context.new_page()
            items: list[dict] = []
            page.route("**/api/v1/connections", lambda route: route.fulfill(json={"items": items}))
            page.goto(site)
            page.get_by_role("link", name="Sign in with GitHub").click()
            page.get_by_role("checkbox").check()
            page.get_by_role("button", name="Acknowledge and continue").click()
            expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible(timeout=20_000)
            page.get_by_role("link", name="Connect", exact=True).click()
            cards = page.get_by_role("group", name="Which tool do you use?")
            gemini = cards.get_by_role("button", name="Gemini")
            expect(gemini).to_have_attribute("aria-disabled", "true")
            expect(gemini).to_contain_text("Coming soon")
            gemini.click(force=True)
            expect(page.get_by_role("heading", name="Connect Gemini")).to_have_count(0)
            expect(cards.get_by_role("button")).to_have_count(8)
            # A web tool not yet tested is offered, and says so.
            cards.get_by_role("button", name="ChatGPT").click()
            expect(page.get_by_text("Not tested with E-BRAIN yet", exact=False)).to_be_visible()
            expect(page.get_by_text("This is a limit of our current free plan", exact=False)).to_be_visible()
            cards.get_by_role("button", name="Other tool").click()
            expect(page.get_by_text(f"{site}/mcp", exact=True)).to_be_visible()
            expect(page.get_by_text("Waiting for your tool.", exact=False)).to_be_visible()
            items.append(_connection("Other: Owl", "connected"))
            expect(page.get_by_text("Save this in E-BRAIN: I connected Other: Owl today.")).to_be_visible(
                timeout=15_000
            )
            items[0] = items[0] | {"state": "working"}
            expect(page.get_by_role("link", name="See what it saved")).to_be_visible(timeout=15_000)
            items[0] = items[0] | {"state": "reconnect"}
            expect(page.get_by_role("button", name="Reconnect Other: Owl")).to_be_visible(timeout=15_000)
            page.locator("summary", has_text="Not working?").click()
            page.get_by_role("button", name="Check the server").click()
            expect(page.get_by_text("the connection address is ready", exact=False)).to_be_visible(timeout=15_000)
        finally:
            context.close()
