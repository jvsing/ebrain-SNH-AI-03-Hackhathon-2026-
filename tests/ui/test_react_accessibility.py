from pathlib import Path

import pytest
from playwright.sync_api import expect

from .support import seed, write

AXE = Path(__file__).resolve().parents[2] / "frontend" / "node_modules" / "axe-core" / "axe.min.js"


def check_axe(page):
    page.evaluate(AXE.read_text(encoding="utf-8"))
    violations = page.evaluate("""async () => {
        const result = await axe.run();
        return result.violations.filter(item => ['serious', 'critical'].includes(item.impact))
            .map(item => ({ id: item.id, nodes: item.nodes.map(node => ({
                target: node.target, contrast: node.any[0]?.data?.contrastRatio,
            })) }));
    }""")
    assert violations == []


@pytest.mark.parametrize("theme,width", [("light", 1440), ("dark", 1280)])
def test_desktop_pages_have_no_serious_axe_violations(ui_site, ui_page, theme, width):
    ui_page.emulate_media(color_scheme="dark" if theme == "light" else "light", reduced_motion="reduce")
    ui_page.set_viewport_size({"width": width, "height": 900 if width == 1440 else 800})
    ui_page.goto(ui_site)
    expect(ui_page.get_by_role("link", name="Sign in with GitHub")).to_be_visible()
    check_axe(ui_page)
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page.get_by_role("heading", name="E-BRAIN pilot notice")).to_be_visible()
    check_axe(ui_page)
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_role("heading", name="Home")).to_be_visible()
    if theme == "dark":
        ui_page.locator("summary", has_text="Account").click()
        ui_page.get_by_role("group", name="Theme").get_by_role("button", name="Dark", exact=True).click()
        ui_page.locator("summary", has_text="Account").click()
    seeded = seed(ui_page, ui_site, "SYNTHETIC the printer is near the demo desk", "Demo desk")
    memory = seeded["decisions"][0]["memory_id"]
    snapshot = write(ui_page, ui_site, "ask", {"question": "printer location"})["snapshot_id"]
    seed(ui_page, ui_site, "SYNTHETIC the label is blue", "Blue", subject="label", kind="USER_STATEMENT")
    seed(ui_page, ui_site, "SYNTHETIC the label is red", "Red", subject="label", kind="USER_STATEMENT")
    routes = {
        "/": "Recent memories",
        "/mesh": "Memory Mesh",
        "/connect": "Connect your AI agents",
        "/activity/sessions": "Sources and sessions",
        f"/activity/sessions/{seeded['session_id']}": "Original evidence",
        "/activity/conflicts": "Conflicts",
        "/activity/history": "History",
        "/records": "Evidence",
        f"/records/memory/{memory}": "Memory record",
        f"/records/snapshot/{snapshot}": "Evidence for an answer, as answered",
        "/coming-soon": "Coming soon",
        "/compatibility": "Compatibility",
    }
    for path, heading in routes.items():
        ui_page.goto(ui_site + path)
        expect(ui_page.get_by_role("heading", name=heading, exact=True)).to_be_visible(timeout=15_000)
        if path == "/":
            background = ui_page.locator(".knowledge").evaluate("el => getComputedStyle(el).backgroundColor")
            assert background == ("rgb(10, 10, 10)" if theme == "light" else "rgb(26, 26, 26)")
        if path == "/mesh":
            expect(ui_page.get_by_role("searchbox", name="Find in your memory")).to_be_visible()
        if path == "/activity/conflicts":
            ui_page.locator("summary", has_text="Quotes and sources").first.click()
            ui_page.locator("summary", has_text="Source details").first.click()
        check_axe(ui_page)
    ui_page.goto(f"{ui_site}/activity/sessions/{seeded['session_id']}")
    ui_page.get_by_role("button", name="Add a memory from a quote in this session").click()
    expect(ui_page.get_by_role("heading", name="Add Memory", exact=True)).to_be_visible()
    check_axe(ui_page)
