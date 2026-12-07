"""Applies a ChangeSet to a WorkspaceState. This is the reference meaning of every field for persistence."""

from collections.abc import Callable, Iterable
from dataclasses import replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from ebrain.contracts.engine import (
    AssertionRecord,
    ChangeSet,
    ClaimRecord,
    ClaimVersionRecord,
    EvidenceRecord,
    SessionRecord,
    WorkspaceState,
)
from ebrain.contracts.vocabulary import EventType

from .errors import RevisionConflict


class _Identified(Protocol):
    @property
    def id(self) -> UUID: ...


def _merge[R: _Identified](existing: Iterable[R], new: Iterable[R], replaced: Iterable[R] = ()) -> tuple[R, ...]:
    updates = {r.id: r for r in replaced}
    return tuple([*(updates.get(r.id, r) for r in existing), *new])


def _purge[R: _Identified](records: tuple[R, ...], ids: set[UUID], stub: Callable[[R], R]) -> tuple[R, ...]:
    return tuple(stub(r) if r.id in ids else r for r in records)


def purge_session(record: SessionRecord, at: datetime) -> SessionRecord:
    return replace(
        record,
        external_session_id=f"forgotten:{record.id}",
        title=None,
        project="",
        author_label=None,
        agent_label=None,
        forgotten_at=at,
    )


def purge_evidence(record: EvidenceRecord, at: datetime) -> EvidenceRecord:
    return replace(record, source_label="", content="", content_hash="", origin_ref=None, forgotten_at=at)


def purge_assertion(record: AssertionRecord, at: datetime) -> AssertionRecord:
    return replace(
        record,
        subject_text="",
        subject_aliases=(),
        predicate="",
        value="",
        scope=(),
        valid_from=None,
        valid_to=None,
        excerpt="",
        excerpt_start=0,
        excerpt_end=0,
        change_hint=None,
        forgotten_at=at,
    )


def purge_claim(record: ClaimRecord, at: datetime) -> ClaimRecord:
    return replace(
        record,
        project="",
        subject_norm="",
        subject_label="",
        predicate="",
        scope=(),
        slot_key=f"forgotten:{record.id}",
        value="",
        forgotten_at=at,
    )


def apply_changes(state: WorkspaceState, changes: ChangeSet) -> WorkspaceState:
    """Pure. Raises RevisionConflict when the ChangeSet was computed from another revision."""
    if changes.events and changes.events[0].seq != state.revision + 1:
        raise RevisionConflict("the change was computed from another revision")
    closed: tuple[ClaimVersionRecord, ...] = changes.closed_versions
    supports = {(s.claim_id, s.assertion_id): s for s in state.supports}
    for support in changes.new_supports:
        supports.setdefault((support.claim_id, support.assertion_id), support)
    result = WorkspaceState(
        revision=changes.events[-1].seq if changes.events else state.revision,
        sessions=_merge(state.sessions, changes.new_sessions),
        evidence=_merge(state.evidence, changes.new_evidence),
        assertions=_merge(state.assertions, changes.new_assertions),
        claims=_merge(state.claims, changes.new_claims),
        versions=_merge(state.versions, changes.new_versions, closed),
        supports=tuple(supports.values()),
        relations=_merge(state.relations, changes.new_relations, changes.ended_relations),
        exclusions=_merge(state.exclusions, changes.new_exclusions),
    )
    forgetting = next((e for e in changes.events if e.type is EventType.FORGOTTEN), None)
    if forgetting is None:
        return result
    at = forgetting.known_at
    evidence_ids = set(changes.forgotten_evidence_ids)
    assertion_ids = set(changes.forgotten_assertion_ids)
    return replace(
        result,
        sessions=_purge(result.sessions, set(changes.forgotten_session_ids), lambda r: purge_session(r, at)),
        evidence=_purge(result.evidence, evidence_ids, lambda r: purge_evidence(r, at)),
        assertions=_purge(result.assertions, assertion_ids, lambda r: purge_assertion(r, at)),
        claims=_purge(result.claims, set(changes.forgotten_claim_ids), lambda r: purge_claim(r, at)),
        versions=tuple(
            replace(v, evidence_ids=tuple(i for i in v.evidence_ids if i not in evidence_ids)) for v in result.versions
        ),
        supports=tuple(
            s
            for s in result.supports
            if s.assertion_id not in assertion_ids and s.claim_id not in set(changes.forgotten_claim_ids)
        ),
    )
