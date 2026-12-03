"""An indexed working copy of one workspace. It records what a commit adds; it never touches the input."""

from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import (
    AssertionRecord,
    ClaimRecord,
    ClaimVersionRecord,
    EvidenceRecord,
    RelationRecord,
    SessionRecord,
    SupportRecord,
    WorkspaceState,
)
from ebrain.contracts.vocabulary import RelationType, SupportRole

from . import rules
from .projection import Member, Profile, SlotProjection, project_slot


class Book:
    def __init__(self, state: WorkspaceState, seq: int) -> None:
        self.state = state
        self.seq = seq  # the sequence this commit writes
        self.sessions: dict[UUID, SessionRecord] = {s.id: s for s in state.sessions}
        self.evidence: dict[UUID, EvidenceRecord] = {e.id: e for e in state.evidence}
        self.assertions: dict[UUID, AssertionRecord] = {a.id: a for a in state.assertions}
        self.claims: dict[UUID, ClaimRecord] = {c.id: c for c in state.claims}
        self.supports: dict[tuple[UUID, UUID], SupportRecord] = {
            (s.claim_id, s.assertion_id): s for s in state.supports
        }
        self.relations: dict[UUID, RelationRecord] = {r.id: r for r in state.relations}
        self.new_sessions: list[UUID] = []
        self.new_evidence: list[UUID] = []
        self.new_assertions: list[UUID] = []
        self.new_claims: list[UUID] = []
        self.new_supports: dict[tuple[UUID, UUID], None] = {}
        self.new_relations: list[UUID] = []
        self.ended_relations: list[UUID] = []

        self.versions: dict[UUID, list[ClaimVersionRecord]] = {}
        for version in sorted(state.versions, key=lambda v: (v.known_from_seq, str(v.id))):
            self.versions.setdefault(version.claim_id, []).append(version)

        self.held: dict[UUID, str] = {}
        for claim_id, history in self.versions.items():
            first = [v for v in history if v.known_from_seq == history[0].known_from_seq]
            if any(v.reason_code in rules.HELD_CODES for v in first):
                resolved = any(v.reason_code == rules.AMBIGUITY_RESOLVED for v in history)
                self.held[claim_id] = rules.AMBIGUITY_RESOLVED if resolved else first[0].reason_code

        # The commit that first recorded each assertion, read from the versions that cite its evidence.
        cited: dict[UUID, int] = {}
        for version in sorted(state.versions, key=lambda v: v.known_from_seq):
            for evidence_id in version.evidence_ids:
                cited.setdefault(evidence_id, version.known_from_seq)
        self.recorded = {a.id: cited[a.evidence_id] for a in state.assertions if a.evidence_id in cited}

        # An assertion belongs to the most recently founded claim it supports (episodes can be split).
        self.owner: dict[UUID, UUID] = {}
        self.owned: dict[UUID, dict[UUID, None]] = {}
        chosen: dict[UUID, tuple[int, str, UUID]] = {}
        for (claim_id, assertion_id), support in self.supports.items():
            claim = self.claims.get(claim_id)
            if support.role is not SupportRole.SUPPORTS or claim is None or claim.forgotten_at:
                continue
            key = (self.founding(claim_id), str(claim_id), claim_id)
            if assertion_id not in chosen or key > chosen[assertion_id]:
                chosen[assertion_id] = key
        for assertion_id, (_, _, claim_id) in chosen.items():
            self.owner[assertion_id] = claim_id
            self.owned.setdefault(claim_id, {})[assertion_id] = None

        self.slots: dict[str, dict[UUID, None]] = {}
        for claim in state.claims:
            if claim.forgotten_at is None:
                self.slots.setdefault(claim.slot_key, {})[claim.id] = None

    # reading

    def founding(self, claim_id: UUID) -> int:
        history = self.versions.get(claim_id)
        return history[0].known_from_seq if history else self.seq

    def open_versions(self, claim_id: UUID) -> list[ClaimVersionRecord]:
        return [v for v in self.versions.get(claim_id, []) if v.known_to is None]

    def member(self, assertion_id: UUID) -> Member | None:
        assertion = self.assertions.get(assertion_id)
        if assertion is None or assertion.forgotten_at:
            return None
        evidence = self.evidence.get(assertion.evidence_id)
        if evidence is None or evidence.forgotten_at:
            return None
        return Member(assertion, evidence, self.recorded.get(assertion_id, self.seq))

    def profile(self, claim_id: UUID) -> Profile:
        members = (self.member(i) for i in self.owned.get(claim_id, {}))
        return Profile(self.claims[claim_id], (m for m in members if m is not None))

    def profiles(self, claim_ids: Iterable[UUID]) -> list[Profile]:
        return [self.profile(i) for i in claim_ids]

    def project(self, slot: str, eval_at: datetime) -> SlotProjection:
        return project_slot(self.profiles(self.slots.get(slot, {})), eval_at, self.held)

    def live_claims(self) -> list[ClaimRecord]:
        return [c for c in self.claims.values() if c.forgotten_at is None]

    def active_dependencies(self) -> list[RelationRecord]:
        return [r for r in self.relations.values() if r.type is RelationType.DEPENDS_ON and r.ended_seq is None]

    # writing

    def add_session(self, record: SessionRecord) -> None:
        self.sessions[record.id] = record
        self.new_sessions.append(record.id)

    def add_evidence(self, record: EvidenceRecord) -> None:
        self.evidence[record.id] = record
        self.new_evidence.append(record.id)

    def add_assertion(self, record: AssertionRecord) -> None:
        self.assertions[record.id] = record
        self.new_assertions.append(record.id)

    def add_claim(self, record: ClaimRecord) -> None:
        self.claims[record.id] = record
        self.new_claims.append(record.id)
        self.slots.setdefault(record.slot_key, {})[record.id] = None

    def add_support(self, claim_id: UUID, assertion_id: UUID, role: SupportRole, independent: bool) -> None:
        key = (claim_id, assertion_id)
        if key in self.supports:
            return
        self.supports[key] = SupportRecord(claim_id, assertion_id, role, independent)
        self.new_supports[key] = None
        if role is SupportRole.SUPPORTS:
            self.owner[assertion_id] = claim_id
            self.owned.setdefault(claim_id, {})[assertion_id] = None

    def move(self, assertion_id: UUID, claim_id: UUID, independent: bool) -> None:
        previous = self.owner[assertion_id]
        self.owned[previous].pop(assertion_id, None)
        if (previous, assertion_id) in self.new_supports:  # never persisted, so it can simply be dropped
            del self.new_supports[(previous, assertion_id)]
            del self.supports[(previous, assertion_id)]
        self.add_support(claim_id, assertion_id, SupportRole.SUPPORTS, independent)

    def add_relation(self, record: RelationRecord) -> None:
        self.relations[record.id] = record
        self.new_relations.append(record.id)

    def end_relation(self, relation_id: UUID, seq: int) -> None:
        record = self.relations[relation_id]
        if relation_id in self.new_relations:
            self.new_relations.remove(relation_id)
            del self.relations[relation_id]
            return
        self.relations[relation_id] = RelationRecord(
            record.id,
            record.from_claim_id,
            record.to_claim_id,
            record.type,
            record.assertion_id,
            record.created_seq,
            seq,
        )
        self.ended_relations.append(relation_id)
