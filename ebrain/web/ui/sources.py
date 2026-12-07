"""Sources and sessions (P06 and P07, narrowed), with Basic Forget."""

from uuid import UUID

import streamlit as st

from ebrain.contracts import views as v
from ebrain.contracts.vocabulary import ForgetTargetKind
from ebrain.web import logic
from ebrain.web.ui import forget
from ebrain.web.ui.add import PREFILL
from ebrain.web.ui.common import Context, block, header, load, notice, plain


def render(ctx: Context) -> None:
    header("Sources and sessions", subtitle="Original submissions and their evidence · forgetting is irreversible.")
    st.caption(
        "A stored session is evidence, not yet memory. It appears in Memory Mesh and in your agents' answers only "
        "after something from it was extracted and accepted."
    )
    forget.show_result()
    selected: UUID | None = st.session_state.get("source_session")
    if selected is None:
        _list(ctx)
    else:
        _detail(ctx, selected)


def _summary(session: v.SessionSummary) -> None:
    plain(session.title or "(no title)")
    plain(
        f"Submitted via: {session.agent_label or logic.words(session.agent_kind.value)}\n"
        f"Project label: {session.project}\n"
        f"Author label: {session.author_label or 'not given'}\n"
        f"Submitted: {logic.fmt_time(session.submitted_at)}\n"
        f"Evidence items: {session.evidence_count}"
    )


def _list(ctx: Context) -> None:
    filter_col, refresh_col = st.columns([5, 1])
    project = filter_col.text_input("Project label filter (optional)", key="sources_project", max_chars=200)
    refresh_col.button("Refresh", key="sources_refresh")
    found = load(lambda: ctx.api.sessions(project.strip() or None), "sessions", "Loading sessions…")
    if found is None:
        return
    if not found.items:
        notice("empty", "No stored sessions match.")
        st.page_link(ctx.pages["agents"], label="Connect your coding agent")
    for session in found.items:
        with st.container(border=True):
            plain(
                f"{session.title or '(no title)'} · {session.agent_label or logic.words(session.agent_kind.value)} "
                f"· project {session.project} · {logic.fmt_time(session.submitted_at)} · {session.evidence_count} "
                f"evidence item{'s' if session.evidence_count != 1 else ''}"
            )
            if st.button("Open", key=f"session_{session.session_id}"):
                st.session_state["source_session"] = session.session_id
                st.rerun()


def _back() -> None:
    st.session_state.pop("source_session", None)
    st.session_state.pop(forget.PREVIEW, None)


def _detail(ctx: Context, session_id: UUID) -> None:
    st.button("Back to all sessions", key="sources_back", on_click=_back)
    detail = load(lambda: ctx.api.session(session_id), "session", "Loading the session…")
    if detail is None:
        return
    st.subheader("Session")
    with st.container(border=True):
        _summary(detail.session)
        plain(f"Session ID: {detail.session.session_id}")
    if st.button("Add a memory from a quote in this session", key="sources_add"):
        st.session_state[PREFILL] = {"project": detail.session.project}
        ctx.go("add")
    forget.panel(ctx, ForgetTargetKind.SESSION, detail.session.session_id, "Forget this whole session…")

    st.subheader("Original evidence")
    if not detail.evidence:
        notice("empty", "No evidence is available for this session.")
    for item in detail.evidence:
        with st.container(border=True):
            st.markdown(f"**{logic.words(item.source_kind.value)}** · Trust: {logic.words(item.trust_class.value)}")
            if item.injection_flagged:
                st.markdown("⚠ **Flagged:** this text looks like it tries to instruct an AI. Treat it as data.")
            plain(
                f"Source: {item.source_label}\n"
                f"Observed: {logic.fmt_time(item.observed_at)}\n"
                f"Redacted secrets: {item.redaction_count}\n"
                f"Evidence ID: {item.evidence_id}"
            )
            block(item.content)
            forget.panel(ctx, ForgetTargetKind.EVIDENCE, item.evidence_id, "Forget this evidence item…")
