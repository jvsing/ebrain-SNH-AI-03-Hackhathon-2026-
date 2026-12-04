"""The browser data of Mesh Find and detail: stored fields and quotes only, in the shapes of the V2 spec.

All records are synthetic.
"""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import pytest

from ebrain.contracts import views as v
from ebrain.contracts.graph import ClusterBasis, GraphCluster, GraphNode, GraphPayload, NodeKind
from ebrain.contracts.vocabulary import (
    AgentKind,
    ClaimLayer,
    ClaimStatus,
    Confidence,
    EvidenceRole,
    RelationType,
    SourceKind,
    SupportRole,
    TrustClass,
)
from ebrain.web.mesh import panels

NOW = datetime(2026, 12, 4, 9, 30, tzinfo=UTC)
NOW_TEXT = "04 Dec 2026, 15:00 IST"
SNAPSHOT = UUID(int=900)
HOSTILE = '</script><img src=x onerror="window.__pwned=1">'


def memory(number: int, value: str = "PostgreSQL", **changes: Any) -> v.MemorySummary:
    fields: dict[str, Any] = {
        "memory_id": UUID(int=number),
        "project": "shop",
        "subject": "app",
        "predicate": "database",
        "value": value,
        "scope": {},
        "layer": ClaimLayer.BASE,
        "status": ClaimStatus.ACCEPTED,
        "confidence": Confidence.MEDIUM,
        "stale": False,
        "reason_code": "NEW_KNOWLEDGE",
        "explanation": "SYNTHETIC explanation.",
        "valid_from": None,
        "valid_to": None,
    }
    return v.MemorySummary(**(fields | changes))


def evidence(number: int, excerpt: str, role: SupportRole = SupportRole.SUPPORTS, **changes: Any) -> v.EvidenceView:
    fields: dict[str, Any] = {
        "evidence_id": UUID(int=number),
        "session_id": UUID(int=number + 1000),
        "agent_kind": AgentKind.CLAUDE_CODE,
        "source_kind": SourceKind.LOG,
        "source_label": f"SYNTHETIC source {number}",
        "trust_class": TrustClass.TRUSTED,
        "author_label": None,
        "origin_ref": None,
        "observed_at": NOW,
        "excerpt": excerpt,
        "role": role,
        "independent": True,
        "is_ebrain_echo": False,
    }
    return v.EvidenceView(**(fields | changes))


def answered(item: v.MemorySummary, *quotes: v.EvidenceView, gap: str | None = None) -> list[v.SnapshotItem]:
    """One answer as the service stores it: the memory item, its evidence items, then what is missing."""
    rows = [v.SnapshotItem(role=EvidenceRole.SUPPORTING, memory=item, evidence=None, description=None)]
    for quote in quotes:
        role = EvidenceRole.SUPPORTING if quote.role is SupportRole.SUPPORTS else EvidenceRole.OPPOSING
        rows.append(v.SnapshotItem(role=role, memory=None, evidence=quote, description=None))
    if gap:
        rows.append(v.SnapshotItem(role=EvidenceRole.MISSING, memory=None, evidence=None, description=gap))
    return rows


def snapshot(*items: v.SnapshotItem, unavailable: bool = False, snapshot_id: UUID = SNAPSHOT) -> v.Snapshot:
    return v.Snapshot(
        snapshot_id=snapshot_id,
        question=None if unavailable else "SYNTHETIC question",
        created_at=NOW,
        valid_at=NOW,
        known_at=NOW,
        rule_set_version="synthetic",
        items=list(items),
        unavailable=unavailable,
    )


def result(*answers: v.MemorySummary, **changes: Any) -> v.AskResult:
    fields: dict[str, Any] = {
        "question": "Which database does the app use?",
        "answers": list(answers),
        "unknown": False,
        "snapshot_id": SNAPSHOT,
        "evidence_path": f"/?snapshot={SNAPSHOT}",
        "valid_at": NOW,
        "known_at": NOW,
    }
    return v.AskResult(**(fields | changes))


def graph(*shown: int) -> GraphPayload:
    nodes = [
        GraphNode(id=f"memory:{UUID(int=n)}", kind=NodeKind.MEMORY, label="x", cluster_id="c", memory_id=UUID(int=n))
        for n in shown
    ]
    cluster = GraphCluster(id="c", label="c", basis=ClusterBasis.SOURCE, size=len(nodes))
    return GraphPayload(revision=1, generated_at=NOW, nodes=nodes, edges=[], clusters=[cluster])


REQUEST = v.AskRequest(question="Which database does the app use?")


def find(given: v.AskResult, stored: v.Snapshot, view: GraphPayload, request: v.AskRequest = REQUEST) -> dict[str, Any]:
    found = panels.remember(request, given)
    assert found is not None
    return panels.find_data(4, found, stored, view)


def test_a_find_object_holds_the_stored_answer_and_its_quotes_in_the_agreed_shape() -> None:
    item = memory(1)
    quote = evidence(11, "SYNTHETIC: we switched the app from SQLite to PostgreSQL.")
    data = find(result(item, needs_context=["project:shop"]), snapshot(*answered(item, quote)), graph(1))
    assert data == {
        "seq": 4,
        "question": "Which database does the app use?",
        "project": None,
        "scope": {},
        "unknown": False,
        "needs_context": ["project:shop"],
        "answers": [
            {
                "memory_id": str(UUID(int=1)),
                "title": "app · database: PostgreSQL",
                "status": "ACCEPTED",
                "confidence": "MEDIUM",
                "stale": False,
                "context": "shop",
                "in_view": True,
                "open_path": f"/?memory={UUID(int=1)}",
                "quotes": [
                    {
                        "excerpt": "SYNTHETIC: we switched the app from SQLite to PostgreSQL.",
                        "source_label": "SYNTHETIC source 11",
                        "source": "Claude code",
                        "observed_at": NOW_TEXT,
                        "role": "SUPPORTS",
                    }
                ],
            }
        ],
        "evidence_path": f"/?snapshot={SNAPSHOT}",
        "message": None,
    }
    assert list(data) == [
        "seq",
        "question",
        "project",
        "scope",
        "unknown",
        "needs_context",
        "answers",
        "evidence_path",
        "message",
    ]
    assert json.loads(json.dumps(data)) == data


def test_each_answer_gets_only_its_own_quotes_at_most_three_with_supporting_ones_first() -> None:
    first = memory(1, status=ClaimStatus.DISPUTED, scope={"environment": "production", "component": "api"})
    second = memory(2, "SQLite", status=ClaimStatus.DISPUTED, stale=True)
    third = memory(3, "none yet")
    stored = snapshot(
        *answered(
            first,
            evidence(11, "against", SupportRole.OPPOSES),
            evidence(12, "for one"),
            evidence(13, "for two"),
            evidence(14, "for three"),
            gap="SYNTHETIC: what would settle this is missing.",
        ),
        *answered(second, evidence(21, "other", SupportRole.OPPOSES), evidence(22, "own")),
        *answered(third),
        v.SnapshotItem(role=EvidenceRole.MISSING, memory=None, evidence=None, description="SYNTHETIC: unknown."),
    )
    data = find(result(second, first, third, unknown=True), stored, graph(1, 3))
    answers = data["answers"]
    assert [a["memory_id"] for a in answers] == [str(UUID(int=n)) for n in (2, 1, 3)]  # the order of the answer
    assert [[(q["excerpt"], q["role"]) for q in a["quotes"]] for a in answers] == [
        [("own", "SUPPORTS"), ("other", "OPPOSES")],
        [("for one", "SUPPORTS"), ("for two", "SUPPORTS"), ("for three", "SUPPORTS")],
        [],  # no quote is invented
    ]
    assert [a["in_view"] for a in answers] == [False, True, True]
    assert [a["context"] for a in answers] == ["shop", "shop · component=api, environment=production", "shop"]
    assert [(a["status"], a["stale"]) for a in answers] == [
        ("DISPUTED", True),
        ("DISPUTED", False),
        ("ACCEPTED", False),
    ]
    assert data["unknown"] is True
    assert "missing" not in json.dumps(data) and "unknown." not in json.dumps(data)  # gaps are not quotes


def test_a_find_with_no_answer_says_nothing_more_than_what_was_asked() -> None:
    request = v.AskRequest(question="  zebra?  ", project="shop", scope={"environment": "qa"})
    gap = v.SnapshotItem(role=EvidenceRole.MISSING, memory=None, evidence=None, description="SYNTHETIC: nothing.")
    data = find(result(unknown=True), snapshot(gap), graph(1), request)
    assert (data["question"], data["project"], data["scope"]) == ("zebra?", "shop", {"environment": "qa"})
    assert data["answers"] == [] and data["unknown"] and data["needs_context"] == [] and data["message"] is None


def test_what_is_remembered_between_runs_holds_no_quote_label_or_value() -> None:
    item = memory(1, "zanzibar-value", subject="zanzibar-subject", explanation="zanzibar-explanation")
    found = panels.remember(REQUEST, result(item, needs_context=["project:shop"], unknown=True))
    assert found == panels.Found(REQUEST, SNAPSHOT, (UUID(int=1),), ("project:shop",), True)
    assert "zanzibar" not in str(asdict(found))
    assert panels.remember(REQUEST, result(item, snapshot_id=None, evidence_path=None)) is None


@pytest.mark.parametrize(
    "stored",
    [
        snapshot(*answered(memory(1), evidence(11, "zanzibar quote")), unavailable=True),
        snapshot(*answered(memory(2, "zanzibar value"))),  # an answer is no longer in it
        snapshot(*answered(memory(1), evidence(11, "zanzibar quote")), snapshot_id=UUID(int=901)),  # another one
    ],
)
def test_a_snapshot_that_is_not_whole_gives_the_message_and_no_content(stored: v.Snapshot) -> None:
    data = find(result(memory(1)), stored, graph(1))
    assert data == {
        "seq": 4,
        "question": REQUEST.question,
        "project": None,
        "scope": {},
        "message": "Part of what answered this is no longer available.",
    }


def test_the_fixed_messages_are_those_of_the_specification() -> None:
    assert panels.find_message(7, panels.BAD_SEARCH_TEXT) == {"seq": 7, "message": "That search could not be run."}
    request = v.AskRequest(question="q", project="shop", scope={"environment": "production"})
    asked = {"question": "q", "project": "shop", "scope": {"environment": "production"}}
    for text, expected in (
        (panels.SEARCH_UNAVAILABLE_TEXT, "Search is unavailable. Try again."),
        (panels.CHANGED_TEXT, "Your memory changed since this search. Search again."),
    ):
        assert panels.find_message(8, text, request) == {"seq": 8, **asked, "message": expected}
    # Two identical failures still differ, so the component updates and "Searching…" ends.
    assert panels.find_message(9, panels.SEARCH_UNAVAILABLE_TEXT, request) != panels.find_message(
        10, panels.SEARCH_UNAVAILABLE_TEXT, request
    )
    assert panels.detail_message(11, UUID(int=1)) == {
        "seq": 11,
        "memory_id": str(UUID(int=1)),
        "message": "This record is not available.",
    }


def test_hostile_text_is_passed_on_unchanged_as_data() -> None:
    item = memory(1, HOSTILE)
    data = find(result(item), snapshot(*answered(item, evidence(11, HOSTILE, source_label=HOSTILE))), graph())
    [answer] = data["answers"]
    assert answer["title"] == f"app · database: {HOSTILE}"
    assert (answer["quotes"][0]["excerpt"], answer["quotes"][0]["source_label"]) == (HOSTILE, HOSTILE)


def test_detail_holds_history_evidence_and_relations_with_formatted_dates() -> None:
    item = memory(
        2,
        "SQLite",
        status=ClaimStatus.HISTORICAL,
        confidence=Confidence.LOW,
        scope={"environment": "production"},
        valid_from=NOW,
        in_effect=False,
    )
    version = v.MemoryVersionView(
        status=ClaimStatus.ACCEPTED,
        confidence=Confidence.MEDIUM,
        valid_from=None,
        valid_to=NOW,
        known_from=NOW,
        known_to=None,
        reason_code="NEW_KNOWLEDGE",
        explanation="SYNTHETIC first version.",
    )
    later = version.model_copy(update={"status": ClaimStatus.HISTORICAL, "known_to": NOW, "explanation": "later"})
    echo = evidence(
        12,
        "SYNTHETIC echo",
        SupportRole.OPPOSES,
        agent_kind=AgentKind.CODEX,
        source_kind=SourceKind.AGENT_OBSERVATION,
        trust_class=TrustClass.UNVERIFIED,
        independent=False,
        is_ebrain_echo=True,
    )
    relation = v.RelationView(
        type=RelationType.SUPERSEDES,
        direction="IN",
        memory_id=UUID(int=1),
        label="app · database: PostgreSQL",
        status=ClaimStatus.ACCEPTED,
    )
    data = panels.detail_data(
        5, v.MemoryDetail(memory=item, versions=[version, later], evidence=[echo], relations=[relation])
    )
    assert data == {
        "seq": 5,
        "memory_id": str(UUID(int=2)),
        "title": "app · database: SQLite",
        "status": "HISTORICAL",
        "confidence": "LOW",
        "stale": False,
        "in_effect": False,
        "explanation": "SYNTHETIC explanation.",
        "project": "shop",
        "scope": "environment=production",
        "valid": f"{NOW_TEXT} → no end recorded",
        "versions": [
            {
                "status": "ACCEPTED",
                "confidence": "MEDIUM",
                "valid": f"Unknown → {NOW_TEXT}",
                "known": f"{NOW_TEXT} → still known",
                "explanation": "SYNTHETIC first version.",
            },
            {
                "status": "HISTORICAL",
                "confidence": "MEDIUM",
                "valid": f"Unknown → {NOW_TEXT}",
                "known": f"{NOW_TEXT} → {NOW_TEXT}",
                "explanation": "later",
            },
        ],
        "evidence": [
            {
                "evidence_id": str(UUID(int=12)),
                "excerpt": "SYNTHETIC echo",
                "source_label": "SYNTHETIC source 12",
                "source_kind": "Agent observation",
                "agent": "Codex",
                "trust": "Unverified",
                "observed_at": NOW_TEXT,
                "role": "OPPOSES",
                "independent": False,
                "echo": True,
            }
        ],
        "relations": [
            {
                "type": "SUPERSEDES",
                "direction": "IN",
                "memory_id": str(UUID(int=1)),
                "label": "app · database: PostgreSQL",
                "status": "ACCEPTED",
            }
        ],
        "open_path": f"/?memory={UUID(int=2)}",
        "message": None,
    }
    assert json.loads(json.dumps(data)) == data


def test_detail_of_a_bare_memory_invents_nothing() -> None:
    data = panels.detail_data(1, v.MemoryDetail(memory=memory(1), versions=[], evidence=[], relations=[]))
    assert (data["versions"], data["evidence"], data["relations"]) == ([], [], [])
    assert data["scope"] == "none" and data["valid"] == "Unknown → no end recorded" and data["in_effect"] is True
