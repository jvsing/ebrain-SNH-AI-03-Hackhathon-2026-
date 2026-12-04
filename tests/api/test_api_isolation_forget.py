"""Two users see and change only their own records; Forget blocks at once, purges, and refuses resubmission."""

import json

from api_world import claim, environment, runtime_upgrade

from ebrain.api import present
from ebrain.api.ids import new_id
from ebrain.api.notice import NOTICE_VERSION
from ebrain.auth.supabase import Principal
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ForgetTargetKind
from ebrain.db import store
from ebrain.db.access import Database
from ebrain.engine import Engine, apply_changes
from ebrain.settings import load

SENTINEL = "zanzibar-quartz-7781"
CONTENT_TABLES = (
    "memory_session",
    "evidence_item",
    "assertion",
    "memory_event",
    "claim",
    "claim_version",
    "claim_support",
    "claim_relation",
    "submission_receipt",
    "evidence_snapshot",
    "evidence_snapshot_item",
    "forget_operation",
    "forget_exclusion",
    "audit_event",
)


def stored_text(service, workspace):
    found = []
    for table in CONTENT_TABLES:
        found += service.rows(f"select t::text from ebrain.{table} t where workspace_id = %s", workspace)
    return " ".join(row[0] for row in found).lower()


def private_notes(user):
    body = user.body(
        f"SYNTHETIC private note: the vault codename is {SENTINEL}.",
        claim("vault", "codename", SENTINEL),
        session="private-session",
        project="private-project",
    )
    body["session"]["title"] = f"SYNTHETIC about {SENTINEL}"
    return body, user.ok("POST", "/v1/submissions", json=body)


def test_one_user_can_neither_see_nor_change_anothers_memory(service):
    alice, bob = service.user(), service.user()
    _, saved = private_notes(alice)
    runtime_upgrade(alice)
    answer = alice.ok("POST", "/v1/ask", json={"question": "vault codename"})
    memory = saved["decisions"][0]["memory_id"]
    session = saved["session_id"]
    evidence = alice.get(f"/v1/memories/{memory}")["evidence"][0]["evidence_id"]
    before = stored_text(service, alice.workspace_id)

    for path in ("/v1/memories", "/v1/sessions", "/v1/conflicts"):
        assert bob.get(path)["items"] == [] and bob.get(path, project="private-project")["items"] == []
    assert bob.get("/v1/memories", q="vault codename", known_at="2027-01-01T00:00:00Z")["items"] == []
    assert bob.get("/v1/context")["items"] == [] and bob.get("/v1/context")["disputed_or_review"] == 0
    graph = bob.get("/v1/graph", include_evidence=True)
    assert (graph["nodes"], graph["edges"], graph["clusters"], graph["revision"]) == ([], [], [], 0)
    for path in (f"/v1/memories/{memory}", f"/v1/sessions/{session}", f"/v1/evidence/{answer['snapshot_id']}"):
        response = bob.call("GET", path)
        assert response.status_code == 404 and SENTINEL not in response.text, path
    asked = bob.ok("POST", "/v1/ask", json={"question": "vault codename", "project": "private-project"})
    assert asked["unknown"] and asked["answers"] == [] and asked["needs_context"] == []
    for kind, target in (("MEMORY", memory), ("SESSION", session), ("EVIDENCE", evidence)):
        request = {"target_kind": kind, "target_id": target}
        for path, body in (
            ("/v1/forget/preview", request),
            ("/v1/forget/confirm", request | {"expected_revision": 0, "confirm": True}),
        ):
            assert bob.call("POST", path, json=body).status_code == 404, (kind, path)

    # The same external session, key and statements land in Bob's workspace only.
    _, mine = private_notes(bob)
    assert mine["decisions"][0]["reason_code"] == "NEW_KNOWLEDGE" and mine["session_id"] != session
    bob.ok("POST", "/v1/demo/load")
    assert stored_text(service, alice.workspace_id) == before
    assert alice.get(f"/v1/evidence/{answer['snapshot_id']}")["question"] == "vault codename"
    assert memory not in json.dumps(bob.get("/v1/graph", include_evidence=True))


def test_forget_blocks_at_once_purges_and_refuses_resubmission(service):
    user = service.user()
    body, saved = private_notes(user)
    kept = user.say("SYNTHETIC: the queue is orders.", claim("queue", "name", "orders"))
    answer = user.ok("POST", "/v1/ask", json={"question": f"vault codename {SENTINEL}"})
    untouched = user.ok("POST", "/v1/ask", json={"question": "queue name"})
    memory, session = saved["decisions"][0]["memory_id"], saved["session_id"]
    remembered = user.get("/v1/memories")["known_at"]

    request = {"target_kind": "SESSION", "target_id": session}
    preview = user.ok("POST", "/v1/forget/preview", json=request)
    assert preview["sessions"] == 1 and preview["evidence_items"] == 1 and preview["memories"] == 1
    assert any("cannot be undone" in w for w in preview["warnings"])
    stale = request | {"expected_revision": preview["revision"] - 1, "confirm": True}
    refused = user.call("POST", "/v1/forget/confirm", json=stale)
    assert (refused.status_code, refused.json()["code"]) == (409, "REVISION_CONFLICT")
    assert user.get(f"/v1/memories/{memory}")["memory"]["value"] == SENTINEL  # nothing happened
    receipt = user.ok("POST", "/v1/forget/confirm", json=stale | {"expected_revision": preview["revision"]})
    assert receipt["purged_memories"] == 1 and receipt["purged_evidence_items"] == 1
    assert receipt["revision"] > preview["revision"]

    # Blocked from the moment of confirmation, at every clock and on every surface.
    for path in (f"/v1/memories/{memory}", f"/v1/sessions/{session}"):
        assert user.call("GET", path).status_code == 404
    surfaces = [
        user.get("/v1/memories"),
        user.get("/v1/memories", known_at=remembered, valid_at=remembered),
        user.get("/v1/memories", q=SENTINEL),
        user.get("/v1/sessions"),
        user.get("/v1/conflicts"),
        user.get("/v1/context"),
        user.get("/v1/graph", include_evidence=True),
        user.ok("POST", "/v1/ask", json={"question": "vault codename"}),
    ]
    assert SENTINEL not in json.dumps(surfaces) and memory not in json.dumps(surfaces)
    withheld = user.get(f"/v1/evidence/{answer['snapshot_id']}")
    assert withheld["unavailable"] and withheld["question"] is None
    assert SENTINEL not in json.dumps(withheld) and not any(i["role"] == "MISSING" for i in withheld["items"])
    assert user.get(f"/v1/evidence/{untouched['snapshot_id']}")["unavailable"] is False
    assert user.get(f"/v1/memories/{kept['decisions'][0]['memory_id']}")["memory"]["value"] == "orders"

    # Nothing content-bearing remains anywhere in the workspace.
    assert SENTINEL not in stored_text(service, user.workspace_id)
    assert user.call("POST", "/v1/forget/confirm", json=stale).status_code == 404

    # Re-submission is refused: the same request, and the same content under a new key and session.
    again = user.call("POST", "/v1/submissions", json=body)
    assert (again.status_code, again.json()["code"]) == (409, "SUBMISSION_FORGOTTEN")
    for change in ({"external_session_id": "private-session"}, {"external_session_id": "another-session"}):
        retry = body | {"session": body["session"] | change, "idempotency_key": f"retry-{change}"[:90]}
        result = user.ok("POST", "/v1/submissions", json=retry)
        assert {d["reason_code"] for d in result["decisions"]} == {"FORGOTTEN_EXCLUDED"}, result
    assert SENTINEL not in stored_text(service, user.workspace_id)
    assert SENTINEL not in json.dumps(user.get("/v1/memories"))


def test_forgetting_a_premise_hides_its_relations_and_leaves_the_dependent_under_review(service):
    user = service.user()
    production = {"environment": "production"}
    first = user.say(
        "SYNTHETIC: server-a production runs Python 3.10.",
        claim("Server A", "python version", "3.10", scope=production),
    )
    second = user.say(
        "SYNTHETIC: the payments wheels target cp310.",
        claim(
            "Payments service",
            "wheel build",
            "cp310",
            depends_on=[{"subject": "Server A", "predicate": "python version", "scope": production}],
        ),
    )
    premise, dependent = first["decisions"][0]["memory_id"], second["decisions"][0]["memory_id"]
    assert [r["memory_id"] for r in user.get(f"/v1/memories/{dependent}")["relations"]] == [premise]
    preview, _ = user.forget("MEMORY", premise)
    assert preview["dependents"] == 1
    detail = user.get(f"/v1/memories/{dependent}")
    graph = user.get("/v1/graph", include_evidence=True)
    assert detail["memory"]["status"] == "NEEDS_REVIEW" and detail["relations"] == []
    assert premise not in json.dumps(detail) and premise not in json.dumps(graph)
    assert not any(e["kind"] == "DEPENDS_ON" for e in graph["edges"])


def test_a_pin_discloses_nothing_of_another_user_and_nothing_forgotten(service):
    alice, bob = service.user(), service.user()
    _, saved = private_notes(alice)
    memory = saved["decisions"][0]["memory_id"]
    kept = alice.say("SYNTHETIC: the queue is orders.", claim("queue", "name", "orders"))["decisions"][0]["memory_id"]

    for grouping in ("source", "project"):  # S6
        response = bob.call("GET", "/v1/graph", params={"grouping": grouping, "include_evidence": True, "pin": memory})
        assert response.status_code == 200 and memory not in response.text and SENTINEL not in response.text
        graph = response.json()
        assert (graph["nodes"], graph["edges"], graph["clusters"], graph["revision"]) == ([], [], [], 0)
        assert graph["omitted_memories"] == 0 and not graph["truncated"]

    alice.forget("MEMORY", memory)  # S7
    for grouping in ("source", "project"):
        graph = alice.get("/v1/graph", grouping=grouping, include_evidence=True, pin=memory)
        text = json.dumps(graph)
        assert memory not in text and SENTINEL not in text and kept in text
        assert not graph["truncated"] and graph["omitted_memories"] == 0


def comparable(state):
    """Order is not part of a state's meaning."""
    return {
        name: sorted(getattr(state, name), key=repr)
        for name in (
            "sessions",
            "evidence",
            "assertions",
            "claims",
            "versions",
            "supports",
            "relations",
            "exclusions",
        )
    } | {"revision": state.revision}


def test_what_is_stored_is_exactly_what_the_engine_reference_produces(service):
    user = service.user()
    database = Database(load(environment(service.name)).database)
    principal = Principal(user.id, "synthetic-dev", "synthetic", 0)
    key = b"k" * 32

    def commit(change_of):
        with database.workspace(principal, NOTICE_VERSION, write=True) as ws:
            before = store.load_state(ws)
            changes = change_of(before)
            expected = apply_changes(before, changes)
            store.apply(ws, before, changes)
        with database.workspace(principal, NOTICE_VERSION) as ws:
            assert comparable(store.load_state(ws)) == comparable(expected)
        return expected

    def say(content, *claims, **extra):
        submission = Submission.model_validate(user.body(content, *claims, **extra))
        return lambda state: Engine().submit(
            state, submission, known_at=present.commit_clock(state), new_id=new_id, fingerprint_key=key
        )

    production = {"environment": "production"}
    commit(
        say(
            "SYNTHETIC: server-a production runs Python 3.10 and the wheels target cp310.",
            claim("Server A", "python version", "3.10", scope=production, subject_aliases=["srv-a"]),
            claim(
                "Payments",
                "wheel build",
                "cp310",
                depends_on=[{"subject": "Server A", "predicate": "python version", "scope": production}],
            ),
        )
    )
    state = commit(
        say(
            "SYNTHETIC log: server-a production migrated to Python 3.12.",
            claim("Server A", "python version", "3.12", scope=production, change_hint="SUPERSEDES"),
            kind="LOG",
        )
    )
    target = next(c.id for c in state.claims if c.value == "3.10")

    def forget(state):
        engine = Engine()
        plan = engine.plan_forget(state, ForgetTargetKind.MEMORY, target)
        return engine.forget(state, plan, known_at=present.commit_clock(state), new_id=new_id, fingerprint_key=key)

    after = commit(forget)
    assert after.exclusions and any(c.forgotten_at for c in after.claims)
