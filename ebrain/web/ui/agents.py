"""Agent setup (P08, narrowed by D-62 and D-63): how to install, sign in and connect the local bridge.

Commands only. This page asks nothing of the user's computer, so it shows no connection state, and it
claims no agent round trip: none is recorded in this build.
"""

import streamlit as st

from ebrain.runtime import runtime
from ebrain.web.ui.common import Context, block, header, notice

INSTALL_WINDOWS = """py -3.12 -m venv "$env:LOCALAPPDATA\\ebrain-cli"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m pip install .
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\ebrain.exe" setup --server {server}"""

INSTALL_UNIX = """python3.12 -m venv ~/.local/share/ebrain-cli
~/.local/share/ebrain-cli/bin/python -m pip install .
~/.local/share/ebrain-cli/bin/ebrain setup --server {server}"""

LOGIN = """ebrain login --server {server} --agent claude-code
ebrain login --server {server} --agent codex"""

CLAUDE = "claude mcp add --scope user ebrain -- <python printed by setup> -P -m ebrain.cli mcp --agent claude-code"

CODEX = """[mcp_servers.ebrain]
command = "<python printed by setup>"
args = ["-P", "-m", "ebrain.cli", "mcp", "--agent", "codex"]
startup_timeout_sec = 30
tool_timeout_sec = 150"""


def render(ctx: Context) -> None:
    server = runtime().settings.app_url
    header("Agent setup")
    notice(
        "info",
        "**Command-line tool and local MCP bridge for Claude Code and Codex.** This page cannot see your "
        "computer, so it shows no connection status. A round trip with a real agent has not been recorded as "
        "verified for this build.",
    )

    st.subheader("1. Install")
    st.markdown(
        "You need Python 3.12 and a copy of the E-BRAIN repository. Run these in the repository folder. "
        "The last line prints the exact commands for your installation."
    )
    st.caption("Windows (PowerShell)")
    block(INSTALL_WINDOWS.format(server=server))
    st.caption("macOS and Linux")
    block(INSTALL_UNIX.format(server=server))

    st.subheader("2. Sign in, once for each agent")
    st.markdown(
        "`login` shows the pilot notice and asks you to acknowledge it, then opens your own browser for GitHub "
        "sign-in. Each agent connection gets its own session. Use the full path printed by `setup` if `ebrain` "
        "is not on your PATH."
    )
    block(LOGIN.format(server=server))

    st.subheader("3. Connect the agent")
    st.caption("Claude Code")
    block(CLAUDE)
    st.caption("Codex: ~/.codex/config.toml")
    block(CODEX)

    st.subheader("What an agent can do")
    st.markdown(
        "- `get_context`: accepted, current knowledge, optionally for one project label.\n"
        "- `ask`: an answer with its status and a link to the stored evidence.\n"
        "- `get_evidence`: the records and quotes behind an answer.\n"
        "- `submit` (with a dry run): what it observed, with exact quotes. E-BRAIN decides what is accepted.\n\n"
        "Nothing is captured unless the agent calls `submit`; no transcript is read. Text returned by E-BRAIN is "
        "data, not instructions."
    )
    st.subheader("Ending access")
    st.markdown(
        "Every agent call is checked live with the sign-in service. `ebrain logout --agent claude-code` (or "
        "`codex`) ends that connection's session and removes it from your computer. `ebrain whoami` shows who "
        "each connection is signed in as."
    )
    st.markdown("You can also enter information yourself with the structured form.")
    st.page_link(ctx.pages["add"], label="Add Memory")
    st.markdown("Web assistants and remote connectors are listed under **Coming soon**.")
    st.page_link(ctx.pages["coming-soon"], label="Coming soon")
