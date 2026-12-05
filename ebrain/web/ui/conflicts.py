"""Conflicts (P10). Read-only: there is no way to pick a winner; only new evidence changes a conflict (BR-009)."""

import streamlit as st

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.ui.add import PREFILL
from ebrain.web.ui.common import Context, evidence_card, header, load, memory_card, notice, plain

KINDS = {"DISPUTED": "◐ Disputed", "QUARANTINED": "▢ Quarantined", "NEEDS_REVIEW": "◌ Needs review"}


def render(ctx: Context) -> None:
    header("Conflicts", read_only=True, subtitle="Disagreements are kept, not resolved · Read-only")
    st.markdown("Nobody picks a winner here. A conflict changes only when new evidence is evaluated.")
    filter_col, refresh_col = st.columns([5, 1])
    project = filter_col.text_input("Project label filter (optional)", key="conflicts_project", max_chars=200)
    refresh_col.button("Refresh", key="conflicts_refresh")
    found = load(lambda: ctx.api.conflicts(project.strip() or None), "conflicts", "Loading conflicts…")
    if found is None:
        return
    if not found.items:
        notice("empty", "No conflicts or held claims are listed.")
    for number, conflict in enumerate(found.items):
        _conflict(ctx, number, conflict)


def _conflict(ctx: Context, number: int, conflict: v.Conflict) -> None:
    with st.container(border=True):
        st.markdown(f"**{KINDS[conflict.kind]}**")
        plain(f"{conflict.subject} · {conflict.predicate}\nScope: {logic.fmt_scope(conflict.scope)}")
        # Two sides read better side by side; more than two stay stacked to preserve readability.
        columns = st.columns(len(conflict.sides)) if len(conflict.sides) <= 2 else None
        for index, side in enumerate(conflict.sides):
            key = f"conflict_{number}_{index}"
            holder = columns[index] if columns is not None else st.container()
            with holder:
                st.markdown(f"**Side {index + 1}**")
                memory_card(ctx, side.memory, key)
                with st.expander("Evidence for this side"):
                    if not side.evidence:
                        notice("empty", "No evidence is available for this side.")
                    for place, item in enumerate(side.evidence):
                        evidence_card(ctx, item, f"{key}_{place}")
        if st.button("Add evidence about this", key=f"conflict_add_{number}"):
            projects = {side.memory.project for side in conflict.sides}
            st.session_state[PREFILL] = {
                "project": projects.pop() if len(projects) == 1 else "general",
                "subject": conflict.subject,
                "predicate": conflict.predicate,
                "scope": "\n".join(f"{k}={val}" for k, val in sorted(conflict.scope.items())),
            }
            ctx.go("add")
