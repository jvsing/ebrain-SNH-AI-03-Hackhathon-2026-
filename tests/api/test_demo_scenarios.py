"""The two demonstrations of docs/demo-guide.md, with their exact payloads, through the real API and engine.

Every outcome the guide promises is asserted here. It does not show that a live agent builds the same payloads.
"""

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from ebrain.contracts.submission import Submission

DEMOS = Path(__file__).resolve().parents[2] / "docs" / "demos"
AGENT_KINDS = {"claude-code": "CLAUDE_CODE", "codex": "CODEX"}


def load(name: str) -> dict[str, Any]:
    return dict(json.loads((DEMOS / name).read_text(encoding="utf-8")))


def play(user: Any, demo: dict[str, Any], step_id: str) -> dict[str, Any]:
    step = next(item for item in demo["steps"] if item["id"] == step_id)
    body = {
        "session": step["session"] | {"project": demo["project"], "agent_kind": AGENT_KINDS[step["agent"]]},
        "evidence": step["evidence"],
        "candidates": step["candidates"],
        "idempotency_key": f"{step['session']['external_session_id']}-{user.id}",
    }
    Submission.model_validate(body)
    result = user.ok("POST", "/v1/submissions", json=body)
    assert [d["action"] for d in result["decisions"]] == step["expect"], result["decisions"]
    return dict(result)


def current(user: Any, project: str) -> set[tuple[str, str]]:
    found = user.get("/v1/memories", project=project)["items"]
    return {(item["value"], item["status"]) for item in found}


@pytest.mark.parametrize("path", sorted(DEMOS.glob("*.json")), ids=lambda p: p.stem)
def test_every_demo_payload_is_synthetic_and_quotes_its_evidence(path: Path) -> None:
    demo = load(path.name)
    assert demo["project"].startswith("synthetic-demo-")
    for step in demo["steps"]:
        sources = {item["ref"]: item["content"] for item in step["evidence"]}
        assert all(content.startswith("SYNTHETIC") for content in sources.values())
        assert all(claim["excerpt"] in sources[claim["evidence_ref"]] for claim in step["candidates"])


def test_demo_a_replacement_history_and_self_healing(service: Any) -> None:
    user, demo = service.user(), load("demo-a-database-upgrade.json")
    project = demo["project"]
    play(user, demo, "A1")
    assert current(user, project) == {("VaultaDB 4.2", "ACCEPTED"), ("vdb4", "ACCEPTED")}
    changed = play(user, demo, "A2")  # the second decision is the dependent being held for review
    assert [d["reason_code"] for d in changed["decisions"]] == ["SUPERSEDES_EARLIER", "REEVAL_STILL_NEEDS_REVIEW"]
    assert changed["decisions"][0]["affected_memory_ids"]
    assert current(user, project) >= {("VaultaDB 7.1", "ACCEPTED"), ("vdb4", "NEEDS_REVIEW")}

    then = user.get("/v1/memories", project=project, valid_at="2026-06-01T00:00:00Z")["items"]
    assert "VaultaDB 4.2" in {item["value"] for item in then}
    assert "VaultaDB 7.1" not in {item["value"] for item in then}

    context = user.get("/v1/context", project=project)
    assert [item["value"] for item in context["items"]] == ["VaultaDB 7.1"]
    [review] = user.get("/v1/conflicts", project=project)["items"]
    assert review["kind"] == "NEEDS_REVIEW"

    answer = user.ok("POST", "/v1/ask", json={"question": "Kestrel ledger database version", "project": project})
    assert not answer["unknown"]
    assert [a["value"] for a in answer["answers"] if a["status"] == "ACCEPTED"] == ["VaultaDB 7.1"]
    quotes = user.get(f"/v1/evidence/{answer['snapshot_id']}")["items"]
    assert any("upgraded to VaultaDB 7.1" in json.dumps(item) for item in quotes)


def test_demo_b_dispute_context_and_resolution_by_a_stronger_source(service: Any) -> None:
    user, demo = service.user(), load("demo-b-conflicting-incident.json")
    project = demo["project"]
    play(user, demo, "B1")
    disputed = play(user, demo, "B2")
    assert disputed["decisions"][0]["reason_code"] == "DISPUTED_EQUAL_STANDING"
    [conflict] = user.get("/v1/conflicts", project=project)["items"]
    assert conflict["kind"] == "DISPUTED"
    assert {side["memory"]["value"] for side in conflict["sides"]} == {"quartz-north-2", "basalt-east-5"}
    question = {"question": "Borealis payments failover region", "project": project}
    unsure = user.ok("POST", "/v1/ask", json=question | {"scope": {"environment": "production"}})
    assert unsure["unknown"] and {a["status"] for a in unsure["answers"]} == {"DISPUTED"}
    both = user.ok("POST", "/v1/ask", json=question)["answers"]  # without a scope, each answer names its own
    assert {(a["scope"]["environment"], a["status"]) for a in both} == {
        ("staging", "ACCEPTED"),
        ("production", "DISPUTED"),
    }

    resolved = play(user, demo, "B3")
    assert resolved["decisions"][0]["reason_code"] == "CONFLICT_RESOLVED_BY_EVIDENCE"
    context = {
        (item["value"], item["scope"]["environment"]) for item in user.get("/v1/context", project=project)["items"]
    }
    assert context == {("basalt-east-5", "production"), ("mica-south-1", "staging")}
    [held] = user.get("/v1/conflicts", project=project)["items"]  # the weaker account is kept, and visibly held
    assert held["kind"] == "QUARANTINED"
    loser = next(i for i in user.get("/v1/memories", project=project)["items"] if i["value"] == "quartz-north-2")
    assert (loser["status"], loser["reason_code"]) == ("QUARANTINED", "QUARANTINED_OUTRANKED")
    winner_record = next(i for i in user.get("/v1/memories", project=project)["items"] if i["value"] == "basalt-east-5")
    assert (winner_record["status"], winner_record["confidence"]) == ("ACCEPTED", "HIGH")
    detail = user.get(f"/v1/memories/{resolved['decisions'][0]['memory_id']}")
    assert {e["agent_kind"] for e in detail["evidence"] if e["role"] == "SUPPORTS"} == {"CODEX", "CLAUDE_CODE"}
    graph = user.get("/v1/graph", grouping="source", include_evidence=True, limit=1000, project=project)
    winner = next(
        n for n in graph["nodes"] if n["memory_id"] == resolved["decisions"][0]["memory_id"] and n["kind"] == "MEMORY"
    )
    assert winner["cluster_id"].startswith("source:shared")


def test_the_fallback_script_sends_the_same_payloads() -> None:
    sys.path.insert(0, str(DEMOS.parents[1] / "scripts"))
    import submit_demo

    known = submit_demo.steps()
    assert sorted(known) == ["A1", "A2", "B1", "B2", "B3"]
    for demo, step in known.values():
        assert submit_demo.submission(demo, step, save=False).dry_run
        again = submit_demo.submission(demo, step, save=True, suffix="r2")
        assert again.session.project == f"{demo['project']}-r2" and again.session.external_session_id.endswith("-r2")
