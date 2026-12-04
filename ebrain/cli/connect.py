"""`ebrain connect`: from an installed tool to working agent connections in one step (SCR-026).

It signs in each coding agent found on this computer, through the same `login` and with its own session
(D-62), and registers the bridge with that agent's own `mcp add` command. A sign-in that still works is
kept. Running it again is safe. It edits no agent's settings file itself.
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from ebrain.contracts import views as v

from . import account, instructions, remote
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

Say = Callable[[str], None]
Run = Callable[[Sequence[str]], tuple[int, str]]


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
    for agent, program in present.items():
        say(f"\n--- {NAMES[agent]} ---")
        if signed_in(store, agent, server):
            say("Already signed in: the existing session is kept.")
        else:
            login(store, agent, server, say=tell, ask=once, port=port)
        failure = register(agent, program, python, environment, run)
        if failure is None:
            say(f"{NAMES[agent]} is set up with E-BRAIN.")
        else:
            complete = False
            add, _ = registration(agent, program, python, environment)
            say(f"{NAMES[agent]} could not be set up automatically ({failure}). Run this yourself:")
            say("  " + " ".join(f'"{part}"' if " " in part else part for part in add))
    if complete:
        names = " and ".join(NAMES[agent] for agent in present)
        say(f"\nDone. Restart {names}, then ask: What do you remember about me? Use E-BRAIN.")
    return complete
