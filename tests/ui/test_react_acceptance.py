import re
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from playwright.sync_api import expect

from ebrain.web.logic import IST

from .support import seed


def test_ui_shows_quarantine_temporary_override_and_dependency_review(ui_site, signed_in):
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC signed report names North",
        "North",
        kind="DOCUMENT",
        subject="router",
        predicate="region",
    )
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC weak observation names West",
        "West",
        kind="AGENT_OBSERVATION",
        subject="router",
        predicate="region",
    )
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC configured normal retention is 25 days",
        "25 days",
        subject="retention",
        predicate="window",
    )
    today = datetime.now(UTC)
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC temporary retention is seven days",
        "7 days",
        subject="retention",
        predicate="window",
        temporal_kind="OVERRIDE",
        valid_from=(today - timedelta(days=1)).isoformat(),
        valid_to=(today + timedelta(days=2)).isoformat(),
    )
    seed(signed_in, ui_site, "SYNTHETIC database was Alder", "Alder", subject="ledger", predicate="database")
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC export uses the Alder adapter",
        "Alder adapter",
        subject="export",
        predicate="adapter",
        depends_on=[{"subject": "ledger", "predicate": "database"}],
    )
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC database migrated to Fern",
        "Fern",
        subject="ledger",
        predicate="database",
        change_hint="SUPERSEDES",
    )
    signed_in.goto(f"{ui_site}/activity/conflicts")
    expect(signed_in.get_by_role("link", name=re.compile("^Quarantined.*1 to solve"))).to_be_visible()
    signed_in.get_by_role("link", name=re.compile("^Needs review.*1 to solve")).click()
    expect(signed_in.get_by_text("Alder adapter", exact=True)).to_be_visible()
    signed_in.goto(f"{ui_site}/activity/history")
    record = signed_in.get_by_role("article").filter(has_text="7 days")
    record.locator("summary", has_text="Details").click()
    expect(record.get_by_role("definition").filter(has_text="Override").first).to_be_visible()
    expect(signed_in.get_by_text("7 days", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("25 days", exact=True)).to_have_count(0)
    # The page reads a date as 00:00 IST, so the date is counted there: a UTC date can still fall inside the override.
    after_override = (today.astimezone(IST) + timedelta(days=3)).date().isoformat()
    signed_in.locator("summary", has_text="Look at a past time").click()
    signed_in.get_by_label("Valid at: date (empty = current)").fill(after_override)
    expect(signed_in.get_by_text("25 days", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("7 days", exact=True)).to_have_count(0)


@pytest.mark.parametrize(
    "response,wording",
    [
        (404, "Not available yet."),
        (503, "The service cannot do this right now."),
        (500, "Something went wrong on the server."),
        (200, "The server answered in an unexpected form"),
    ],
)
def test_missing_failed_or_malformed_reads_have_a_safe_reason_and_retry(ui_site, signed_in, response, wording):
    path = "**/api/v1/conflicts"
    malformed = {"items": [{"memory_id": "SYNTHETIC invalid format"}]}
    signed_in.route(path, lambda route: route.fulfill(status=response, json=malformed if response == 200 else {}))
    signed_in.goto(f"{ui_site}/activity/conflicts")
    expect(signed_in.get_by_role("alert")).to_contain_text(wording)
    expect(signed_in.get_by_text("No conflicts or held claims are listed.")).to_have_count(0)
    signed_in.unroute(path)
    signed_in.get_by_role("button", name="Retry").click()
    expect(signed_in.get_by_text("No conflicts or held claims are listed.")).to_be_visible()


def test_csrf_rejection_refreshes_the_session_and_never_repeats_the_write(ui_site, signed_in):
    affected = []
    signed_in.route(
        "**/api/v1/demo/load",
        lambda route: (
            affected.append(route.request.method),
            route.continue_(headers={**route.request.headers, "x-csrf-token": "synthetic-invalid-csrf"}),
        ),
    )
    signed_in.get_by_role("checkbox", name="I understand this data is synthetic").check()
    signed_in.get_by_role("button", name="Load demonstration data").click()
    expect(signed_in.get_by_role("alert")).to_contain_text("E-BRAIN checked your session again")
    assert affected == ["POST"]
    assert signed_in.request.get(f"{ui_site}/api/v1/sessions").json()["items"] == []


def test_forget_cancel_has_no_effect_and_confirm_returns_a_receipt(ui_site, signed_in):
    added = seed(signed_in, ui_site, "SYNTHETIC discardable violet record", "Violet")
    memory = added["decisions"][0]["memory_id"]
    url = f"{ui_site}/records/memory/{memory}"
    signed_in.goto(url)
    forget = signed_in.get_by_role("button", name="Forget this memory…")
    forget.click()
    expect(signed_in.get_by_role("dialog")).to_contain_text("Nothing has been removed yet.")
    signed_in.get_by_role("button", name="Cancel").click()
    expect(signed_in.get_by_role("dialog")).to_have_count(0)
    expect(signed_in.get_by_text("Violet", exact=True)).to_be_visible()
    forget.click()
    confirm = signed_in.get_by_role("button", name="Forget permanently (irreversible)")
    expect(confirm).to_be_disabled()
    signed_in.get_by_role("checkbox", name="I understand this cannot be undone").check()
    attempts = []
    signed_in.on(
        "request", lambda request: attempts.append(request.method) if request.url.endswith("/forget/confirm") else None
    )
    confirm.dblclick()
    expect(signed_in.get_by_text("Forgotten.", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("Unavailable.", exact=True)).to_be_visible()
    expect(signed_in.get_by_text("Violet", exact=True)).to_have_count(0)
    assert attempts == ["POST"]


def test_home_caps_real_records_at_five_and_keeps_both_cards_locked(ui_site, signed_in):
    for number in range(6):
        seed(signed_in, ui_site, f"SYNTHETIC numbered example {number}.", str(number), subject=f"Example {number}")
    signed_in.goto(ui_site)
    expect(signed_in.get_by_role("heading", name="Recent memories")).to_be_visible()
    expect(signed_in.get_by_role("link", name="Open record →")).to_have_count(5)
    expect(signed_in.get_by_role("link", name="Open source →")).to_have_count(5)
    expect(signed_in.get_by_text("Coming soon on the website")).to_have_count(2)
    expect(signed_in.get_by_role("navigation", name="Main navigation").get_by_text("Add Memory")).to_have_count(0)


def test_source_context_opens_add_and_missing_submit_operation_is_explained(ui_site, signed_in):
    added = seed(signed_in, ui_site, "SYNTHETIC source only", project="context-project")
    signed_in.goto(f"{ui_site}/activity/sessions/{added['session_id']}")
    signed_in.get_by_role("button", name="Add a memory from a quote in this session").click()
    expect(signed_in.get_by_label("Project label", exact=True)).to_have_value("context-project")
    signed_in.get_by_label("Source name or reference *", exact=True).fill("SYNTHETIC reference")
    signed_in.get_by_label("Source text *", exact=True).fill("SYNTHETIC source drafted")
    signed_in.get_by_role("spinbutton", name="Number of claims").fill("0")
    signed_in.route("**/api/v1/submissions", lambda route: route.fulfill(status=404, json={"detail": "Not Found"}))
    signed_in.get_by_role("button", name="Save to memory").click()
    expect(signed_in.get_by_role("alert")).to_contain_text("Not available yet.")
    expect(signed_in.get_by_role("heading", name="Last saved submission")).to_have_count(0)


def test_direct_unknown_routes_and_foreign_record_shapes_remain_unavailable(ui_site, signed_in):
    for record in (str(uuid4()), "not-a-record"):
        signed_in.goto(f"{ui_site}/records/memory/{record}")
        expect(signed_in.get_by_text("Unavailable.", exact=True)).to_be_visible()
    signed_in.goto(f"{ui_site}/ask")
    expect(signed_in.get_by_role("heading", name="Page not found")).to_be_visible()
