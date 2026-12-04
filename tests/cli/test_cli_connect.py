"""`ebrain connect` with stand-in agent programs and temporary folders. No real agent setting is ever touched.
All data is synthetic."""

import sys
from pathlib import Path

import pytest
from cli_world import browser, stored_session

from ebrain.cli import account, connect, main
from ebrain.cli.errors import CliError

SERVER = "https://ebrain.synthetic.invalid"


class Agents:
    """Stands for the agents' own `mcp add` and `mcp remove` commands."""

    def __init__(self, refuse=(), existing=()):
        self.commands: list[list[str]] = []
        self.refuse, self.existing = set(refuse), set(existing)

    def __call__(self, command):
        self.commands.append(list(command))
        program, verb = command[0], command[2]
        if program in self.refuse:
            return 1, "synthetic refusal"
        if verb == "remove":
            self.existing.discard(program)
            return 0, ""
        if program in self.existing:
            return 1, "MCP server ebrain already exists"
        return 0, ""


class Logins:
    def __init__(self):
        self.agents: list[str] = []
        self.answers: list[str] = []

    def __call__(self, store, agent, server, *, say, ask, port):
        say("SYNTHETIC notice\n\nNotice version: synthetic-1\n")
        self.answers.append(ask(account.ACKNOWLEDGE))
        if self.answers[-1] != "yes":
            raise CliError("The notice was not acknowledged. Sign-in was not started and nothing was stored.")
        self.agents.append(agent)


def run(store, found, *, agents=None, logins=None, answers=("yes",), chosen=None, env=None):
    said: list[str] = []
    asked: list[str] = []
    replies = list(answers)

    def ask(prompt):
        asked.append(prompt)
        return replies.pop(0)

    done = connect.connect(
        store,
        SERVER,
        agents=chosen,
        say=said.append,
        ask=ask,
        find=found.get,
        run=agents or Agents(),
        login=logins or Logins(),
        python="/synthetic/python",
        env={} if env is None else env,
    )
    return done, "\n".join(said), asked


def test_both_agents_are_signed_in_and_registered_after_one_answer(store):
    agents, logins = Agents(), Logins()
    done, said, asked = run(store, {"claude-code": "claude", "codex": "codex"}, agents=agents, logins=logins)
    assert done and logins.agents == ["claude-code", "codex"] and logins.answers == ["yes", "yes"]
    assert len(asked) == 1 and said.count("Notice version:") == 1
    bridge = ["--", "/synthetic/python", "-P", "-m", "ebrain.cli", "mcp", "--agent"]
    assert agents.commands == [
        ["claude", "mcp", "add", "--scope", "user", "ebrain", *bridge, "claude-code"],
        ["codex", "mcp", "add", "ebrain", *bridge, "codex"],
    ]
    assert "Done. Restart Claude Code and Codex" in said


def test_only_what_is_installed_is_set_up_and_an_old_entry_is_replaced(store, home):
    agents, logins = Agents(existing={"claude"}), Logins()
    done, said, _ = run(store, {"claude-code": "claude"}, agents=agents, logins=logins, env={"EBRAIN_CLI_HOME": "/x y"})
    assert done and logins.agents == ["claude-code"] and "Codex" not in said
    assert [command[2] for command in agents.commands] == ["add", "remove", "add"]
    assert agents.commands[1] == ["claude", "mcp", "remove", "--scope", "user", "ebrain"]
    assert agents.commands[0][6:8] == ["--env", "EBRAIN_CLI_HOME=/x y"]


def test_a_refused_notice_changes_no_agent(store):
    agents = Agents()
    with pytest.raises(CliError, match="not acknowledged"):
        run(store, {"claude-code": "claude", "codex": "codex"}, agents=agents, answers=("no",))
    assert agents.commands == []


def test_an_agent_that_refuses_gets_the_line_to_run_by_hand(store):
    done, said, _ = run(store, {"claude-code": "claude", "codex": "codex"}, agents=Agents(refuse={"claude"}))
    assert not done and "could not be set up automatically (synthetic refusal)" in said
    assert "claude mcp add --scope user ebrain -- /synthetic/python" in said
    assert "Codex is set up" in said and "Done." not in said


def test_without_an_agent_nothing_is_signed_in_and_the_manual_lines_are_given(store):
    logins = Logins()
    done, said, asked = run(store, {}, logins=logins)
    assert not done and not logins.agents and not asked
    assert "No Claude Code or Codex was found" in said and "[mcp_servers.ebrain]" in said


def test_one_chosen_agent_leaves_the_other_alone(store):
    logins = Logins()
    done, _, _ = run(store, {"claude-code": "claude", "codex": "codex"}, logins=logins, chosen=["codex"])
    assert done and logins.agents == ["codex"]


def test_a_program_inside_an_editor_extension_is_found(tmp_path: Path):
    name = "codex.exe" if sys.platform == "win32" else "codex"
    inside = tmp_path / ".vscode" / "extensions" / "openai.chatgpt-1.0-synthetic" / "bin" / "platform"
    inside.mkdir(parents=True)
    (inside / name).write_bytes(b"")
    assert connect.find_program("codex", tmp_path, which=lambda _: None) == str(inside / name)
    assert connect.find_program("claude-code", tmp_path, which=lambda _: None) is None
    assert connect.find_program("claude-code", tmp_path, which=lambda wanted: f"/bin/{wanted}") == "/bin/claude"


def test_the_command_is_offered(capsys):
    with pytest.raises(SystemExit):
        main.parser().parse_args(["connect", "--help"])
    assert "--server" in capsys.readouterr().out


# with the real API and the stand-in authentication server


def test_a_real_sign_in_is_made_once_and_kept_on_the_next_run(world, api, store):
    agents = Agents()

    def sign_in(store, agent, server, *, say, ask, port):
        account.login(store, agent, server, say=say, ask=ask, port=0, open_browser=browser())

    options = {"find": {"claude-code": "claude"}.get, "run": agents, "login": sign_in, "env": {}, "say": lambda _: None}
    assert connect.connect(store, api, ask=lambda prompt: "yes", **options)
    first = store.load("claude-code")
    assert first is not None and connect.signed_in(store, "claude-code", api)

    def never(prompt):
        raise AssertionError("a working session must be kept without asking")

    assert connect.connect(store, api, ask=never, **options)
    assert store.load("claude-code") == first and len(world.active()) == 1


def test_a_session_for_another_server_is_not_taken_for_this_one(world, api, store):
    stored_session(store, world, "http://127.0.0.1:1")
    assert not connect.signed_in(store, "claude-code", api)
