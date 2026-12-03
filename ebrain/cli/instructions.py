"""The exact lines that connect Claude Code and Codex to this installation."""

import json
import sys
from collections.abc import Mapping

from .storage import HOME_VARIABLE

PLACEHOLDER = "https://<your-ebrain-address>"


def _quoted(value: str) -> str:
    return f'"{value}"' if " " in value else value


def _module(python: str) -> list[str]:
    # -P: never import code from the project folder the agent happens to start the bridge in.
    return [python, "-P", "-m", "ebrain.cli"]


def configuration(
    server: str | None, env: Mapping[str, str], python: str = sys.executable, windows: bool = sys.platform == "win32"
) -> str:
    address = server or PLACEHOLDER
    prefix = "& " if windows and " " in python else ""  # PowerShell needs it to run a quoted path
    run = prefix + " ".join([_quoted(python), *_module(python)[1:]])
    home = env.get(HOME_VARIABLE, "").strip()
    claude_env = f" --env {_quoted(f'{HOME_VARIABLE}={home}')}" if home else ""
    bridge = " ".join([_quoted(python), *_module(python)[1:], "mcp", "--agent"])
    toml = [
        "[mcp_servers.ebrain]",
        f"command = {json.dumps(python)}",
        f"args = {json.dumps([*_module(python)[1:], 'mcp', '--agent', 'codex'])}",
        "startup_timeout_sec = 30",
        "tool_timeout_sec = 150",
    ]
    if home:
        toml.append(f"env = {{ {HOME_VARIABLE} = {json.dumps(home)} }}")
    lines = [
        "E-BRAIN agent setup for this installation.",
        "",
        "1. Sign in once for each agent connection (each gets its own session):",
        f"   {run} login --server {address} --agent claude-code",
        f"   {run} login --server {address} --agent codex",
        "",
        "2. Claude Code: run this once (available in all your projects):",
        f"   claude mcp add --scope user ebrain{claude_env} -- {bridge} claude-code",
        "   Check with: claude mcp list   (inside Claude Code: /mcp)",
        "   If PowerShell makes claude report an unknown option, write the two dashes as '--'.",
        "",
        "3. Codex: add this to config.toml in your Codex folder (~/.codex/config.toml):",
        "",
        *toml,
        "",
        "   Check with: codex mcp list   (inside Codex: /mcp)",
        "",
        "Nothing is captured unless the agent calls the submit tool. Restart the agent after changing its setup.",
    ]
    return "\n".join(lines)
