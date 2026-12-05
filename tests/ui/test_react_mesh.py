from uuid import uuid4

import pytest
from playwright.sync_api import expect

from .support import seed, write

HOST = "[data-testid=ebrain-mesh-host]"
LITERAL = "SYNTHETIC <b data-mesh-inert>the shop moved from SQLite to PostgreSQL</b>."


def open_mesh(page, origin):
    response = page.goto(f"{origin}/mesh")
    assert response and "script-src 'self'" in response.headers["content-security-policy"]
    return page.locator(f"{HOST} .mesh")


def ask(mesh, question):
    field = mesh.locator(".find-input")
    field.fill(question)
    field.press("Enter")
    expect(mesh.locator(".panel")).to_be_visible(timeout=15_000)


def test_empty_real_mesh_explains_why_nothing_is_drawn(ui_site, signed_in):
    mesh = open_mesh(signed_in, ui_site)
    expect(signed_in.get_by_text("Nothing is stored yet, so there is no mesh to draw.")).to_be_visible()
    expect(mesh).to_have_count(0)
    expect(signed_in.get_by_role("link", name="Connect your coding agent")).to_be_visible()


def test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links(ui_site, signed_in):
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC shop ran SQLite.",
        "SQLite",
        subject="shop",
        predicate="database",
        valid_from="2026-02-01T00:00:00Z",
    )
    added = seed(
        signed_in,
        ui_site,
        LITERAL,
        "PostgreSQL",
        subject="shop",
        predicate="database",
        valid_from="2026-10-01T00:00:00Z",
        change_hint="SUPERSEDES",
    )
    memory = added["decisions"][0]["memory_id"]
    mesh = open_mesh(signed_in, ui_site)
    expect(mesh).to_have_attribute("data-state", "ready")
    assert mesh.locator(".stage").bounding_box()["width"] >= 900
    ask(mesh, "shop database")
    panel = mesh.locator(".panel")
    expect(panel.locator("blockquote", has_text=LITERAL)).to_be_visible(timeout=15_000)
    expect(panel).to_contain_text("SQLite (Historical)")
    expect(panel.locator("[data-mesh-inert]")).to_have_count(0)
    expect(mesh.get_by_role("button", name="Focus", exact=True)).to_be_visible()
    mesh.locator("button.answer-title", has_text="PostgreSQL").click()
    expect(panel.locator(".history .version").first).to_be_visible(timeout=15_000)
    mesh.locator("button.lens-open").click()
    expect(mesh).to_have_attribute("data-lens", f"memory:{memory}")
    mesh.locator("button.lens-back").click()
    signed_in.evaluate("() => { window.__sameDocumentTest = true }")
    panel.locator("a.evidence-link").click()
    expect(signed_in).to_have_url(f"{ui_site}/records/memory/{memory}")
    expect(signed_in.get_by_role("heading", name="Memory record")).to_be_visible()
    assert signed_in.evaluate("window.__sameDocumentTest === true")
    assert signed_in.evaluate("Boolean(window.__ebrainMeshMemory?.positions)")
    signed_in.get_by_role("link", name="Mesh", exact=True).click()
    expect(mesh).to_have_attribute("data-state", "ready")


def test_mesh_context_choices_and_revision_change_remove_the_search(ui_site, signed_in):
    for environment, value in (("production", "redis"), ("staging", "memcached")):
        seed(
            signed_in,
            ui_site,
            f"SYNTHETIC cache engine for {environment} is {value}.",
            value,
            subject="cache",
            predicate="engine",
            scope={"environment": environment},
        )
    mesh = open_mesh(signed_in, ui_site)
    expect(mesh).to_have_attribute("data-state", "ready")
    ask(mesh, "cache engine")
    choices = mesh.locator(".needs-context button.choice")
    expect(choices).to_have_count(2, timeout=15_000)
    choices.filter(has_text="production").click()
    expect(mesh.locator(".answer", has_text="redis")).to_be_visible(timeout=15_000)
    expect(mesh.locator(".answer", has_text="memcached")).to_have_count(0)
    seed(signed_in, ui_site, "SYNTHETIC: a new unrelated record.", "Sand", subject="garden", predicate="soil")
    signed_in.get_by_role("button", name="Refresh", exact=True).click()
    expect(mesh.locator(".search-message")).to_contain_text("Your memory changed since this search. Search again.")
    expect(mesh.locator(".answer")).to_have_count(0)
    ask(mesh, "qqqq no matches")
    expect(mesh.locator(".panel")).to_contain_text("Nothing stored matched this question.")


def test_mesh_without_webgl_can_open_a_record_and_sign_out_clears_the_renderer(ui_site, signed_in):
    added = seed(signed_in, ui_site, "SYNTHETIC notebook is upstairs.", "Upstairs", subject="notebook")
    memory = added["decisions"][0]["memory_id"]
    signed_in.context.add_init_script("HTMLCanvasElement.prototype.getContext = () => null;")
    mesh = open_mesh(signed_in, ui_site)
    expect(mesh).to_have_attribute("data-state", "no-canvas")
    expect(mesh.locator(".unavailable")).to_contain_text("No substitute picture is shown.")
    signed_in.locator("summary", has_text="Open a record without the canvas").click()
    signed_in.get_by_role("combobox", name="Memory").select_option(memory)
    signed_in.get_by_role("link", name="Open record and evidence").click()
    expect(signed_in.get_by_role("heading", name="Memory record")).to_be_visible()
    signed_in.get_by_role("link", name="Mesh", exact=True).click()
    expect(mesh).to_have_attribute("data-state", "no-canvas")
    signed_in.evaluate("window.__ebrainMeshMemory = { positions: {} }")
    signed_in.locator("summary", has_text="Account").click()
    signed_in.get_by_role("button", name="Sign out", exact=True).click()
    expect(signed_in.get_by_role("link", name="Sign in with GitHub")).to_be_visible()
    expect(mesh).to_have_count(0)
    assert signed_in.evaluate("typeof window.__ebrainMeshMemory === 'undefined'")


def test_mesh_applies_project_then_environment_without_losing_either(ui_site, signed_in):
    for project, environment, version in (
        ("repo-a", "production", "3.12"),
        ("repo-a", "staging", "3.11"),
        ("repo-b", "production", "3.10"),
    ):
        seed(
            signed_in,
            ui_site,
            f"SYNTHETIC server Python {version} in {environment} of {project}",
            version,
            subject="Server A",
            predicate="python version",
            project=project,
            scope={"environment": environment},
        )
    mesh = open_mesh(signed_in, ui_site)
    ask(mesh, "server A python version")
    mesh.locator("button.choice", has_text="project:repo-a").click()
    mesh.locator("button.choice", has_text="environment=production").click()
    expect(mesh.locator(".answer")).to_have_count(1)
    expect(mesh.locator(".answer")).to_contain_text("3.12")
    expect(mesh.locator("button.choice")).to_have_count(0)


def test_large_real_mesh_pins_the_old_answer_then_its_related_record(ui_site, signed_in):
    related = seed(
        signed_in, ui_site, "SYNTHETIC zeppelin tether uses fibres.", "Fibres", subject="tether", predicate="material"
    )
    old = seed(
        signed_in,
        ui_site,
        "SYNTHETIC the zeppelin hangar is north.",
        "North",
        subject="zeppelin",
        predicate="hangar",
        depends_on=[{"subject": "tether", "predicate": "material"}],
    )
    old_id, related_id = (item["decisions"][0]["memory_id"] for item in (old, related))
    for batch in range(17):
        number = 17 * batch
        evidence = [
            {
                "ref": f"e{i}",
                "source_kind": "LOG",
                "source_label": "SYNTHETIC load evidence",
                "content": f"SYNTHETIC graph load record {number + i}.",
            }
            for i in range(17)
        ]
        candidates = [
            {
                "subject": f"graph load {batch} {i}",
                "predicate": "example",
                "value": str(i),
                "evidence_ref": item["ref"],
                "excerpt": item["content"],
            }
            for i, item in enumerate(evidence * 3)
        ][:50]
        nonce = uuid4().hex
        write(
            signed_in,
            ui_site,
            "submissions",
            {
                "session": {"agent_kind": "CODEX", "external_session_id": nonce, "project": "synthetic-load"},
                "evidence": evidence,
                "candidates": candidates,
                "idempotency_key": f"synthetic-{nonce}",
            },
        )
    graph = signed_in.request.get(f"{ui_site}/api/v1/graph?grouping=source&limit=1000&include_evidence=true").json()
    assert graph["truncated"] and len(graph["nodes"]) <= 1000
    assert old_id not in {node["memory_id"] for node in graph["nodes"]}
    mesh = open_mesh(signed_in, ui_site)
    expect(signed_in.get_by_text("not everything is shown.", exact=True)).to_be_visible(timeout=20_000)
    ask(mesh, "zeppelin hangar")
    mesh.locator("button.answer-title", has_text="hangar: North").click(timeout=25_000)
    expect(mesh.locator(".history .version").first).to_be_visible(timeout=25_000)
    signed_in.wait_for_function(
        """id => document.querySelector('[data-testid=ebrain-mesh-host]')?.shadowRoot
        .__ebrainMesh.worldPosition(`memory:${id}`) !== null""",
        arg=related_id,
        timeout=25_000,
    )


@pytest.mark.parametrize(
    "surface,status,wording",
    [
        ("ask", 503, "Search is unavailable. Try again."),
        ("snapshot", 404, "Part of what answered this is no longer available."),
        ("snapshot", 503, "Search is unavailable. Try again."),
    ],
)
def test_mesh_failed_ask_or_snapshot_keeps_the_view_and_an_explicit_retry(ui_site, signed_in, surface, status, wording):
    seed(signed_in, ui_site, "SYNTHETIC printer stays nearby.", "Nearby")
    mesh = open_mesh(signed_in, ui_site)
    endpoint = "**/api/v1/ask" if surface == "ask" else "**/api/v1/evidence/*"
    signed_in.route(endpoint, lambda route: route.fulfill(status=status, json={}))
    ask(mesh, "printer location")
    expect(mesh.locator(".search-message")).to_contain_text(wording, timeout=12_000)
    expect(mesh.locator(".answer")).to_have_count(0)
    ask(mesh, "printer location")
    expect(mesh.locator(".search-message")).to_contain_text(wording, timeout=12_000)
    signed_in.unroute(endpoint)
    ask(mesh, "printer location")
    expect(mesh.locator(".answer")).to_contain_text("Nearby", timeout=12_000)


def test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab(ui_site, signed_in):
    first = seed(
        signed_in,
        ui_site,
        "SYNTHETIC router uses blackberry",
        "blackberry",
        subject="router",
        predicate="region",
        kind="USER_STATEMENT",
    )
    seed(
        signed_in,
        ui_site,
        "SYNTHETIC router uses pear",
        "pear",
        subject="router",
        predicate="region",
        kind="USER_STATEMENT",
    )
    other = signed_in.context.new_page()
    mesh = open_mesh(other, ui_site)
    ask(mesh, "router region")
    expect(mesh.locator(".search-message", has_text="Sources disagree")).to_be_visible()
    expect(mesh.locator(".answer")).to_have_count(2)
    signed_in.goto(f"{ui_site}/activity/sessions/{first['session_id']}")
    signed_in.get_by_role("button", name="Forget this whole session…").click()
    signed_in.get_by_role("checkbox", name="I understand this cannot be undone").check()
    signed_in.get_by_role("button", name="Forget permanently (irreversible)").click()
    expect(signed_in.get_by_text("Forgotten.", exact=True)).to_be_visible()
    expect(other.get_by_text("blackberry", exact=False)).to_have_count(0)
    expect(mesh.locator(".answer")).to_have_count(0)
    assert other.evaluate("typeof window.__ebrainMeshMemory === 'undefined'")


def test_mesh_failed_detail_retries_and_links_must_be_currently_offered(ui_site, signed_in):
    seed(signed_in, ui_site, "SYNTHETIC printer location is upstairs.", "Upstairs")
    mesh = open_mesh(signed_in, ui_site)
    ask(mesh, "printer location")
    bad = f"/?memory={uuid4()}"
    signed_in.evaluate(
        """path => document.querySelector('[data-testid=ebrain-mesh-host]')
        .shadowRoot.__ebrainMesh.navigate(path)""",
        bad,
    )
    expect(signed_in.get_by_role("alert")).to_contain_text("That link does not name a record")
    expect(signed_in).to_have_url(f"{ui_site}/mesh")
    endpoint = "**/api/v1/memories/*"
    signed_in.route(endpoint, lambda route: route.fulfill(status=503, json={}))
    mesh.locator("button.answer-title", has_text="Upstairs").click()
    expect(signed_in.get_by_role("button", name="Retry", exact=True)).to_be_visible(timeout=12_000)
    signed_in.unroute(endpoint)
    signed_in.get_by_role("button", name="Retry", exact=True).click()
    expect(mesh.locator(".history .version").first).to_be_visible(timeout=12_000)
