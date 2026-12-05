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


@pytest.mark.parametrize("theme,width", [("light", 1440), ("dark", 1024)])
def test_desktop_pages_have_no_serious_axe_violations(ui_site, ui_page, theme, width):
    ui_page.emulate_media(color_scheme=theme)
    ui_page.set_viewport_size({"width": width, "height": 950})
    ui_page.goto(ui_site)
    expect(ui_page.get_by_role("link", name="Sign in with GitHub")).to_be_visible()
    check_axe(ui_page)
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page.get_by_role("heading", name="E-BRAIN pilot notice")).to_be_visible()
    check_axe(ui_page)
    ui_page.get_by_role("checkbox").check()
    ui_page.get_by_role("button", name="Acknowledge and continue").click()
    expect(ui_page.get_by_role("heading", name="Home")).to_be_visible()
    seeded = seed(ui_page, ui_site, "SYNTHETIC the printer is near the demo desk", "Demo desk")
    memory = seeded["decisions"][0]["memory_id"]
    snapshot = write(ui_page, ui_site, "ask", {"question": "printer location"})["snapshot_id"]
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
            assert background == ("rgb(0, 0, 0)" if theme == "light" else "rgb(255, 255, 255)")
        if path == "/mesh":
            expect(ui_page.get_by_role("searchbox", name="Find in your memory")).to_be_visible()
        check_axe(ui_page)
    ui_page.goto(f"{ui_site}/activity/sessions/{seeded['session_id']}")
    ui_page.get_by_role("button", name="Add a memory from a quote in this session").click()
    expect(ui_page.get_by_role("heading", name="Add Memory", exact=True)).to_be_visible()
    check_axe(ui_page)
