"""Import in a real browser: a synthetic export, a stand-in agent, review, save, conflict link and undo."""

import json

from playwright.sync_api import expect

from .conftest import serve_ui

FACT = "We decided the Harbor database is PostgreSQL."
EXPORT = [
    {
        "uuid": "synthetic-harbor",
        "name": "SYNTHETIC Harbor chat",
        "updated_at": "2026-11-01T10:00:00Z",
        "chat_messages": [{"sender": "human", "text": FACT}, {"sender": "assistant", "text": "Noted."}],
    }
]


def test_a_chat_export_becomes_memory_only_after_review_and_can_be_undone(
    ui_browser, ui_database, ui_auth, tls_options, tmp_path
):
    export = tmp_path / "conversations.json"
    export.write_text(json.dumps(EXPORT), encoding="utf-8")
    with serve_ui(ui_database, ui_auth, tls_options, imports=True) as site:
        context = ui_browser.new_context(viewport={"width": 1440, "height": 1000}, ignore_https_errors=True)
        try:
            page = context.new_page()
            page.goto(site)
            page.get_by_role("link", name="Sign in with GitHub").click()
            page.get_by_role("checkbox").check()
            page.get_by_role("button", name="Acknowledge and continue").click()
            expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible(timeout=20_000)
            page.get_by_role("link", name="Import", exact=True).click()
            expect(page.get_by_text("This is a limit of our current free plan", exact=False)).to_be_visible()
            page.get_by_label("Where from?").select_option("CLAUDE_AI")
            page.locator("input[type=file]").set_input_files(export)
            page.get_by_label("Project name for these memories").fill("Harbor")
            page.get_by_role("button", name="Start import").click()
            expect(page.get_by_role("heading", name="Waiting for your agent")).to_be_visible()
            expect(page.get_by_text("Process my pending E-BRAIN import.")).to_be_visible()

            bearer = {"Authorization": f"Bearer {next(iter(ui_auth.access))}"}
            part = page.request.post(f"{site}/api/v1/imports/next-part", headers=bearer).json()
            candidate = {
                "subject": "Harbor",
                "predicate": "database",
                "value": "PostgreSQL",
                "evidence_ref": "p",
                "excerpt": FACT,
            }
            done = page.request.post(
                f"{site}/api/v1/imports/parts/{part['part_id'][4:]}/extraction",
                headers=bearer,
                data={"candidates": [candidate]},
            )
            assert done.ok, done.status

            expect(page.get_by_role("heading", name="Review before saving")).to_be_visible(timeout=20_000)
            expect(page.get_by_text(FACT, exact=True)).to_be_visible()
            expect(page.get_by_role("meter", name="Your free space used").first).to_be_visible()
            assert page.request.get(f"{site}/api/v1/memories", headers=bearer).json()["items"] == []
            page.get_by_role("link", name="Home", exact=True).click()
            expect(page.get_by_text("1 import is waiting for your review.", exact=False)).to_be_visible()
            page.get_by_role("link", name="Open Import").click()
            page.get_by_role("button", name="Save to memory").click()
            expect(page.get_by_role("button", name="Undo import conversations.json")).to_be_visible(timeout=20_000)
            saved = page.request.get(f"{site}/api/v1/memories", headers=bearer).json()["items"]
            assert [item["value"] for item in saved] == ["PostgreSQL"]
            page.get_by_role("button", name="Undo import conversations.json").click()
            page.get_by_role("button", name="Forget it").click()
            expect(page.get_by_text("Undone", exact=True)).to_be_visible(timeout=20_000)
            assert page.request.get(f"{site}/api/v1/memories", headers=bearer).json()["items"] == []
        finally:
            context.close()
