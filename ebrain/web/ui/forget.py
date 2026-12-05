"""Basic Forget (FR-038, BR-020): preview first, then an explicit, irreversible confirmation."""

from uuid import UUID

import streamlit as st

from ebrain.contracts import views as v
from ebrain.contracts.vocabulary import ForgetTargetKind
from ebrain.web import logic
from ebrain.web.client import Kind
from ebrain.web.ui import loading
from ebrain.web.ui.common import Context, failure, notice, plain

PREVIEW = "forget_preview"
RESULT = "forget_result"
# Anything on screen that may quote forgotten content.
DERIVED_STATE = ("ask_result", "add_preview", "add_receipt", "history_memory", "demo_result")


def show_result() -> None:
    """The outcome of the last confirmation, shown once."""
    outcome = st.session_state.pop(RESULT, None)
    if outcome is None:
        return
    if outcome.ok:
        receipt: v.ForgetReceipt = outcome.value
        notice("success", "**Forgotten.** The server returned this receipt.")
        plain(
            f"Operation: {receipt.operation_id}\n"
            f"Completed: {logic.fmt_time(receipt.completed_at)}\n"
            f"Evidence items purged: {receipt.purged_evidence_items}\n"
            f"Memories purged: {receipt.purged_memories}"
        )
        st.caption("This receipt does not claim that provider backups are erased.")
    else:
        failure(outcome, "forget_confirm")


def panel(ctx: Context, kind: ForgetTargetKind, target_id: UUID, label: str) -> None:
    preview: v.ForgetPreview | None = st.session_state.get(PREVIEW)
    key = f"{kind.value}_{target_id}"
    if preview is None or (preview.target_kind, preview.target_id) != (kind, target_id):
        if st.button(label, key=f"preview_{key}", help="Shows the effect first. Nothing is removed yet."):
            loading.tick("Preparing the Forget preview")
            with st.spinner("Preparing the preview…"):
                outcome = ctx.api.forget_preview(v.ForgetRequest(target_kind=kind, target_id=target_id))
                if outcome.ok:
                    st.session_state[PREVIEW] = outcome.value
            if outcome.ok:
                st.rerun()
            failure(outcome, f"forget_preview_{key}", retry=False)
        return

    with st.container(border=True):
        st.markdown(f"⚠ **Forget preview: this {kind.value.lower()}.** Nothing has been removed yet.")
        plain(
            f"Sessions affected: {preview.sessions}\n"
            f"Evidence items affected: {preview.evidence_items}\n"
            f"Memories affected: {preview.memories}\n"
            f"Dependent memories to re-evaluate: {preview.dependents}"
        )
        for warning in preview.warnings:
            plain(f"Warning: {warning}")
        st.markdown(
            "**This is irreversible.** There is no undo or restore. Copies that already left E-BRAIN, for example "
            "in an agent's conversation, are not recalled. Detection of re-submitted content has limits: a "
            "reworded copy may not be recognised."
        )
        understood = st.checkbox("I understand this cannot be undone", key=f"ack_{key}_{preview.revision}")
        left, right = st.columns(2)
        confirmed = left.button(
            "Forget permanently (irreversible)",
            key=f"confirm_{key}",
            disabled=not understood,
        )
        if right.button("Cancel", key=f"cancel_{key}"):
            del st.session_state[PREVIEW]
            st.rerun()
        if not understood:
            st.caption("Tick the box to enable the confirmation.")
        if confirmed and understood:
            request = v.ForgetConfirm(
                target_kind=kind, target_id=target_id, expected_revision=preview.revision, confirm=True
            )
            loading.tick("Forgetting")
            with st.spinner("Forgetting…"):
                done = ctx.api.forget_confirm(request)
                # Recorded before anything else can interrupt the run; a preview is good for one attempt.
                st.session_state.pop(PREVIEW, None)
                st.session_state[RESULT] = done
                if done.ok or done.uncertain_write or done.kind is Kind.STALE:
                    for name in DERIVED_STATE:
                        st.session_state.pop(name, None)
                if done.ok and kind is ForgetTargetKind.SESSION:
                    st.session_state.pop("source_session", None)
            st.rerun()
