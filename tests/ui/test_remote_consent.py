import re
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect

from ebrain.auth.supabase import pkce_pair

from .conftest import LOCAL_TLS, serve_ui


def test_browser_can_approve_remote_oauth_with_an_external_callback(ui_browser, ui_database, ui_auth, tls_options):
    with serve_ui(ui_database, ui_auth, tls_options, remote_mcp=True) as site:
        context = ui_browser.new_context(ignore_https_errors=LOCAL_TLS)
        try:
            _approve(context.new_page(), site)
        finally:
            context.close()


def _approve(page, site):
    page.goto(f"{site}/auth/web/start")  # BrowserAuth uses the synthetic sign-in route on this loopback app.
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Acknowledge and continue").click()
    expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    origin = urlsplit(site)
    callback = f"{origin.scheme}://localhost:{origin.port}/api/health"
    registration = page.request.post(
        f"{site}/register",
        data={"client_name": "Example MCP", "redirect_uris": [callback], "token_endpoint_auth_method": "none"},
    )
    assert registration.ok
    client_id = registration.json()["client_id"]
    verifier, challenge = pkce_pair()
    authorization = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": callback,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    page.goto(f"{site}/authorize?{authorization}")
    expect(page.get_by_text("Other: Example MCP", exact=True)).to_be_visible()
    expect(page.get_by_text("synthetic-dev", exact=True)).to_be_visible()
    with page.expect_response(
        lambda response: "/oauth/consent?" in response.url and response.request.method == "POST"
    ) as posted:
        page.get_by_role("button", name="Allow").click()
    assert posted.value.status == 303, (posted.value.status, page.locator("main").inner_text())
    expect(page).to_have_url(re.compile(f"^{re.escape(callback)}\\?"))
    code = parse_qs(urlsplit(page.url).query)["code"][0]
    token = page.request.post(
        f"{site}/token",
        form={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": code,
            "redirect_uri": callback,
            "code_verifier": verifier,
        },
    )
    assert token.ok
