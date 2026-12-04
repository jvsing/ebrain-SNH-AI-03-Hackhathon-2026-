"""Agent setup (P08, narrowed by D-62 and D-63): how to install, sign in and connect the local bridge.

Commands only. This page asks nothing of the user's computer, so it shows no connection state, and it
claims no agent round trip: none is recorded in this build.
"""

import logging

import streamlit as st

from ebrain.runtime import runtime
from ebrain.web import cli_package
from ebrain.web.ui.common import Context, block, header, notice

log = logging.getLogger(__name__)

INSTALL_WINDOWS = """py -3.12 -m venv "$env:LOCALAPPDATA\\ebrain-cli"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m pip install "$HOME\\Downloads\\{package}"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\ebrain.exe" setup --server {server}"""

INSTALL_UNIX = """python3.12 -m venv ~/.local/share/ebrain-cli
~/.local/share/ebrain-cli/bin/python -m pip install ~/Downloads/{package}
~/.local/share/ebrain-cli/bin/ebrain setup --server {server}"""

LOGIN = """ebrain login --server {server} --agent claude-code
ebrain login --server {server} --agent codex"""

CLAUDE = "claude mcp add --scope user ebrain -- <python printed by setup> -P -m ebrain.cli mcp --agent claude-code"

CODEX = """[mcp_servers.ebrain]
command = "<python printed by setup>"
args = ["-P", "-m", "ebrain.cli", "mcp", "--agent", "codex"]
startup_timeout_sec = 30
tool_timeout_sec = 150"""


def _download() -> None:
    try:
        package = cli_package.build()
    except OSError as error:  # a file is missing from this build: offer nothing rather than a partial tool
        log.error("the command-line package could not be assembled: %s", type(error).__name__)
        notice("warning", "The download is not available on this server. Installing needs a copy of the repository.")
        return
    st.download_button(
        "Download the command-line tool",
        data=package,
        file_name=cli_package.FILE_NAME,
        mime="application/octet-stream",
        on_click="ignore",  # no rerun: the file is saved and this session stays as it is
        key="agents_download",
    )
    st.caption("Only the command-line tool and MCP bridge: no server, database or memory data.")


def render(ctx: Context) -> None:
    server = runtime().settings.app_url
    header("Agent setup")
    notice(
        "info",
        "**Command-line tool and local MCP bridge for Claude Code and Codex.** This page cannot see your "
        "computer, so it shows no connection status. A round trip with a real agent has not been recorded as "
        "verified for this build.",
    )

    st.subheader("1. Download and install")
    st.markdown(
        "You need Python 3.12. Download the command-line package, then run the commands for your system. "
        "The last line prints the exact commands that connect your agents."
    )
    _download()
    st.caption("Windows (PowerShell)")
    block(INSTALL_WINDOWS.format(server=server, package=cli_package.FILE_NAME))
    st.caption("macOS and Linux")
    block(INSTALL_UNIX.format(server=server, package=cli_package.FILE_NAME))
    st.markdown(
        "The commands expect the file in your Downloads folder under that exact name: if your browser added "
        "a number to it, rename it back. Installing fetches its libraries from the Python package index. "
        "With a copy of the repository, `pip install .` in its folder installs the same tool."
    )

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
