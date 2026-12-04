"""`ebrain connect`: from an installed tool to working agent connections in one step (SCR-026).

It signs in each coding agent found on this computer, through the same `login` and with its own session
(D-62), and registers the bridge with that agent's own `mcp add` command. A sign-in that still works is
kept. Running it again is safe. Registration uses the agents' own commands. Session capture is asked about
once and is off unless the answer is yes; restoring earlier sessions always needs its own approval.
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from ebrain.contracts import views as v

from . import account, capture, history, instructions, remote
from .connection import Connection
from .errors import CliError, clean
from .loopback import PORT
from .storage import AGENTS, HOME_VARIABLE, CredentialStore

NAMES = {"claude-code": "Claude Code", "codex": "Codex"}
PROGRAMS = {"claude-code": "claude", "codex": "codex"}
# Where the editor extensions keep their copy of the program, for people who never installed a command line.
EXTENSIONS = {
    "claude-code": "anthropic.claude-code-*/resources/native-binary",
    "codex": "openai.chatgpt-*/bin/*",
}
EDITORS = (".vscode", ".vscode-insiders", ".cursor")
TIMEOUT = 60.0
_NOTICE_MARK = "Notice version:"
HISTORY_VARIABLE = "EBRAIN_HISTORY_DAYS"  # set by the Agent setup page's "restore" choice
CAPTURE_QUESTION = """
Automatic session capture, for Claude Code (off unless you say yes)
  If a Claude Code session ends and your agent saved nothing, or you went on after it saved, E-BRAIN keeps
  what you typed and the agent's final answers from that session: only from now on, never earlier sessions.
  It is stored in your E-BRAIN workspace on its server. It may contain private information. Obvious secrets are
  screened out, but screening cannot promise to catch every one. It is kept as evidence only: no memory is
  created from it. You can turn it off at any time.
"""
CAPTURE_ASK = "Turn on automatic session capture? [y/N] "
RESTORE_ASK = "Type yes to approve restoring these sessions (anything else cancels): "
# An invented database: forgetting the demonstration later blocks no real words from being saved.
DEMO_SAVE = (
    "For our onboarding-demo-orchid project, remember that we selected OrchidDB (an invented database for this "
    "demo) because the demo shop needs orchid snapshots. Save this decision to E-BRAIN with its exact evidence."
)
DEMO_ASK = (
    "For the onboarding-demo-orchid project, which database did we select and why? Retrieve the decision using "
    "E-BRAIN and include its evidence link."
)

Say = Callable[[str], None]
Run = Callable[[Sequence[str]], tuple[int, str]]


def command_line(python: str, action: str) -> str:
    """A line that works as typed: the tool is not necessarily on the PATH."""
    run = f'& "{python}"' if sys.platform == "win32" else f'"{python}"'
    return f"{run} -P -m ebrain.cli {action}"


def find_program(agent: str, home: Path | None = None, which: Callable[[str], str | None] = shutil.which) -> str | None:
    """The agent's own program: on the PATH, else inside its editor extension."""
    name = PROGRAMS[agent]
    found = which(name)
    if found:
        return found
    file = f"{name}.exe" if sys.platform == "win32" else name
    root = home or Path.home()
    inside = [
        path
        for editor in EDITORS
        for path in (root / editor / "extensions").glob(f"{EXTENSIONS[agent]}/{file}")
        if path.is_file()
    ]
    return str(max(inside, key=lambda path: path.stat().st_mtime)) if inside else None


def _run(command: Sequence[str]) -> tuple[int, str]:
    try:
        done = subprocess.run(  # noqa: S603 - a found program and fixed arguments, never a shell
            list(command),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as problem:
        return 1, type(problem).__name__
    return done.returncode, done.stderr or done.stdout


def registration(agent: str, program: str, python: str, env: Mapping[str, str]) -> tuple[list[str], list[str]]:
    """The agent's own commands to add the bridge, and to remove an older entry of that name."""
    home = env.get(HOME_VARIABLE, "").strip()
    settings = ["--env", f"{HOME_VARIABLE}={home}"] if home else []
    bridge = [python, "-P", "-m", "ebrain.cli", "mcp", "--agent", agent]
    scope = ["--scope", "user"] if agent == "claude-code" else []
    add = [program, "mcp", "add", *scope, "ebrain", *settings, "--", *bridge]
    return add, [program, "mcp", "remove", *scope, "ebrain"]


def register(agent: str, program: str, python: str, env: Mapping[str, str], run: Run = _run) -> str | None:
    """None when registered, otherwise what the agent's program said. An older entry is replaced."""
    add, remove = registration(agent, program, python, env)
    code, said = run(add)
    if code != 0:  # an entry of that name exists already, or the program refused
        run(remove)
        code, said = run(add)
    return None if code == 0 else clean(said.strip()[-300:])


def signed_in(store: CredentialStore, agent: str, server: str) -> bool:
    """True when this agent connection already has a session that the server honours now, for this server."""
    try:
        credential = store.load(agent)
        if credential is None or credential.server != server:
            return False
        me, _ = Connection(store, agent).call("GET", "/v1/me", v.Me)
    except CliError:
        return False
    return me.notice_acknowledged


def connect(
    store: CredentialStore,
    server: str,
    *,
    agents: Sequence[str] | None = None,
    say: Say = print,
    ask: Callable[[str], str] = input,
    find: Callable[[str], str | None] = find_program,
    run: Run = _run,
    login: Callable[..., None] = account.login,
    python: str = sys.executable,
    env: Mapping[str, str] | None = None,
    port: int = PORT,
    enable: Callable[..., object] = capture.enable,
) -> bool:
    """True when every agent found is signed in and registered."""
    server = remote.normalize_server(server)
    environment = os.environ if env is None else env
    programs = {agent: find(agent) for agent in (agents or sorted(AGENTS))}
    present = {agent: program for agent, program in programs.items() if program}
    if not present:
        say("No Claude Code or Codex was found on this computer. Install one and run this again,")
        say("or connect it by hand:\n")
        say(instructions.configuration(server, environment, python))
        return False
    say("Found: " + ", ".join(NAMES[agent] for agent in present))

    answer: list[str] = []
    shown = False

    def once(prompt: str) -> str:
        """The notice is read and answered once in this run; each sign-in records that answer."""
        if not answer:
            answer.append(ask(prompt))
        return answer[0]

    def tell(text: str) -> None:
        nonlocal shown
        if _NOTICE_MARK in text:
            if shown:
                return
            shown = True
        say(text)

    complete = True
    ready: list[str] = []
    for agent, program in present.items():
        say(f"\n--- {NAMES[agent]} ---")
        if signed_in(store, agent, server):
            say("Already signed in: the existing session is kept.")
        else:
            login(store, agent, server, say=tell, ask=once, port=port)
        failure = register(agent, program, python, environment, run)
        if failure is None:
            ready.append(agent)
            say(f"{NAMES[agent]} is signed in and E-BRAIN is registered.")
        else:
            complete = False
            add, _ = registration(agent, program, python, environment)
            say(f"{NAMES[agent]} could not be set up automatically ({failure}). Run this yourself:")
            say("  " + " ".join(f'"{part}"' if " " in part else part for part in add))
    if ready:
        _offer_capture(store.home, ready, python, environment, say, ask, enable)
    days = environment.get(HISTORY_VARIABLE, "").strip()
    if ready and days:
        say("\nRestoring earlier sessions")
        try:
            period = int(days) if days.isdigit() else None
            restore(store.home, days=period, agents=sorted(AGENTS), approval=True, say=say, ask=ask)
        except CliError as problem:
            say(f"Nothing was approved: {problem}")
    if complete:
        names = " and ".join(NAMES[agent] for agent in present)
        say(f"\nSetup finished. Restart {names}. Connecting creates no memory yet; try your first one:")
        say(f"\n  1. In one agent:  {DEMO_SAVE}")
        say(f"  2. In another, in a new chat:  {DEMO_ASK}")
    return complete


def _offer_capture(
    home: Path,
    agents: Sequence[str],
    python: str,
    env: Mapping[str, str],
    say: Say,
    ask: Callable[[str], str],
    enable: Callable[..., object],
) -> None:
    """Asked once. A later run keeps the earlier choice and only refreshes the hook."""
    if "codex" in agents:
        say("\nAutomatic capture is not available for Codex yet: Codex saves only when it calls submit.")
    agents = [agent for agent in agents if agent in capture.SUPPORTED]
    unasked = [agent for agent in agents if "enabled" not in capture.preference(home, agent)]
    wanted = [agent for agent in agents if capture.preference(home, agent).get("enabled") is True]
    if unasked:
        say(CAPTURE_QUESTION)
        try:
            yes = ask(CAPTURE_ASK).strip().lower() in {"y", "yes"}
        except EOFError:
            yes = False
        if yes:
            wanted += unasked
        else:
            for agent in unasked:
                try:
                    capture.disable(home, agent, env)
                except CliError as problem:
                    say(str(problem))
            say("Capture stays off. Turn it on later with:\n  " + command_line(python, "capture on"))
    for agent in wanted:
        _turn_on(home, agent, python, env, say, enable)


def _turn_on(
    home: Path,
    agent: str,
    python: str,
    env: Mapping[str, str],
    say: Say,
    enable: Callable[..., object] = capture.enable,
) -> bool:
    try:
        enable(home, agent, python, env)
    except (CliError, OSError) as problem:
        why = str(problem) if isinstance(problem, CliError) else type(problem).__name__
        say(f"Capture could not be turned on for {NAMES[agent]}: {why}")
        return False
    say(f"Capture is on for {NAMES[agent]}, from now. Turn it off with:\n  {command_line(python, 'capture off')}")
    return True


def capture_command(
    store: CredentialStore, action: str, agent: str | None, *, quiet: bool = False, say: Say = print
) -> int:
    agents = [agent] if agent else list(capture.SUPPORTED)
    if action != "status" and any(name not in capture.SUPPORTED for name in agents):
        say("Automatic capture is not available for Codex yet.")
        return 1
    home = store.home
    done = True
    for name in agents:
        if action == "on":
            if store.load(name) is None:
                say(f"{NAMES[name]} is not signed in, so capture stays off for it.")
                done = False
                continue
            say(CAPTURE_QUESTION) if name == agents[0] else None
            done = _turn_on(home, name, sys.executable, os.environ, say) and done
        elif action == "off":
            capture.disable(home, name)
            say(f"Capture is off for {NAMES[name]}. Anything waiting to be sent was dropped.")
        elif action == "flush":
            sent, left = capture.flush(store, name, settle=capture.SETTLE if quiet else 0.0)
            if not quiet:
                say(f"{NAMES[name]}: {sent} sessions sent, {left} waiting.")
        else:
            chosen = capture.preference(home, name)
            on = f"on since {chosen.get('since')}" if chosen.get("enabled") is True else "off"
            say(f"{NAMES[name]}: capture {on}; {capture.waiting(home, name)} waiting.")
            if capture.last(home, name):
                say(f"  Last: {capture.last(home, name)}")
    return 0 if done else 1


def restore(
    home: Path,
    *,
    days: int | None,
    since: str | None = None,
    project: str | None = None,
    agents: Sequence[str],
    approval: bool,
    say: Say = print,
    ask: Callable[[str], str] = input,
) -> bool:
    """Shows the scope. With `approval`, records it only after a typed yes. Sends nothing either way."""
    now = datetime.now(UTC)
    found = history.preview(history.start_of(days, since, now), now, agents=agents, project=project)
    say(history.describe(found))
    if not approval or not found.sessions:
        return False
    try:
        answer = ask(RESTORE_ASK)
    except EOFError:
        answer = ""
    if answer.strip().lower() != "yes":
        say("Not approved. Nothing was changed or sent.")
        return False
    history.approve(home, found)
    say('Approved. In your agent, say: "Restore my approved E-BRAIN history and save each part." It can be')
    say("stopped and continued at any time. Progress:\n  " + command_line(sys.executable, "history status"))
    return True
