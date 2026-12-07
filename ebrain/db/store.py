"""Persistence of the engine's records (S03). Every function runs inside a scoped, workspace-locked transaction.

`apply` writes exactly the difference between the loaded state and `ebrain.engine.apply_changes`, the
engine's reference meaning of a ChangeSet. Forget therefore keeps the same content-free stubs, drops the
same support rows and strips forgotten evidence ids from every claim version.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from ebrain.contracts.engine import (
    AssertionRecord,
    ChangeSet,
    ClaimRecord,
    ClaimVersionRecord,
    EvidenceRecord,
    ExclusionRecord,
    RelationRecord,
    SessionRecord,
    SupportRecord,
    WorkspaceState,
)
from ebrain.contracts.vocabulary import (
    AgentKind,
    ChangeHint,
    ClaimLayer,
    ClaimStatus,
    Confidence,
    EventType,
    Modality,
    Polarity,
    RelationType,
    SourceKind,
    SupportRole,
    TemporalKind,
    TrustClass,
)
from ebrain.engine import apply_changes

from .access import Workspace

SESSION_COLUMNS = (
    "id",
    "agent_kind",
    "agent_label",
    "external_session_id",
    "title",
    "project",
    "author_label",
    "independence_root_id",
    "submitted_at",
    "forgotten_at",
)
EVIDENCE_COLUMNS = (
    "id",
    "session_id",
    "source_kind",
    "source_label",
    "trust_class",
    "content",
    "content_hash",
    "origin_ref",
    "derived_from_id",
    "independence_root_id",
    "observed_at",
    "is_ebrain_echo",
    "injection_flagged",
    "redaction_count",
    "forgotten_at",
)
ASSERTION_COLUMNS = (
    "id",
    "evidence_id",
    "subject_text",
    "subject_aliases",
    "predicate",
    "value",
    "scope",
    "polarity",
    "modality",
    "temporal_kind",
    "valid_from",
    "valid_to",
    "excerpt",
    "excerpt_start",
    "excerpt_end",
    "change_hint",
    "forgotten_at",
)
CLAIM_COLUMNS = (
    "id",
    "project",
    "subject_norm",
    "subject_label",
    "predicate",
    "scope",
    "slot_key",
    "value",
    "layer",
    "forgotten_at",
)
VERSION_COLUMNS = (
    "id",
    "claim_id",
    "status",
    "confidence",
    "valid_from",
    "valid_to",
    "known_from",
    "known_from_seq",
    "known_to",
    "known_to_seq",
    "reason_code",
    "explanation",
    "evidence_ids",
)
SUPPORT_COLUMNS = ("claim_id", "assertion_id", "role", "independent")
RELATION_COLUMNS = ("id", "from_claim_id", "to_claim_id", "type", "assertion_id", "created_seq", "ended_seq")
EXCLUSION_COLUMNS = ("id", "kind", "fingerprint", "created_at")


def _column(name: str, value: Any) -> Any:
    if name == "scope":
        return Jsonb(dict(value))
    if name == "subject_aliases":
        return Jsonb(list(value))
    if name == "evidence_ids":
        return list(value)
    return value.value if isinstance(value, Enum) else value


def _values(record: object, columns: Sequence[str]) -> list[Any]:
    return [_column(name, getattr(record, name)) for name in columns]


def _rows(ws: Workspace, table: str, columns: Sequence[str], order: str) -> list[dict[str, Any]]:
    # Table, column and order names are constants of this module; only values are parameters.
    query = f"select {', '.join(columns)} from ebrain.{table} where workspace_id = %s order by {order}"  # noqa: S608
    return [dict(zip(columns, row, strict=True)) for row in ws.db.execute(query, (ws.workspace_id,)).fetchall()]


def _pairs(stored: dict[str, str]) -> tuple[tuple[str, str], ...]:
    return tuple(sorted(stored.items()))


def _session(r: dict[str, Any]) -> SessionRecord:
    return SessionRecord(**{**r, "agent_kind": AgentKind(r["agent_kind"])})


def _evidence(r: dict[str, Any]) -> EvidenceRecord:
    return EvidenceRecord(
        **{**r, "source_kind": SourceKind(r["source_kind"]), "trust_class": TrustClass(r["trust_class"])}
    )


def _assertion(r: dict[str, Any]) -> AssertionRecord:
    return AssertionRecord(
        **{
            **r,
            "subject_aliases": tuple(r["subject_aliases"]),
            "scope": _pairs(r["scope"]),
            "polarity": Polarity(r["polarity"]),
            "modality": Modality(r["modality"]),
            "temporal_kind": TemporalKind(r["temporal_kind"]),
            "change_hint": ChangeHint(r["change_hint"]) if r["change_hint"] else None,
        }
    )


def _claim(r: dict[str, Any]) -> ClaimRecord:
    return ClaimRecord(**{**r, "scope": _pairs(r["scope"]), "layer": ClaimLayer(r["layer"])})


def _version(r: dict[str, Any]) -> ClaimVersionRecord:
    return ClaimVersionRecord(
        **{
            **r,
            "status": ClaimStatus(r["status"]),
            "confidence": Confidence(r["confidence"]),
            "evidence_ids": tuple(r["evidence_ids"]),
        }
    )


def agent_status(ws: Workspace) -> dict[str, tuple[int, datetime | None]]:
    rows = ws.db.execute(
        """
        select s.agent_kind, count(distinct s.id), max(e.observed_at)
          from ebrain.memory_session s
          left join ebrain.evidence_item e
            on e.workspace_id = s.workspace_id and e.session_id = s.id and e.forgotten_at is null
         where s.workspace_id = %s and s.forgotten_at is null and s.agent_kind in ('CLAUDE_CODE', 'CODEX')
         group by s.agent_kind
        """,
        (ws.workspace_id,),
    ).fetchall()
    return {kind: (count, latest) for kind, count, latest in rows}


def load_state(ws: Workspace) -> WorkspaceState:
    """The whole workspace, closed versions included. Identifiers are time-ordered, so id order is creation order."""
    return WorkspaceState(
        revision=ws.revision,
        sessions=tuple(map(_session, _rows(ws, "memory_session", SESSION_COLUMNS, "id"))),
        evidence=tuple(map(_evidence, _rows(ws, "evidence_item", EVIDENCE_COLUMNS, "id"))),
        assertions=tuple(map(_assertion, _rows(ws, "assertion", ASSERTION_COLUMNS, "id"))),
        claims=tuple(map(_claim, _rows(ws, "claim", CLAIM_COLUMNS, "id"))),
        versions=tuple(map(_version, _rows(ws, "claim_version", VERSION_COLUMNS, "known_from_seq, id"))),
        supports=tuple(
            SupportRecord(r["claim_id"], r["assertion_id"], SupportRole(r["role"]), r["independent"])
            for r in _rows(ws, "claim_support", SUPPORT_COLUMNS, "assertion_id, claim_id")
        ),
        relations=tuple(
            RelationRecord(**{**r, "type": RelationType(r["type"])})
            for r in _rows(ws, "claim_relation", RELATION_COLUMNS, "created_seq, id")
        ),
        exclusions=tuple(
            ExclusionRecord(r["id"], r["kind"], bytes(r["fingerprint"]), r["created_at"])
            for r in _rows(ws, "forget_exclusion", EXCLUSION_COLUMNS, "id")
        ),
    )


def _insert_many(ws: Workspace, table: str, columns: Sequence[str], rows: Iterable[list[Any]]) -> None:
    batch = [[ws.workspace_id, *row] for row in rows]
    if not batch:
        return
    names = ", ".join(("workspace_id", *columns))
    marks = ", ".join(["%s"] * (len(columns) + 1))
    with ws.db.cursor() as cursor:
        cursor.executemany(f"insert into ebrain.{table} ({names}) values ({marks})", batch)  # noqa: S608


def _sync(ws: Workspace, table: str, columns: Sequence[str], before: Sequence[Any], after: Sequence[Any]) -> None:
    """Inserts the records that are new in `after`, in its order, and rewrites those that changed."""
    old = {r.id: r for r in before}
    _insert_many(ws, table, columns, (_values(r, columns) for r in after if r.id not in old))
    changed = [r for r in after if r.id in old and old[r.id] != r]
    if not changed:
        return
    settable = [c for c in columns if c != "id"]
    assignments = ", ".join(f"{c} = %s" for c in settable)
    with ws.db.cursor() as cursor:
        cursor.executemany(
            f"update ebrain.{table} set {assignments} where workspace_id = %s and id = %s",  # noqa: S608
            [[*_values(r, settable), ws.workspace_id, r.id] for r in changed],
        )


def apply(ws: Workspace, before: WorkspaceState, changes: ChangeSet) -> WorkspaceState:
    """Writes a ChangeSet under the exclusive workspace lock and returns the resulting state."""
    after = apply_changes(before, changes)  # refuses a change computed from another revision
    _sync(ws, "memory_session", SESSION_COLUMNS, before.sessions, after.sessions)
    _sync(ws, "evidence_item", EVIDENCE_COLUMNS, before.evidence, after.evidence)
    _sync(ws, "assertion", ASSERTION_COLUMNS, before.assertions, after.assertions)
    _sync(ws, "claim", CLAIM_COLUMNS, before.claims, after.claims)
    _sync(ws, "claim_version", VERSION_COLUMNS, before.versions, after.versions)

    old = {(s.claim_id, s.assertion_id) for s in before.supports}
    new = {(s.claim_id, s.assertion_id) for s in after.supports}
    if old - new:
        with ws.db.cursor() as cursor:
            cursor.executemany(
                "delete from ebrain.claim_support where workspace_id = %s and claim_id = %s and assertion_id = %s",
                [(ws.workspace_id, c, a) for c, a in sorted(old - new)],
            )
    _insert_many(
        ws,
        "claim_support",
        SUPPORT_COLUMNS,
        (_values(s, SUPPORT_COLUMNS) for s in after.supports if (s.claim_id, s.assertion_id) not in old),
    )
    _sync(ws, "claim_relation", RELATION_COLUMNS, before.relations, after.relations)
    _insert_many(
        ws,
        "memory_event",
        ("seq", "id", "type", "known_at", "rule_set_version", "session_id", "payload"),
        (
            [e.seq, e.id, e.type.value, e.known_at, e.rule_set_version, e.session_id, Jsonb(e.payload)]
            for e in changes.events
        ),
    )
    _insert_many(
        ws, "forget_exclusion", EXCLUSION_COLUMNS, (_values(x, EXCLUSION_COLUMNS) for x in changes.new_exclusions)
    )
    if any(e.type is EventType.FORGOTTEN for e in changes.events):
        _purge_derived(ws, before, changes)
    if after.revision != before.revision:
        ws.db.execute(
            "update ebrain.workspace set event_head_seq = %s where workspace_id = %s",
            (after.revision, ws.workspace_id),
        )
        ws.revision = after.revision
    return after


def _purge_derived(ws: Workspace, before: WorkspaceState, changes: ChangeSet) -> None:
    """Content the engine does not model: stored submission results and answer snapshots (BR-020, BR-043)."""
    evidence = list(changes.forgotten_evidence_ids)
    gone = set(evidence)
    sessions = {e.session_id for e in before.evidence if e.id in gone} | set(changes.forgotten_session_ids)
    ws.db.execute(
        "update ebrain.submission_receipt set result = null, body_hash = '' "
        "where workspace_id = %s and session_id = any(%s)",
        (ws.workspace_id, list(sessions)),
    )
    ws.db.execute(
        "with gone as (delete from ebrain.evidence_snapshot_item where workspace_id = %s "
        "and (claim_id = any(%s) or evidence_id = any(%s) or assertion_id = any(%s)) returning snapshot_id) "
        "update ebrain.evidence_snapshot set question = '', redacted_at = %s "
        "where workspace_id = %s and id in (select snapshot_id from gone)",
        (
            ws.workspace_id,
            list(changes.forgotten_claim_ids),
            evidence,
            list(changes.forgotten_assertion_ids),
            changes.events[0].known_at,
            ws.workspace_id,
        ),
    )


# submission receipts: the key and the body are kept only as keyed digests


@dataclass(frozen=True)
class Receipt:
    body_hash: str  # empty once Forget cleared the receipt
    result: dict[str, Any] | None


def find_receipt(ws: Workspace, key_hash: str) -> Receipt | None:
    row = ws.db.execute(
        "select body_hash, result from ebrain.submission_receipt where workspace_id = %s and idempotency_key = %s",
        (ws.workspace_id, key_hash),
    ).fetchone()
    return Receipt(row[0], row[1]) if row else None


def save_receipt(ws: Workspace, key_hash: str, body_hash: str, session_id: UUID | None, result: dict[str, Any]) -> None:
    ws.db.execute(
        "insert into ebrain.submission_receipt (workspace_id, idempotency_key, body_hash, session_id, result) "
        "values (%s, %s, %s, %s, %s)",
        (ws.workspace_id, key_hash, body_hash, session_id, Jsonb(result)),
    )


def audit(ws: Workspace, action: str, target_kind: str | None = None, target_id: UUID | None = None) -> None:
    """Content-free: who did what to which record."""
    ws.db.execute(
        "insert into ebrain.audit_event (workspace_id, actor_user_id, action, target_kind, target_id) "
        "values (%s, %s, %s, %s, %s)",
        (ws.workspace_id, ws.user_id, action, target_kind, target_id),
    )


def record_forget(
    ws: Workspace, operation_id: UUID, target_kind: str, target_id: UUID, at: datetime, counts: dict[str, int]
) -> None:
    ws.db.execute(
        "insert into ebrain.forget_operation (workspace_id, id, target_kind, target_id, requested_at, completed_at, "
        "counts) values (%s, %s, %s, %s, %s, %s, %s)",
        (ws.workspace_id, operation_id, target_kind, target_id, at, at, Jsonb(counts)),
    )


# answer-time evidence snapshots


@dataclass(frozen=True)
class SnapshotRow:
    role: str
    claim_id: UUID | None = None
    claim_version_id: UUID | None = None
    evidence_id: UUID | None = None
    assertion_id: UUID | None = None
    description: str | None = None


SNAPSHOT_ITEM_COLUMNS = ("role", "claim_id", "claim_version_id", "evidence_id", "assertion_id", "description")


@dataclass(frozen=True)
class Snapshot:
    id: UUID
    question: str
    valid_at: datetime
    known_at: datetime
    eval_at: datetime
    rule_set_version: str
    created_at: datetime
    redacted_at: datetime | None = None
    items: tuple[SnapshotRow, ...] = ()


SNAPSHOT_HEAD = ("id", "question", "valid_at", "known_at", "eval_at", "rule_set_version", "created_at", "redacted_at")


def save_snapshot(ws: Workspace, snapshot: Snapshot) -> None:
    ws.db.execute(
        "insert into ebrain.evidence_snapshot (workspace_id, id, question, valid_at, known_at, eval_at, "
        "rule_set_version, as_of_seq, created_at) values (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            ws.workspace_id,
            snapshot.id,
            snapshot.question,
            snapshot.valid_at,
            snapshot.known_at,
            snapshot.eval_at,
            snapshot.rule_set_version,
            ws.revision,
            snapshot.created_at,
        ),
    )
    _insert_many(
        ws,
        "evidence_snapshot_item",
        ("snapshot_id", "position", *SNAPSHOT_ITEM_COLUMNS),
        ([snapshot.id, n, *_values(item, SNAPSHOT_ITEM_COLUMNS)] for n, item in enumerate(snapshot.items)),
    )


def load_snapshot(ws: Workspace, snapshot_id: UUID) -> Snapshot | None:
    head = ws.db.execute(
        f"select {', '.join(SNAPSHOT_HEAD)} from ebrain.evidence_snapshot where workspace_id = %s and id = %s",  # noqa: S608
        (ws.workspace_id, snapshot_id),
    ).fetchone()
    if head is None:
        return None
    rows = ws.db.execute(
        "select role, claim_id, claim_version_id, evidence_id, assertion_id, description "
        "from ebrain.evidence_snapshot_item where workspace_id = %s and snapshot_id = %s order by position",
        (ws.workspace_id, snapshot_id),
    ).fetchall()
    found = Snapshot(**dict(zip(SNAPSHOT_HEAD, head, strict=True)))
    return replace(found, items=tuple(SnapshotRow(*row) for row in rows))
