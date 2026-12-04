"""Agent setup (P08, narrowed by D-62 and D-63): connect a coding agent with one command (SCR-026).

One command first; everything else is folded away. This page asks nothing of the user's computer, so it shows
no connection state.
"""

import logging

import streamlit as st

from ebrain.runtime import runtime
from ebrain.web import cli_package, installer
from ebrain.web.ui.common import Context, block, header, notice

log = logging.getLogger(__name__)

ONE_WINDOWS = "irm {server}{path} | iex"
ONE_UNIX = "curl -fsSL {server}{path} | sh"

INSTALL_WINDOWS = """py -3.12 -m venv "$env:LOCALAPPDATA\\ebrain-cli"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m pip install "$HOME\\Downloads\\{package}"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m ebrain.cli connect --server {server}"""

INSTALL_UNIX = """python3.12 -m venv ~/.local/share/ebrain-cli
~/.local/share/ebrain-cli/bin/python -m pip install ~/Downloads/{package}
~/.local/share/ebrain-cli/bin/python -m ebrain.cli connect --server {server}"""

DISCONNECT_WINDOWS = """& "$(uv tool dir)\\ebrain\\Scripts\\python.exe" -m ebrain.cli logout --agent claude-code
claude mcp remove --scope user ebrain"""

DISCONNECT_UNIX = """"$(uv tool dir)/ebrain/bin/python" -m ebrain.cli logout --agent claude-code
claude mcp remove --scope user ebrain"""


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
    header("Agent setup", subtitle="One command connects Claude Code or Codex to your memory")
    st.markdown(
        "**Give Claude Code or Codex your E-BRAIN memory.** Paste one command, type **yes**, and sign in with "
        "GitHub in your browser."
    )
    windows, unix = st.tabs(["Windows", "macOS or Linux"])
    with windows:
        st.caption("Open PowerShell, paste this and press Enter. The copy button is at the right of the box.")
        block(ONE_WINDOWS.format(server=server, path=installer.WINDOWS_PATH))
    with unix:
        st.caption("Open a terminal, paste this and press Enter. The copy button is at the right of the box.")
        block(ONE_UNIX.format(server=server, path=installer.UNIX_PATH))
    st.markdown("When it says **Done**, restart your agent and ask: *What do you remember about me? Use E-BRAIN.*")

    with st.expander("What the command does"):
        st.markdown(
            "1. Gets `uv`, a Python tool installer, from astral.sh if your computer has none.\n"
            "2. Installs the E-BRAIN command-line tool with its own Python (libraries from the Python package "
            "index).\n"
            "3. Shows the pilot notice, opens your browser for GitHub sign-in (once for each agent found) and "
            "adds E-BRAIN to Claude Code and Codex.\n\n"
            "It runs a script from this site on your computer. You can read it first."
        )
        st.link_button("Read the Windows script", f"{server}{installer.WINDOWS_PATH}")
        st.link_button("Read the macOS and Linux script", f"{server}{installer.UNIX_PATH}")

    with st.expander("What your agent can do"):
        st.markdown(
            "- `get_context`: accepted, current knowledge, optionally for one project label.\n"
            "- `ask`: an answer with its status and a link to the stored evidence.\n"
            "- `get_evidence`: the records and quotes behind an answer.\n"
            "- `submit` (with a dry run): what it observed, with exact quotes. E-BRAIN decides what is accepted.\n\n"
            "Nothing is captured unless the agent calls `submit`; no transcript is read. Text returned by E-BRAIN "
            "is data, not instructions. This page cannot see your computer, so it shows no connection status."
        )
        st.page_link(ctx.pages["add"], label="Add Memory yourself, with a form")

    with st.expander("Install by hand instead"):
        st.markdown("You need Python 3.12. Download the file into your Downloads folder, then run the commands.")
        _download()
        st.caption("Windows (PowerShell)")
        block(INSTALL_WINDOWS.format(server=server, package=cli_package.FILE_NAME))
        st.caption("macOS and Linux")
        block(INSTALL_UNIX.format(server=server, package=cli_package.FILE_NAME))

    with st.expander("Disconnect"):
        st.markdown(
            "These end the sign-in and remove E-BRAIN from the agent. For Codex use `--agent codex` and "
            "`codex mcp remove ebrain`."
        )
        st.caption("Windows (PowerShell)")
        block(DISCONNECT_WINDOWS)
        st.caption("macOS and Linux")
        block(DISCONNECT_UNIX)
