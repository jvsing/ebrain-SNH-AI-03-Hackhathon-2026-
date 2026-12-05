"""Signed-in pages against a scripted API: honest states, safe rendering, deliberate writes."""

import json
import re
import sys
import types

import httpx
import pytest
from web_fakes import (
    HOSTILE,
    MEMORY_ID,
    SESSION_ID,
    SNAPSHOT_ID,
    all_text,
    conflicts,
    evidence,
    literal_texts,
    memory,
    memory_list,
    preview,
    problem,
    receipt,
    rich_texts,
    session_detail,
    session_summary,
    submission_result,
)

from ebrain.web.ui import coming_soon, shell

CLOCKS = {"valid_at": "2026-12-03T00:00:00Z", "known_at": "2026-12-03T00:00:00Z"}
REQUIRED = (
    "Organization workspaces",
    "Member roles and permissions",
    "Invitations",
    "Sealed-project recovery",
    "Google sign-in",
    "Bring your own key (BYOK)",
    "Background AI processing",
    "Repository attachment",
    "Advanced import and export",
    "Automatic synchronization",
    "Claude Web",
    "ChatGPT Web",
    "Organization knowledge sharing",
    "Advanced knowledge organization",
    "Structured 2D Knowledge Map",
    "Semantic vector search",
    "Advanced backup and restore",
)


def button(at, label):
    return next(b for b in at.button if b.label == label)


@pytest.mark.parametrize("page", [key for key, _, _ in shell.PAGES])
def test_every_page_stays_honest_when_the_server_has_none_of_the_operations(api, open_page, page):
    at = open_page(page)
    shown = all_text(at)
    assert "SYNTHETIC server" not in shown and "Submitted." not in shown and "Forgotten." not in shown
    reads = {"home", "sources", "conflicts", "history"}
    if page in reads:
        assert "Not available yet" in shown
    assert not [r for r in api.requests if r.method != "GET"]  # opening a page never writes


@pytest.mark.parametrize(
    ("answer", "text"),
    [
        (problem(500, "INTERNAL_ERROR"), "Something went wrong"),
        (httpx.ReadTimeout, "did not answer"),
        (httpx.Response(200, json={"items": [{"memory_id": "x"}]}), "unexpected form"),
    ],
)
def test_a_failed_read_shows_a_safe_reason_and_retry(api, open_page, answer, text):
    api.on("GET", "/v1/conflicts", answer)
    at = open_page("conflicts")
    assert text in all_text(at) and "Retry" in [b.label for b in at.button]


def test_a_session_refused_during_a_page_ends_the_session(api, open_page):
    api.on("GET", "/v1/sessions", problem(401, "UNAUTHENTICATED"))
    at = open_page("sources", token="synthetic-token", ask_result="SYNTHETIC leftover")
    assert "token" not in at.session_state and "ask_result" not in at.session_state


def test_stored_text_is_never_interpreted_as_markup(api, open_page):
    hostile = {**memory(value=HOSTILE), "subject": HOSTILE, "explanation": HOSTILE, "project": HOSTILE}
    api.on("GET", f"/v1/sessions/{SESSION_ID}", session_detail())
    quoted = {**evidence(), "excerpt": HOSTILE, "source_label": HOSTILE}
    side = {"memory": hostile, "evidence": [quoted]}
    api.on("GET", "/v1/conflicts", conflicts(side, subject=HOSTILE, scope={HOSTILE: HOSTILE}))
    for at in (open_page("conflicts"), open_page("sources", source_session=SESSION_ID)):
        assert any(HOSTILE in text for text in literal_texts(at))
        assert not any("<script>" in text or "javascript:" in text for text in rich_texts(at))


def test_ask_separates_current_truth_from_everything_else(api, open_page):
    other = memory("DISPUTED", "SYNTHETIC 3.10", memory_id="00000000-0000-0000-0000-000000000102")
    result = {"question": "SYNTHETIC question", "answers": [memory(), other], "needs_context": [], "unknown": False}
    result |= {"snapshot_id": str(SNAPSHOT_ID), "evidence_path": None, "retrieval": "KEYWORD", **CLOCKS}
    api.on("POST", "/v1/ask", result)
    at = open_page("ask")
    at.button(key="ask_submit").click().run()
    assert "Enter a question." in all_text(at) and not api.requests
    at.text_input(key="ask_question").input("SYNTHETIC question")
    at.button(key="ask_submit").click().run()
    shown = all_text(at)
    assert "Accepted, current" in shown and "◐ Disputed" in shown and "not current truth" in shown
    assert shown.count("● Accepted · current") == 1 and "Mode: Keyword" in shown
    assert api.bodies("POST", "/v1/ask") == [
        {"question": "SYNTHETIC question", "project": None, "scope": {}, "valid_at": None, "known_at": None}
    ]
    at.run()
    assert len(api.calls("POST", "/v1/ask")) == 1  # a rerun never asks again
    gap = {"role": "MISSING", "memory": None, "evidence": None, "description": "SYNTHETIC gap"}
    snapshot = {"snapshot_id": str(SNAPSHOT_ID), "question": None, "created_at": CLOCKS["valid_at"], **CLOCKS}
    snapshot |= {"rule_set_version": "synthetic", "unavailable": True, "items": [gap]}
    api.on("GET", f"/v1/evidence/{SNAPSHOT_ID}", snapshot)
    button(at, "Show the evidence for this answer").click().run()
    shown = all_text(at)
    assert "Missing evidence" in shown and "can no longer be shown" in shown and "Question:" not in shown


def test_each_context_choice_fills_the_field_it_belongs_to(api, open_page):
    choices = ["environment=production", "environment=staging", "project:synthetic-b", "region=eu"]
    result = {"question": "SYNTHETIC question", "answers": [memory()], "needs_context": choices, "unknown": False}
    result |= {"snapshot_id": str(SNAPSHOT_ID), "evidence_path": None, "retrieval": "KEYWORD", **CLOCKS}
    api.on("POST", "/v1/ask", result)
    at = open_page("ask")
    at.text_input(key="ask_question").input("SYNTHETIC question")
    at.button(key="ask_submit").click().run()
    assert [at.button(key=f"context_{n}").label for n in (0, 2)] == ["Use this scope", "Use this project label"]
    at.button(key="context_0").click().run()
    at.button(key="context_3").click().run()
    at.button(key="context_1").click().run()  # the same key again replaces the earlier choice
    assert at.text_area(key="ask_scope").value == "region=eu\nenvironment=staging"
    assert at.text_input(key="ask_project").value == ""
    at.button(key="context_2").click().run()
    assert at.text_input(key="ask_project").value == "synthetic-b"
    at.button(key="ask_submit").click().run()
    sent = api.bodies("POST", "/v1/ask")[-1]
    assert (sent["project"], sent["scope"]) == ("synthetic-b", {"region": "eu", "environment": "staging"})
    assert "Scope asked: environment=staging, region=eu" in all_text(at)


def test_a_malformed_scope_is_refused_before_anything_is_sent(api, open_page):
    at = open_page("ask")
    at.text_input(key="ask_question").input("SYNTHETIC question")
    at.text_area(key="ask_scope").input("production")
    at.button(key="ask_submit").click().run()
    assert "Check the scope" in all_text(at) and not api.requests


def test_unknown_foreign_and_malformed_records_look_the_same(api, open_page):
    api.on("GET", f"/v1/memories/{MEMORY_ID}", problem(404, "NOT_FOUND"))
    for value in (str(MEMORY_ID), "../me"):
        at = open_page("evidence")
        at.query_params["memory"] = value
        at.run()
        assert "Unavailable." in all_text(at) and "Retry" not in [b.label for b in at.button]
    assert {r.url.path for r in api.requests} == {f"/api/v1/memories/{MEMORY_ID}"}


def fill_add(at):
    at.text_input(key="add_source_label").input("SYNTHETIC log")
    at.text_area(key="add_content").input("SYNTHETIC: server migrated to 3.12.")
    at.text_input(key="add_c0_subject").input("SYNTHETIC server")
    at.text_input(key="add_c0_predicate").input("version")
    at.text_area(key="add_c0_value").input("3.12")
    return at.run()


def test_add_memory_previews_without_storing_then_saves_once(api, open_page):
    def answer(request):
        return httpx.Response(200, json=submission_result(json.loads(request.content)["dry_run"]))

    api.on("POST", "/v1/submissions", answer)
    at = open_page("add")
    at.button(key="add_save_button").click().run()
    assert "Nothing was sent" in all_text(at) and not api.requests
    at = fill_add(at)
    at.button(key="add_preview_button").click().run()
    assert "nothing has been stored" in all_text(at) and "Submitted." not in all_text(at)
    at.button(key="add_save_button").click().run()
    assert "Submitted." in all_text(at) and at.button(key="add_save_button").disabled
    sent = api.bodies("POST", "/v1/submissions")
    assert [s["dry_run"] for s in sent] == [True, False]
    assert sent[0]["idempotency_key"] != sent[1]["idempotency_key"]
    assert sent[1]["candidates"][0]["excerpt"] == sent[1]["evidence"][0]["content"]
    at.run()
    assert len(api.requests) == 2


def test_a_lost_answer_is_not_called_saved_and_resending_reuses_the_key(api, open_page):
    api.on("POST", "/v1/submissions", httpx.ReadTimeout)
    at = fill_add(open_page("add"))
    at.button(key="add_save_button").click().run()
    shown = all_text(at)
    assert "not known" in shown and "Submitted." not in shown and len(api.requests) == 1
    at.run()
    assert len(api.requests) == 1  # nothing retries by itself
    at.button(key="add_save_button").click().run()
    first, second = api.bodies("POST", "/v1/submissions")
    assert first == second


def test_a_missing_submit_operation_is_said_plainly(api, open_page):
    at = fill_add(open_page("add"))
    at.button(key="add_save_button").click().run()
    assert "Not available yet" in all_text(at) and "Submitted." not in all_text(at)


def forget_page(api, open_page):
    api.on("GET", f"/v1/sessions/{SESSION_ID}", session_detail())
    api.on("GET", "/v1/sessions", {"items": [session_summary()]})
    api.on("POST", "/v1/forget/preview", preview())
    at = open_page("sources")
    button(at, "Open").click().run()
    button(at, "Forget this whole session…").click().run()
    return at


CONFIRM = "Forget permanently (irreversible)"


def test_forget_needs_a_preview_and_an_explicit_irreversible_confirmation(api, open_page):
    api.on("POST", "/v1/forget/confirm", receipt())
    at = forget_page(api, open_page)
    shown = all_text(at)
    assert "irreversible" in shown and "Warning: SYNTHETIC warning" in shown
    assert button(at, CONFIRM).disabled and not api.calls("POST", "/v1/forget/confirm")
    at.checkbox[0].check().run()
    button(at, CONFIRM).click().run()
    assert api.bodies("POST", "/v1/forget/confirm") == [
        {"target_kind": "SESSION", "target_id": str(SESSION_ID), "expected_revision": 7, "confirm": True}
    ]
    assert "Forgotten." in all_text(at) and CONFIRM not in [b.label for b in at.button]


def test_cancelling_a_preview_changes_nothing(api, open_page):
    at = forget_page(api, open_page)
    button(at, "Cancel").click().run()
    assert CONFIRM not in [b.label for b in at.button] and not api.calls("POST", "/v1/forget/confirm")


@pytest.mark.parametrize(
    ("answer", "text"),
    [(problem(409, "REVISION_CONFLICT"), "changed since the preview"), (httpx.ReadTimeout, "not known")],
)
def test_a_forget_that_is_not_confirmed_is_never_reported_as_done(api, open_page, answer, text):
    api.on("POST", "/v1/forget/confirm", answer)
    at = forget_page(api, open_page)
    at.checkbox[0].check().run()
    button(at, CONFIRM).click().run()
    shown = all_text(at)
    assert text in shown and "Forgotten." not in shown
    assert len(api.calls("POST", "/v1/forget/confirm")) == 1 and CONFIRM not in [b.label for b in at.button]


def test_conflicts_offer_evidence_and_no_way_to_pick_a_winner(api, open_page):
    side = {"memory": memory("DISPUTED"), "evidence": [evidence()]}
    api.on("GET", "/v1/conflicts", conflicts(side, side | {"evidence": []}))
    at = open_page("conflicts")
    assert {b.label for b in at.button} == {
        "Refresh",
        "Open record, evidence and history",
        "Open source session",
        "Add evidence about this",
    }
    assert "● Accepted" not in all_text(at)
    button(at, "Add evidence about this").click().run()
    assert at.text_input(key="add_c0_subject").value == "SYNTHETIC server"
    assert not [r for r in api.requests if r.method != "GET"]


def test_history_sends_both_clocks_and_never_calls_the_past_current(api, open_page):
    api.on("GET", "/v1/memories", memory_list(memory()))
    at = open_page("history")
    at.date_input(key="history_valid_day").set_value("2026-11-18")
    at.date_input(key="history_known_day").set_value("2026-11-21")
    at.run()
    params = api.requests[-1].url.params
    assert params["valid_at"] == "2026-11-18T00:00:00+05:30" and params["known_at"] == "2026-11-21T00:00:00+05:30"
    shown = all_text(at)
    assert "Historical view · read-only" in shown and "Accepted · current" not in shown
    assert not [b for b in at.button if "Forget" in b.label]
    at.button(key="history_reset").click().run()
    assert "valid_at" not in api.requests[-1].url.params


def test_coming_soon_is_text_only_and_covers_every_deferred_feature(api, open_page):
    at = open_page("coming-soon")
    assert not at.button and not at.checkbox and not at.text_input and not api.requests
    assert set(REQUIRED) <= {f.name for f in coming_soon.FEATURES}
    assert "Automatic session capture" not in {f.name for f in coming_soon.FEATURES}
    shown = all_text(at)
    assert shown.count("Coming in an upcoming MVP.") == len(coming_soon.FEATURES) and "Sorry" in shown
    for feature in coming_soon.FEATURES:
        assert all((feature.does, feature.example, feature.expect, feature.why))
    months = r"\b(January|February|March|April|June|July|August|September|October|November|December|20\d\d)\b"
    assert not re.search(months, shown)


def test_agent_setup_gives_the_real_commands_and_claims_only_what_arrived(api, open_page):
    session = {"session_id": str(MEMORY_ID), "agent_kind": "CODEX", "title": None, "project": "synthetic"}
    session |= {"author_label": None, "submitted_at": CLOCKS["valid_at"], "evidence_count": 1}
    api.on("GET", "/v1/sessions", {"items": [session]})
    at = open_page("agents")
    shown = all_text(at)
    assert "/connect.ps1 | iex" in shown and "curl -fsSL" in shown and "/connect.sh | sh" in shown
    assert "--agent claude-code" in shown and "ebrain.cli connect --server" in shown
    assert "Codex: verified, something was received" in shown and "Claude Code: not verified" in shown
    assert "OrchidDB" in shown and "creates no memory" in shown and "EBRAIN_HISTORY_DAYS" not in shown
    assert "Cursor" not in shown and "Hermes" not in shown and not at.button
    assert [r.method for r in api.requests] == ["GET"]
    [download] = at.get("download_button")
    assert download.proto.label == "Download the command-line tool"
    assert "ebrain-0.1.0-py3-none-any.whl" in shown and "no server, database or memory data" in shown


def test_agent_setup_asks_for_a_period_only_to_restore(api, open_page):
    at = open_page("agents")  # the sessions cannot be read: nothing is claimed
    assert not at.selectbox and "could not be checked" in all_text(at)
    at.radio(key="agents_start").set_value("Restore my previous knowledge").run()
    assert "$env:EBRAIN_HISTORY_DAYS=14; irm" in all_text(at)
    at.selectbox(key="agents_period").set_value("Custom").run()
    at.number_input(key="agents_days").set_value(21).run()
    assert "| EBRAIN_HISTORY_DAYS=21 sh" in all_text(at) and "unless you type **yes**" in all_text(at)


def test_agent_setup_offers_nothing_when_the_package_cannot_be_assembled(api, open_page, monkeypatch):
    def missing():
        raise FileNotFoundError("synthetic")

    monkeypatch.setattr("ebrain.web.cli_package.build", missing)
    at = open_page("agents")
    assert not at.get("download_button") and "download is not available" in all_text(at)


def graph(nodes=True):
    node = {"id": f"memory:{MEMORY_ID}", "kind": "MEMORY", "label": "SYNTHETIC node", "status": "ACCEPTED"}
    node["memory_id"] = str(MEMORY_ID)
    payload = {"revision": 1, "generated_at": CLOCKS["valid_at"], "edges": [], "clusters": [], "synthetic": True}
    return {**payload, "nodes": [node] if nodes else []}


def test_the_mesh_page_says_when_the_component_is_absent(api, open_page, monkeypatch):
    monkeypatch.setitem(sys.modules, "ebrain.web.mesh", None)  # makes the import fail
    at = open_page("mesh")
    assert "Not available yet" in all_text(at) and not api.requests


def test_the_mesh_page_hands_the_component_only_the_server_payload(api, open_page, monkeypatch):
    received = []
    module = types.ModuleType("ebrain.web.mesh")
    module.render_mesh = lambda payload, *, height=640, **kwargs: received.append((payload, height))
    monkeypatch.setitem(sys.modules, "ebrain.web.mesh", module)
    at = open_page("mesh")
    assert "Not available yet" in all_text(at) and not received  # no endpoint, nothing drawn
    api.on("GET", "/v1/graph", graph(nodes=False))
    at = open_page("mesh")
    assert "no mesh to draw" in all_text(at) and not received
    api.on("GET", "/v1/graph", graph())
    at = open_page("mesh")
    assert received[-1][0]["nodes"][0]["label"] == "SYNTHETIC node" and received[-1][1] == 640
    assert "Synthetic demonstration data" in all_text(at)
    module.render_mesh = lambda payload, *, height=640, **kwargs: 1 / 0
    at = open_page("mesh")
    assert "could not be drawn" in all_text(at) and "ZeroDivisionError" not in all_text(at)


def mesh_returning(monkeypatch, query):
    """A stand-in component that reports one clicked evidence link, once, like the real trigger value."""
    pending = [query]
    module = types.ModuleType("ebrain.web.mesh")
    module.render_mesh = lambda payload, *, height=640, **kwargs: pending.pop() if pending else None
    monkeypatch.setitem(sys.modules, "ebrain.web.mesh", module)


def test_a_clicked_mesh_link_opens_the_record_in_the_same_session(api, open_page, monkeypatch):
    api.on("GET", "/v1/graph", graph())
    mesh_returning(monkeypatch, {"memory": [str(MEMORY_ID)], "extra": ["SYNTHETIC ignored"]})
    at = open_page("mesh")
    assert [title.value for title in at.title] == ["Evidence"]
    assert api.calls("GET", f"/v1/memories/{MEMORY_ID}")
    assert dict(at.query_params) == {"memory": str(MEMORY_ID)}


def test_a_mesh_link_that_names_no_record_opens_nothing(api, open_page, monkeypatch):
    api.on("GET", "/v1/graph", graph())
    mesh_returning(monkeypatch, {"memory": ["not-an-id"]})
    at = open_page("mesh")
    assert [title.value for title in at.title] == ["Memory Mesh"]
    assert "does not name a record" in all_text(at)


def test_demo_data_is_loaded_only_after_agreeing(api, open_page):
    api.on("POST", "/v1/demo/load", {"sessions_submitted": 2, "decisions": [], "synthetic": True})
    at = open_page("home")
    assert at.button(key="demo_load").disabled
    at.checkbox(key="demo_agree").check().run()
    at.button(key="demo_load").click().run()
    assert len(api.calls("POST", "/v1/demo/load")) == 1 and "synthetic" in all_text(at)


def _script_home(api, *, memories=None, sessions=None, conflicts=None):
    api.on("GET", "/v1/memories", memory_list(*(memories or [])))
    api.on("GET", "/v1/sessions", {"items": sessions or []})
    api.on("GET", "/v1/conflicts", conflicts or {"items": []})


def test_home_approved_section_is_first_and_exact(api, open_page):
    _script_home(api)
    at = open_page("home")
    assert [title.value for title in at.title] == ["Home"]
    assert "Your personal memory workspace." in [caption.value for caption in at.caption]
    html = " ".join(item.value for item in at.html)
    for text in ("KNOWLEDGE MAP", "Explore your memory.", "Discover connections and trace evidence."):
        assert text in html
    assert 'aria-hidden="true"' in html  # the artwork is decorative, not stored records
    assert "data:image/svg+xml;base64," in html and "<svg" not in html  # st.html would strip inline SVG
    assert "<script>" not in html and not at.text_input  # no search box: asking happens through an agent
    assert "Open Memory Mesh →" in [link.label for link in at.page_link]


@pytest.mark.parametrize(
    ("shown", "base", "dark"), [("light", "dark", False), ("dark", "light", True), (None, "dark", True)]
)
def test_colours_follow_the_theme_the_browser_shows(monkeypatch, shown, base, dark):
    from ebrain.web.ui import loading

    monkeypatch.setattr(loading.st, "context", types.SimpleNamespace(theme=types.SimpleNamespace(type=shown)))
    monkeypatch.setattr(loading.st, "get_option", lambda name: base)
    assert loading.dark_theme() is dark


def test_home_locks_add_and_ask_and_says_how_to_do_both_through_an_agent(api, open_page):
    _script_home(api)
    at = open_page("home")
    shown = all_text(at)
    assert "Add Memory" in shown and "Ask Memory" in shown and shown.count("Coming soon on the website") == 2
    prompts = " ".join(code.value for code in at.code)
    for tool in ("submit tool", "ask or get_context", "get_evidence"):
        assert tool in prompts
    labels = [link.label for link in at.page_link]
    assert "Connect your coding agent →" in labels and not [x for x in labels if "Add Memory" in x or "Ask" in x]
    assert {r.method for r in api.requests} == {"GET"}


def test_locked_pages_are_hidden_from_the_menu(api, open_page, monkeypatch):
    seen = {}
    real = shell.st.navigation

    def navigation(pages, **options):
        seen.update({page.title: page.visibility for group in pages.values() for page in group})
        return real(pages, **options)

    monkeypatch.setattr(shell.st, "navigation", navigation)
    open_page("home")
    assert {title for title, shown in seen.items() if shown == "hidden"} == {"Add Memory", "Ask Memory"}


def test_a_stored_session_still_leads_to_adding_a_memory_from_it(api, open_page):
    api.on("GET", "/v1/sessions", {"items": [session_summary()]})
    api.on("GET", f"/v1/sessions/{SESSION_ID}", session_detail())
    at = open_page("sources")
    button(at, "Open").click().run()
    at.button(key="sources_add").click().run()
    assert [title.value for title in at.title] == ["Add Memory"]
    assert at.text_input(key="add_project").value == session_summary()["project"]


def test_panel_is_inverse_in_both_themes():
    from ebrain.web.ui import home as home_ui

    light, dark = home_ui._panel_html(False), home_ui._panel_html(True)
    assert "background:#000000" in light and "color:#FFFFFF" in light
    assert "background:#FFFFFF" in dark and "color:#111111" in dark


def test_home_first_run_keeps_setup_below_the_approved_section(api, open_page):
    _script_home(api)
    at = open_page("home")
    shown = all_text(at)
    assert "See it working with synthetic data" in shown and "Workspace tools" in shown
    assert "Recent memories" not in shown and "Recent sessions" not in shown
    assert "Ask Memory: find what is stored" not in shown  # the sidebar owns navigation
    assert at.button(key="demo_load").disabled


def test_home_working_mode_is_a_compact_snapshot(api, open_page):
    _script_home(api, memories=[memory()], sessions=[session_summary()])
    at = open_page("home")
    shown = all_text(at)
    assert "Recent memories" in shown and "Recent sessions" in shown
    assert "Open record →" in shown and "Open source →" in shown
    assert "SYNTHETIC_REASON" not in shown  # engine metadata belongs on the record page
    assert "Ask Memory: find what is stored" not in shown
    assert "Conflicts or held claims listed" not in shown


def test_home_lists_at_most_five_records_without_fabricating_rows(api, open_page):
    _script_home(api, memories=[memory() for _ in range(100)], sessions=[session_summary()])
    at = open_page("home")
    assert len([b for b in at.button if b.label == "Open record →"]) == 5


def test_home_failed_read_keeps_the_start_here_card(api, open_page):
    _script_home(api, sessions=[session_summary()])
    api.on("GET", "/v1/memories", problem(500, "INTERNAL_ERROR"))
    at = open_page("home")
    shown = all_text(at)
    assert "Something went wrong" in shown
    assert "See it working with synthetic data" in shown


def test_home_conflicts_line_only_when_conflicts_are_listed(api, open_page):
    side = {"memory": memory("DISPUTED"), "evidence": [evidence()]}
    _script_home(api, memories=[memory()], sessions=[session_summary()], conflicts=conflicts(side))
    at = open_page("home")
    assert "Conflicts or held claims listed: 1" in all_text(at)


def test_opening_home_writes_nothing(api, open_page):
    _script_home(api, memories=[memory()], sessions=[session_summary()])
    open_page("home")
    assert not [r for r in api.requests if r.method != "GET"]


def test_home_preview_keeps_stored_text_literal(api, open_page):
    hostile = {**memory(value=HOSTILE), "subject": HOSTILE, "explanation": HOSTILE}
    _script_home(api, memories=[hostile], sessions=[session_summary()])
    at = open_page("home")
    assert any(HOSTILE in text for text in literal_texts(at))
    assert not any("<script>" in text or "javascript:" in text for text in rich_texts(at))


@pytest.mark.parametrize(
    ("page", "subtitle"),
    [
        ("home", "Your personal memory workspace."),
        ("ask", "Keyword search over your stored memory"),
        ("add", "One source and the claims it supports"),
        ("sources", "Original submissions and their evidence"),
        ("conflicts", "Disagreements are kept, not resolved"),
        ("history", "What was valid in the world"),
        ("evidence", "Trace a claim to its sources"),
        ("agents", "One command connects Claude Code or Codex"),
        ("coming-soon", "Planned capabilities"),
    ],
)
def test_pages_have_a_consistent_subtitle(api, open_page, page, subtitle):
    assert subtitle in all_text(open_page(page))


def test_sources_list_rows_are_compact_and_detail_retains_metadata(api, open_page):
    api.on("GET", "/v1/sessions", {"items": [session_summary()]})
    api.on("GET", f"/v1/sessions/{SESSION_ID}", session_detail())
    at = open_page("sources")
    shown = all_text(at)
    assert "SYNTHETIC session" in shown and "1 evidence item" in shown
    assert "Submitted via:" not in shown  # reserved for the detail view
    button(at, "Open").click().run()
    assert "Submitted via:" in all_text(at)


def test_ask_keeps_optional_narrowing_disclosed_but_reachable(api, open_page):
    at = open_page("ask")
    assert "Narrow this search (optional)" in all_text(at)
    at.text_input(key="ask_project").input("synthetic-project")
    at.button(key="ask_submit").click().run()
    assert "Enter a question." in all_text(at) and not api.requests


def test_loading_bar_is_a_small_centred_monochrome_overlay():
    from ebrain.web.ui.loading import _markup

    dark, light = _markup(70, "Working", True), _markup(70, "Working", False)
    assert 'aria-valuenow="70"' in dark and "70%" in dark and 'role="progressbar"' in dark
    assert "position:fixed" in dark and "inset:0" in dark and "width:240px" in dark  # centred on a full canvas
    assert "background:#000000" in dark and "background:#FFFFFF" in dark  # canvas then fill
    assert "background:#FFFFFF" in light and "background:#000000" in light


def test_progress_advances_on_real_steps_and_clears():
    from ebrain.web.ui.loading import Progress

    class Holder:
        def __init__(self):
            self.values = []
            self.cleared = False

        def html(self, value):
            self.values.append(value)

        def empty(self):
            self.cleared = True

    holder = Holder()
    progress = Progress(holder, total=4, label="Working")
    progress.step("One")
    progress.step("Two")
    assert 'aria-valuenow="50"' in holder.values[-1]
    progress.finish()
    assert 'aria-valuenow="100"' in holder.values[-1]  # 100% is rendered before the page is revealed
    assert holder.cleared


def test_mesh_page_has_no_loading_bar(api, open_page, monkeypatch):
    api.on("GET", "/v1/graph", graph())
    mesh_returning(monkeypatch, None)
    at = open_page("mesh")
    assert not any("progressbar" in item.value for item in at.html)


def test_navigation_groups_cover_every_route_once():
    from ebrain.web.ui import shell

    indexes = [index for _, group in shell.GROUPS for index in group]
    assert sorted(indexes) == list(range(len(shell.PAGES)))
    assert [key for key, _, _ in shell.PAGES] == [
        "home",
        "ask",
        "add",
        "sources",
        "conflicts",
        "history",
        "evidence",
        "mesh",
        "agents",
        "coming-soon",
    ]
