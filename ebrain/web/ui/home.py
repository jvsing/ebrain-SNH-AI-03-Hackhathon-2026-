"""Home: the approved Section 8 composition, then a compact workspace overview.

Design contract: EBRAIN_WEBSITE_DESIGN_SYSTEM.md §8. Only package text reaches markdown/st.html;
stored text goes through `plain()`/`block()`. No graph fetch or write occurs to draw the panel.
"""

from collections.abc import Sequence

import streamlit as st

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.client import ApiClient
from ebrain.web.ui import forget, loading
from ebrain.web.ui.common import Context, decisions, failure, header, load, notice, open_session, plain

COUNT_CAP = 100
LIST_LIMIT = 5
SEARCH_LABEL = "Search or ask your memory..."
SHORTCUT = "Ctrl K"
PANEL_EYEBROW = "KNOWLEDGE MAP"
PANEL_HEADING = "Explore your memory."
PANEL_DESCRIPTION = "Discover connections and trace evidence."
PANEL_ACTION = "Open Memory Mesh →"


def render(ctx: Context) -> None:
    """The approved section is always first; the workspace below it depends on the data we actually have."""
    _approved_section(ctx)

    memories = load(lambda: ctx.api.memories(limit=COUNT_CAP), "home_memories")
    sessions = load(lambda: ctx.api.sessions(limit=COUNT_CAP), "home_sessions")
    conflicts = load(ctx.api.conflicts, "home_conflicts")

    if memories is None or sessions is None or conflicts is None:
        _start_here(ctx)  # a failed read is never reported as an empty workspace
        _tools(ctx, demo=False)
        return
    if not memories.items and not sessions.items:
        _start_here(ctx)
        _tools(ctx, demo=False)
        return

    _recent_memories(ctx, memories.items)
    _recent_sessions(ctx, sessions.items)
    _attention(ctx, conflicts.items)
    _tools(ctx, demo=True)


def _approved_section(ctx: Context) -> None:
    header("Home", subtitle="Your personal memory workspace.")
    _search(ctx)
    _knowledge_panel(ctx)


def _search(ctx: Context) -> None:
    """Enter or the explicit action hands the query to the Ask page; no new search service is implied."""
    field, hint = st.columns([6, 1])
    with field:
        with st.form("home_search_form", border=False, clear_on_submit=False, enter_to_submit=True):
            question = st.text_input(
                SEARCH_LABEL,
                key="home_search",
                type="search",
                placeholder=SEARCH_LABEL,
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Search →", key="home_search_submit")
    hint.caption(SHORTCUT)
    _shortcut_script()
    if submitted:
        if not question.strip():
            notice("info", "Enter a question, then press Search.")
        else:
            st.session_state["ask_question"] = question
            ctx.go("ask")


def _shortcut_script() -> None:
    """Best-effort Ctrl/Cmd+K focus. A static script: no record or person text is ever put into it."""
    st.html(
        """<script>
(function () {
  if (window.__ebrainSearchShortcut) return;
  window.__ebrainSearchShortcut = true;
  document.addEventListener('keydown', function (event) {
    if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== 'k') return;
    var input = document.querySelector('input[aria-label="Search or ask your memory..."]');
    if (!input) return;
    event.preventDefault();
    input.focus();
    input.select();
  }, true);
})();
</script>""",
        unsafe_allow_javascript=True,
    )


def _network_svg(node: str, edge: str) -> str:
    """Decorative, monochrome, 7 outer nodes and thin edges. It is never a picture of stored records."""
    points = ((18, 22), (60, 12), (122, 18), (146, 54), (124, 92), (60, 100), (16, 78))
    centre = (80, 55)
    lines = "".join(f'<line x1="{centre[0]}" y1="{centre[1]}" x2="{x}" y2="{y}" />' for x, y in points)
    links = '<line x1="18" y1="22" x2="60" y2="12" /><line x1="122" y1="18" x2="146" y2="54" />'
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="5" />' for x, y in points)
    return (
        f'<svg width="160" height="110" viewBox="0 0 160 110" aria-hidden="true" focusable="false" '
        f'style="flex:0 0 160px">'
        f'<g stroke="{edge}" stroke-width="1">{lines}{links}</g>'
        f'<g fill="{node}"><circle cx="{centre[0]}" cy="{centre[1]}" r="7" />{dots}</g>'
        f"</svg>"
    )


def _panel_html(dark: bool) -> str:
    """Exact inverse relationship: black panel in light mode, white panel in dark mode."""
    background = "#FFFFFF" if dark else "#000000"
    heading = "#111111" if dark else "#FFFFFF"
    muted = "#525252" if dark else "#B3B3B3"
    node = "#111111" if dark else "#FFFFFF"
    edge = "#737373" if dark else "#A3A3A3"
    return (
        f'<div style="background:{background};color:{muted};border-radius:10px;padding:24px;min-height:150px;'
        f'box-sizing:border-box;display:flex;gap:24px;align-items:center;justify-content:space-between">'
        f'<div style="flex:1;min-width:0">'
        f'<div style="font-size:12px;line-height:18px;font-weight:500;letter-spacing:.08em;'
        f'text-transform:uppercase;color:{muted}">{PANEL_EYEBROW}</div>'
        f'<div style="font-size:27px;line-height:35px;font-weight:600;color:{heading};margin-top:8px">'
        f"{PANEL_HEADING}</div>"
        f'<div style="font-size:15px;line-height:24px;color:{muted};margin-top:4px">{PANEL_DESCRIPTION}</div>'
        f"</div>{_network_svg(node, edge)}</div>"
    )


def _knowledge_panel(ctx: Context) -> None:
    st.html(_panel_html(st.get_option("theme.base") == "dark"))
    # Streamlit cannot nest a page_link inside raw HTML. Keeping the real link next to the panel preserves
    # in-session navigation (a plain <a> would reload the page and end the session).
    st.page_link(ctx.pages["mesh"], label=PANEL_ACTION)


def _start_here(ctx: Context) -> None:
    st.subheader("Get started")
    _demo(ctx)
    _secondary_cards(ctx)


def _recent_memories(ctx: Context, items: list[v.MemorySummary]) -> None:
    title, action = st.columns([5, 1])
    title.subheader("Recent memories")
    action.page_link(ctx.pages["ask"], label="View all →")
    for number, item in enumerate(items[:LIST_LIMIT]):
        label = logic.status_label(item.status, item.stale, False, item.in_effect)
        with st.container(border=True):
            st.markdown(f"**{label}** · {logic.CONFIDENCE_LABELS[item.confidence]}")
            plain(f"{item.subject} · {item.predicate}")
            plain(item.value)  # inline value, not a full-height code block
            if st.button("Open record →", key=f"home_record_{number}_{item.memory_id}"):
                ctx.go("evidence", memory=str(item.memory_id))


def _recent_sessions(ctx: Context, items: list[v.SessionSummary]) -> None:
    st.subheader("Recent sessions")
    for number, item in enumerate(items[:LIST_LIMIT]):
        with st.container(border=True):
            plain(
                f"{item.title or '(no title)'} · {logic.words(item.agent_kind.value)} · project {item.project} · "
                f"{logic.fmt_time(item.submitted_at)}"
            )
            if st.button("Open source →", key=f"home_source_{number}_{item.session_id}"):
                open_session(ctx, item.session_id)


def _attention(ctx: Context, items: list[v.Conflict]) -> None:
    st.subheader("Conflicts / Needs attention")
    if items:
        plain(f"Conflicts or held claims listed: {len(items)}")
        st.page_link(ctx.pages["conflicts"], label="Review conflicts →")
    else:
        notice("empty", "No conflicts are listed.")


def _tools(ctx: Context, *, demo: bool) -> None:
    with st.expander("Workspace tools"):
        if demo:
            _demo(ctx)
        _workspace_details(ctx)


def _demo(ctx: Context) -> None:
    """The one write on Home: consent-gated, labelled synthetic data through the normal pipeline."""
    with st.container(border=True):
        st.markdown("**See it working with synthetic data**")
        plain(
            "Invented, clearly labelled records are submitted through the normal pipeline into your own "
            "private workspace. They are stored like any others and can be forgotten later."
        )
        agreed = st.checkbox("I understand this data is synthetic", key="demo_agree")
        if st.button("Load demonstration data", disabled=not agreed, key="demo_load") and agreed:
            loading.tick("Submitting the demonstration data")
            with st.spinner("Submitting the demonstration data…"):
                outcome = ctx.api.load_demo()
                if outcome.ok:
                    st.session_state["demo_result"] = outcome.value
                    st.session_state.pop(forget.PREVIEW, None)
            if outcome.ok:
                st.rerun()
            failure(outcome, "demo")
        result = st.session_state.get("demo_result")
        if result is not None:
            notice("success", "The server processed the **synthetic** dataset.")
            plain(f"Sessions submitted: {result.sessions_submitted}")
            decisions(ctx, result.decisions, "demo", links=True)


def _secondary_cards(ctx: Context) -> None:
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("**Add your own memory**")
            plain("A short form: you write the source and the claims it supports.")
            st.page_link(ctx.pages["add"], label="Add Memory →")
    with right:
        with st.container(border=True):
            st.markdown("**Connect your coding agent**")
            plain("One command sets up Claude Code or Codex on your computer.")
            st.page_link(ctx.pages["agents"], label="Agent setup →")


def _workspace_details(ctx: Context) -> None:
    plain(f"Account ID: {ctx.me.user_id}\nPersonal workspace ID: {ctx.me.workspace_id or 'not created'}")
    system_status(ctx.api)


def system_status(api: ApiClient) -> None:
    outcome = api.ready()
    if outcome.ok and outcome.value is not None:
        state = outcome.value
        plain(f"Sign-in: {state.sign_in} · Database: {state.database}")
    else:
        plain("The API did not answer.")


def _count(items: Sequence[object]) -> str:
    shown = len(items)
    return f"{shown}+" if shown >= COUNT_CAP else str(shown)
