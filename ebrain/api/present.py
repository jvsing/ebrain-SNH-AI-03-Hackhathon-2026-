"""Turns a loaded workspace state into contract views. Forgotten records never leave this module."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cached_property
from typing import Literal
from uuid import UUID

from ebrain.contracts import views as v
from ebrain.contracts.engine import (
    AssertionRecord,
    ClaimRecord,
    ClaimVersionRecord,
    Clocks,
    EvidenceRecord,
    MemoryAt,
    SessionRecord,
    SupportRecord,
    WorkspaceState,
)
from ebrain.contracts.vocabulary import ClaimStatus, SupportRole
from ebrain.engine import Engine, normalize
from ebrain.engine.book import Book

STALE_CODE = "STALE_EVIDENCE"
STALE_TEXT = "The supporting evidence is old, or rests on old evidence. It needs review."
NOT_IN_EFFECT = "Not the value in effect at this moment: it starts later, ended, or a temporary override applies. "
OLDEST = datetime.min.replace(tzinfo=UTC)


def _recorded(state: WorkspaceState) -> list[datetime]:
    return [t for x in state.versions for t in (x.known_from, x.known_to) if t] + [
        s.submitted_at for s in state.sessions
    ]


def read_clock(state: WorkspaceState) -> datetime:
    """Never earlier than anything the workspace has already recorded, even if the wall clock stepped back."""
    now = datetime.now(UTC)
    return max(now, max(_recorded(state), default=now))


def commit_clock(state: WorkspaceState) -> datetime:
    """Strictly later than everything recorded, so every commit has its own known time."""
    now = datetime.now(UTC)
    latest = max(_recorded(state), default=None)
    return latest + timedelta(microseconds=1) if latest and now <= latest else now


@dataclass(frozen=True)
class Support:
    record: SupportRecord
    assertion: AssertionRecord
    evidence: EvidenceRecord
    session: SessionRecord


class Records:
    """Indexes of the live (not forgotten) records of one state, read at one moment."""

    def __init__(self, state: WorkspaceState, now: datetime) -> None:
        self.state = state
        self.now = now
        self.sessions = {s.id: s for s in state.sessions if s.forgotten_at is None}
        self.evidence = {e.id: e for e in state.evidence if e.forgotten_at is None}
        self.assertions = {a.id: a for a in state.assertions if a.forgotten_at is None}
        self.claims = {c.id: c for c in state.claims if c.forgotten_at is None}
        self.versions: dict[UUID, list[ClaimVersionRecord]] = {}
        for version in state.versions:
            if version.claim_id in self.claims:
                self.versions.setdefault(version.claim_id, []).append(version)
        self.supports: dict[UUID, list[SupportRecord]] = {}
        for support in state.supports:
            self.supports.setdefault(support.claim_id, []).append(support)

    @cached_property
    def owner(self) -> dict[UUID, UUID]:
        """The claim each assertion supports today (a value episode can be split in two)."""
        return Book(self.state, self.state.revision + 1).owner

    @cached_property
    def in_effect(self) -> dict[UUID, MemoryAt]:
        """What the engine reads as applying right now."""
        return {m.claim.id: m for m in Engine().memories_at(self.state, Clocks(self.now, self.now, self.now))}

    @cached_property
    def current(self) -> dict[UUID, MemoryAt]:
        """Every memory with a standing today. One that does not apply right now keeps its recorded version."""
        found = dict(self.in_effect)
        for claim_id, claim in self.claims.items():
            if claim_id in found:
                continue
            open_ = [x for x in self.versions.get(claim_id, []) if x.known_to is None]
            if open_:
                found[claim_id] = recorded(claim, max(open_, key=lambda x: (x.valid_from or OLDEST, str(x.id))))
        return found

    def latest(self, claim_id: UUID) -> MemoryAt | None:
        if claim_id in self.current:
            return self.current[claim_id]
        history = self.versions.get(claim_id)
        if not history:
            return None
        return recorded(self.claims[claim_id], max(history, key=lambda x: (x.known_from_seq, str(x.id))))

    def today(self, memory: MemoryAt) -> v.MemorySummary:
        """A memory presented as of now, saying so when it is accepted but not what applies at this moment."""
        shown = summary(memory)
        if memory.status is ClaimStatus.ACCEPTED and memory.claim.id not in self.in_effect:
            return shown.model_copy(update={"in_effect": False, "explanation": NOT_IN_EFFECT + shown.explanation})
        return shown

    def support(self, record: SupportRecord) -> Support | None:
        assertion = self.assertions.get(record.assertion_id)
        evidence = self.evidence.get(assertion.evidence_id) if assertion else None
        session = self.sessions.get(evidence.session_id) if evidence else None
        if assertion is None or evidence is None or session is None:
            return None
        return Support(record, assertion, evidence, session)

    def _sorted(self, supports: Iterable[SupportRecord]) -> list[Support]:
        found = [s for s in (self.support(r) for r in supports) if s is not None]
        return sorted(
            found,
            key=lambda s: (
                s.record.role is not SupportRole.SUPPORTS,
                s.evidence.observed_at,
                str(s.evidence.id),
                str(s.assertion.id),
            ),
        )

    def supports_now(self, claim_id: UUID) -> list[Support]:
        return self._sorted(
            s
            for s in self.supports.get(claim_id, [])
            if s.role is SupportRole.OPPOSES or self.owner.get(s.assertion_id) == claim_id
        )

    def supports_of(self, version: ClaimVersionRecord, known_at: datetime) -> list[Support]:
        """What stood behind one version: its cited evidence, and the opposition known by then."""
        cited = set(version.evidence_ids)
        return [
            s
            for s in self._sorted(self.supports.get(version.claim_id, []))
            if (s.record.role is SupportRole.SUPPORTS and s.evidence.id in cited)
            or (s.record.role is SupportRole.OPPOSES and s.evidence.observed_at <= known_at)
        ]


def recorded(claim: ClaimRecord, version: ClaimVersionRecord) -> MemoryAt:
    """A memory exactly as its version records it, without any overlay."""
    return MemoryAt(claim, version, version.status, version.confidence, False)


def summary(memory: MemoryAt) -> v.MemorySummary:
    claim, version = memory.claim, memory.version
    code, explanation = version.reason_code, version.explanation
    if memory.stale:
        code, explanation = STALE_CODE, STALE_TEXT
    return v.MemorySummary(
        memory_id=claim.id,
        project=claim.project,
        subject=claim.subject_label,
        predicate=claim.predicate,
        value=claim.value,
        scope=dict(claim.scope),
        layer=claim.layer,
        status=memory.status,
        confidence=memory.confidence,
        stale=memory.stale,
        reason_code=code,
        explanation=explanation,
        valid_from=version.valid_from,
        valid_to=version.valid_to,
    )


def label(claim: ClaimRecord) -> str:
    return f"{claim.subject_label} · {claim.predicate}: {claim.value}"


def evidence_view(item: Support) -> v.EvidenceView:
    return v.EvidenceView(
        evidence_id=item.evidence.id,
        session_id=item.session.id,
        agent_kind=item.session.agent_kind,
        agent_label=item.session.agent_label,
        source_kind=item.evidence.source_kind,
        source_label=item.evidence.source_label,
        trust_class=item.evidence.trust_class,
        author_label=item.session.author_label,
        origin_ref=item.evidence.origin_ref,
        observed_at=item.evidence.observed_at,
        excerpt=item.assertion.excerpt,
        role=item.record.role,
        independent=item.record.independent,
        is_ebrain_echo=item.evidence.is_ebrain_echo,
    )


def memory_detail(records: Records, claim_id: UUID) -> v.MemoryDetail | None:
    if claim_id not in records.claims:
        return None
    memory = records.latest(claim_id)
    if memory is None:
        return None
    versions = sorted(records.versions.get(claim_id, []), key=lambda x: (x.known_from_seq, x.valid_from or OLDEST))
    relations = []
    for relation in records.state.relations:
        if relation.ended_seq is not None or claim_id not in (relation.from_claim_id, relation.to_claim_id):
            continue
        outward = relation.from_claim_id == claim_id
        other_id = relation.to_claim_id if outward else relation.from_claim_id
        other = records.latest(other_id) if other_id in records.claims else None
        if other is None:  # forgotten: not shown at all (BR-019)
            continue
        relations.append(
            v.RelationView(
                type=relation.type,
                direction="OUT" if outward else "IN",
                memory_id=other_id,
                label=label(other.claim),
                status=other.status,
            )
        )
    return v.MemoryDetail(
        memory=records.today(memory),
        versions=[
            v.MemoryVersionView(
                status=x.status,
                confidence=x.confidence,
                valid_from=x.valid_from,
                valid_to=x.valid_to,
                known_from=x.known_from,
                known_to=x.known_to,
                reason_code=x.reason_code,
                explanation=x.explanation,
            )
            for x in versions
        ],
        evidence=[evidence_view(s) for s in records.supports_now(claim_id)],
        relations=relations,
    )


def in_project(stored: str, wanted: str | None) -> bool:
    return wanted is None or normalize.name(stored) == normalize.name(wanted)


ConflictKind = Literal["DISPUTED", "QUARANTINED", "NEEDS_REVIEW"]
_KINDS: dict[ClaimStatus, ConflictKind] = {
    ClaimStatus.DISPUTED: "DISPUTED",
    ClaimStatus.QUARANTINED: "QUARANTINED",
    ClaimStatus.NEEDS_REVIEW: "NEEDS_REVIEW",
}


def conflicts(records: Records, project: str | None) -> v.ConflictList:
    """Disputed, held and under-review memories, grouped by what they are about. Nothing picks a winner (BR-009)."""
    live = [m for m in records.current.values() if in_project(m.claim.project, project)]
    groups: dict[tuple[str, ConflictKind], list[MemoryAt]] = {}
    for memory in live:
        if memory.status in _KINDS:
            groups.setdefault((memory.claim.slot_key, _KINDS[memory.status]), []).append(memory)
    items = []
    for (slot, kind), sides in sorted(groups.items()):
        if kind == "QUARANTINED":  # shown beside what it conflicts with, when there is such knowledge
            sides = sides + [m for m in live if m.claim.slot_key == slot and m.status is ClaimStatus.ACCEPTED]
        sides = sorted(sides, key=lambda m: (m.status is not ClaimStatus.ACCEPTED, str(m.claim.id)))
        first = sides[0].claim
        items.append(
            v.Conflict(
                subject=first.subject_label,
                predicate=first.predicate,
                scope=dict(first.scope),
                sides=[
                    v.ConflictSide(
                        memory=records.today(m),
                        evidence=[evidence_view(s) for s in records.supports_now(m.claim.id)],
                    )
                    for m in sides
                ],
                kind=kind,
            )
        )
    return v.ConflictList(items=items)


def session_summary(records: Records, session: SessionRecord) -> v.SessionSummary:
    return v.SessionSummary(
        session_id=session.id,
        agent_kind=session.agent_kind,
        agent_label=session.agent_label,
        title=session.title,
        project=session.project,
        author_label=session.author_label,
        submitted_at=session.submitted_at,
        evidence_count=sum(e.session_id == session.id for e in records.evidence.values()),
    )


def session_list(records: Records, project: str | None, limit: int) -> v.SessionList:
    found = sorted(
        (s for s in records.sessions.values() if in_project(s.project, project)),
        key=lambda s: (s.submitted_at, str(s.id)),
        reverse=True,
    )
    return v.SessionList(items=[session_summary(records, s) for s in found[:limit]])


def session_detail(records: Records, session_id: UUID) -> v.SessionDetail | None:
    session = records.sessions.get(session_id)
    if session is None:
        return None
    found = sorted(
        (e for e in records.evidence.values() if e.session_id == session_id),
        key=lambda e: (e.observed_at, str(e.id)),
    )
    return v.SessionDetail(
        session=session_summary(records, session),
        evidence=[
            v.SessionEvidence(
                evidence_id=e.id,
                source_kind=e.source_kind,
                source_label=e.source_label,
                trust_class=e.trust_class,
                content=e.content,
                observed_at=e.observed_at,
                injection_flagged=e.injection_flagged,
                redaction_count=e.redaction_count,
            )
            for e in found
        ],
    )
