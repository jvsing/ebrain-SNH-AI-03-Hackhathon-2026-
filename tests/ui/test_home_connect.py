from playwright.sync_api import expect


def test_home_starts_with_setup_and_loads_demo_only_with_consent(ui_site, signed_in):
    expect(signed_in.get_by_role("heading", name="Get started")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Recent memories")).to_have_count(0)
    expect(signed_in.get_by_role("heading", name="Add Memory")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Ask Memory")).to_be_visible()
    assert not signed_in.request.get(f"{ui_site}/api/v1/sessions").json()["items"]
    load = signed_in.get_by_role("button", name="Load demonstration data")
    expect(load).to_be_disabled()
    signed_in.get_by_role("checkbox", name="I understand this data is synthetic").check()
    load.click()
    expect(signed_in.get_by_text("The server processed the synthetic dataset.")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Get started")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Recent sessions")).to_have_count(0)


def test_connect_selects_safe_commands_downloads_and_reports_only_received(ui_site, signed_in):
    signed_in.get_by_role("link", name="Connect", exact=True).click()
    expect(signed_in.get_by_role("heading", name="Connect your AI agents")).to_be_visible()
    signed_in.get_by_role("radio", name="Windows").check()
    expect(signed_in.get_by_text(f"irm {ui_site}/connect.ps1 | iex", exact=True)).to_be_visible()
    signed_in.get_by_role("radio", name="Restore my previous knowledge").check()
    select = signed_in.get_by_role("combobox", name="How far back?")
    expect(select).to_have_value("14")
    for days in (7, 14, 30, 50):
        select.select_option(str(days))
        expect(
            signed_in.get_by_text(f"$env:EBRAIN_HISTORY_DAYS={days}; irm {ui_site}/connect.ps1 | iex", exact=True)
        ).to_be_visible()
    select.select_option("custom")
    signed_in.get_by_role("spinbutton", name="Days").fill("0")
    expect(signed_in.get_by_role("button", name="Copy installer command")).to_have_count(0)
    signed_in.get_by_role("spinbutton", name="Days").fill("19")
    signed_in.get_by_role("radio", name="macOS or Linux").check()
    expect(
        signed_in.get_by_text(f"curl -fsSL {ui_site}/connect.sh | EBRAIN_HISTORY_DAYS=19 sh", exact=True)
    ).to_be_visible()
    expect(signed_in.get_by_role("switch")).to_have_count(0)
    signed_in.locator("summary", has_text="Install by hand instead").click()
    with signed_in.expect_download() as downloading:
        signed_in.get_by_role("link", name="Download the command-line tool").click()
    wheel = downloading.value
    expected = signed_in.request.get(f"{ui_site}/download/{wheel.suggested_filename}").body()
    assert wheel.path().read_bytes() == expected

    expect(signed_in.get_by_text("Waiting for the first thing from Claude Code…")).to_be_visible()
    csrf = signed_in.request.get(f"{ui_site}/api/v1/session").json()["csrf_token"]
    response = signed_in.request.post(
        f"{ui_site}/api/v1/submissions",
        headers={"Origin": ui_site, "X-CSRF-Token": csrf},
        data={
            "session": {
                "agent_kind": "CLAUDE_CODE",
                "external_session_id": "synthetic-connect-test",
                "project": "synthetic",
            },
            "evidence": [
                {"ref": "e", "source_kind": "LOG", "source_label": "SYNTHETIC", "content": "SYNTHETIC agent receipt."}
            ],
            "idempotency_key": "synthetic-connect-test-001",
        },
    )
    assert response.ok
    expect(signed_in.get_by_text("Claude Code: ✓ Received just now", exact=True)).to_be_visible(timeout=8000)
    signed_in.get_by_role("link", name="Home", exact=True).click()
    expect(signed_in.get_by_role("heading", name="Recent sessions")).to_be_visible()
    expect(signed_in.get_by_text("No conflicts are listed.")).to_be_visible()


def test_home_failed_read_shows_retry_without_empty_state(signed_in):
    signed_in.route("**/api/v1/conflicts", lambda route: route.abort())
    signed_in.reload()
    expect(signed_in.get_by_role("alert").get_by_role("button", name="Retry")).to_be_visible()
    expect(signed_in.get_by_text("No conflicts are listed.")).to_have_count(0)
    expect(signed_in.get_by_role("heading", name="Get started")).to_have_count(0)
    signed_in.unroute("**/api/v1/conflicts")
    signed_in.get_by_role("button", name="Retry").click()
    expect(signed_in.get_by_role("heading", name="Get started")).to_be_visible()


def test_shell_keyboard_navigation_and_accurate_compatibility(signed_in):
    signed_in.keyboard.press("Tab")
    expect(signed_in.get_by_role("link", name="Skip to content")).to_be_focused()
    signed_in.keyboard.press("Enter")
    expect(signed_in.get_by_role("main")).to_be_focused()
    signed_in.get_by_role("link", name="Coming soon", exact=True).click()
    expect(signed_in.get_by_role("heading", name="Coming soon")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Automatic session capture")).to_have_count(0)
    signed_in.get_by_role("link", name="Compatibility", exact=True).click()
    expect(signed_in.get_by_role("table", name="Platform verification")).to_be_visible()
    signed_in.set_viewport_size({"width": 1023, "height": 900})
    expect(
        signed_in.get_by_text("E-BRAIN is designed for desktop. Phones and tablets are not supported.")
    ).to_be_visible()


def test_connect_keeps_an_unavailable_package_unoffered(signed_in):
    signed_in.route("**/download/*.whl", lambda route: route.fulfill(status=503, body="Unavailable"))
    signed_in.get_by_role("link", name="Connect", exact=True).click()
    signed_in.locator("summary", has_text="Install by hand instead").click()
    expect(signed_in.get_by_role("alert")).to_contain_text("The download is not available on this server.")
    expect(signed_in.get_by_role("link", name="Download the command-line tool")).to_have_count(0)
