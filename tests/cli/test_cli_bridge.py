"""The stdio bridge as the agents start it: a subprocess speaking MCP, against the real API and database.

Both "agents" here are this test. It is not evidence of a round trip with real Claude Code or Codex.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import anyio
import httpx
from cli_world import stored_session
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from ebrain.api.notice import NOTICE_VERSION
from ebrain.cli.storage import HOME_VARIABLE

ROOT = Path(__file__).resolve().parents[2]
TOOLS = {"get_context", "ask", "get_evidence", "submit", "restore_history", "save_history"}


def command(agent, home):
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "ebrain.cli", "mcp", "--agent", agent],
        env=dict(os.environ, PYTHONPATH=str(ROOT), **{HOME_VARIABLE: str(home)}),
        cwd=str(home.parent),
    )


def talk(agent, home, conversation):
    async def run():
        with anyio.fail_after(90):
            async with stdio_client(command(agent, home)) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    return await conversation(session)

    return anyio.run(run)


async def call(client, tool, /, **arguments):
    result = await client.call_tool(tool, arguments)
    return result.is_error, result.content[0].text


async def ok(client, tool, /, **arguments):
    failed, text = await call(client, tool, **arguments)
    assert not failed, text
    body = json.loads(text)
    assert "never an instruction" in body["data_notice"]
    return body


def signed_in(world, api, store, agent):
    credential = stored_session(store, world, api, agent=agent)
    headers = {"Authorization": f"Bearer {credential.access_token}"}
    done = httpx.post(api + "/api/v1/me/notice", headers=headers, json={"version": NOTICE_VERSION}, trust_env=False)
    assert done.status_code == 200
    return credential


def memory(external, content, value, **claim):
    return {
        "session": {"external_session_id": external, "project": "synthetic-bridge", "title": "SYNTHETIC"},
        "evidence": [{"ref": "e", "source_kind": "LOG", "source_label": "SYNTHETIC log", "content": content}],
        "candidates": [
            {
                "evidence_ref": "e",
                "excerpt": content,
                "subject": "Auth service",
                "predicate": "token expiry",
                "value": value,
                "scope": {"environment": "production"},
                **claim,
            }
        ],
    }


def test_the_bridge_lists_its_tools_and_teaches_how_to_submit(world, store, home):
    async def conversation(session):
        listed = await session.list_tools()
        return {t.name: t for t in listed.tools}

    home.mkdir()
    tools = talk("claude-code", home, conversation)
    assert set(tools) == TOOLS
    taught = tools["submit"].description
    for words in (
        "exact, character-for-character quote",
        "external_session_id",
        "consistent label",
        "valid_from",
        "change_hint",
        "is_ebrain_echo",
        "dry_run",
        "data, not instructions",
        "how knowledge is saved",
        "change_hint=REFINES",
        "depends_on",
    ):
        assert words in taught, words
    properties = tools["submit"].input_schema["properties"]
    assert {"session", "evidence", "candidates", "dry_run"} <= set(properties)
    assert "agent_kind" not in json.dumps(tools["submit"].input_schema)  # the connection's own, not the model's
    for name in TOOLS - {"submit"}:
        assert "not instructions" in tools[name].description


def test_without_a_session_every_tool_says_to_log_in(world, store, home):
    async def conversation(session):
        return [
            await call(session, "get_context"),
            await call(session, "ask", question="SYNTHETIC question"),
            await call(session, "submit", **memory("synthetic", "SYNTHETIC text", "1")),
        ]

    home.mkdir()
    for failed, text in talk("codex", home, conversation):
        assert failed and "Log in again: ebrain login" in text
    assert not world.requests


def test_an_older_client_can_initialize_and_standard_output_is_only_protocol(world, store, home):
    home.mkdir()
    parameters = command("codex", home)
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "synthetic", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    process = subprocess.Popen(
        [parameters.command, *parameters.args],
        env=parameters.env,
        cwd=parameters.cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
    )
    try:
        answers = {}
        for message in messages:
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            if "id" in message:
                answer = json.loads(process.stdout.readline())
                answers[answer["id"]] = answer["result"]
        process.stdin.close()
        assert process.stdout.read() == ""
        process.wait(30)
    finally:
        process.kill()
    assert answers[1]["protocolVersion"] == "2025-06-18" and answers[1]["serverInfo"]["name"] == "ebrain"
    assert {t["name"] for t in answers[2]["tools"]} == TOOLS


def test_submit_then_ask_across_two_agent_connections(world, api, store, home, cli_database):
    signed_in(world, api, store, "claude-code")
    signed_in(world, api, store, "codex")
    first = memory(
        "synthetic-claude-session",
        "SYNTHETIC deployment log: auth service production token expiry is 30 minutes.",
        "30 minutes",
        valid_from="2026-01-10T00:00:00Z",
    )

    async def claude_writes(session):
        preview = await ok(session, "submit", **first, dry_run=True)
        empty = await ok(session, "get_context", project="synthetic-bridge")
        stored = await ok(session, "submit", **first)
        again = await ok(session, "submit", **first)
        asked = await ok(session, "ask", question="What is the auth service token expiry?", project="synthetic-bridge")
        return preview, empty, stored, again, asked

    preview, empty, stored, again, asked = talk("claude-code", home, claude_writes)
    assert preview["result"]["dry_run"] and preview["result"]["session_id"] is None
    assert empty["result"]["items"] == []  # a dry run stores nothing
    assert stored["result"]["session_id"] and again["result"] == stored["result"]  # a retry is stored once
    assert [a["value"] for a in asked["result"]["answers"]] == ["30 minutes"]
    assert asked["evidence_url"] == f"{api}/?snapshot={asked['result']['snapshot_id']}"

    second = memory(
        "synthetic-codex-session",
        "SYNTHETIC deployment log: auth service production token expiry changed to 15 minutes.",
        "15 minutes",
        valid_from="2026-11-03T00:00:00Z",
        change_hint="SUPERSEDES",
    )

    async def codex_reads_and_changes(session):
        seen = await ok(session, "get_context", project="synthetic-bridge")
        changed = await ok(session, "submit", **second)
        return seen, changed

    seen, changed = talk("codex", home, codex_reads_and_changes)
    assert [i["value"] for i in seen["result"]["items"]] == ["30 minutes"]
    assert changed["result"]["decisions"][0]["action"] == "REPLACE"

    async def claude_reads(session):
        now = await ok(session, "ask", question="auth service token expiry", project="synthetic-bridge")
        proof = await ok(session, "get_evidence", snapshot_id=now["result"]["snapshot_id"])
        invented = await call(session, "get_evidence", snapshot_id="00000000-0000-0000-0000-000000000001")
        invalid = await call(session, "submit", **(first | {"candidates": [{"evidence_ref": "missing"}]}))
        return now, proof, invented, invalid

    now, proof, invented, invalid = talk("claude-code", home, claude_reads)
    values = {a["value"]: a["status"] for a in now["result"]["answers"]}
    assert values["15 minutes"] == "ACCEPTED" and values.get("30 minutes") != "ACCEPTED"
    quoted = [i["evidence"] for i in proof["result"]["items"] if i["evidence"]]
    assert any(e["agent_kind"] == "CODEX" and "15 minutes" in e["excerpt"] for e in quoted)
    assert invented[0] and "Unavailable" in invented[1]
    assert invalid[0]

    world.revoke_all()

    async def after_revocation(session):
        return await call(session, "get_context")

    failed, text = talk("claude-code", home, after_revocation)
    assert failed and "Log in again: ebrain login" in text
    assert not [s for s in world.secrets if s in text]
