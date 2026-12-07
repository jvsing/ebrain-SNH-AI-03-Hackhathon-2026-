"""The boundary between the memory engine (S02) and persistence (S03).

The engine is a pure library: no database, network, wall clock or model call. It receives the workspace
state and injected clocks and returns the records to write. Persistence applies a ChangeSet in one
transaction under the workspace lock (D-21, D-22). Records mirror the memory tables.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

from .submission import Submission
from .vocabulary import (
    AgentKind,
    ChangeHint,
    ClaimLayer,
    ClaimStatus,
    Confidence,
    EventType,
    ForgetTargetKind,
    Modality,
    Polarity,
    RelationType,
    ResolutionAction,
    SourceKind,
    SupportRole,
    TemporalKind,
    TrustClass,
)


@dataclass(frozen=True)
class SessionRecord:
    id: UUID
    agent_kind: AgentKind
    external_session_id: str
    title: str | None
    project: str
    author_label: str | None
    independence_root_id: UUID
    submitted_at: datetime
    forgotten_at: datetime | None = None
    agent_label: str | None = None


@dataclass(frozen=True)
class EvidenceRecord:
    id: UUID
    session_id: UUID
    source_kind: SourceKind
    source_label: str
    trust_class: TrustClass
    content: str  # after secret filtering; empty once forgotten
    content_hash: str
    origin_ref: str | None
    derived_from_id: UUID | None
    independence_root_id: UUID
    observed_at: datetime
    is_ebrain_echo: bool = False
    injection_flagged: bool = False
    redaction_count: int = 0
    forgotten_at: datetime | None = None


@dataclass(frozen=True)
class AssertionRecord:
    id: UUID
    evidence_id: UUID
    subject_text: str
    subject_aliases: tuple[str, ...]
    predicate: str
    value: str
    scope: tuple[tuple[str, str], ...]
    polarity: Polarity
    modality: Modality
    temporal_kind: TemporalKind
    valid_from: datetime | None
    valid_to: datetime | None
    excerpt: str
    excerpt_start: int
    excerpt_end: int
    change_hint: ChangeHint | None
    forgotten_at: datetime | None = None


@dataclass(frozen=True)
class ClaimRecord:
    """A stable memory: one value episode for one slot. A rollback is a new claim (E1-4)."""

    id: UUID
    project: str
    subject_norm: str
    subject_label: str
    predicate: str
    scope: tuple[tuple[str, str], ...]
    slot_key: str
    value: str
    layer: ClaimLayer = ClaimLayer.BASE
    forgotten_at: datetime | None = None


@dataclass(frozen=True)
class ClaimVersionRecord:
    id: UUID
    claim_id: UUID
    status: ClaimStatus
    confidence: Confidence
    valid_from: datetime | None
    valid_to: datetime | None
    known_from: datetime
    known_from_seq: int
    reason_code: str
    explanation: str
    evidence_ids: tuple[UUID, ...] = ()
    known_to: datetime | None = None
    known_to_seq: int | None = None


@dataclass(frozen=True)
class SupportRecord:
    claim_id: UUID
    assertion_id: UUID
    role: SupportRole
    independent: bool


@dataclass(frozen=True)
class RelationRecord:
    id: UUID
    from_claim_id: UUID
    to_claim_id: UUID
    type: RelationType
    assertion_id: UUID
    created_seq: int
    ended_seq: int | None = None


@dataclass(frozen=True)
class EventRecord:
    id: UUID
    seq: int
    type: EventType
    known_at: datetime
    rule_set_version: str
    session_id: UUID | None
    payload: dict[str, object]


@dataclass(frozen=True)
class ExclusionRecord:
    """Keyed fingerprint that stops forgotten content from returning (BR-020)."""

    id: UUID
    kind: str  # SESSION | ORIGIN | CONTENT | SEGMENT
    fingerprint: bytes
    created_at: datetime


@dataclass(frozen=True)
class WorkspaceState:
    revision: int = 0  # last event seq
    sessions: tuple[SessionRecord, ...] = ()
    evidence: tuple[EvidenceRecord, ...] = ()
    assertions: tuple[AssertionRecord, ...] = ()
    claims: tuple[ClaimRecord, ...] = ()
    versions: tuple[ClaimVersionRecord, ...] = ()
    supports: tuple[SupportRecord, ...] = ()
    relations: tuple[RelationRecord, ...] = ()
    exclusions: tuple[ExclusionRecord, ...] = ()


@dataclass(frozen=True)
class Decision:
    candidate_index: int | None  # None for outcomes of re-evaluation
    action: ResolutionAction
    reason_code: str
    explanation: str
    claim_id: UUID | None = None
    affected_claim_ids: tuple[UUID, ...] = ()


@dataclass(frozen=True)
class Notice:
    """Something not stored, reported to the submitter without echoing the content."""

    code: str  # INJECTION_BLOCKED | SECRET_REDACTED | FORGOTTEN_EXCLUDED | EXCERPT_MISMATCH | DUPLICATE
    evidence_ref: str | None = None
    candidate_index: int | None = None


@dataclass(frozen=True)
class ChangeSet:
    new_sessions: tuple[SessionRecord, ...] = ()
    new_evidence: tuple[EvidenceRecord, ...] = ()
    new_assertions: tuple[AssertionRecord, ...] = ()
    new_claims: tuple[ClaimRecord, ...] = ()
    new_versions: tuple[ClaimVersionRecord, ...] = ()
    closed_versions: tuple[ClaimVersionRecord, ...] = ()  # same id, known_to and known_to_seq now set
    new_supports: tuple[SupportRecord, ...] = ()
    new_relations: tuple[RelationRecord, ...] = ()
    ended_relations: tuple[RelationRecord, ...] = ()
    events: tuple[EventRecord, ...] = ()
    new_exclusions: tuple[ExclusionRecord, ...] = ()
    forgotten_session_ids: tuple[UUID, ...] = ()
    forgotten_evidence_ids: tuple[UUID, ...] = ()
    forgotten_assertion_ids: tuple[UUID, ...] = ()
    forgotten_claim_ids: tuple[UUID, ...] = ()
    decisions: tuple[Decision, ...] = ()
    notices: tuple[Notice, ...] = ()


@dataclass(frozen=True)
class ForgetPlan:
    target_kind: ForgetTargetKind
    target_id: UUID
    revision: int
    session_ids: tuple[UUID, ...] = ()
    evidence_ids: tuple[UUID, ...] = ()
    claim_ids: tuple[UUID, ...] = ()
    dependent_claim_ids: tuple[UUID, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class MemoryAt:
    """One memory as evaluated at the given clocks. Decay is an overlay, never written (data model §5)."""

    claim: ClaimRecord
    version: ClaimVersionRecord
    status: ClaimStatus
    confidence: Confidence
    stale: bool


@dataclass(frozen=True)
class Clocks:
    valid_at: datetime
    known_at: datetime
    eval_at: datetime


class MemoryEngine(Protocol):
    rule_set_version: str

    def submit(
        self,
        state: WorkspaceState,
        submission: Submission,
        *,
        known_at: datetime,
        new_id: Callable[[], UUID],
        fingerprint_key: bytes,
    ) -> ChangeSet: ...

    def plan_forget(self, state: WorkspaceState, kind: ForgetTargetKind, target_id: UUID) -> ForgetPlan: ...

    def forget(
        self,
        state: WorkspaceState,
        plan: ForgetPlan,
        *,
        known_at: datetime,
        new_id: Callable[[], UUID],
        fingerprint_key: bytes,
    ) -> ChangeSet: ...

    def memories_at(
        self, state: WorkspaceState, clocks: Clocks, project: str | None = None
    ) -> tuple[MemoryAt, ...]: ...
