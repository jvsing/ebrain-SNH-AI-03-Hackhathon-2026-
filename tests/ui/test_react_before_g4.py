import re

import pytest
from playwright.sync_api import expect

from .support import seed, write


@pytest.mark.parametrize("width,height", [(1280, 800), (1440, 900)])
def test_preview_signin_keeps_the_notice_and_github_link_in_view(ui_preview_site, ui_page, width, height):
    ui_page.set_viewport_size({"width": width, "height": height})
    ui_page.emulate_media(reduced_motion="reduce")
    response = ui_page.goto(f"{ui_preview_site}/new/")
    assert response and "default-src 'self'" in response.headers["content-security-policy"]
    assert "media-src" not in response.headers["content-security-policy"]
    expect(ui_page.get_by_role("heading", name="Your knowledge. Across every agent.")).to_be_in_viewport()
    expect(
        ui_page.get_by_text(
            "A persistent memory layer for your AI agents, without requiring a separate API key.", exact=True
        )
    ).to_be_in_viewport()
    expect(ui_page.get_by_text("Claude Code and Codex.", exact=False)).to_be_visible()
    notice = ui_page.get_by_role("region", name="Pilot notice")
    for text in ("26 Dec 2026, 08:00 IST", "9 Jan 2027, 08:00 IST", "This build offers no export."):
        expect(notice.get_by_text(text, exact=False)).to_be_in_viewport()

    link = ui_page.get_by_role("link", name="Sign in with GitHub")
    expect(link).to_be_in_viewport()
    expect(link).to_have_attribute("href", "/auth/web/start")
    expect(ui_page.get_by_text(re.compile(r"Google|Apple|email", re.I))).to_have_count(0)
    control = ui_page.get_by_role("button", name="Play video")
    expect(control).to_have_attribute("aria-pressed", "false")
    video = ui_page.locator("video")
    expect(video).to_have_class("media-ready")
    assert video.evaluate("(el) => el.paused && el.muted")
    panels = ui_page.evaluate(
        "() => ['.signin-left', '.signin-media'].map(q => {"
        " const r = document.querySelector(q).getBoundingClientRect();"
        " return [r.x, r.y, r.width, r.height]; })"
    )
    assert panels[0][2] == pytest.approx(panels[1][2])
    assert panels[0][1] == pytest.approx(panels[1][1], abs=1)
    assert panels[0][3] == pytest.approx(panels[1][3], abs=1)
    hero = ui_page.locator(".signin-hero").bounding_box()
    assert hero and hero["y"] + hero["height"] <= panels[0][1] and hero["width"] > panels[0][2] * 1.8
    expect(video).to_have_css("object-fit", "cover")
    expect(ui_page.locator(".signin-poster")).to_have_css("object-fit", "cover")
    video_box, control_box = video.bounding_box(), control.bounding_box()
    assert video_box and control_box
    assert control_box["y"] + control_box["height"] <= video_box["y"] + video_box["height"]
    control.focus()
    control.press("Enter")
    expect(ui_page.get_by_role("button", name="Pause video")).to_have_attribute("aria-pressed", "true")
    ui_page.get_by_role("button", name="Pause video").press("Space")
    expect(control).to_have_attribute("aria-pressed", "false")


def test_video_is_same_origin_seekable_and_loops_only_on_the_signed_out_screen(ui_site, ui_page):
    requests = []
    ui_page.on("request", lambda request: requests.append(request.url) if "signin-hero" in request.url else None)
    ui_page.goto(ui_site)
    expect(ui_page.get_by_role("button", name="Pause video")).to_be_visible()
    media = ui_page.locator("video")
    source = media.evaluate("(el) => el.currentSrc")
    assert re.fullmatch(re.escape(ui_site) + r"/ui-assets/assets/signin-hero-[\w-]{8,}\.mp4", source)
    range_response = ui_page.request.get(source, headers={"Range": "bytes=0-31"})
    assert range_response.status == 206
    assert len(range_response.body()) == 32
    assert media.evaluate("(el) => el.loop && el.duration > 30")
    media.evaluate("(el) => { el.currentTime = el.duration - 0.25; }")
    ui_page.wait_for_function(
        "() => { const el = document.querySelector('video'); return !el.seeking && el.currentTime < 3; }"
    )
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page.locator("video")).to_have_count(0)
    requests.clear()
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    ui_page.reload()
    expect(ui_page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    assert requests == []


def test_media_failure_does_not_prevent_fake_signin_or_snapshot_restoration(ui_preview_site, ui_page):
    # Use the stand-in to create a real synthetic snapshot, then open it signed out.
    preview = f"{ui_preview_site}/new"
    ui_page.goto(preview)
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    seed(ui_page, ui_preview_site, "SYNTHETIC console location is the south wall.", "South wall", subject="console")
    snapshot = write(ui_page, ui_preview_site, "ask", {"question": "console location"})["snapshot_id"]
    ui_page.context.clear_cookies()
    ui_page.route("**/ui-assets/assets/*.mp4", lambda route: route.abort())
    errors = []
    ui_page.on("pageerror", lambda error: errors.append(str(error)))
    ui_page.goto(f"{preview}/?snapshot={snapshot}")
    link = ui_page.get_by_role("link", name="Sign in with GitHub")
    expect(link).to_have_attribute("href", f"/auth/web/start?snapshot={snapshot}")
    expect(ui_page.locator(".signin-media .graph-art")).to_be_visible()
    expect(ui_page.locator("video")).to_have_count(0)
    link.click()
    expect(ui_page).to_have_url(f"{preview}/records/snapshot/{snapshot}")
    expect(ui_page.get_by_text("Question: console location")).to_be_visible()
    assert errors == []


def test_save_data_leaves_the_video_paused(ui_site, ui_page):
    ui_page.add_init_script("Object.defineProperty(navigator, 'connection', { value: { saveData: true } })")
    ui_page.goto(ui_site)
    expect(ui_page.locator("video")).to_have_class("media-ready")
    assert ui_page.locator("video").evaluate("(el) => el.paused && el.currentTime === 0")
    expect(ui_page.get_by_role("button", name="Play video")).to_be_in_viewport()


@pytest.mark.parametrize("os_theme", ["light", "dark"])
def test_light_is_default_and_explicit_dark_persists(signed_in, os_theme):
    signed_in.emulate_media(color_scheme=os_theme)
    signed_in.reload()
    expect(signed_in.get_by_role("heading", name="Home", exact=True)).to_be_visible()
    brand = signed_in.get_by_role("link", name="E-BRAIN", exact=True)
    expect(brand).to_have_attribute("href", "/")
    logo = brand.get_by_role("img", name="E-BRAIN", exact=True)
    expect(logo).to_have_attribute("src", re.compile(r"/assets/ebrain-logo-[\w-]+\.png$"))
    logo.evaluate("img => img.decode()")
    expect(brand).to_have_css("background-color", "rgb(10, 10, 10)")
    assert signed_in.locator(".sidebar").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
    assert signed_in.locator("body").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
    for surface in signed_in.locator(".knowledge, .card.ink").all():
        assert surface.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(10, 10, 10)"
    surface = signed_in.get_by_role("heading", name="See it working with synthetic data").locator("..")
    expect(surface).to_have_css("background-color", "rgb(10, 10, 10)")
    expect(surface).to_have_css("color", "rgb(255, 255, 255)")
    account = signed_in.locator("summary", has_text="Account")
    account.click()
    theme = signed_in.get_by_role("group", name="Theme", exact=True)
    light = theme.get_by_role("button", name="Light", exact=True)
    dark = theme.get_by_role("button", name="Dark", exact=True)
    expect(light).to_have_attribute("aria-pressed", "true")
    dark.click()
    expect(signed_in.locator("html")).to_have_attribute("data-theme", "dark")
    signed_in.reload()
    expect(signed_in.locator("html")).to_have_attribute("data-theme", "dark")
    expect(logo).to_be_visible()
    expect(brand).to_have_css("background-color", "rgb(26, 26, 26)")
    account.click()
    expect(dark).to_have_attribute("aria-pressed", "true")
    light.click()
    expect(signed_in.locator("html")).to_have_attribute("data-theme", "light")
    expect(signed_in.locator(".application")).to_have_css("background-color", "rgb(255, 255, 255)")
    expect(surface).to_have_css("background-color", "rgb(10, 10, 10)")
    expect(surface).to_have_css("color", "rgb(255, 255, 255)")


def test_home_graph_rotates_by_default_and_respects_motion_preferences(signed_in):
    signed_in.emulate_media(reduced_motion="no-preference")
    signed_in.reload()
    canvas = signed_in.locator(".knowledge canvas")
    pause = signed_in.get_by_role("button", name="Pause graph rotation")
    start = signed_in.get_by_role("button", name="Start graph rotation")
    expect(pause).to_be_visible()
    first_frame = canvas.evaluate("el => el.toDataURL()")
    signed_in.wait_for_function(
        "frame => document.querySelector('.knowledge canvas').toDataURL() !== frame", arg=first_frame
    )
    pause.click()
    expect(start).to_be_visible()
    next_frames_match = """el => new Promise(resolve => requestAnimationFrame(() => {
        const frame = el.toDataURL();
        requestAnimationFrame(() => resolve(el.toDataURL() === frame));
    }))"""
    assert canvas.evaluate(next_frames_match)
    start.click()
    expect(pause).to_be_visible()
    signed_in.emulate_media(reduced_motion="reduce")
    expect(start).to_be_visible()
    assert canvas.evaluate(next_frames_match)
    signed_in.reload()
    expect(start).to_be_visible()
    assert canvas.evaluate(next_frames_match)


def test_conflicts_show_the_engine_reason_quotes_and_keyboard_disclosures(ui_site, signed_in):
    left = "SYNTHETIC first witness: the printer is upstairs."
    right = "SYNTHETIC second witness: the printer is downstairs."
    seed(signed_in, ui_site, left, "Upstairs", kind="USER_STATEMENT")
    seed(signed_in, ui_site, right, "Downstairs", kind="USER_STATEMENT", agent="CLAUDE_CODE")
    item = signed_in.request.get(f"{ui_site}/api/v1/conflicts").json()["items"][0]
    requests = []
    signed_in.on(
        "request", lambda request: requests.append(request.url) if "/api/v1/memories/" in request.url else None
    )
    signed_in.goto(f"{ui_site}/activity/conflicts")
    card = signed_in.get_by_role("article", name="SYNTHETIC printer · location")
    for text in ("What happened", "Why it is unresolved", "What happens next", "Upstairs", "Downstairs"):
        expect(card.get_by_text(text, exact=True)).to_be_visible()
    assert card.locator(".answer-list dd").nth(1).text_content() == item["sides"][0]["memory"]["explanation"]
    assert requests == []
    technical = card.locator(":scope > details").filter(has_text="Technical details")
    details = technical.locator("summary")
    code = technical.get_by_text("DISPUTED_EQUAL_STANDING", exact=True).first
    expect(code).to_be_hidden()

    help_button = signed_in.get_by_role("button", name="How it works")
    signed_in.locator("#main-content").focus()
    signed_in.keyboard.press("Tab")
    expect(help_button).to_be_focused()
    help_button.press("Enter")
    expect(help_button).to_have_attribute("aria-expanded", "true")
    expect(signed_in.get_by_text("What results mean")).to_be_visible()
    help_button.press("Space")
    expect(help_button).to_have_attribute("aria-expanded", "false")

    hint = card.get_by_role("button", name="About confidence").first
    hint.focus()
    expect(signed_in.get_by_role("tooltip")).to_be_visible()
    hint.press("Escape")
    expect(signed_in.get_by_role("tooltip")).to_be_hidden()
    quotes = card.locator("summary", has_text="Quotes and sources")
    quotes.first.press("Enter")
    quotes.last.press("Space")
    expect(card.get_by_text(left, exact=True).first).to_be_visible()
    expect(card.get_by_text(right, exact=True).last).to_be_visible()
    assert requests == []
    card.locator("summary", has_text="Timeline").first.click()
    expect(card.get_by_role("heading", name="Recorded versions")).to_be_visible()
    assert len(requests) == 1
    details.press("Enter")
    expect(code).to_be_visible()
    expect(card.get_by_role("button", name=re.compile(r"pick winner|override|resolve", re.I))).to_have_count(0)


def test_preview_explains_added_supported_and_rejected_claims(ui_site, signed_in):
    original = seed(signed_in, ui_site, "SYNTHETIC handbook: the printer is upstairs.", "Upstairs")
    signed_in.goto(f"{ui_site}/activity/sessions/{original['session_id']}")
    signed_in.get_by_role("button", name="Add a memory from a quote in this session").click()
    signed_in.get_by_label("Kind of source").select_option("DOCUMENT")
    signed_in.get_by_label("Source name or reference *", exact=True).fill("SYNTHETIC office survey")
    signed_in.get_by_label("Source text *", exact=True).fill(
        "SYNTHETIC survey: the printer is upstairs and the wall is blue."
    )
    signed_in.get_by_label("Number of claims").fill("2")
    for index, (subject, prop, value) in enumerate(
        (("SYNTHETIC printer", "location", "Upstairs"), ("wall", "color", "Blue")), start=1
    ):
        claim = signed_in.get_by_role("group", name=f"Claim {index}", exact=True)
        claim.get_by_label("Subject *", exact=True).fill(subject)
        claim.get_by_label("Property *", exact=True).fill(prop)
        claim.get_by_label("Value *", exact=True).fill(value)
    preview = signed_in.get_by_role("button", name="Preview (stores nothing)")
    preview.click()
    expect(signed_in.locator(".outcome", has_text="Added")).to_be_visible()
    expect(signed_in.locator(".outcome", has_text="Supported")).to_be_visible()
    signed_in.get_by_role("checkbox", name=re.compile("This text came from E-BRAIN")).check()
    preview.click()
    rejected = signed_in.locator(".decision", has=signed_in.get_by_text("Not accepted", exact=True))
    expect(rejected).to_contain_text("Repeated or echoed text cannot create knowledge on its own.")
    rejected.locator("summary", has_text="Technical details").click()
    expect(rejected.get_by_text("ECHO_WITHOUT_ORIGIN", exact=True)).to_be_visible()
    assert len(signed_in.request.get(f"{ui_site}/api/v1/sessions").json()["items"]) == 1


def test_evidence_explains_relation_direction_using_the_recorded_status(ui_site, signed_in):
    seed(signed_in, ui_site, "SYNTHETIC printer moved upstairs.", "Upstairs", valid_from="2026-02-01T00:00:00Z")
    receipt = seed(
        signed_in,
        ui_site,
        "SYNTHETIC printer moved downstairs.",
        "Downstairs",
        valid_from="2026-10-01T00:00:00Z",
        change_hint="SUPERSEDES",
    )
    memory = receipt["decisions"][0]["memory_id"]
    signed_in.goto(f"{ui_site}/records/memory/{memory}")
    expect(signed_in.get_by_text("This replaces the other record.")).to_be_visible()
    expect(signed_in.get_by_role("link", name="Open related record")).to_be_visible()
    expect(signed_in.get_by_text("Engine action", exact=True)).to_have_count(0)
