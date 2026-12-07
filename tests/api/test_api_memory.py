"""S03 end to end: supersession and history, evidence, graph, idempotency, concurrency, demo, web client."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import UUID

from api_world import claim, runtime_upgrade
from api_world import environment as service_environment
from starlette.testclient import TestClient

from ebrain.api import service as memory_service
from ebrain.api.notice import NOTICE_VERSION
from ebrain.contracts import views as v
from ebrain.contracts.graph import GraphPayload
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ForgetTargetKind
from ebrain.db.access import Database
from ebrain.settings import load
from ebrain.web import client as web_client
from ebrain.web import logic
from ebrain.web.mesh.component import in_app_query, view_model


def values(listing, status=None):
    return sorted(m["value"] for m in listing["items"] if status is None or m["status"] == status)


def test_supersession_from_submit_to_history_ask_evidence_and_graph(service):
    user = service.user()
    first = user.say(
        "SYNTHETIC inventory: server-a production runs Python 3.10 and the wheels target cp310.",
        claim(
            "Server A",
            "python version",
            "3.10",
            scope={"environment": "production"},
            valid_from="2026-01-10T00:00:00Z",
        ),
        claim(
            "Payments service",
            "wheel build",
            "cp310",
            depends_on=[{"subject": "Server A", "predicate": "python version", "scope": {"environment": "production"}}],
        ),
    )
    assert [d["action"] for d in first["decisions"]] == ["ACCEPT", "ACCEPT"]
    assert first["revision"] >= 1 and first["session_id"] and not first["dry_run"]
    before = user.get("/v1/memories")["known_at"]
    second = user.say(
        "SYNTHETIC deployment log: server-a production migrated to Python 3.12.",
        claim(
            "Server A",
            "python version",
            "3.12",
            scope={"environment": "production"},
            valid_from="2026-11-03T00:00:00Z",
            change_hint="SUPERSEDES",
        ),
        kind="LOG",
    )
    assert second["decisions"][0]["action"] == "REPLACE" and second["revision"] > first["revision"]
    old_id, new_id = first["decisions"][0]["memory_id"], second["decisions"][0]["memory_id"]
    build_id = first["decisions"][1]["memory_id"]

    now = user.get("/v1/memories")
    assert values(now, "ACCEPTED") == ["3.12"] and values(now, "NEEDS_REVIEW") == ["cp310"]  # self-healing
    assert values(user.get("/v1/memories", status="NEEDS_REVIEW")) == ["cp310"]
    then = user.get("/v1/memories", valid_at="2026-06-01T00:00:00Z")  # what was true then, as known now
    assert values(then, "HISTORICAL") == ["3.10", "cp310"] and "3.12" not in values(then)
    believed = user.get("/v1/memories", valid_at="2026-12-01T00:00:00Z", known_at=before)  # as known before
    assert values(believed, "ACCEPTED") == ["3.10", "cp310"]
    assert values(user.get("/v1/memories", q="python version"))[0] in ("3.10", "3.12")

    detail = user.get(f"/v1/memories/{old_id}")
    assert detail["memory"]["status"] == "HISTORICAL" and len(detail["versions"]) >= 2
    assert detail["evidence"][0]["excerpt"].startswith("SYNTHETIC inventory")
    assert {(r["type"], r["direction"], r["memory_id"]) for r in detail["relations"]} >= {
        ("SUPERSEDES", "IN", new_id),
        ("DEPENDS_ON", "IN", build_id),
    }

    answer = user.ok("POST", "/v1/ask", json={"question": "Which python version does server A use?"})
    assert not answer["unknown"] and answer["retrieval"] == "KEYWORD"
    assert [m["value"] for m in answer["answers"] if m["status"] == "ACCEPTED"] == ["3.12"]
    assert answer["evidence_path"] == f"/?snapshot={answer['snapshot_id']}"
    snapshot = user.get(f"/v1/evidence/{answer['snapshot_id']}")
    assert snapshot["question"] == answer["question"] and not snapshot["unavailable"]
    assert [i["memory"] for i in snapshot["items"] if i["memory"]] == answer["answers"]
    assert any(i["evidence"] and "3.12" in i["evidence"]["excerpt"] for i in snapshot["items"])

    old_answer = user.ok(
        "POST", "/v1/ask", json={"question": "server A python version", "valid_at": "2026-06-01T00:00:00Z"}
    )
    assert [m["value"] for m in old_answer["answers"]] == ["3.10"] and not old_answer["unknown"]
    nothing = user.ok("POST", "/v1/ask", json={"question": "zebra migration"})
    assert nothing["unknown"] and nothing["answers"] == []
    missing = user.get(f"/v1/evidence/{nothing['snapshot_id']}")["items"]
    assert [i["role"] for i in missing] == ["MISSING"]
    # A stored snapshot keeps what was answered, whatever is learned later.
    user.say(
        "SYNTHETIC log: server-a production migrated to Python 3.13.",
        claim(
            "Server A",
            "python version",
            "3.13",
            scope={"environment": "production"},
            valid_from="2026-12-01T00:00:00Z",
            change_hint="SUPERSEDES",
        ),
        kind="LOG",
    )
    assert user.get(f"/v1/evidence/{answer['snapshot_id']}") == snapshot

    context = user.get("/v1/context", project="synthetic")
    assert [m["value"] for m in context["items"]] == ["3.13"] and context["disputed_or_review"] == 1
    assert "SYNTHETIC deployment log" not in str(context)
    conflicts = user.get("/v1/conflicts")["items"]
    assert [(c["kind"], c["predicate"]) for c in conflicts] == [("NEEDS_REVIEW", "wheel build")]

    graph = GraphPayload.model_validate(user.get("/v1/graph", include_evidence=True))
    kinds = {e.kind.value for e in graph.edges}
    assert {"ABOUT", "SUPERSEDES", "DEPENDS_ON", "SUPPORTED_BY", "FROM_SESSION"} <= kinds
    assert not graph.synthetic and not graph.truncated
    assert all(n.open_path == f"/?memory={n.memory_id}" for n in graph.nodes if n.kind.value == "MEMORY")
    stored = {str(r[0]) for r in service.rows("select id from ebrain.claim")}
    assert {str(n.memory_id) for n in graph.nodes if n.memory_id} <= stored
    small = GraphPayload.model_validate(user.get("/v1/graph", limit=2))
    assert small.truncated and len(small.nodes) == 2
    assert user.get("/v1/graph", project="no such project")["nodes"] == []

    listed = user.get("/v1/sessions")["items"]
    assert [s["evidence_count"] for s in listed] == [1, 1, 1]
    opened = user.get(f"/v1/sessions/{listed[-1]['session_id']}")
    assert "Python 3.10" in opened["evidence"][0]["content"]


def test_a_dispute_is_listed_with_both_sides_and_their_evidence(service):
    user = service.user()
    user.say("SYNTHETIC: the region is ap-south-1.", claim("queue", "region", "ap-south-1"), kind="USER_STATEMENT")
    user.say("SYNTHETIC: the region is eu-west-1.", claim("queue", "region", "eu-west-1"), kind="USER_STATEMENT")
    [conflict] = user.get("/v1/conflicts")["items"]
    assert conflict["kind"] == "DISPUTED" and len(conflict["sides"]) == 2
    assert all({e["role"] for e in side["evidence"]} == {"SUPPORTS", "OPPOSES"} for side in conflict["sides"])
    answer = user.ok("POST", "/v1/ask", json={"question": "queue region"})
    assert answer["unknown"] and {m["status"] for m in answer["answers"]} == {"DISPUTED"}
    roles = {i["role"] for i in user.get(f"/v1/evidence/{answer['snapshot_id']}")["items"]}
    assert roles == {"SUPPORTING", "OPPOSING", "MISSING"}


def test_an_accepted_memory_that_does_not_apply_yet_says_so(service):
    user = service.user()
    saved = user.say(
        "SYNTHETIC decision record: the release train is weekly from 2030.",
        claim("release train", "cadence", "weekly", valid_from="2030-01-01T00:00:00Z"),
    )
    memory = saved["decisions"][0]["memory_id"]
    assert user.get("/v1/memories")["items"] == [] and user.get("/v1/context")["items"] == []
    shown = user.get(f"/v1/memories/{memory}")["memory"]
    assert shown["status"] == "ACCEPTED" and shown["explanation"].startswith("Not the value in effect")
    assert shown["in_effect"] is False


def test_every_context_choice_can_be_answered(service):
    user = service.user()
    for environment, version in (("production", "3.12"), ("staging", "3.11")):
        user.say(
            f"SYNTHETIC record: server-a {environment} runs Python {version}.",
            claim("Server A", "python version", version, scope={"environment": environment}),
        )
    for project, style in (("repo-a", "tabs"), ("repo-b", "spaces")):
        user.say(f"SYNTHETIC: I use {style} here.", claim("developer", "indentation", style), project=project)

    def ask(question, **extra):
        return user.ok("POST", "/v1/ask", json={"question": question} | extra)

    vague = ask("server A python version")
    assert vague["needs_context"] == ["environment=production", "environment=staging"]
    for choice, version in zip(vague["needs_context"], ("3.12", "3.11"), strict=True):
        key, _, value = choice.partition("=")
        chosen = ask("server A python version", scope={key: value})
        assert [a["value"] for a in chosen["answers"]] == [version] and chosen["needs_context"] == []
        snapshot = user.get(f"/v1/evidence/{chosen['snapshot_id']}")
        assert {i["memory"]["value"] for i in snapshot["items"] if i["memory"]} == {version}
    short = ask("server A python version", scope={"env": "prod"})  # the same names the engine accepts
    assert [a["value"] for a in short["answers"]] == ["3.12"]
    nowhere = ask("server A python version", scope={"environment": "qa"})
    assert nowhere["unknown"] and nowhere["answers"] == []

    which = ask("developer indentation")
    assert which["needs_context"] == ["project:repo-a", "project:repo-b"]
    assert [a["value"] for a in ask("developer indentation", project="repo-b")["answers"]] == ["spaces"]
    for bad in ({"environment": ""}, {f"k{n}": "v" for n in range(9)}):
        assert user.call("POST", "/v1/ask", json={"question": "x", "scope": bad}).status_code == 422


def test_submissions_are_idempotent_and_a_preview_stores_nothing(service):
    user = service.user()
    body = user.body("SYNTHETIC: the queue is orders.", claim("queue", "name", "orders"))
    preview = user.ok("POST", "/v1/submissions", json=body | {"dry_run": True})
    assert preview["dry_run"] and preview["session_id"] is None and preview["revision"] == 0
    assert preview["decisions"][0]["action"] == "ACCEPT" and preview["decisions"][0]["memory_id"] is None
    assert user.get("/v1/sessions")["items"] == [] and user.get("/v1/memories")["items"] == []

    saved = user.ok("POST", "/v1/submissions", json=body)  # the preview did not consume the key
    assert user.ok("POST", "/v1/submissions", json=body) == saved
    changed = body | {"candidates": [body["candidates"][0] | {"value": "billing"}]}
    refused = user.call("POST", "/v1/submissions", json=changed)
    assert (refused.status_code, refused.json()["code"]) == (409, "IDEMPOTENCY_KEY_REUSED")
    assert len(user.get("/v1/sessions")["items"]) == 1
    stored = service.rows(
        "select idempotency_key, body_hash from ebrain.submission_receipt where workspace_id = %s", user.workspace_id
    )
    assert len(stored) == 1 and body["idempotency_key"] not in stored[0]


def test_concurrent_submissions_serialize_under_the_workspace_lock(service):
    user = service.user()
    bodies = [
        user.body(f"SYNTHETIC: worker {n} listens on port {9000 + n}.", claim(f"worker {n}", "port", str(9000 + n)))
        for n in range(6)
    ]
    twin = user.body("SYNTHETIC: the twin is here.", claim("twin", "state", "here"))

    def send(body):
        client = TestClient(service.app)
        return client.post("/api/v1/submissions", json=body, headers={"Authorization": f"Bearer {user.token}"})

    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(send, [*bodies, twin, twin]))
    assert [r.status_code for r in answers] == [200] * 8, [r.text for r in answers]
    assert answers[-1].json() == answers[-2].json()  # one key, stored once
    workspace = user.workspace_id
    sequences = [r[0] for r in service.rows("select seq from ebrain.memory_event where workspace_id = %s", workspace)]
    head = service.rows("select event_head_seq from ebrain.workspace where workspace_id = %s", workspace)
    assert sorted(sequences) == list(range(1, 8)) and head == [(7,)]
    assert len(user.get("/v1/memories")["items"]) == 7


def test_the_demonstration_dataset_goes_through_the_pipeline_once(service):
    user = service.user()
    first = user.ok("POST", "/v1/demo/load")
    assert first["synthetic"] and first["sessions_submitted"] == 6
    assert {d["action"] for d in first["decisions"]} >= {"ACCEPT", "REPLACE", "DISPUTE", "QUARANTINE", "COEXIST"}
    again = user.ok("POST", "/v1/demo/load")
    assert again["sessions_submitted"] == 0 and again["decisions"] == first["decisions"]
    assert len(user.get("/v1/sessions")["items"]) == 6
    assert {c["kind"] for c in user.get("/v1/conflicts")["items"]} == {"DISPUTED", "QUARANTINED", "NEEDS_REVIEW"}
    assert user.get("/v1/graph", include_evidence=True)["synthetic"] is True
    assert all("SYNTHETIC" in s["title"] for s in user.get("/v1/sessions")["items"])

    session = user.get("/v1/sessions")["items"][0]["session_id"]
    user.forget("SESSION", session)
    reloaded = user.ok("POST", "/v1/demo/load")  # forgotten demonstration data stays forgotten
    assert reloaded["sessions_submitted"] == 0 and len(user.get("/v1/sessions")["items"]) == 5
    user.say("SYNTHETIC: a real note.", claim("note", "kind", "own"))
    assert user.get("/v1/graph")["synthetic"] is False


def test_the_web_client_reads_every_real_response(service, monkeypatch):
    monkeypatch.setattr(web_client, "default_http", lambda: TestClient(service.app))
    user = service.user(acknowledged=False)
    api = web_client.ApiClient("http://testserver/api", user.token)

    def value(outcome):
        assert outcome.ok, (outcome.kind, outcome.status, outcome.code)
        return outcome.value

    assert value(api.me()).notice_acknowledged is False
    assert api.memories().kind is web_client.Kind.NOTICE_REQUIRED
    notice = value(api.notice())
    assert notice.version == NOTICE_VERSION
    assert value(api.acknowledge_notice(notice.version)).notice_acknowledged
    value(api.ready())
    assert value(api.load_demo()).sessions_submitted == 6
    first, second = runtime_upgrade(user)
    draft = logic.Draft(source_label="SYNTHETIC note", content="SYNTHETIC: the cache is redis.")
    draft.claims = [logic.ClaimDraft(subject="cache", predicate="engine", value="redis")]
    for dry_run in (True, False):
        submission, errors = logic.build_submission(draft, "synthetic", "synthetic-web-key", dry_run)
        assert isinstance(submission, Submission), errors
        assert value(api.submit(submission)).dry_run is dry_run
    listing = value(api.memories(q="python", project="synthetic", limit=10))
    assert listing.items
    value(api.memories(valid_at=logic.clock(listing.valid_at.date(), None), known_at=listing.known_at))
    value(api.memory(listing.items[0].memory_id))
    answer = value(api.ask(v.AskRequest(question="python version")))
    target = logic.parse_link(answer.evidence_path)
    assert target and target.kind == "snapshot" and value(api.evidence(target.id)).items
    assert value(api.conflicts()).items and value(api.conflicts("synthetic"))
    sessions = value(api.sessions(limit=5))
    value(api.session(sessions.items[0].session_id))
    graph = value(api.graph(include_evidence=True))
    drawn = view_model(graph)
    links = [n["open_path"] for n in drawn["nodes"] if n["open_path"]]
    assert links and not any(n["open_path_rejected"] for n in drawn["nodes"])
    assert in_app_query(links[0], drawn)
    memory = second["decisions"][0]["memory_id"]
    request = v.ForgetRequest(target_kind=ForgetTargetKind.MEMORY, target_id=memory)
    preview = value(api.forget_preview(request))
    confirm = v.ForgetConfirm(**request.model_dump(), expected_revision=preview.revision - 1, confirm=True)
    assert api.forget_confirm(confirm).kind is web_client.Kind.STALE
    done = confirm.model_copy(update={"expected_revision": preview.revision})
    assert value(api.forget_confirm(done)).purged_memories >= 1
    assert api.memory(request.target_id).kind is web_client.Kind.NOT_FOUND
    assert first["session_id"]


# Memory Mesh V2, grouping by source (docs/archive/memory-mesh-v2.md sections 3.1 and 3.2, task T-02: S1-S5, S8-S10).


def say_as(user, agent, content, *claims, author=None, title=True, echo=False, **extra):
    """A submission as one named source: the agent kind of the session decides its cluster."""
    body = user.body(content, *claims, **extra)
    body["session"]["agent_kind"] = agent
    if author:
        body["session"]["author_label"] = author
    if not title:
        del body["session"]["title"]
    body["evidence"][0]["is_ebrain_echo"] = echo
    return user.ok("POST", "/v1/submissions", json=body)


def graph_of(user, **params):
    return GraphPayload.model_validate(user.get("/v1/graph", **params))


def by_source(user, **params):
    return graph_of(user, grouping="source", **params)


def memory_nodes(graph):
    return {str(n.memory_id): n for n in graph.nodes if n.kind.value == "MEMORY"}


def clusters_of(graph):
    return {c.id: c for c in graph.clusters}


def test_two_agents_make_one_shared_memory_and_forgetting_one_moves_it_back(service):
    user = service.user()
    queue = claim("queue", "name", "orders")
    first = say_as(user, "CLAUDE_CODE", "SYNTHETIC claude: the queue is orders.", queue)
    second = say_as(user, "CODEX", "SYNTHETIC codex: the queue is called orders.", queue)
    assert second["decisions"][0]["action"] == "CORROBORATE"
    memory = first["decisions"][0]["memory_id"]

    # S1: one node, in Shared, naming both sources.
    graph = by_source(user, include_evidence=True)
    [(found, node)] = memory_nodes(graph).items()
    assert found == memory and node.cluster_id == "source:shared|project:synthetic"
    assert node.sources == ["source:claude-code", "source:codex"]
    assert (node.subject, node.project, node.synthetic) == ("queue", "synthetic", False)
    assert node.open_path == f"/?memory={memory}" and node.label == "name: orders"
    clusters = clusters_of(graph)
    assert {key: (c.label, c.basis.value, c.parent_id, c.size, c.total) for key, c in clusters.items()} == {
        "source:shared": ("Shared", "SHARED", None, 1, 1),
        "source:shared|project:synthetic": ("synthetic", "COLLECTION", "source:shared", 1, 1),
        "source:claude-code": ("Claude Code", "SOURCE", None, 2, 0),
        "source:claude-code|project:synthetic": ("synthetic", "COLLECTION", "source:claude-code", 2, 0),
        "source:codex": ("Codex", "SOURCE", None, 2, 0),
        "source:codex|project:synthetic": ("synthetic", "COLLECTION", "source:codex", 2, 0),
    }
    assert not {n.kind.value for n in graph.nodes} & {"SUBJECT"}
    assert {e.kind.value for e in graph.edges} == {"SUPPORTED_BY", "FROM_SESSION"}
    for item in (n for n in graph.nodes if n.kind.value in ("EVIDENCE", "SESSION")):
        [own] = item.sources  # each record sits under the source of its own session
        assert item.cluster_id == f"{own}|project:synthetic" and own != "source:shared"
    assert not graph.truncated and graph.omitted_memories == 0 and not graph.synthetic

    bare = by_source(user)  # without evidence the contributing sources are still named, as empty clusters
    assert [n.id for n in bare.nodes] == [f"memory:{memory}"] and bare.edges == []
    assert {(c.id, c.size, c.total) for c in bare.clusters if c.parent_id is None} == {
        ("source:shared", 1, 1),
        ("source:claude-code", 0, 0),
        ("source:codex", 0, 0),
    }

    # S2: forget the Codex session; the same node is Claude Code's alone again.
    user.forget("SESSION", second["session_id"])
    after = by_source(user, include_evidence=True)
    [(found, node)] = memory_nodes(after).items()
    assert found == memory and node.cluster_id == "source:claude-code|project:synthetic"
    assert node.sources == ["source:claude-code"]
    assert set(clusters_of(after)) == {"source:claude-code", "source:claude-code|project:synthetic"}
    assert after.revision > graph.revision


def test_an_echo_does_not_make_a_second_source(service):  # S3
    user = service.user()
    queue = claim("queue", "name", "orders")
    first = say_as(user, "CLAUDE_CODE", "SYNTHETIC claude: the queue is orders.", queue)
    say_as(user, "CODEX", "SYNTHETIC E-BRAIN said earlier that the queue is orders.", queue, echo=True)
    memory = first["decisions"][0]["memory_id"]
    assert sorted(e["is_ebrain_echo"] for e in user.get(f"/v1/memories/{memory}")["evidence"]) == [False, True]
    graph = by_source(user, include_evidence=True)
    node = memory_nodes(graph)[memory]
    assert node.sources == ["source:claude-code"] and node.cluster_id == "source:claude-code|project:synthetic"
    assert "source:shared" not in clusters_of(graph)
    assert {tuple(n.sources) for n in graph.nodes if n.kind.value == "EVIDENCE"} == {
        ("source:claude-code",),
        ("source:codex",),  # the echo is still shown, under its own session
    }
    assert clusters_of(graph)["source:codex"].total == 0


def test_demonstration_data_never_makes_a_real_memory_shared(service):  # S4
    user = service.user()
    queue = claim("queue", "name", "orders")
    real = say_as(user, "CODEX", "SYNTHETIC codex: the queue is orders.", queue)
    say_as(user, "DEMO", "SYNTHETIC demo: the queue is orders.", queue, author="Claude Code")
    cache = claim("cache", "engine", "redis")
    plain = say_as(user, "DEMO", "SYNTHETIC demo: the cache is redis.", cache, project="synthetic-demo")
    say_as(
        user, "DEMO", "SYNTHETIC team note: the cache is redis.", cache, author="Team notes", project="synthetic-demo"
    )
    index = say_as(
        user,
        "DEMO",
        "SYNTHETIC demo: the index is nightly.",
        claim("index", "run", "nightly"),
        project="synthetic-demo",
    )

    graph = by_source(user)
    nodes = memory_nodes(graph)
    mixed = nodes[real["decisions"][0]["memory_id"]]
    assert mixed.sources == ["source:codex"] and mixed.cluster_id == "source:codex|project:synthetic"
    assert not mixed.synthetic and not graph.synthetic
    both = nodes[plain["decisions"][0]["memory_id"]]  # two demonstration sources only: Shared among themselves
    assert both.sources == ["source:demo", "source:demo:team-notes"] and both.synthetic
    assert both.cluster_id == "source:shared|project:synthetic demo"
    alone = nodes[index["decisions"][0]["memory_id"]]
    assert alone.sources == ["source:demo"] and alone.cluster_id == "source:demo|project:synthetic demo"
    labels = {c.id: c.label for c in graph.clusters if c.parent_id is None}
    assert labels["source:demo"] == "Demonstration (synthetic)"
    assert labels["source:demo:team-notes"] == "Team notes (synthetic)"
    assert "source:demo:claude-code" not in labels  # it contributed to no placement
    only = by_source(user, project="synthetic-demo", include_evidence=True)
    assert only.synthetic and all(n.synthetic for n in memory_nodes(only).values())


def test_documents_are_collected_by_note(service):  # S5
    user = service.user()
    titled = say_as(user, "WEB", "SYNTHETIC page: the queue is orders.", claim("queue", "name", "orders"))
    imported = user.body(
        "SYNTHETIC import: the cache is redis and the port is 6379.",
        claim("cache", "engine", "redis"),
        claim("cache", "port", "6379"),
    )
    # Old import records still appear in Mesh. The public submission route reserves this identity for the server.
    imported["session"]["agent_kind"] = "IMPORT"
    del imported["session"]["title"]
    settings = load(service_environment(service.name))
    database = Database(settings.database)
    assert settings.fingerprint_key is not None
    with database.workspace(service.auth.client.principal(user.token), NOTICE_VERSION, write=True) as ws:
        saved = memory_service.submit(ws, Submission.model_validate(imported), settings.fingerprint_key)
        untitled = saved.result.model_dump(mode="json")
    say_as(user, "WEB", "SYNTHETIC later page: the queue is called orders.", claim("queue", "name", "orders"))
    graph = by_source(user, include_evidence=True)
    nodes, clusters = memory_nodes(graph), clusters_of(graph)
    first = f"source:documents|session:{titled['session_id']}"
    second = f"source:documents|session:{untitled['session_id']}"
    assert nodes[titled["decisions"][0]["memory_id"]].cluster_id == first  # its earliest supporting note
    assert {nodes[d["memory_id"]].cluster_id for d in untitled["decisions"]} == {second}
    assert {tuple(n.sources) for n in graph.nodes} == {("source:documents",)}
    stored = {s["session_id"]: s for s in user.get("/v1/sessions")["items"]}
    day = datetime.fromisoformat(stored[untitled["session_id"]]["submitted_at"]).astimezone(UTC).date()
    assert clusters[second].label == f"Note of {day.isoformat()}"
    assert clusters[first].label == stored[titled["session_id"]]["title"]
    assert all(clusters[key].parent_id == "source:documents" for key in (first, second))
    assert clusters["source:documents"].label == "Documents & notes"
    assert clusters["source:documents"].total == 3 and clusters[second].total == 2
    assert "source:shared" not in clusters


def test_a_truncated_source_graph_keeps_the_pinned_memory_with_valid_edges(service):  # S8
    user = service.user()
    production = {"environment": "production"}
    old = say_as(
        user,
        "CLAUDE_CODE",
        "SYNTHETIC: server-a production runs Python 3.10.",
        claim("Server A", "python version", "3.10", scope=production),
    )["decisions"][0]["memory_id"]
    new = say_as(
        user,
        "CLAUDE_CODE",
        "SYNTHETIC log: server-a production migrated to Python 3.12.",
        claim("Server A", "python version", "3.12", scope=production, change_hint="SUPERSEDES"),
        kind="LOG",
    )["decisions"][0]["memory_id"]
    for number in range(3):
        say_as(user, "CLAUDE_CODE", f"SYNTHETIC: worker {number} is idle.", claim(f"worker {number}", "state", "idle"))

    def checked(graph):
        shown = {n.id for n in graph.nodes}
        assert all(e.source in shown and e.target in shown for e in graph.edges)
        top = clusters_of(graph)["source:claude-code"]
        collection = clusters_of(graph)["source:claude-code|project:synthetic"]
        assert top.total == collection.total == 5  # shown or not
        assert top.size == collection.size == len(graph.nodes)
        assert graph.omitted_memories == 5 - len(memory_nodes(graph))
        return graph

    everything = checked(by_source(user, include_evidence=True))
    assert not everything.truncated and everything.omitted_memories == 0
    assert (f"memory:{new}", f"memory:{old}", "SUPERSEDES") in {
        (e.source, e.target, e.kind.value) for e in everything.edges
    }
    without = checked(by_source(user, include_evidence=True, limit=6))
    assert without.truncated and without.omitted_memories == 3 and old not in memory_nodes(without)
    assert len(without.nodes) == 6  # two memories, each with its evidence and session

    pinned = checked(by_source(user, include_evidence=True, limit=6, pin=[old]))
    assert pinned.truncated and pinned.omitted_memories == 3
    assert pinned.nodes[0].id == f"memory:{old}"  # first in, with its evidence
    assert f"memory:{old}" in {e.source for e in pinned.edges if e.kind.value == "SUPPORTED_BY"}
    assert not any(e.kind.value == "SUPERSEDES" for e in pinned.edges)  # the other end is not shown

    pair = checked(by_source(user, include_evidence=True, limit=6, pin=[old, new]))
    assert set(memory_nodes(pair)) == {old, new} and any(e.kind.value == "SUPERSEDES" for e in pair.edges)

    tiny = by_source(user, include_evidence=True, limit=2, pin=[old])  # no room for its evidence
    assert [n.id for n in tiny.nodes] == [f"memory:{old}"] and tiny.edges == []
    assert tiny.truncated and tiny.omitted_memories == 4

    flat = graph_of(user, limit=2, pin=[old])  # the project grouping honours a pin too
    assert flat.truncated and old in memory_nodes(flat)


def test_a_memory_that_does_not_fit_is_skipped_and_a_smaller_one_still_enters(service):
    user = service.user()
    small = say_as(user, "CODEX", "SYNTHETIC: the cache is redis.", claim("cache", "engine", "redis"))
    queue = claim("queue", "name", "orders")
    large = say_as(user, "CODEX", "SYNTHETIC: the queue is orders.", queue)
    say_as(user, "CODEX", "SYNTHETIC again: the queue is called orders.", queue)  # newest, with two evidence items
    graph = by_source(user, include_evidence=True, limit=3)
    assert list(memory_nodes(graph)) == [small["decisions"][0]["memory_id"]]
    assert large["decisions"][0]["memory_id"] not in memory_nodes(graph)
    assert graph.truncated and graph.omitted_memories == 1 and len(graph.nodes) == 3


def test_pins_are_bounded_and_the_default_grouping_is_unchanged(service):
    user = service.user()
    saved = say_as(user, "CODEX", "SYNTHETIC: the queue is orders.", claim("queue", "name", "orders"))
    memory = saved["decisions"][0]["memory_id"]
    many = [str(UUID(int=n)) for n in range(1, 11)]  # S9
    assert user.call("GET", "/v1/graph", params={"grouping": "source", "pin": many}).status_code == 200
    for bad in ({"pin": [*many, memory]}, {"pin": ["not-an-id"]}, {"grouping": "agent"}):
        assert user.call("GET", "/v1/graph", params=bad).status_code == 422, bad

    def stable(**params):
        graph = user.get("/v1/graph", include_evidence=True, **params)
        del graph["generated_at"]
        return graph

    default = stable()  # S10
    assert default == stable(grouping="project") == stable(pin=many)
    assert {c["basis"] for c in default["clusters"]} == {"PROJECT"} and default["omitted_memories"] == 0
    assert {c["parent_id"] for c in default["clusters"]} == {None}
    assert {e["kind"] for e in default["edges"]} == {"ABOUT", "SUPPORTED_BY", "FROM_SESSION"}
    assert all(n["sources"] == [] and n["subject"] is None and not n["synthetic"] for n in default["nodes"])


def test_the_web_client_asks_for_a_source_graph_with_repeated_pins(service, monkeypatch):
    monkeypatch.setattr(web_client, "default_http", lambda: TestClient(service.app))
    user = service.user()
    ids = [
        say_as(user, "CODEX", f"SYNTHETIC: worker {n} is idle.", claim(f"worker {n}", "state", "idle"))["decisions"][0][
            "memory_id"
        ]
        for n in range(3)
    ]
    api = web_client.ApiClient("http://testserver/api", user.token)
    outcome = api.graph(grouping="source", include_evidence=False, limit=2, pins=[UUID(ids[0]), UUID(ids[1])])
    assert outcome.ok, (outcome.kind, outcome.status)
    assert set(memory_nodes(outcome.value)) == set(ids[:2]) and outcome.value.omitted_memories == 1
    assert api.graph().ok and api.graph(pins=[UUID(ids[0])] * 11).kind is web_client.Kind.INVALID
