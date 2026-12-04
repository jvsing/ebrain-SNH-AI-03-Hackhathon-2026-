"""Find through Ask and the L4 detail on the real Mesh page, against the real API (T-07 F1 to F10, T-08).

The browser is stood in for at Streamlit's protocol: a fired trigger is sent exactly as the component's frontend
sends it, so the real callbacks, `take_event` and the page handle it. A real browser sends the same in
test_mesh_trigger_browser.py. All data is synthetic. Needs EBRAIN_TEST_DB_URL; skipped otherwise.
"""

import json
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
import psycopg
import pytest
from starlette.testclient import TestClient
from streamlit.components.v2.bidi_component.main import _make_trigger_id
from streamlit.testing.v1 import AppTest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "api"), str(TESTS / "web")]

from api_world import Service, claim  # noqa: E402
from test_database import ADMIN, APP_PASSWORD, database_url, disposable_database, migrate  # noqa: E402
from web_fakes import all_text, literal_texts, problem, rich_texts  # noqa: E402

from ebrain.contracts import views as v  # noqa: E402
from ebrain.web.mesh import component, panels  # noqa: E402
from ebrain.web.ui import mesh_page  # noqa: E402

pytestmark = pytest.mark.skipif(not ADMIN, reason="EBRAIN_TEST_DB_URL not set")
SENTINEL = "zanzibar-quartz-7781"
HOSTILE = '</script><script>window.__pwned=1</script><img src=x onerror="window.__pwned=2">'
SWITCH = "Why did we switch from SQLite to PostgreSQL?"


@pytest.fixture(scope="module")
def database() -> Iterator[str]:
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield name


class Wire:
    """The web client's transport to the real API. It records every request and can fail chosen paths."""

    def __init__(self, app: Any) -> None:
        self.app = app
        self.sent: list[tuple[str, str, dict[str, Any]]] = []
        self.fail: dict[str, int | None] = {}  # path prefix -> status answered, or None for a timeout

    def __call__(self) -> TestClient:
        client = TestClient(self.app)
        forward = client.request

        def request(method: str, url: str, **kwargs: Any) -> httpx.Response:
            path = urlsplit(str(url)).path.removeprefix("/api")
            self.sent.append((method, path, kwargs))
            for prefix, status in self.fail.items():
                if path.startswith(prefix):
                    if status is None:
                        raise httpx.ReadTimeout("synthetic timeout")
                    return problem(status, "SYNTHETIC_FAILURE")
            return forward(method, url, **kwargs)

        client.request = request  # type: ignore[method-assign]
        return client

    def to(self, prefix: str) -> list[dict[str, Any]]:
        return [kwargs for _, path, kwargs in self.sent if path.startswith(prefix)]


def signed_in(token: str) -> None:
    """The signed-in app opened on the Mesh, talking to the API through the patched transport."""
    import streamlit as st
    from web_fakes import me

    from ebrain.contracts import views
    from ebrain.web.client import ApiClient
    from ebrain.web.ui import shell

    if "flash" in st.session_state:
        st.stop()
    shell.run(ApiClient("http://testserver/api", token), views.Me(**me()), landing="mesh")


class Mesh:
    def __init__(self, user: Any, wire: Wire) -> None:
        self.user, self.wire = user, wire
        component._component.cache_clear()  # each AppTest has its own component registry
        self.at = AppTest.from_function(signed_in, args=(user.token,), default_timeout=60)
        self.run()

    def run(self) -> None:
        self.at.run()
        assert not self.at.exception, [e.value for e in self.at.exception]

    def send(self, name: str, value: Any) -> None:
        """What `setTriggerValue(name, value)` makes the browser send."""
        [element] = self.at.get("bidi_component")
        states = self.at._tree.get_widget_states()
        trigger = states.widgets.add()
        trigger.id = _make_trigger_id(element.proto.id, "events")
        trigger.json_trigger_value = json.dumps([{"event": name, "value": value}])
        self.at._run(states)
        assert not self.at.exception, [e.value for e in self.at.exception]

    def ask(self, question: str, project: str | None = None, scope: dict[str, str] | None = None) -> dict[str, Any]:
        self.send("find", {"question": question, "project": project, "scope": scope or {}})
        found = self.find
        assert found is not None
        return found

    @property
    def data(self) -> dict[str, Any]:
        [element] = self.at.get("bidi_component")
        return json.loads(element.proto.json)

    def _part(self, name: str) -> dict[str, Any] | None:
        raw = self.data[name]
        return None if raw is None else json.loads(raw)

    @property
    def find(self) -> dict[str, Any] | None:
        return self._part("find")

    @property
    def detail(self) -> dict[str, Any] | None:
        return self._part("detail")

    @property
    def graph(self) -> dict[str, Any]:
        return json.loads(self.data["graph"])

    @property
    def shown(self) -> set[str]:
        return {n["memory_id"] for n in self.graph["nodes"] if n["kind"] == "MEMORY"}

    @property
    def state(self) -> dict[str, Any]:
        return dict(self.at.session_state.to_dict())

    @property
    def title(self) -> list[str]:
        return [item.value for item in self.at.title]


@pytest.fixture
def world(database: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    service = Service(database)
    wire = Wire(service.app)
    monkeypatch.setattr("ebrain.web.client.default_http", wire)

    class World:
        def user(self) -> Any:
            return service.user()

        def mesh(self, user: Any) -> Mesh:
            return Mesh(user, wire)

    world = World()
    world.wire = wire  # type: ignore[attr-defined]
    yield world
    component._component.cache_clear()


def replacement(user: Any) -> tuple[str, str]:
    first = user.say("SYNTHETIC: the shop app database is SQLite.", claim("app", "database", "SQLite"), project="shop")
    second = user.say(
        "SYNTHETIC log: the shop app database moved to PostgreSQL after write locks.",
        claim("app", "database", "PostgreSQL", change_hint="SUPERSEDES"),
        project="shop",
        kind="LOG",
    )
    return first["decisions"][0]["memory_id"], second["decisions"][0]["memory_id"]


def newer(user: Any, count: int = 3) -> None:
    for n in range(count):
        user.say(f"SYNTHETIC: worker {n} is idle.", claim(f"worker {n}", "state", "idle"))


def choose(find: dict[str, Any], choice: str) -> dict[str, Any]:
    """The browser's rule for a context button (section 4.4)."""
    request = {"question": find["question"], "project": find["project"], "scope": dict(find["scope"])}
    if choice.startswith("project:"):
        request["project"] = choice.removeprefix("project:")
    else:
        key, _, value = choice.partition("=")
        request["scope"][key] = value
    return request


def test_a_search_shows_the_stored_replacement_with_its_quote(world: Any) -> None:  # F1
    user = world.user()
    old, new = replacement(user)
    mesh = world.mesh(user)
    assert mesh.find is None and mesh.detail is None and not world.wire.to("/v1/ask")

    found = mesh.ask(SWITCH)
    assert (found["seq"], found["question"], found["project"], found["scope"]) == (1, SWITCH, None, {})
    assert not found["unknown"] and found["message"] is None and found["needs_context"] == []
    [answer] = found["answers"]
    assert answer["memory_id"] == new and answer["title"] == "app · database: PostgreSQL" and answer["in_view"]
    assert (answer["status"], answer["context"], answer["open_path"]) == ("ACCEPTED", "shop", f"/?memory={new}")
    [quote] = answer["quotes"]
    assert quote["excerpt"] == "SYNTHETIC log: the shop app database moved to PostgreSQL after write locks."
    assert quote["role"] == "SUPPORTS" and quote["source"] == "Claude code" and quote["observed_at"].endswith("IST")
    # What the browser needs for "Replaced: ... SQLite (Historical)": a verified edge and the other node.
    edges = {(e["source"], e["target"], e["kind"]) for e in mesh.graph["edges"]}
    assert (f"memory:{new}", f"memory:{old}", "SUPERSEDES") in edges
    [other] = [n for n in mesh.graph["nodes"] if n["id"] == f"memory:{old}"]
    assert (other["status"], other["subject"], other["label"]) == ("HISTORICAL", "app", "database: SQLite")
    assert world.wire.to("/v1/graph")[-1]["params"]["pin"] == [new]

    kept = mesh.state[mesh_page.FIND_KEY]
    assert kept.found.answer_ids == (uuid.UUID(new),) and kept.revision == mesh.graph["revision"]
    assert "write locks" not in repr(mesh.state) and "SQLite is" not in repr(mesh.state)
    asked = len(world.wire.to("/v1/ask"))
    mesh.run()  # an ordinary rerun asks nothing again and sends the same message
    assert mesh.find == found and len(world.wire.to("/v1/ask")) == asked == 1
    assert len(world.wire.to("/v1/evidence/")) == 2  # but reads the snapshot again every time

    mesh.send("close", "find")
    assert mesh.find is None and mesh_page.FIND_KEY not in mesh.state
    assert "pin" not in world.wire.to("/v1/graph")[-1]["params"]


def test_a_clicked_link_of_the_answer_opens_in_the_same_session(world: Any) -> None:
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    found = mesh.ask(SWITCH)
    for foreign in ("//evil.example/x", "https://evil.example/", f"/?memory={uuid.uuid4()}", 7):
        mesh.send("navigate", foreign)
        assert mesh.title == ["Memory Mesh"]
    mesh.send("navigate", found["evidence_path"])
    assert mesh.title == ["Evidence"]
    assert dict(mesh.at.query_params) == {"snapshot": found["evidence_path"].partition("=")[2]}


def test_words_that_match_nothing_light_nothing(world: Any) -> None:  # F2
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    found = mesh.ask("zebra migration")
    assert found["answers"] == [] and found["unknown"] and found["needs_context"] == [] and found["message"] is None
    assert found["evidence_path"].startswith("/?snapshot=")


def test_both_sides_of_a_dispute_are_answers_and_none_wins(world: Any) -> None:  # F3
    user = world.user()
    sides = {
        user.say(f"SYNTHETIC: the queue region is {region}.", claim("queue", "region", region), kind="USER_STATEMENT")[
            "decisions"
        ][0]["memory_id"]
        for region in ("ap-south-1", "eu-west-1")
    }
    mesh = world.mesh(user)
    found = mesh.ask("queue region")
    assert found["unknown"] and {a["memory_id"] for a in found["answers"]} == sides
    assert {a["status"] for a in found["answers"]} == {"DISPUTED"} and all(a["in_view"] for a in found["answers"])
    assert all({q["role"] for q in a["quotes"]} == {"SUPPORTS", "OPPOSES"} for a in found["answers"])
    assert all(a["quotes"][0]["role"] == "SUPPORTS" for a in found["answers"])


def test_a_context_choice_asks_again_and_settles(world: Any) -> None:  # F4
    user = world.user()
    for project, style in (("repo-a", "tabs"), ("repo-b", "spaces")):
        user.say(f"SYNTHETIC: I use {style} here.", claim("developer", "indentation", style), project=project)
    mesh = world.mesh(user)
    vague = mesh.ask("developer indentation")
    assert vague["needs_context"] == ["project:repo-a", "project:repo-b"]
    mesh.send("find", choose(vague, "project:repo-b"))
    settled = mesh.find
    assert settled["seq"] > vague["seq"] and settled["project"] == "repo-b" and settled["needs_context"] == []
    assert [a["title"] for a in settled["answers"]] == ["developer · indentation: spaces"]


def test_two_context_choices_in_turn_both_stay_applied(world: Any) -> None:  # F8d
    user = world.user()
    for project, environment, version in (
        ("repo-a", "production", "3.12"),
        ("repo-a", "staging", "3.11"),
        ("repo-b", "production", "3.10"),
    ):
        user.say(
            f"SYNTHETIC: server-a {environment} of {project} runs Python {version}.",
            claim("Server A", "python version", version, scope={"environment": environment}),
            project=project,
        )
    mesh = world.mesh(user)
    found = mesh.ask("server A python version")
    assert "project:repo-a" in found["needs_context"]
    mesh.send("find", choose(found, "project:repo-a"))
    narrowed = mesh.find
    assert "environment=production" in narrowed["needs_context"]
    mesh.send("find", choose(narrowed, "environment=production"))
    settled = mesh.find
    sent = world.wire.to("/v1/ask")[-1]["json"]
    assert (sent["project"], sent["scope"]) == ("repo-a", {"environment": "production"})
    assert (settled["project"], settled["scope"]) == ("repo-a", {"environment": "production"})
    assert [a["title"] for a in settled["answers"]] == ["Server A · python version: 3.12"]
    assert settled["needs_context"] == [] and narrowed["seq"] < settled["seq"]


def test_an_answer_outside_a_cut_off_view_is_pinned_into_it(world: Any, monkeypatch: pytest.MonkeyPatch) -> None:  # F5
    monkeypatch.setattr(mesh_page, "NODE_LIMIT", 3)  # room for one memory with its evidence and session
    user = world.user()
    old = user.say("SYNTHETIC: the zeppelin hangar is north.", claim("zeppelin", "hangar", "north"))
    old = old["decisions"][0]["memory_id"]
    newer(user)
    mesh = world.mesh(user)
    assert old not in mesh.shown and mesh.graph["truncated"]
    [answer] = mesh.ask("zeppelin hangar")["answers"]
    assert answer["memory_id"] == old and answer["in_view"] and mesh.shown == {old}
    assert mesh.graph["omitted_memories"] == 3


@pytest.mark.parametrize("kind", ["SESSION", "MEMORY"])
def test_forget_drops_a_stored_search_and_leaves_nothing_of_it(world: Any, kind: str) -> None:  # F6
    user = world.user()
    saved = user.say(f"SYNTHETIC private note: the vault codename is {SENTINEL}.", claim("vault", "codename", SENTINEL))
    memory = saved["decisions"][0]["memory_id"]
    user.say("SYNTHETIC: the vault door is steel.", claim("vault", "door", "steel"))
    mesh = world.mesh(user)
    found = mesh.ask("vault codename")
    assert SENTINEL in json.dumps(found) and SENTINEL not in repr(mesh.state)

    user.forget(kind, saved["session_id"] if kind == "SESSION" else memory)
    mesh.run()
    dropped = mesh.find
    assert dropped == {
        "seq": dropped["seq"],
        "question": "vault codename",
        "project": None,
        "scope": {},
        "message": "Your memory changed since this search. Search again.",
    }
    assert dropped["seq"] > found["seq"]
    everything = json.dumps(mesh.data) + repr(mesh.state) + all_text(mesh.at)
    assert SENTINEL not in everything and memory not in everything
    assert mesh_page.FIND_KEY not in mesh.state
    mesh.run()
    assert mesh.find is None


def test_a_new_submission_drops_the_search_with_the_message(world: Any) -> None:  # F7
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    first = mesh.ask(SWITCH)
    newer(user, 1)
    mesh.run()
    assert mesh.find["message"] == panels.CHANGED_TEXT and mesh.find["seq"] > first["seq"]
    assert "answers" not in mesh.find and mesh_page.FIND_KEY not in mesh.state
    assert len(world.wire.to("/v1/evidence/")) == 1  # nothing of the old answer was read again
    mesh.run()
    assert mesh.find is None
    assert mesh.ask(SWITCH)["answers"]  # searching again works


def test_untrusted_requests_ask_and_fetch_nothing(world: Any) -> None:  # F8
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    good = {"question": SWITCH, "project": None, "scope": {}}
    for bad in (
        good | {"question": "x" * 501},
        good | {"scope": {f"k{n}": "v" for n in range(9)}},
        good | {"valid_at": "2026-01-01T00:00:00Z"},
        "SQLite",
        None,
    ):
        before = mesh.find["seq"] if mesh.find else 0
        mesh.send("find", bad)
        assert mesh.find == {"seq": mesh.find["seq"], "message": "That search could not be run."}
        assert mesh.find["seq"] > before and mesh_page.FIND_KEY not in mesh.state
    for bad in ("not-an-id", "//evil.example", "/?memory=1", 7, None, str(uuid.uuid4()).upper()):
        mesh.send("open", bad)
        assert mesh.detail is None and mesh_page.OPEN_KEY not in mesh.state
    for bad in ("everything", None, 3):
        mesh.send("close", bad)
    mesh.send("navigate", "//evil.example/steal")
    assert mesh.title == ["Memory Mesh"]
    assert not world.wire.to("/v1/ask") and not world.wire.to("/v1/memories") and not world.wire.to("/v1/evidence")
    assert "evil.example" not in json.dumps(mesh.data) + repr(mesh.state)

    mesh.ask(SWITCH)
    mesh.send("find", good | {"question": " "})  # a rejected search replaces the one shown before
    assert mesh.find["message"] == panels.BAD_SEARCH_TEXT
    mesh.run()
    assert mesh.find is None


def test_opening_another_users_or_an_unknown_memory_discloses_nothing(world: Any) -> None:  # F8b
    alice, bob = world.user(), world.user()
    saved = alice.say(f"SYNTHETIC: the vault codename is {SENTINEL}.", claim("vault", "codename", SENTINEL))
    theirs = saved["decisions"][0]["memory_id"]
    newer(bob, 1)
    mesh = world.mesh(bob)
    seen = []
    for target in (theirs, str(uuid.uuid4())):
        mesh.send("open", target)
        assert mesh.detail == {
            "seq": mesh.detail["seq"],
            "memory_id": target,
            "message": "This record is not available.",
        }
        assert theirs not in mesh.shown and mesh_page.OPEN_KEY not in mesh.state
        assert SENTINEL not in json.dumps(mesh.data) + repr(mesh.state) + all_text(mesh.at)
        seen.append(mesh.detail["seq"])
        mesh.run()
        assert mesh.detail is None
    assert seen[0] < seen[1]


def test_two_identical_failures_are_two_messages(world: Any) -> None:  # F8c
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    world.wire.fail["/v1/ask"] = None  # times out
    first, second = mesh.ask(SWITCH), mesh.ask(SWITCH)
    for reply in (first, second):
        assert reply == {
            "seq": reply["seq"],
            "question": SWITCH,
            "project": None,
            "scope": {},
            "message": "Search is unavailable. Try again.",
        }
    assert first["seq"] < second["seq"] and mesh_page.FIND_KEY not in mesh.state
    assert len(world.wire.to("/v1/ask")) == 2


def test_hostile_quotes_travel_as_text(world: Any) -> None:  # F9
    user = world.user()
    content = f"SYNTHETIC: the banner text is {HOSTILE}"
    user.say(content, claim("banner", "text", HOSTILE))
    mesh = world.mesh(user)
    found = mesh.ask("banner text")
    [answer] = found["answers"]
    assert answer["quotes"][0]["excerpt"] == content and HOSTILE in answer["title"]
    mesh.send("open", answer["memory_id"])
    assert mesh.detail["evidence"][0]["excerpt"] == content
    assert "__pwned" not in component.component_js() and not any("__pwned" in text for text in rich_texts(mesh.at))
    assert "__pwned" not in "".join(literal_texts(mesh.at)) and "__pwned" not in repr(mesh.state)


@pytest.mark.parametrize("status", [503, 500, 429, None])
def test_the_page_stays_usable_when_ask_is_unavailable(world: Any, status: int | None) -> None:  # F10
    user = world.user()
    _, new = replacement(user)
    mesh = world.mesh(user)
    world.wire.fail["/v1/ask"] = status
    assert mesh.ask(SWITCH)["message"] == "Search is unavailable. Try again."
    assert new in mesh.shown and mesh.title == ["Memory Mesh"]
    mesh.send("open", new)
    assert mesh.detail["memory_id"] == new and mesh.find is None
    world.wire.fail.clear()
    assert mesh.ask(SWITCH)["answers"]


@pytest.mark.parametrize(("status", "message"), [(404, panels.GONE_TEXT), (503, panels.SEARCH_UNAVAILABLE_TEXT)])
def test_a_snapshot_that_cannot_be_read_drops_the_search(world: Any, status: int, message: str) -> None:
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    first = mesh.ask(SWITCH)
    world.wire.fail["/v1/evidence"] = status
    mesh.run()
    assert mesh.find["message"] == message and mesh.find["seq"] > first["seq"]
    assert "answers" not in mesh.find and "write locks" not in mesh.data["find"]
    assert mesh_page.FIND_KEY not in mesh.state


def test_a_search_whose_asking_was_interrupted_is_asked_by_the_next_run(world: Any) -> None:
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    # What an interrupted run leaves behind: the search, taken over from the browser, without an answer.
    mesh.at.session_state[mesh_page.FIND_KEY] = mesh_page.Find(41, v.AskRequest(question=SWITCH))
    mesh.run()
    assert mesh.find["seq"] == 41 and mesh.find["answers"] and len(world.wire.to("/v1/ask")) == 1


def test_a_refused_session_ends_and_keeps_no_search(world: Any) -> None:
    user = world.user()
    replacement(user)
    mesh = world.mesh(user)
    mesh.ask(SWITCH)
    world.wire.fail["/v1/ask"] = 401
    mesh.send("find", {"question": "SYNTHETIC again", "project": None, "scope": {}})
    assert "flash" in mesh.state and not {mesh_page.FIND_KEY, mesh_page.OPEN_KEY, mesh_page.SEQ_KEY} & set(mesh.state)
    assert not mesh.at.get("bidi_component")


# T-08: the detail of the selected memory -------------------------------------------------------------------


def test_an_opened_memory_shows_its_history_quotes_and_relations(world: Any) -> None:
    user = world.user()
    old, new = replacement(user)
    mesh = world.mesh(user)
    mesh.send("open", old)
    detail = mesh.detail
    assert (detail["seq"], detail["memory_id"], detail["status"]) == (1, old, "HISTORICAL")
    assert detail["title"] == "app · database: SQLite" and detail["message"] is None
    assert len(detail["versions"]) >= 2 and all(x["known"] and x["explanation"] for x in detail["versions"])
    assert "SYNTHETIC: the shop app database is SQLite." in [e["excerpt"] for e in detail["evidence"]]
    assert ("SUPERSEDES", "IN", new) in {(r["type"], r["direction"], r["memory_id"]) for r in detail["relations"]}
    nodes = {n["id"] for n in mesh.graph["nodes"]}
    assert {f"evidence:{e['evidence_id']}" for e in detail["evidence"]} <= nodes
    assert world.wire.to("/v1/graph")[-1]["params"]["pin"] == [old]
    assert "shop app database" not in repr(mesh.state) and "SQLite" not in repr(mesh.state)
    mesh.run()
    assert mesh.detail == detail

    found = mesh.ask(SWITCH)  # the open memory is pinned first, then the answers
    assert world.wire.to("/v1/graph")[-1]["params"]["pin"] == [old, new]
    assert mesh.detail == detail and found["answers"]
    mesh.send("open", new)
    assert mesh.detail["memory_id"] == new and mesh.detail["seq"] > found["seq"]
    mesh.send("close", "detail")
    assert mesh.detail is None and mesh_page.OPEN_KEY not in mesh.state and mesh.find == found
    mesh.send("navigate", detail["open_path"])  # no longer offered by the detail, but still by the graph
    assert mesh.title == ["Evidence"]


def test_forgetting_the_opened_memory_closes_it_without_content(world: Any) -> None:
    user = world.user()
    saved = user.say(f"SYNTHETIC: the vault codename is {SENTINEL}.", claim("vault", "codename", SENTINEL))
    memory = saved["decisions"][0]["memory_id"]
    newer(user, 1)
    mesh = world.mesh(user)
    mesh.send("open", memory)
    first = mesh.detail
    assert SENTINEL in json.dumps(first)
    user.forget("MEMORY", memory)
    mesh.run()
    assert mesh.detail == {"seq": mesh.detail["seq"], "memory_id": memory, "message": panels.NO_RECORD_TEXT}
    assert mesh.detail["seq"] > first["seq"] and mesh_page.OPEN_KEY not in mesh.state
    assert SENTINEL not in json.dumps(mesh.data) + repr(mesh.state) + all_text(mesh.at)
    mesh.run()
    assert mesh.detail is None


def test_a_relation_to_a_memory_outside_a_cut_off_view_pins_it(world: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mesh_page, "NODE_LIMIT", 6)  # room for two memories with their evidence and sessions
    user = world.user()
    old, new = replacement(user)
    newer(user)
    mesh = world.mesh(user)
    assert old not in mesh.shown and mesh.graph["truncated"]
    mesh.send("open", new)
    assert mesh.shown == {new, old} and mesh.detail["memory_id"] == new
    assert (f"memory:{new}", f"memory:{old}", "SUPERSEDES") in {
        (e["source"], e["target"], e["kind"]) for e in mesh.graph["edges"]
    }
    assert world.wire.to("/v1/graph")[-1]["params"]["pin"] == [new, old]
    found = mesh.ask(SWITCH)
    assert found["answers"][0]["in_view"] and mesh.shown == {new, old}


def test_a_detail_that_cannot_be_read_now_is_tried_again(world: Any) -> None:
    user = world.user()
    _, new = replacement(user)
    mesh = world.mesh(user)
    world.wire.fail["/v1/memories/"] = None
    mesh.send("open", new)
    assert mesh.detail is None and mesh.state[mesh_page.OPEN_KEY].memory_id == uuid.UUID(new)
    assert mesh.title == ["Memory Mesh"] and new in mesh.shown
    world.wire.fail.clear()
    mesh.run()
    assert mesh.detail["memory_id"] == new and mesh.detail["seq"] == 1
