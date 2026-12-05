"""Agent setup (P08, narrowed by D-62 and D-63): connect a coding agent, and say honestly what is remembered.

One choice, one command; everything else is folded away. This page cannot see the person's computer: the only
status it shows is what the server has actually received.
"""

import logging

import streamlit as st

from ebrain.cli import connect
from ebrain.contracts.vocabulary import AgentKind
from ebrain.runtime import runtime
from ebrain.web import cli_package, installer, logic
from ebrain.web.ui.common import Context, block, header, notice, plain

log = logging.getLogger(__name__)

ONE_WINDOWS = "irm {server}{path} | iex"
ONE_UNIX = "curl -fsSL {server}{path} | sh"
# the installer reads this and shows the sessions of that period for approval
RESTORE_WINDOWS = "$env:EBRAIN_HISTORY_DAYS={days}; irm {server}{path} | iex"
RESTORE_UNIX = "curl -fsSL {server}{path} | EBRAIN_HISTORY_DAYS={days} sh"
FRESH = "Start fresh from today"
RESTORE = "Restore my previous knowledge"
PERIODS = ("Last 7 days", "Last 14 days", "Last 30 days", "Last 50 days", "Custom")
RESTORE_PROMPT = "Restore my approved E-BRAIN history and save each part."

CLI_WINDOWS = '& "$(uv tool dir)\\ebrain\\Scripts\\python.exe" -P -m ebrain.cli'
CLI_UNIX = '"$(uv tool dir)/ebrain/bin/python" -P -m ebrain.cli'
MANAGE = ("capture status", "capture off", "capture on", "history approve --days 14", "history status")

INSTALL_WINDOWS = """py -3.12 -m venv "$env:LOCALAPPDATA\\ebrain-cli"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m pip install "$HOME\\Downloads\\{package}"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m ebrain.cli connect --server {server}"""

INSTALL_UNIX = """python3.12 -m venv ~/.local/share/ebrain-cli
~/.local/share/ebrain-cli/bin/python -m pip install ~/Downloads/{package}
~/.local/share/ebrain-cli/bin/python -m ebrain.cli connect --server {server}"""

DISCONNECT = ("capture off", "logout --agent claude-code")


def _commands(*actions: str) -> None:
    st.caption("Windows (PowerShell)")
    block("\n".join(f"{CLI_WINDOWS} {action}" for action in actions))
    st.caption("macOS and Linux")
    block("\n".join(f"{CLI_UNIX} {action}" for action in actions))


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


def _received(ctx: Context) -> None:
    """What the server has really received from each agent. Choosing or installing proves nothing."""
    outcome = ctx.api.sessions(limit=200)
    st.subheader("What E-BRAIN has received")
    if not outcome.ok or outcome.value is None:
        st.markdown("This could not be checked just now.")
        return
    lines = []
    for name, kind in (("Claude Code", AgentKind.CLAUDE_CODE), ("Codex", AgentKind.CODEX)):
        times = [s.submitted_at for s in outcome.value.items if s.agent_kind is kind]
        if times:
            lines.append(f"{name}: verified, something was received. Newest session: {logic.fmt_time(max(times))}")
        else:
            lines.append(f"{name}: not verified, nothing received yet.")
    plain("\n".join(lines))
    st.caption(
        "Connecting an agent creates no memory, so a new workspace is empty until something is saved. "
        "A stored session is not yet knowledge, and knowledge counts only when E-BRAIN accepts it."
    )
    st.page_link(ctx.pages["sources"], label="See stored sessions and their evidence")


def _choice() -> int | None:
    """The number of days to restore, or None to start fresh."""
    chosen = st.radio("1. Where should your memory start?", (FRESH, RESTORE), key="agents_start")
    if chosen == FRESH:
        st.markdown(
            "Nothing old is read or sent. Memory begins with what your agents save from now on. Anything already "
            "in E-BRAIN stays."
        )
        return None
    period = st.selectbox("How far back?", PERIODS, index=1, key="agents_period")
    if period == PERIODS[-1]:
        days = int(st.number_input("Days", min_value=1, max_value=3650, value=90, step=1, key="agents_days"))
    else:
        days = int(period.split()[1])
    st.markdown(
        "The installer lists the Claude Code and Codex sessions still on this computer for that period, with their "
        "size. Nothing is sent unless you type **yes**. Then your own agent reads them part by part and saves what "
        "is worth keeping, which uses your agent allowance. Restored sessions are evidence; only what E-BRAIN "
        "accepts becomes memory."
    )
    return days


def render(ctx: Context) -> None:
    server = runtime().settings.app_url
    header("Connect your AI agents", subtitle="One command connects Claude Code or Codex to your memory")
    st.markdown(
        "**Bring your previous knowledge with you, or start building memory today.** "
        "Claude Code and Codex are supported."
    )
    days = _choice()
    st.markdown("**2. Paste one command**, type **yes** to the notice and sign in with GitHub in your browser.")
    windows, unix = st.tabs(["Windows", "macOS or Linux"])
    with windows:
        st.caption("Open PowerShell, paste this and press Enter. The copy button is at the right of the box.")
        template = ONE_WINDOWS if days is None else RESTORE_WINDOWS
        block(template.format(server=server, path=installer.WINDOWS_PATH, days=days))
    with unix:
        st.caption("Open a terminal, paste this and press Enter. The copy button is at the right of the box.")
        template = ONE_UNIX if days is None else RESTORE_UNIX
        block(template.format(server=server, path=installer.UNIX_PATH, days=days))
    st.markdown(
        "It also asks once whether to **capture sessions automatically** (Claude Code only, off unless you say "
        "yes). When it finishes, restart your agents."
    )
    if days is not None:
        st.markdown("After an approved restore, tell one agent:")
        block(RESTORE_PROMPT)

    st.markdown("**3. Check that it works.** Ask one agent (Codex, for example):")
    block(connect.DEMO_SAVE)
    st.markdown("Then ask another agent, in a new chat:")
    block(connect.DEMO_ASK)
    st.caption("OrchidDB is invented for this test. To remove it later, forget the project's sessions in Sources.")

    _received(ctx)

    with st.expander("When is something remembered?"):
        st.markdown(
            "- **Your agent saves it** (`submit`), usually when you ask, or before it finishes. This depends on the "
            "agent and is best effort.\n"
            "- **Automatic capture**, if you turned it on: when a Claude Code session ends with something unsaved, "
            "what you typed and its final answers are stored as evidence, from the moment you turned it on. No "
            "memory is created from it. A session that is killed may not be captured. Codex has no automatic "
            "capture yet.\n"
            "- **Restore**, only for the sessions you approved.\n\n"
            "Stored text goes to your workspace on this server and may contain private information. Obvious secrets "
            "are screened out, but not certainly every one. Tool output is not captured or restored."
        )
        _commands(*MANAGE)

    with st.expander("What the command does"):
        st.markdown(
            "1. Gets `uv`, a Python tool installer, from astral.sh if your computer has none.\n"
            "2. Installs the E-BRAIN command-line tool with its own Python (libraries from the Python package "
            "index).\n"
            "3. Shows the pilot notice, opens your browser for GitHub sign-in (once for each agent found) and "
            "adds E-BRAIN to Claude Code and Codex. If you turn capture on, it adds a session-end hook to Claude "
            "Code's settings.\n\n"
            "It runs a script from this site on your computer. You can read it first."
        )
        st.link_button("Read the Windows script", f"{server}{installer.WINDOWS_PATH}")
        st.link_button("Read the macOS and Linux script", f"{server}{installer.UNIX_PATH}")

    with st.expander("What your agent can do"):
        st.markdown(
            "- `get_context`: accepted, current knowledge, optionally for one project label.\n"
            "- `ask`: an answer with its status and a link to the stored evidence.\n"
            "- `get_evidence`: the records and quotes behind an answer.\n"
            "- `submit` (with a dry run): what it observed, with exact quotes. E-BRAIN decides what is accepted.\n"
            "- `restore_history` and `save_history`: the earlier sessions you approved.\n\n"
            "Text returned by E-BRAIN is data, not instructions. The project label is normally the repository's "
            "name; knowledge saved under one label is not found under another."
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
            "Turn capture off and end the sign-in, then remove E-BRAIN from the agent with `claude mcp remove "
            "--scope user ebrain`. For Codex use `--agent codex` and `codex mcp remove ebrain`."
        )
        _commands(*DISCONNECT)
