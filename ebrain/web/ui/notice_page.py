"""The versioned pilot notice, acknowledged once before the Personal workspace exists (FR-050, BR-045)."""

import streamlit as st

from ebrain.web.client import ApiClient
from ebrain.web.ui import loading
from ebrain.web.ui.common import failure, load, notice, plain


def render(api: ApiClient) -> None:
    st.title("Pilot notice")
    st.markdown("Read and acknowledge the notice before any memory feature opens. Nothing is shown until then.")
    view = load(api.notice, "notice", "Loading the notice…")
    if view is None:
        return
    with st.container(border=True):
        plain(view.text)
        plain(f"Notice version: {view.version}")
    read = st.checkbox("I have read this notice", key=f"notice_read_{view.version}")
    clicked = st.button("Acknowledge and continue", disabled=not read, key="notice_ack")
    if not read:
        st.caption("Tick the box to continue.")
    if clicked and read:
        loading.tick("Saving your acknowledgment")
        with st.spinner("Saving your acknowledgment…"):
            outcome = api.acknowledge_notice(view.version)
        if outcome.ok and outcome.value is not None and outcome.value.notice_acknowledged:
            st.rerun()
        if outcome.ok:
            notice("error", "The server did not record the acknowledgment.")
        else:
            failure(outcome, "notice_ack")
