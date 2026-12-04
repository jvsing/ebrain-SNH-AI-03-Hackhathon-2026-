"""Home (P03, narrowed by SCR-024): shortcuts, recent stored records and honest service status."""

import streamlit as st

from ebrain.web import logic
from ebrain.web.client import ApiClient
from ebrain.web.ui import forget
from ebrain.web.ui.common import Context, decisions, failure, header, load, memory_card, notice, open_session, plain

RECENT = 5
SHORTCUTS = (
    ("ask", "Ask Memory: find what is stored, with evidence"),
    ("add", "Add Memory: submit a source and the claims it supports"),
    ("sources", "Sources and sessions: inspect originals, or forget them"),
    ("conflicts", "Conflicts: see what disagrees and why"),
    ("history", "History: what was valid, and what was known, at a time"),
    ("mesh", "Memory Mesh: the 3D view of stored records"),
    ("agents", "Agent setup"),
)


def render(ctx: Context) -> None:
    header("Home")
    for page, label in SHORTCUTS:
        st.page_link(ctx.pages[page], label=label)

    st.subheader("Recent memories")
    found = load(lambda: ctx.api.memories(limit=RECENT), "home_memories")
    if found is not None:
        if not found.items:
            notice("empty", "No memories are stored yet. Start with **Add Memory**.")
        for item in found.items[:RECENT]:
            memory_card(ctx, item, f"home_{item.memory_id}")

    st.subheader("Recent sessions")
    sessions = load(lambda: ctx.api.sessions(limit=RECENT), "home_sessions")
    if sessions is not None:
        if not sessions.items:
            notice("empty", "No sessions are stored yet.")
        for session in sessions.items[:RECENT]:
            with st.container(border=True):
                plain(session.title or "(no title)")
                plain(
                    f"{logic.words(session.agent_kind.value)} · project {session.project} · "
                    f"{logic.fmt_time(session.submitted_at)}"
                )
                if st.button("Open session", key=f"home_session_{session.session_id}"):
                    open_session(ctx, session.session_id)

    st.subheader("Conflicts")
    conflicts = load(ctx.api.conflicts, "home_conflicts")
    if conflicts is not None:
        if conflicts.items:
            plain(f"Conflicts or held claims listed: {len(conflicts.items)}")
            st.page_link(ctx.pages["conflicts"], label="Review conflicts")
        else:
            notice("empty", "No conflicts are listed.")

    _demo(ctx)
    with st.expander("Account"):
        plain(f"Account ID: {ctx.me.user_id}\nPersonal workspace ID: {ctx.me.workspace_id or 'not created'}")
    with st.expander("System status"):
        system_status(ctx.api)


def system_status(api: ApiClient) -> None:
    outcome = api.ready()
    if outcome.ok and outcome.value is not None:
        state = outcome.value
        plain(f"Sign-in: {state.sign_in} · Database: {state.database}")
    else:
        plain("The API did not answer.")


def _demo(ctx: Context) -> None:
    with st.expander("Synthetic demonstration data"):
        st.markdown(
            "Submits a labelled, synthetic dataset through the normal pipeline into **your own** workspace. "
            "The records are stored like any others; you can forget them on Sources and sessions."
        )
        agreed = st.checkbox("Add synthetic records to my workspace", key="demo_agree")
        if st.button("Load demonstration data", disabled=not agreed, key="demo_load") and agreed:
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
