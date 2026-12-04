"""Two-account isolation and account-state checks on the deployed service (SCR-024 verification), synthetic data.

    python tests/local/live_isolation.py baseline     record what account A holds (read only, plus one question)
    python tests/local/live_isolation.py login        sign the second account in; the address goes to the clipboard
    python tests/local/live_isolation.py isolation    account B against account A: API and agent bridge
    python tests/local/live_isolation.py expect active|refused|ineligible

Account A is the owner's, with its command-line session in the normal place. Account B, the designated test
account, keeps its session in a separate private folder, so A's agent connections are never touched. Nothing
here changes or removes anything of A's. It never prints a token.
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

import anyio  # noqa: E402
import httpx  # noqa: E402
from mcp import ClientSession  # noqa: E402
from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: E402

from ebrain.cli import account  # noqa: E402
from ebrain.cli.connection import Connection  # noqa: E402
from ebrain.cli.errors import CliError  # noqa: E402
from ebrain.cli.storage import HOME_VARIABLE, CredentialStore, default_home  # noqa: E402

SERVER = "https://ebrain-uplb.onrender.com"
AGENT = "claude-code"
PRIVATE = Path.home() / ".ebrain"
B_HOME = PRIVATE / "t5-account-b"
STATE = PRIVATE / "transcripts" / "t5-state.json"
FAILED: list[str] = []
COUNT = 0


def check(name, passed, detail=""):
    global COUNT
    COUNT += 1
    if not passed:
        FAILED.append(name)
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + ("" if passed else f"  -> {str(detail)[:300]}"))
    return bool(passed)


class Account:
    def __init__(self, home):
        self.home = home
        self.connection = Connection(CredentialStore(home), AGENT)

    def send(self, method, path, *, params=None, body=None, refresh=True):
        store = self.connection.store
        credential = self.connection.credential() if refresh else store.load(AGENT)
        with httpx.Client(timeout=120, follow_redirects=False) as http:
            response = http.request(
                method,
                credential.server + "/api/v1" + path,
                params=params,
                json=body,
                headers={"Authorization": f"Bearer {credential.access_token}"},
            )
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, {}

    def ok(self, method, path, **kwargs):
        status, content = self.send(method, path, **kwargs)
        if status != 200:
            raise SystemExit(f"{method} {path} answered {status} {content.get('code', '')}")
        return content


def primary():
    return Account(default_home())


def second():
    if not (B_HOME / f"{AGENT}.credential").exists():
        raise SystemExit("The second account is not signed in. Run: live_isolation.py login")
    return Account(B_HOME)


def fingerprint(who):
    sessions = who.ok("GET", "/sessions", params={"limit": 200})["items"]
    memories = who.ok("GET", "/memories", params={"limit": 100})
    graph = who.ok("GET", "/graph", params={"include_evidence": True, "limit": 500})
    return {
        "sessions": sorted(s["session_id"] for s in sessions),
        "memories": sorted([m["memory_id"], m["status"], m["value"], m["confidence"]] for m in memories["items"]),
        "revision": memories["revision"],
        "nodes": sorted(n["id"] for n in graph["nodes"]),
    }


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8"))


def baseline():
    a = primary()
    me = a.ok("GET", "/me")
    prints = fingerprint(a)
    evidence, projects, values = set(), set(), set()
    for memory_id, _, value, _ in prints["memories"]:
        detail = a.ok("GET", f"/memories/{memory_id}")
        evidence.update(e["evidence_id"] for e in detail["evidence"])
        projects.add(detail["memory"]["project"])
        values.add(value)
    question = {"question": "Which region is the payments queue in?"}
    snapshot = a.ok("POST", "/ask", body=question)["snapshot_id"]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    state = {"a": me, "fingerprint": prints, "evidence": sorted(evidence), "snapshot": snapshot}
    state |= {"projects": sorted(projects), "values": sorted(values)}
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(f"account A: {me['github_login']}")
    print(
        f"holds {len(prints['sessions'])} sessions, {len(prints['memories'])} memories, {len(evidence)} evidence "
        f"items, {len(prints['nodes'])} graph nodes, revision {prints['revision']}; projects {sorted(projects)}"
    )


def login():
    state = load_state()
    CredentialStore(B_HOME).prepare()

    def to_clipboard(url):
        # The address goes in on standard input, never on a command line, and is read back to prove it arrived.
        script = (
            "$u = [Console]::In.ReadToEnd().Trim(); Set-Clipboard -Value $u; Start-Sleep -Milliseconds 1500; "
            "if ((Get-Clipboard -Raw).Trim() -ceq $u) { exit 0 } else { exit 1 }"
        )
        done = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], input=url, text=True)  # noqa: S607
        if done.returncode != 0:
            raise CliError("CLIPBOARD FAILED: the address could not be copied and read back.")
        print("CLIPBOARD VERIFIED. Waiting for the private window ...", flush=True)

    def quiet(text):
        if "/start/" not in text and ("Signed in" in text or "Note:" in text):
            print(text)

    store = CredentialStore(B_HOME)
    try:
        account.login(store, AGENT, SERVER, say=quiet, ask=lambda _: "yes", open_browser=to_clipboard)
    except CliError as problem:
        raise SystemExit(f"sign-in failed: {problem}") from None
    me = second().ok("GET", "/me")
    if me["user_id"] == state["a"]["user_id"] or me["github_login"] == state["a"]["github_login"]:
        account.logout(store, AGENT)
        raise SystemExit("That was account A, not the second account. Its extra session was ended. Try again.")
    state["b"] = me
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(f"second account: {me['github_login']}  user id {me['user_id']}")


async def _bridge(conversation):
    env = dict(os.environ, PYTHONPATH=str(ROOT), **{HOME_VARIABLE: str(B_HOME)})
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "ebrain.cli", "mcp", "--agent", AGENT], env=env, cwd=str(PRIVATE)
    )
    with anyio.fail_after(240):
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await conversation(session)


def bridge(*calls):
    """Each call is (tool, arguments); the answers are (is_error, text)."""

    async def conversation(session):
        answers = []
        for tool, arguments in calls:
            result = await session.call_tool(tool, arguments)
            answers.append((result.is_error, result.content[0].text))
        return answers

    return anyio.run(_bridge, conversation)


def isolation():
    state, a, b = load_state(), primary(), second()
    mine, theirs = b.ok("GET", "/me"), state["a"]
    held = state["fingerprint"]
    memories = [m[0] for m in held["memories"]]
    secrets_of_a = [v for v in state["values"] if len(v) > 4] + memories + held["sessions"] + state["evidence"]

    def leaked(content):
        text = json.dumps(content)
        return [s for s in secrets_of_a if s in text]

    check("different account and workspace", mine["workspace_id"] not in (None, theirs["workspace_id"]), mine)
    for path, params in (
        ("/sessions", None),
        ("/memories", None),
        ("/memories", {"q": "payments queue region"}),
        ("/memories", {"known_at": "2026-12-04T12:00:00Z", "valid_at": "2026-12-04T12:00:00Z"}),
        ("/conflicts", None),
        ("/context", None),
        ("/graph", {"include_evidence": True}),
    ):
        status, content = b.send("GET", path, params=params)
        items = content.get("items", content.get("nodes"))
        check(f"B sees nothing of A: {path} {params or ''}", status == 200 and not leaked(content), (status, items))
    for project in state["projects"]:
        content = b.ok("GET", "/context", params={"project": project})
        check(f"A's project label gives B nothing: {project}", not leaked(content), content)
    for kind, ids, path in (
        ("memory", memories, "/memories/"),
        ("session", held["sessions"], "/sessions/"),
        ("evidence snapshot", [state["snapshot"]], "/evidence/"),
    ):
        answers = [b.send("GET", path + i) for i in ids]
        bad = [(s, c) for s, c in answers if s != 404 or leaked(c)]
        check(f"B is refused all {len(ids)} of A's {kind} records (404)", ids and not bad, bad[:2])
    for kind, target in (("MEMORY", memories[0]), ("SESSION", held["sessions"][0]), ("EVIDENCE", state["evidence"][0])):
        request = {"target_kind": kind, "target_id": target}
        first, _ = b.send("POST", "/forget/preview", body=request)
        then, _ = b.send("POST", "/forget/confirm", body=request | {"expected_revision": 0, "confirm": True})
        check(f"B cannot forget A's {kind.lower()}", (first, then) == (404, 404), (first, then))
    for question in ("Which region is the payments queue in?", "What is the release window of the orbit service?"):
        answer = b.ok("POST", "/ask", body={"question": question})
        check(f"B asking about A's knowledge gets unknown: {question[:34]}", answer["unknown"] and not leaked(answer))

    tag = secrets.token_hex(3)
    text = f"SYNTHETIC second-account note {tag}: the payments queue region is test-region-{tag}."
    submission = {
        "session": {
            "agent_kind": "CLAUDE_CODE",
            "external_session_id": f"t5-{tag}",
            "title": f"SYNTHETIC T5 account B {tag}",
            "project": "demo-payments (synthetic)",
        },
        "evidence": [
            {"ref": "e", "source_kind": "USER_STATEMENT", "source_label": "SYNTHETIC B note", "content": text}
        ],
        "candidates": [
            {
                "evidence_ref": "e",
                "excerpt": text,
                "subject": "Payments queue",
                "predicate": "region",
                "value": f"test-region-{tag}",
            }
        ],
        "idempotency_key": f"t5-key-{tag}",
    }
    saved = b.ok("POST", "/submissions", body=submission)
    decision = saved["decisions"][0]
    check(
        "B's claim on A's subject and project is new knowledge, not a conflict",
        decision["action"] == "ACCEPT" and not decision["affected_memory_ids"],
        decision,
    )
    graph = b.ok("GET", "/graph", params={"include_evidence": True})
    check("B's mesh holds only B's records", graph["nodes"] and not leaked(graph), len(graph["nodes"]))
    status, content = a.send("GET", f"/memories/{decision['memory_id']}")
    check("A is refused B's record too", status == 404 and tag not in json.dumps(content), status)

    project = next(p for p in state["projects"] if p.startswith("synthetic-t4-"))
    answers = bridge(
        ("get_context", {"project": project}),
        ("ask", {"question": "What is the release window of the orbit service?", "project": project}),
        ("get_evidence", {"snapshot_id": state["snapshot"]}),
        ("get_context", {"project": "demo-payments (synthetic)"}),
    )
    (e1, context), (e2, asked), (e3, evidence), (e4, own) = answers
    check("agent bridge as B: A's project is empty", not e1 and json.loads(context)["result"]["items"] == [], context)
    check("agent bridge as B: question is unknown", not e2 and json.loads(asked)["result"]["unknown"], asked)
    check("agent bridge as B: A's evidence is unavailable", e3 and "Unavailable" in evidence, evidence)
    items = json.loads(own)["result"]["items"]
    check("agent bridge as B: sees only its own note", [i["value"] for i in items] == [f"test-region-{tag}"], items)

    after = fingerprint(a)
    check("A's workspace is exactly as before", after == held, {k: after[k] != held[k] for k in held})
    state["b_tag"], state["b_memory"] = tag, decision["memory_id"]
    STATE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def expect(wanted):
    state, a, b = load_state(), primary(), second()
    # The stored token is presented as it is: a refresh would hide whether this session itself is refused.
    answers = [b.send("GET", path, refresh=False) for path in ("/me", "/memories", "/graph")]
    seen = [(s, c.get("code")) for s, c in answers]
    codes = {"active": 200, "refused": 401, "ineligible": 403}
    check(f"B's command-line session on the API is {wanted}", all(s == codes[wanted] for s, _ in answers), seen)
    if wanted == "ineligible":
        check("the reason is account eligibility", all(c == "ACCOUNT_NOT_ELIGIBLE" for _, c in seen), seen)
    [(failed, text)] = bridge(("get_context", {}))
    if wanted == "active":
        check("B's agent bridge works", not failed, text)
    else:
        reason = "cannot use the pilot" if wanted == "ineligible" else "no longer valid"
        check(f"B's agent bridge refuses ({reason})", failed and reason in text and state["b_tag"] not in text, text)
    status, me = a.send("GET", "/me")
    check("account A is unaffected", status == 200 and me["user_id"] == state["a"]["user_id"], status)


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "baseline":
        baseline()
    elif command == "login":
        login()
    elif command == "isolation":
        isolation()
    elif command == "expect" and sys.argv[2:3] and sys.argv[2] in ("active", "refused", "ineligible"):
        expect(sys.argv[2])
    else:
        raise SystemExit(__doc__)
    if COUNT:
        print(f"{COUNT - len(FAILED)} passed, {len(FAILED)} failed, {COUNT} checks")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
