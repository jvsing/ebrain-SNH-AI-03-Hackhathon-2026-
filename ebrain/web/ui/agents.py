"""Agent setup (P08, narrowed by D-62 and D-63). Text only until the CLI and bridge slice is delivered:
no commands, buttons or connection indicators for software this build does not contain."""

import streamlit as st

from ebrain.web.ui.common import Context, header, notice


def render(ctx: Context) -> None:
    header("Agent setup")
    notice(
        "empty",
        "**Not available yet.** The E-BRAIN command-line tool and the MCP bridge are not part of this build. "
        "There is nothing to install or connect, so no connection status is shown.",
    )
    st.subheader("What is planned for this release")
    st.markdown(
        "- A command-line tool that signs in through your own browser and holds its own session, one per agent "
        "connection.\n"
        "- A local MCP bridge for **Claude Code** and **Codex**, running on your machine.\n"
        "- Through it, an agent can ask for accepted context, read evidence, and submit what it observed with "
        "an exact quote. E-BRAIN decides what is accepted.\n"
        "- Every agent call is checked live with the sign-in service, so signing out or losing the account "
        "applies to agents too."
    )
    st.subheader("What you can do now")
    st.markdown("Enter information yourself with the structured form. No agent is needed for that.")
    st.page_link(ctx.pages["add"], label="Add Memory")
    st.markdown("Web assistants and remote connectors are listed under **Coming soon**.")
    st.page_link(ctx.pages["coming-soon"], label="Coming soon")
