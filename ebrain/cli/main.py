"""`ebrain` and `python -m ebrain.cli`."""

import argparse
import io
import os
import sys
from collections.abc import Sequence

from ebrain import __version__

from . import account, capture, connect, history, hook, instructions, remote
from .errors import CliError
from .storage import AGENTS, CredentialStore


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="ebrain", description="E-BRAIN sign-in and local MCP bridge.")
    top.add_argument("--version", action="version", version=__version__)
    commands = top.add_subparsers(dest="command", required=True)

    def command(name: str, text: str, agent: bool | None) -> argparse.ArgumentParser:
        made = commands.add_parser(name, help=text, description=text)
        if agent is not None:
            made.add_argument("--agent", choices=sorted(AGENTS), required=agent, help="the agent connection")
        return made

    login = command("login", "Acknowledge the notice, then sign in with GitHub in your browser.", True)
    login.add_argument("--server", required=True, help="E-BRAIN address, https://...")
    logout = command("logout", "End this agent connection's session and remove it from this computer.", True)
    logout.add_argument("--force", action="store_true", help="remove it here even if the server cannot confirm")
    command("whoami", "Show who each agent connection is signed in as, as confirmed by the server.", False)
    command("mcp", "Run the stdio MCP bridge (started by the agent, not by hand).", True)
    together = command("connect", "Sign in and set up every coding agent found on this computer.", False)
    together.add_argument("--server", required=True, help="E-BRAIN address, https://...")
    kept = commands.add_parser("capture", help="Save unsaved sessions as evidence when they end (off by default).")
    kept.add_argument("action", choices=["on", "off", "status", "flush"])
    kept.add_argument("--agent", choices=sorted(AGENTS), help="one agent; otherwise both")
    kept.add_argument("--quiet", action="store_true", help=argparse.SUPPRESS)
    past = commands.add_parser("history", help="Preview and approve earlier sessions to restore.")
    past.add_argument("action", choices=["preview", "approve", "status", "clear"])
    past.add_argument("--agent", choices=sorted(AGENTS), help="one agent's sessions; otherwise both")
    past.add_argument("--days", type=int, help="how far back, for example 7, 14, 30 or 50")
    past.add_argument("--since", help="or from this date, YYYY-MM-DD")
    past.add_argument("--project", help="only sessions of this project label")
    setup = command("setup", "Print the configuration lines for Claude Code and Codex.", None)
    setup.add_argument("--server", help="E-BRAIN address; taken from a stored session if omitted")
    return top


def _known_server(store: CredentialStore) -> str | None:
    for agent in sorted(AGENTS):
        try:
            found = store.load(agent)
        except CliError:
            continue
        if found:
            return found.server
    return None


def run(arguments: argparse.Namespace) -> int:
    store = CredentialStore()
    if arguments.command == "mcp":
        from ebrain.mcp import server as mcp_server  # the protocol library is loaded only when it is used

        from .connection import Connection

        if capture.waiting(store.home, arguments.agent):
            hook.start_worker(store.home, arguments.agent)  # sessions that could not be sent earlier
        mcp_server.serve(Connection(store, arguments.agent))
        return 0
    if arguments.command == "capture":
        return connect.capture_command(store, arguments.action, arguments.agent, quiet=arguments.quiet)
    if arguments.command == "history":
        if arguments.action == "status":
            print(history.progress(store.home))
        elif arguments.action == "clear":
            history.clear(store.home)
            print("The restore approval was removed. What was already saved stays in E-BRAIN.")
        else:
            connect.restore(
                store.home,
                days=arguments.days,
                since=arguments.since,
                project=arguments.project,
                agents=[arguments.agent] if arguments.agent else sorted(AGENTS),
                approval=arguments.action == "approve",
            )
        return 0
    if arguments.command == "connect":
        agents = [arguments.agent] if arguments.agent else None
        return 0 if connect.connect(store, arguments.server, agents=agents) else 1
    if arguments.command == "login":
        account.login(store, arguments.agent, arguments.server)
    elif arguments.command == "logout":
        account.logout(store, arguments.agent, force=arguments.force)
    elif arguments.command == "whoami":
        agents = [arguments.agent] if arguments.agent else sorted(AGENTS)
        return 0 if account.whoami(store, agents) else 1
    else:
        server = remote.normalize_server(arguments.server) if arguments.server else _known_server(store)
        print(instructions.configuration(server, os.environ))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")  # a narrow console never turns a message into a crash
    arguments = parser().parse_args(argv)
    try:
        return run(arguments)
    except CliError as problem:
        print(f"ebrain: {problem}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("ebrain: cancelled", file=sys.stderr)
        return 130
    except Exception as problem:  # a traceback could carry a request with a token
        print(f"ebrain: unexpected failure ({type(problem).__name__})", file=sys.stderr)
        return 1
