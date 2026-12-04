"""Evidence view (FR-032, MVP form): a stored answer snapshot or one memory record, opened by query parameter.

An unknown, foreign or forgotten ID shows the same plain "Unavailable" (BR-043).
"""

import streamlit as st

from ebrain.contracts import views as v
from ebrain.contracts.vocabulary import EvidenceRole, ForgetTargetKind
from ebrain.web import logic
from ebrain.web.ui import forget
from ebrain.web.ui.common import Context, block, evidence_card, header, load, memory_card, notice, plain, versions

ROLES = (
    (EvidenceRole.SUPPORTING, "Supporting"),
    (EvidenceRole.OPPOSING, "Opposing"),
    (EvidenceRole.MISSING, "Missing"),
)


def render(ctx: Context) -> None:
    header("Evidence", read_only=True, subtitle="Trace a claim to its sources, quotes and history · Read-only")
    forget.show_result()
    params = st.query_params.to_dict()
    if not logic.has_target(params):
        _open_form(ctx)
        return
    if st.button("Close this record", key="evidence_close"):
        ctx.go("evidence")
    target = logic.target_from(params)
    if target is None:
        notice("empty", "**Unavailable.**")
    elif target.kind == "snapshot":
        found = load(lambda: ctx.api.evidence(target.id), "snapshot", "Loading the evidence…")
        if found is not None:
            _snapshot(ctx, found)
    else:
        detail = load(lambda: ctx.api.memory(target.id), "memory", "Loading the record…")
        if detail is not None:
            _memory(ctx, detail)


def _open_form(ctx: Context) -> None:
    st.markdown(
        "Open an evidence link here. Opening a link in a new tab starts a new, signed-out session, so paste "
        "the link (or its ID) after signing in."
    )
    pasted = st.text_input("Evidence link or ID", key="evidence_link", max_chars=500)
    kind = st.radio(
        "If you pasted only an ID, it is",
        logic.TARGET_KINDS,
        key="evidence_kind",
        format_func=lambda x: "An answer's evidence snapshot" if x == "snapshot" else "A memory record",
    )
    if st.button("Open", key="evidence_open"):
        target = logic.parse_link(pasted)
        if target is None:
            value = logic.parse_uuid(pasted)
            target = logic.Target(kind, value) if value else None
        if target is None:
            notice("error", "That is not an E-BRAIN evidence link or record ID.")
        else:
            ctx.go("evidence", **{target.kind: str(target.id)})


def _snapshot(ctx: Context, snapshot: v.Snapshot) -> None:
    st.subheader("Evidence for an answer, as answered")
    if snapshot.question is not None:
        plain(f"Question: {snapshot.question}")
    plain(
        f"Answered: {logic.fmt_time(snapshot.created_at)}\n"
        f"Valid at: {logic.fmt_time(snapshot.valid_at)} · Known at: {logic.fmt_time(snapshot.known_at)}\n"
        f"Rule set: {snapshot.rule_set_version}\n"
        f"Snapshot ID: {snapshot.snapshot_id}"
    )
    st.caption("These are the records used then. Open a record to see its current state.")
    if snapshot.unavailable:
        notice("empty", "**Unavailable:** some content of this answer can no longer be shown.")
    if not snapshot.items:
        notice("empty", "No evidence items can be shown.")
    for role, title in ROLES:
        items = [(n, item) for n, item in enumerate(snapshot.items) if item.role is role]
        if items:
            st.subheader(title)
        for number, item in items:
            if item.description:
                with st.container(border=True):
                    if role is EvidenceRole.MISSING:
                        st.markdown("✕ **Missing evidence**")
                    plain(item.description)
            if item.memory:
                memory_card(ctx, item.memory, f"snapshot_{number}", historical=True)
            if item.evidence:
                evidence_card(ctx, item.evidence, f"snapshot_{number}")


def _memory(ctx: Context, detail: v.MemoryDetail) -> None:
    st.subheader("Memory record")
    memory_card(ctx, detail.memory, "record", link=False)
    block(f"Memory ID: {detail.memory.memory_id}")

    st.subheader("Evidence")
    if not detail.evidence:
        notice("empty", "No evidence is available for this record.")
    for number, item in enumerate(detail.evidence):
        evidence_card(ctx, item, f"record_{number}")

    st.subheader("Relations")
    if not detail.relations:
        notice("empty", "No stored relations.")
    for number, relation in enumerate(detail.relations):
        with st.container(border=True):
            direction = "from this record to the other" if relation.direction == "OUT" else "from the other to this one"
            st.markdown(f"**{logic.words(relation.type.value)}** · {direction}")
            st.markdown(logic.status_label(relation.status))
            plain(relation.label)
            if st.button("Open related record", key=f"relation_{number}"):
                ctx.go("evidence", memory=str(relation.memory_id))

    versions(detail.versions)
    st.subheader("Forget")
    forget.panel(ctx, ForgetTargetKind.MEMORY, detail.memory.memory_id, "Forget this memory…")
