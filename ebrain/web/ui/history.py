"""Memory History (P11): what was valid, and what E-BRAIN knew, at chosen times (FR-027). Read-only."""

from uuid import UUID

import streamlit as st

from ebrain.contracts.vocabulary import ClaimStatus
from ebrain.web import logic
from ebrain.web.ui.common import Context, clock_inputs, header, load, memory_card, notice, plain, versions

STATUSES: tuple[ClaimStatus | None, ...] = (None, *ClaimStatus)


def _reset() -> None:
    for key in ("history_valid_day", "history_valid_time", "history_known_day", "history_known_time"):
        st.session_state[key] = None
    st.session_state.pop("history_memory", None)


def _close() -> None:
    st.session_state.pop("history_memory", None)


def render(ctx: Context) -> None:
    header("History", read_only=True, subtitle="What was valid in the world, and what E-BRAIN knew · Read-only")
    st.markdown("**Valid at** asks about the real world. **Known at** asks what E-BRAIN had recorded by then.")
    text = st.text_input("Search words (optional)", key="history_q", max_chars=200)
    left, right = st.columns(2)
    project = left.text_input("Project label (optional)", key="history_project", max_chars=200)
    status = right.selectbox(
        "Status",
        STATUSES,
        key="history_status",
        format_func=lambda x: "Any status" if x is None else logic.STATUS_LABELS[x],
    )
    clock_inputs("history")
    st.button("Reset to current", key="history_reset", on_click=_reset)

    state = st.session_state
    valid = logic.clock(state.get("history_valid_day"), state.get("history_valid_time"))
    known = logic.clock(state.get("history_known_day"), state.get("history_known_time"))
    for name, title in (("valid", "Valid at"), ("known", "Known at")):
        if state.get(f"history_{name}_time") is not None and state.get(f"history_{name}_day") is None:
            notice("warning", f"**{title}:** a time without a date is ignored.")
    historical = valid is not None or known is not None
    if historical:
        notice("info", "**Historical view · read-only.** This is not necessarily what is true now.")

    selected: UUID | None = state.get("history_memory")
    if selected is not None:
        st.button("Close detail", key="history_close", on_click=_close)
        detail = load(lambda: ctx.api.memory(selected), "history_detail", "Loading versions…")
        if detail is not None:
            plain(f"{detail.memory.subject} · {detail.memory.predicate}")
            versions(detail.versions)
            if st.button("Open the current record and its evidence", key="history_open"):
                ctx.go("evidence", memory=str(selected))
        st.divider()

    found = load(
        lambda: ctx.api.memories(
            q=text.strip() or None,
            project=project.strip() or None,
            status=status,
            valid_at=valid,
            known_at=known,
        ),
        "history",
        "Loading memories…",
    )
    if found is None:
        return
    plain(f"Showing: valid at {logic.fmt_time(found.valid_at)} · known at {logic.fmt_time(found.known_at)}")
    if not found.items:
        notice("empty", "**Unknown.** Nothing stored matches at these times.")
    for memory in found.items:
        memory_card(ctx, memory, f"history_{memory.memory_id}", historical, link=False)
        if st.button("Show recorded versions", key=f"versions_{memory.memory_id}"):
            st.session_state["history_memory"] = memory.memory_id
            st.rerun()
