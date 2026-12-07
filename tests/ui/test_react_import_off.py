"""With Import off the website offers no way in, also by a typed address."""

from playwright.sync_api import expect

from .conftest import serve_ui


def test_import_is_hidden_and_its_address_leads_nowhere(ui_browser, ui_database, ui_auth, tls_options):
    with serve_ui(ui_database, ui_auth, tls_options, remote_mcp=True) as site:
        context = ui_browser.new_context(viewport={"width": 1440, "height": 1000}, ignore_https_errors=True)
        try:
            page = context.new_page()
            asked = []
            page.on("request", lambda request: asked.append(request.url))
            page.goto(site)
            page.get_by_role("link", name="Sign in with GitHub").click()
            page.get_by_role("checkbox").check()
            page.get_by_role("button", name="Acknowledge and continue").click()
            expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible(timeout=20_000)
            expect(page.get_by_role("link", name="Import", exact=True)).to_have_count(0)
            page.goto(f"{site}/import")
            expect(page.get_by_role("heading", name="Page not found")).to_be_visible(timeout=20_000)
            expect(page.locator("input[type=file]")).to_have_count(0)
            assert not [url for url in asked if "/api/v1/imports" in url]
        finally:
            context.close()
