from uuid import uuid4

from playwright.sync_api import expect

from .support import seed, write

LITERAL = "SYNTHETIC <b data-test-inert>the printer is upstairs</b>"


def test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id(ui_site, ui_page):
    missing = uuid4()
    ui_page.goto(f"{ui_site}/?snapshot={missing}")
    expect(ui_page.get_by_role("link", name="Sign in with GitHub")).to_have_attribute(
        "href", f"/auth/web/start?snapshot={missing}"
    )
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page).to_have_url(f"{ui_site}/records/snapshot/{missing}")
    expect(ui_page.get_by_role("navigation")).to_have_count(0)
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_text("Unavailable.", exact=True)).to_be_visible()

    receipt = seed(ui_page, ui_site, LITERAL, "Upstairs")
    memory = receipt["decisions"][0]["memory_id"]
    ui_page.goto(f"{ui_site}/?memory={memory}")
    expect(ui_page).to_have_url(f"{ui_site}/records/memory/{memory}")
    expect(ui_page.get_by_text(LITERAL, exact=True)).to_be_visible()
    expect(ui_page.locator("[data-test-inert]")).to_have_count(0)
    ui_page.get_by_role("link", name="Close this record").click()
    ui_page.get_by_role("textbox", name="Evidence link or ID").fill(f"https://example.invalid/?memory={memory}")
    ui_page.get_by_role("button", name="Open", exact=True).click()
    expect(ui_page).to_have_url(f"{ui_site}/records/memory/{memory}")
    ui_page.get_by_role("link", name="Open source session").click()
    expect(ui_page.get_by_text(LITERAL, exact=True)).to_be_visible()
    expect(ui_page.locator("[data-test-inert]")).to_have_count(0)
    expect(ui_page.get_by_text("Redacted secrets: 0", exact=False)).to_be_visible()


def test_history_uses_both_ist_clocks_and_separates_recorded_versions(ui_site, signed_in):
    seed(signed_in, ui_site, "SYNTHETIC: printer moved upstairs.", "Upstairs", valid_from="2026-02-01T00:00:00Z")
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC: printer moved downstairs.",
        "Downstairs",
        valid_from="2026-10-01T00:00:00Z",
        change_hint="SUPERSEDES",
    )
    signed_in.goto(f"{ui_site}/activity/history")
    expect(signed_in.get_by_text("Downstairs", exact=True)).to_be_visible()
    signed_in.locator("summary", has_text="Look at a past time").click()
    signed_in.get_by_label("Known at: time, IST (empty = 00:00)").fill("18:00")
    expect(signed_in.get_by_text("Known at: a time without a date is ignored.")).to_be_visible()
    signed_in.get_by_label("Valid at: date (empty = current)").fill("2026-06-01")
    expect(signed_in.get_by_text("Historical view · read-only.", exact=False)).to_be_visible()
    expect(signed_in.get_by_text("Upstairs", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("● Accepted · current", exact=True)).to_have_count(0)
    expect(signed_in.get_by_text("Showing: valid at 01 Jun 2026, 00:00 IST", exact=False)).to_be_visible()
    signed_in.get_by_role("button", name="Show recorded versions").first.click()
    expect(signed_in.get_by_role("heading", name="Recorded versions")).to_be_visible()
    signed_in.get_by_role("button", name="Reset to current").click()
    expect(signed_in.get_by_role("heading", name="Recorded versions")).to_have_count(0)
    expect(signed_in.get_by_text("Downstairs", exact=True)).to_be_visible()


def test_conflict_shows_both_sides_and_contextual_add_reuses_key_after_a_lost_response(ui_site, signed_in):
    left = "SYNTHETIC one witness: the printer is upstairs."
    right = "SYNTHETIC second witness: the printer is downstairs."
    seed(signed_in, ui_site, left, "Upstairs", kind="USER_STATEMENT", scope={"building": "north"})
    seed(
        signed_in, ui_site, right, "Downstairs", kind="USER_STATEMENT", agent="CLAUDE_CODE", scope={"building": "north"}
    )
    signed_in.goto(f"{ui_site}/activity/conflicts")
    expect(signed_in.get_by_text("◐ Disputed", exact=True)).to_be_visible()
    for disclosure in signed_in.locator("summary", has_text="Quotes and sources").all():
        disclosure.click()
    expect(signed_in.get_by_text(left, exact=True).first).to_be_visible()
    expect(signed_in.get_by_text(right, exact=True).first).to_be_visible()
    expect(signed_in.get_by_role("button", name="Pick winner")).to_have_count(0)
    signed_in.get_by_role("button", name="Add evidence about this").click()
    expect(signed_in.get_by_label("Subject *", exact=True)).to_have_value("SYNTHETIC printer")
    expect(signed_in.get_by_label("Scope, one key=value per line (optional)")).to_have_value("building=north")
    signed_in.get_by_role("button", name="Save to memory").click()
    expect(signed_in.get_by_role("alert")).to_contain_text("Nothing was sent")

    source = "SYNTHETIC signed facilities record: the printer is downstairs."
    signed_in.get_by_label("Kind of source").select_option("DOCUMENT")
    signed_in.get_by_label("Source name or reference *", exact=True).fill("SYNTHETIC facilities record")
    signed_in.get_by_label("Source text *", exact=True).fill(source)
    signed_in.get_by_label("Value *", exact=True).fill("Downstairs")
    signed_in.get_by_role("button", name="Preview (stores nothing)").click()
    expect(signed_in.get_by_role("heading", name="Preview: nothing has been stored")).to_be_visible()
    assert len(signed_in.request.get(f"{ui_site}/api/v1/sessions").json()["items"]) == 2

    keys = []

    def lose_first_save(route):
        keys.append(route.request.post_data_json["idempotency_key"])
        if len(keys) == 1:
            response = route.fetch()
            assert response.ok
            route.abort()
        else:
            route.continue_()

    signed_in.route("**/api/v1/submissions", lose_first_save)
    save = signed_in.get_by_role("button", name="Save to memory")
    save.click()
    expect(signed_in.get_by_role("alert")).to_contain_text("The outcome is unknown.")
    save.click()
    expect(signed_in.get_by_role("heading", name="Last saved submission")).to_be_visible()
    expect(save).to_be_disabled()
    keys_match = len(keys) == 2 and keys[0] == keys[1]
    assert keys_match
    assert len(signed_in.request.get(f"{ui_site}/api/v1/sessions").json()["items"]) == 3
    signed_in.reload()
    expect(signed_in.get_by_text("Open a conflict or a stored session", exact=False)).to_be_visible()


def test_forget_consumes_preview_and_clears_every_tab_after_a_lost_response(ui_site, signed_in):
    receipt = seed(signed_in, ui_site, LITERAL, "Upstairs")
    memory = receipt["decisions"][0]["memory_id"]
    record = f"{ui_site}/records/memory/{memory}"
    signed_in.goto(record)
    other = signed_in.context.new_page()
    other.goto(record)
    expect(other.get_by_text(LITERAL, exact=True)).to_be_visible()
    signed_in.bring_to_front()
    signed_in.get_by_role("button", name="Forget this memory…").click()
    confirm = signed_in.get_by_role("button", name="Forget permanently (irreversible)")
    expect(confirm).to_be_disabled()
    signed_in.get_by_role("checkbox", name="I understand this cannot be undone").check()
    seed(signed_in, ui_site, "SYNTHETIC intervening session.")
    confirm.click()
    expect(signed_in.get_by_role("alert")).to_contain_text("The workspace changed.")
    expect(confirm).to_have_count(0)
    signed_in.get_by_role("button", name="Prepare a new preview").click()
    signed_in.get_by_role("checkbox", name="I understand this cannot be undone").check()
    confirmations = []

    def lose_confirmation(route):
        confirmations.append(route.request.method)
        assert route.fetch().ok
        route.abort()

    signed_in.route("**/api/v1/forget/confirm", lose_confirmation)
    confirm.click()
    expect(signed_in.get_by_role("alert")).to_contain_text("The outcome is unknown.")
    expect(signed_in.get_by_text("Forgotten.", exact=True)).to_have_count(0)
    expect(other.get_by_text("Unavailable.", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("Unavailable.", exact=True)).to_be_visible()
    assert confirmations == ["POST"]
    for page in (signed_in, other):
        expect(page.get_by_text(LITERAL, exact=True)).to_have_count(0)


def test_answer_snapshot_shows_the_source_and_both_clocks(ui_site, signed_in):
    seed(signed_in, ui_site, LITERAL, "Upstairs")
    result = write(signed_in, ui_site, "ask", {"question": "printer location"})
    signed_in.goto(f"{ui_site}/?snapshot={result['snapshot_id']}")
    expect(signed_in.get_by_role("heading", name="Evidence for an answer, as answered")).to_be_visible()
    expect(signed_in.get_by_role("heading", name="Supporting", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("Question: printer location")).to_be_visible()
    expect(signed_in.get_by_text(LITERAL, exact=True)).to_be_visible()
    expect(signed_in.locator("[data-test-inert]")).to_have_count(0)
