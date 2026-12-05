"""Is the Memory Mesh true? Controlled synthetic submissions through the real API, then every node, edge, count and
evidence reference of the graph is checked against the records the API reports. Skipped without EBRAIN_TEST_DB_URL.
"""

import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS), str(TESTS / "api")]

from api_world import Service, User, claim  # noqa: E402
from test_database import ADMIN, APP_PASSWORD, database_url, disposable_database, migrate  # noqa: E402

from ebrain.contracts.graph import GraphPayload  # noqa: E402

pytestmark = pytest.mark.skipif(not ADMIN, reason="EBRAIN_TEST_DB_URL not set")
PROJECT = "synthetic-atlas"
SLUG = "synthetic atlas"  # how a project label reads inside a cluster id
PROD = {"environment": "production"}


@pytest.fixture(scope="module")
def service() -> Iterator[Service]:
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield Service(name)


def say(user: User, agent: str, content: str, *claims: dict[str, Any], kind: str = "DOCUMENT") -> dict[str, Any]:
    body = user.body(content, *claims, kind=kind, project=PROJECT)
    body["session"]["agent_kind"] = agent
    return user.ok("POST", "/v1/submissions", json=body)


def mesh(user: User, **params: Any) -> GraphPayload:
    found = user.get("/v1/graph", grouping="source", include_evidence=True, limit=1000, **params)
    return GraphPayload.model_validate(found)


def memories(graph: GraphPayload) -> dict[str, Any]:
    return {str(node.memory_id): node for node in graph.nodes if node.kind.value == "MEMORY"}


def relations(graph: GraphPayload) -> set[tuple[str, str, str]]:
    return {
        (edge.kind.value, edge.source.split(":", 1)[1], edge.target.split(":", 1)[1])
        for edge in graph.edges
        if edge.kind.value in ("SUPERSEDES", "CONTRADICTS", "DEPENDS_ON", "REFINES")
    }


def agrees_with_the_records(user: User, graph: GraphPayload) -> None:
    """Nothing in the picture that the records do not say."""
    shown = memories(graph)
    edges_of: dict[str, set[str]] = {}
    for edge in graph.edges:
        if edge.kind.value in ("SUPPORTED_BY", "OPPOSED_BY"):
            edges_of.setdefault(edge.source.split(":", 1)[1], set()).add(edge.target.split(":", 1)[1])
    for memory_id, node in shown.items():
        detail = user.get(f"/v1/memories/{memory_id}")
        record = detail["memory"]
        assert node.label == f"{record['predicate']}: {record['value']}"
        assert node.status.value == record["status"] and node.confidence.value == record["confidence"]
        assert node.project == record["project"] and node.subject == record["subject"]
        assert edges_of.get(memory_id, set()) == {item["evidence_id"] for item in detail["evidence"]}
    evidence_nodes = {node.id.split(":", 1)[1] for node in graph.nodes if node.kind.value == "EVIDENCE"}
    assert evidence_nodes == set().union(*edges_of.values()) if edges_of else not evidence_nodes
    for edge in graph.edges:
        assert {str(item) for item in edge.evidence_ids} <= evidence_nodes or edge.grouping
    tops = {cluster.id for cluster in graph.clusters if cluster.parent_id is None}
    assert sum(cluster.total for cluster in graph.clusters if cluster.id in tops) == len(shown)
    sizes = Counter(node.cluster_id for node in graph.nodes)
    for cluster in graph.clusters:
        if cluster.parent_id is not None:
            assert cluster.size == sizes[cluster.id]


def test_the_mesh_shows_what_is_stored_and_nothing_else(service: Service) -> None:
    user, other = service.user(), service.user()
    assert mesh(user).nodes == []

    first = say(
        user,
        "CLAUDE_CODE",
        "SYNTHETIC inventory: atlas ledger production runs LarkDB 4.2 and the nightly export uses the lark4 driver.",
        claim("atlas ledger", "database", "LarkDB 4.2", scope=PROD, valid_from="2026-01-10T00:00:00Z"),
        claim(
            "nightly export",
            "driver",
            "lark4",
            depends_on=[{"subject": "atlas ledger", "predicate": "database", "scope": PROD}],
        ),
    )
    old, export = (decision["memory_id"] for decision in first["decisions"])
    graph = mesh(user)
    assert set(memories(graph)) == {old, export}  # a newly accepted memory appears
    assert {memories(graph)[old].cluster_id} == {f"source:claude-code|project:{SLUG}"}
    assert ("DEPENDS_ON", export, old) in relations(graph)
    agrees_with_the_records(user, graph)

    # A second, independent source supports the same fact: one node, moved to Shared.
    same = say(
        user,
        "CODEX",
        "SYNTHETIC deploy sheet: the production database of atlas ledger is LarkDB 4.2.",
        claim("atlas ledger", "database", "LarkDB 4.2", scope=PROD),
        kind="LOG",
    )
    assert same["decisions"][0]["action"] == "CORROBORATE" and same["decisions"][0]["memory_id"] == old
    graph = mesh(user)
    assert len(memories(graph)) == 2
    assert memories(graph)[old].cluster_id == f"source:shared|project:{SLUG}"
    assert sorted(memories(graph)[old].sources) == ["source:claude-code", "source:codex"]
    agrees_with_the_records(user, graph)

    # A dated change replaces it; the old value stays, with its history, and the dependent needs review.
    change = say(
        user,
        "CODEX",
        "SYNTHETIC migration log: atlas ledger production moved to LarkDB 7.1.",
        claim(
            "atlas ledger",
            "database",
            "LarkDB 7.1",
            scope=PROD,
            valid_from="2026-11-20T00:00:00Z",
            change_hint="SUPERSEDES",
        ),
        kind="LOG",
    )
    assert change["decisions"][0]["action"] == "REPLACE"
    new = change["decisions"][0]["memory_id"]
    graph = mesh(user)
    shown = memories(graph)
    assert (shown[new].status.value, shown[old].status.value, shown[export].status.value) == (
        "ACCEPTED",
        "HISTORICAL",
        "NEEDS_REVIEW",
    )
    assert ("SUPERSEDES", new, old) in relations(graph)
    assert len(user.get(f"/v1/memories/{old}")["versions"]) >= 2
    agrees_with_the_records(user, graph)

    # Two equal sources disagree: both drawn as disputed, joined by a backed contradiction.
    sides = [
        say(
            user,
            agent,
            f"SYNTHETIC note: the atlas ledger failover region is {region}.",
            claim("atlas ledger", "failover region", region),
            kind="USER_STATEMENT",
        )["decisions"][0]["memory_id"]
        for agent, region in (("CLAUDE_CODE", "orbit-south-9"), ("CODEX", "orbit-west-4"))
    ]
    graph = mesh(user)
    assert {memories(graph)[side].status.value for side in sides} == {"DISPUTED"}
    assert any(kind == "CONTRADICTS" and {a, b} == set(sides) for kind, a, b in relations(graph))
    agrees_with_the_records(user, graph)

    # Find answers only with records the mesh holds.
    answer = user.ok("POST", "/v1/ask", json={"question": "atlas ledger database", "project": PROJECT})
    assert new in {item["memory_id"] for item in answer["answers"]} <= set(memories(graph))

    # Another account sees none of it, and a pin on a foreign memory has no effect.
    assert mesh(other).nodes == [] and mesh(other, pins=[new]).nodes == [] and mesh(other).clusters == []
    assert other.call("GET", f"/v1/memories/{new}").status_code == 404
    assert other.ok("POST", "/v1/ask", json={"question": "atlas ledger database"})["unknown"]
    assert other.call("GET", f"/v1/evidence/{answer['snapshot_id']}").status_code == 404

    # Forget removes the node, its evidence and its relations from the next fetch.
    before = mesh(user)
    user.forget("MEMORY", sides[0])
    after = mesh(user)
    assert sides[0] not in memories(after) and len(memories(after)) == len(memories(before)) - 1
    assert not any(sides[0] in (a, b) for _, a, b in relations(after))
    assert "orbit-south-9" not in after.model_dump_json()
    assert after.revision > before.revision
    agrees_with_the_records(user, after)
