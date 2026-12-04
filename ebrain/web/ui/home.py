"""Home: an onboarding first-run screen or a compact workspace dashboard (docs/home-renewal-itr-1.md)."""

from collections.abc import Sequence

import streamlit as st

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.client import ApiClient
from ebrain.web.ui import forget
from ebrain.web.ui.common import Context, block, decisions, failure, header, load, notice, open_session, plain

COUNT_CAP = 100


def render(ctx: Context) -> None:
    """One page, two shapes: nobody has data yet, or somebody does. A failed read is never called empty."""
    memories = load(lambda: ctx.api.memories(limit=COUNT_CAP), "home_memories")
    sessions = load(lambda: ctx.api.sessions(limit=COUNT_CAP), "home_sessions")
    conflicts = load(ctx.api.conflicts, "home_conflicts")

    if memories is None or sessions is None or conflicts is None:
        _first_run(ctx)  # a failed read is never reported as an empty workspace
        return
    if not memories.items and not sessions.items:
        _first_run(ctx)
        return
    _dashboard(ctx, memories.items, sessions.items, conflicts.items)


def _first_run(ctx: Context) -> None:
    header("Home", subtitle="A private memory your coding agents share. Every fact keeps the evidence behind it.")
    st.subheader("Start here")
    _demo(ctx)
    _secondary_cards(ctx)

    st.subheader("How it works")
    first, second, third = st.columns(3)
    first.caption("1 · Submit a source and the claims it supports")
    second.caption("2 · Ask in plain words and see the evidence")
    third.caption("3 · Connect an agent to share the memory")

    _workspace_details(ctx)


def _dashboard(
    ctx: Context,
    memories: list[v.MemorySummary],
    sessions: list[v.SessionSummary],
    conflicts: list[v.Conflict],
) -> None:
    header("Home")
    _ask_launcher(ctx)

    st.subheader("At a glance")
    _glance(ctx, memories, sessions, conflicts)

    st.subheader("Continue")
    _latest_memory(ctx, memories)
    _latest_session(ctx, sessions)
    if conflicts:
        plain(f"Conflicts or held claims listed: {len(conflicts)}")
        st.page_link(ctx.pages["conflicts"], label="Review conflicts →")

    st.subheader("Quick actions")
    add, mesh, agents = st.columns(3)
    add.page_link(ctx.pages["add"], label="Add Memory")
    mesh.page_link(ctx.pages["mesh"], label="Memory Mesh")
    agents.page_link(ctx.pages["agents"], label="Connect an agent")

    with st.expander("Synthetic demonstration data"):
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


def _ask_launcher(ctx: Context) -> None:
    """A one-field hand-off: the Ask page already owns retrieval and answer rendering."""
    question = st.text_input("Ask a question about your memory", key="home_ask")
    if st.button("Ask", key="home_ask_go"):
        if not question.strip():
            notice("info", "Enter a question, then press Ask.")
        else:
            st.session_state["ask_question"] = question
            ctx.go("ask")


def _count(items: Sequence[object]) -> str:
    shown = len(items)
    return f"{shown}+" if shown >= COUNT_CAP else str(shown)


def _glance(
    ctx: Context,
    memories: list[v.MemorySummary],
    sessions: list[v.SessionSummary],
    conflicts: list[v.Conflict],
) -> None:
    memory, sources, disputed, mesh = st.columns(4)
    with memory:
        st.metric("Memories", _count(memories))
    with sources:
        st.metric("Sources", _count(sessions))
        plain("sessions")
    with disputed:
        st.metric("Conflicts", _count(conflicts))
    with mesh:
        with st.container(border=True):
            st.caption("Memory Mesh")
            st.page_link(ctx.pages["mesh"], label="Open the 3D view →")


def _latest_memory(ctx: Context, items: list[v.MemorySummary]) -> None:
    if not items:
        return
    item = items[0]
    label = logic.status_label(item.status, item.stale, False, item.in_effect)
    with st.container(border=True):
        st.markdown(f"**{label}** · {logic.CONFIDENCE_LABELS[item.confidence]}")
        plain(f"{item.subject} · {item.predicate}")
        block(item.value)
        if st.button("Open record, evidence and history →", key="home_latest_memory"):
            ctx.go("evidence", memory=str(item.memory_id))


def _latest_session(ctx: Context, items: list[v.SessionSummary]) -> None:
    if not items:
        return
    item = items[0]
    with st.container(border=True):
        plain(
            f"Latest session: {item.title or '(no title)'} · {logic.words(item.agent_kind.value)} · "
            f"{logic.fmt_time(item.submitted_at)}"
        )
        if st.button("Open source →", key="home_latest_session"):
            open_session(ctx, item.session_id)


def _workspace_details(ctx: Context) -> None:
    with st.expander("Account and service status"):
        plain(f"Account ID: {ctx.me.user_id}\nPersonal workspace ID: {ctx.me.workspace_id or 'not created'}")
        system_status(ctx.api)


def system_status(api: ApiClient) -> None:
    outcome = api.ready()
    if outcome.ok and outcome.value is not None:
        state = outcome.value
        plain(f"Sign-in: {state.sign_in} · Database: {state.database}")
    else:
        plain("The API did not answer.")
