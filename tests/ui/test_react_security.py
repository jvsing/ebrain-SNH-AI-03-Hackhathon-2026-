from uuid import uuid4

import pytest
from playwright.sync_api import expect

from .support import seed, write

PRIVATE = "SYNTHETIC private sentinel cobaltarbor <b data-ebrain-inert>literal</b>"


def sign_in(page, origin, path="/"):
    page.goto(origin + path)
    page.get_by_role("link", name="Sign in with GitHub").click()
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Acknowledge and continue").click()


def test_signed_out_routes_and_notice_never_fetch_private_records(ui_site, ui_page):
    urls = []
    ui_page.on("request", lambda request: urls.append(request.url))
    ui_page.goto(f"{ui_site}/activity/history")
    expect(ui_page.get_by_role("heading", name="Your knowledge. Across every agent.")).to_be_visible()
    expect(ui_page.get_by_role("region", name="Pilot notice")).to_be_visible()
    expect(ui_page.get_by_role("navigation")).to_have_count(0)
    assert not [url for url in urls if "/api/v1/" in url and not url.endswith("/api/v1/session")]
    assert all(url.startswith(ui_site) for url in urls)
    assert ui_page.request.get(f"{ui_site}/api/v1/memories").status == 401
    ui_page.route("**/api/v1/notice", lambda route: route.fulfill(status=404, json={"detail": "Not Found"}))
    ui_page.get_by_role("link", name="Sign in with GitHub").click()
    expect(ui_page.get_by_role("alert")).to_contain_text("Not available yet.")
    expect(ui_page.get_by_role("navigation")).to_have_count(0)
    expect(ui_page.get_by_role("checkbox")).to_have_count(0)


@pytest.mark.parametrize(
    "error,text",
    [
        ("failed", "Sign-in failed."),
        ("not-eligible", "This account cannot use the pilot."),
        ("unavailable", "Sign-in is unavailable right now."),
    ],
)
def test_sign_in_uses_fixed_failure_copy(ui_site, ui_page, error, text):
    ui_page.goto(f"{ui_site}/sign-in?error={error}")
    expect(ui_page.get_by_role("alert")).to_contain_text(text)
    expect(ui_page.get_by_role("navigation")).to_have_count(0)


def test_unconfirmed_session_hides_everything_and_retry_recovers(ui_auth, ui_site, signed_in):
    seed(signed_in, ui_site, PRIVATE, PRIVATE)
    signed_in.reload()
    expect(signed_in.get_by_text(PRIVATE, exact=False)).to_be_visible()
    ui_auth.fail_with = "network"
    signed_in.locator("summary", has_text="Account").click()
    signed_in.get_by_role("button", name="Check session again").click()
    expect(signed_in.get_by_role("alert")).to_contain_text("Your session could not be confirmed.")
    expect(signed_in.get_by_text(PRIVATE, exact=False)).to_have_count(0)
    expect(signed_in.get_by_role("navigation")).to_have_count(0)
    ui_auth.fail_with = None
    signed_in.get_by_role("button", name="Retry").click()
    expect(signed_in.get_by_text(PRIVATE, exact=False)).to_be_visible()
    ui_auth.access.clear()
    signed_in.get_by_role("link", name="Mesh", exact=True).click()
    expect(signed_in.get_by_role("link", name="Sign in with GitHub")).to_be_visible()
    expect(signed_in.get_by_text(PRIVATE, exact=False)).to_have_count(0)


@pytest.mark.parametrize("scope,confirmed", [("local", True), ("local", False), ("global", True), ("global", False)])
def test_signout_clears_private_routes_back_and_other_tabs(ui_auth, ui_site, signed_in, scope, confirmed, caplog):
    added = seed(signed_in, ui_site, PRIVATE, "Synthetic location")
    memory = added["decisions"][0]["memory_id"]
    record = f"{ui_site}/records/memory/{memory}"
    signed_in.goto(record)
    expect(signed_in.get_by_text(PRIVATE, exact=True)).to_be_visible()
    other = signed_in.context.new_page()
    other.goto(record)
    expect(other.get_by_text(PRIVATE, exact=True)).to_be_visible()
    cookies = signed_in.context.cookies()
    opaque = next(cookie["value"] for cookie in cookies if cookie["name"] == "__Host-ebsid")
    provider_token = next(iter(ui_auth.access))
    response_body = signed_in.request.get(f"{ui_site}/api/v1/session").text()
    leaked_in_response = opaque in response_body or provider_token in response_body
    assert not leaked_in_response
    ui_auth.revoke_on_logout = confirmed
    signed_in.locator("summary", has_text="Account").click()
    if scope == "global":
        signed_in.get_by_role("button", name="Sign out everywhere", exact=True).click()
        dialog = signed_in.get_by_role("dialog")
        expect(dialog).to_contain_text("This signs out every browser and every connected agent.")
        dialog.get_by_role("button", name="Sign out everywhere").click()
        wording = "Signed out everywhere." if confirmed else "connected agents may still be signed in."
    else:
        signed_in.get_by_role("button", name="Sign out", exact=True).click()
        wording = "Signed out." if confirmed else "The sign-out could not be confirmed"
    expect(signed_in.get_by_text(wording, exact=False)).to_be_visible()
    signed_in.go_back()
    for page in (signed_in, other):
        expect(page.get_by_role("link", name="Sign in with GitHub")).to_be_visible()
        expect(page.get_by_text(PRIVATE, exact=True)).to_have_count(0)
        storage_empty = page.evaluate(
            "[localStorage.length, sessionStorage.length, document.cookie.length].every(n => n === 0)"
        )
        assert storage_empty
        leaked = provider_token in page.content() or opaque in page.content() or "code=dev" in page.url
        assert not leaked
    leaked_to_logs = provider_token in caplog.text or opaque in caplog.text or "code=dev" in caplog.text
    assert not leaked_to_logs


def test_two_accounts_see_identical_unknown_and_foreign_records_and_forget_failures(ui_site, ui_browser, signed_in):
    first = seed(signed_in, ui_site, PRIVATE, "Secret synthetic value", title=PRIVATE)
    memory_id = first["decisions"][0]["memory_id"]
    snapshot_id = write(signed_in, ui_site, "ask", {"question": "printer location"})["snapshot_id"]
    origin = f"{ui_site}/api/v1"
    first_detail = signed_in.request.get(f"{origin}/sessions/{first['session_id']}").json()
    evidence_id = first_detail["evidence"][0]["evidence_id"]
    via_second = ui_browser.new_context(extra_http_headers={"X-EBrain-Test-Account": "secondary"})
    try:
        other = via_second.new_page()
        sign_in(other, ui_site)
        expect(other.get_by_role("heading", name="Home")).to_be_visible()
        expect(other.get_by_role("heading", name="Get started")).to_be_visible()
        for path in (
            "/mesh",
            "/activity/history",
            "/activity/sessions",
            "/activity/conflicts",
            "/connect",
            "/records",
            "/add",
        ):
            other.goto(ui_site + path)
            expect(other.get_by_role("main")).to_be_visible()
            expect(other.get_by_text(PRIVATE, exact=False)).to_have_count(0)
        for path, api_path, foreign in (
            ("/records/memory", "memories", memory_id),
            ("/records/snapshot", "evidence", snapshot_id),
            ("/activity/sessions", "sessions", first["session_id"]),
        ):
            pages = []
            responses = []
            for target in (foreign, str(uuid4())):
                other.goto(f"{ui_site}{path}/{target}")
                expect(other.get_by_text("Unavailable.", exact=True)).to_be_visible()
                pages.append(other.get_by_role("main").inner_text())
                answer = other.request.get(f"{origin}/{api_path}/{target}")
                responses.append(
                    (answer.status, {key: value for key, value in answer.json().items() if key != "request_id"})
                )
            assert pages[0] == pages[1] and responses[0] == responses[1]
        for path in ("memories", "sessions", "conflicts", "context", "graph", "agents/status"):
            data = other.request.get(f"{origin}/{path}").json()
            if path == "agents/status":
                assert all(item["session_count"] == 0 and item["last_received_at"] is None for item in data["items"])
            else:
                assert data["nodes" if path == "graph" else "items"] == []
        ask = write(other, ui_site, "ask", {"question": "cobaltarbor", "project": "synthetic-ui"})
        assert ask["answers"] == [] and not ask["needs_context"]
        csrf = other.request.get(f"{origin}/session").json()["csrf_token"]
        for kind, foreign in (("MEMORY", memory_id), ("EVIDENCE", evidence_id), ("SESSION", first["session_id"])):
            for operation in ("preview", "confirm"):
                answers = []
                for target in (foreign, str(uuid4())):
                    body = {"target_kind": kind, "target_id": target}
                    if operation == "confirm":
                        body |= {"confirm": True, "expected_revision": 0}
                    response = other.request.post(
                        f"{origin}/forget/{operation}", headers={"Origin": ui_site, "X-CSRF-Token": csrf}, data=body
                    )
                    answers.append(
                        (response.status, {key: value for key, value in response.json().items() if key != "request_id"})
                    )
                assert answers[0] == answers[1] and answers[0][0] == 404
        add_b = seed(other, ui_site, "SYNTHETIC second account only", "Second workspace", project="second-project")
        b_id = add_b["decisions"][0]["memory_id"]
        assert signed_in.request.get(f"{origin}/memories/{b_id}").status == 404
        assert signed_in.request.get(f"{origin}/memories/{memory_id}").ok
    finally:
        via_second.close()


def test_hostile_labels_and_values_are_literal_on_home_sources_history_and_conflicts(ui_site, signed_in):
    seed(signed_in, ui_site, PRIVATE, PRIVATE, title=PRIVATE, kind="USER_STATEMENT")
    seed(signed_in, ui_site, "SYNTHETIC different source", "Different", kind="USER_STATEMENT")
    for path in ("/", "/activity/sessions", "/activity/history", "/activity/conflicts/disputed"):
        signed_in.goto(ui_site + path)
        expect(signed_in.get_by_text(PRIVATE, exact=False).first).to_be_visible()
        expect(signed_in.locator("[data-ebrain-inert]")).to_have_count(0)
