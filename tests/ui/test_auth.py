from uuid import uuid4

from playwright.sync_api import expect


def test_stand_in_sign_in_gates_notice_and_keeps_session_on_reload(ui_site, ui_page):
    response = ui_page.goto(ui_site)
    assert response is not None and "script-src 'self'" in response.headers["content-security-policy"]
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page.get_by_role("heading", name="E-BRAIN pilot notice")).to_be_visible()
    proceed = ui_page.get_by_role("button", name="Acknowledge and continue")
    expect(proceed).to_be_disabled()
    ui_page.get_by_role("checkbox").check()
    proceed.click()
    expect(ui_page.get_by_role("heading", name="Home")).to_be_visible()
    ui_page.reload()
    expect(ui_page.get_by_role("heading", name="Home")).to_be_visible()
    ui_page.locator("summary", has_text="Account").click()
    expect(ui_page.get_by_text("Signed in as synthetic-dev")).to_be_visible()
    ui_page.get_by_role("button", name="Sign out", exact=True).click()
    expect(ui_page.get_by_text("Signed out.", exact=True)).to_be_visible()
    assert ui_page.evaluate("[localStorage.length, sessionStorage.length, document.cookie.length]") == [0, 0, 0]
    expect(ui_page.get_by_text("Signed in as synthetic-dev")).to_have_count(0)


def test_preview_sign_in_and_navigation_keep_the_new_basename(ui_preview_site, ui_browser):
    context = ui_browser.new_context(ignore_https_errors=ui_preview_site.startswith("https://"))
    try:
        page = context.new_page()
        identifier = uuid4()
        page.goto(f"{ui_preview_site}/new/?memory={identifier}")
        page.get_by_role("link", name="Sign in with GitHub").click()
        page.get_by_role("checkbox").check()
        page.get_by_role("button", name="Acknowledge and continue").click()
        expect(page).to_have_url(f"{ui_preview_site}/new/records/memory/{identifier}")
        expect(page.get_by_text("Unavailable.", exact=True)).to_be_visible()
        page.get_by_role("link", name="Connect", exact=True).click()
        expect(page).to_have_url(f"{ui_preview_site}/new/connect")
        expect(page.get_by_role("heading", name="Connect your AI agents")).to_be_visible()
    finally:
        context.close()
