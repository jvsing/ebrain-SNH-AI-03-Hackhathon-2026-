from playwright.sync_api import expect

from .support import seed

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
