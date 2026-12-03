"""Irreversible Forget: purge closure, content-free stubs, exclusions and self-healing (BR-020, BR-030)."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import (
    ChangeSet,
    ClaimRecord,
    ExclusionRecord,
    ForgetPlan,
    RelationRecord,
    WorkspaceState,
)
from ebrain.contracts.vocabulary import EventType, ForgetTargetKind, Polarity, RelationType, SupportRole

from . import exclusions, normalize
from .apply import purge_assertion, purge_claim, purge_evidence, purge_session
from .book import Book
from .commit import dependents_of_slots, finalize
from .errors import ForgetTargetNotFound, RevisionConflict
from .projection import Profile


@dataclass(frozen=True)
class _Closure:
    sessions: tuple[UUID, ...]
    evidence: tuple[UUID, ...]
    assertions: tuple[UUID, ...]
    claims: tuple[UUID, ...]  # no surviving support
    refounded: tuple[UUID, ...]  # survive, but their stored labels came only from forgotten content
    weakened: tuple[UUID, ...]  # survive and lose part of their support
    slots: tuple[str, ...]
    dependents: tuple[UUID, ...]


def _shown_value(profile: Profile, raw: str) -> str:
    return raw if profile.polarity is Polarity.POSITIVE else f"not {raw}"


def _closure(state: WorkspaceState, kind: ForgetTargetKind, target_id: UUID) -> _Closure:
    book = Book(state, state.revision + 1)
    live = {e.id: e for e in state.evidence if e.forgotten_at is None}
    evidence: dict[UUID, None] = {}
    target_claim: UUID | None = None
    target_session: UUID | None = None
    if kind is ForgetTargetKind.SESSION:
        session = book.sessions.get(target_id)
        if session is None or session.forgotten_at:
            raise ForgetTargetNotFound("no such session")
        target_session = target_id
        evidence = dict.fromkeys(i for i, e in live.items() if e.session_id == target_id)
    elif kind is ForgetTargetKind.EVIDENCE:
        if target_id not in live:
            raise ForgetTargetNotFound("no such evidence")
        evidence = {target_id: None}
    else:
        claim = book.claims.get(target_id)
        if claim is None or claim.forgotten_at:
            raise ForgetTargetNotFound("no such memory")
        target_claim = target_id
        evidence = dict.fromkeys(m.evidence.id for m in book.profile(target_id).members)

    profiles = [book.profile(c.id) for c in book.live_claims()]
    while True:
        size = len(evidence)
        for item in live.values():
            if item.derived_from_id in evidence:
                evidence[item.id] = None
        removed = dict.fromkeys(a.id for a in state.assertions if not a.forgotten_at and a.evidence_id in evidence)
        gone: dict[UUID, None] = {}
        weakened: dict[UUID, list[UUID]] = {}
        for profile in profiles:
            lost = [m for m in profile.members if m.assertion.id in removed]
            if profile.id != target_claim and not lost:
                continue
            kept = [m for m in profile.members if m.assertion.id not in removed]
            if profile.id == target_claim or all(m.echo for m in kept):
                gone[profile.id] = None
            else:
                weakened[profile.id] = [m.assertion.id for m in kept]
        # Echoes of forgotten knowledge go with it.
        for profile in profiles:
            if profile.id not in gone:
                continue
            for member in profile.members:
                said = [a.id for a in state.assertions if a.evidence_id == member.evidence.id and not a.forgotten_at]
                if member.echo and all(book.owner.get(a) in gone for a in said):
                    evidence[member.evidence.id] = None
        if len(evidence) == size:
            break

    sessions: dict[UUID, None] = {}
    for session in state.sessions:
        if session.forgotten_at:
            continue
        items = [i for i, e in live.items() if e.session_id == session.id]
        if session.id == target_session or (items and all(i in evidence for i in items)):
            sessions[session.id] = None

    refounded: dict[UUID, None] = {}
    for claim_id, kept_ids in weakened.items():
        profile = book.profile(claim_id)
        kept = [m for m in profile.members if m.assertion.id in kept_ids]
        labelled = any(
            profile.claim.subject_label in (m.assertion.subject_text, *m.assertion.subject_aliases) for m in kept
        )
        valued = any(profile.claim.value == _shown_value(profile, m.assertion.value) for m in kept)
        if not (labelled and valued):
            refounded[claim_id] = None

    slots = dict.fromkeys(book.claims[i].slot_key for i in [*gone, *weakened])
    dependents = [i for i in dependents_of_slots(book, slots, gone) if i not in gone and i not in refounded]
    return _Closure(
        sessions=tuple(sessions),
        evidence=tuple(evidence),
        assertions=tuple(removed),
        claims=tuple(gone),
        refounded=tuple(refounded),
        weakened=tuple(weakened),
        slots=tuple(slots),
        dependents=tuple(dependents),
    )


def _matching_survivors(state: WorkspaceState, closure: _Closure) -> int:
    forgotten = set(closure.evidence)
    assertions = set(closure.assertions)
    phrases = exclusions.segments_of(
        [e.content for e in state.evidence if e.id in forgotten],
        [a.excerpt for a in state.assertions if a.id in assertions],
        [a.value for a in state.assertions if a.id in assertions],
    )
    wanted = [f" {' '.join(p)} " for p in phrases]
    count = 0
    for item in state.evidence:
        if item.forgotten_at or item.id in forgotten:
            continue
        text = f" {' '.join(normalize.words(item.content))} "
        count += any(w in text for w in wanted)
    return count


def plan_forget(state: WorkspaceState, kind: ForgetTargetKind, target_id: UUID) -> ForgetPlan:
    closure = _closure(state, kind, target_id)
    warnings = [
        "Forget cannot be undone.",
        "Copies, paraphrases, translations or transformed versions of this content are not guaranteed to be detected.",
        "Text already copied or exported elsewhere cannot be recalled.",
        "Later versions of the same source reference, and matching text, will not be accepted again.",
    ]
    if kind is not ForgetTargetKind.SESSION and closure.sessions:
        warnings.append("All content of one or more sessions is affected, so those sessions cannot be resubmitted.")
    if closure.weakened:
        warnings.append(f"Memories that keep other support and are re-evaluated: {len(closure.weakened)}.")
    matching = _matching_survivors(state, closure)
    if matching:
        warnings.append(f"Other evidence with matching text that is NOT removed automatically: {matching}.")
    return ForgetPlan(
        target_kind=kind,
        target_id=target_id,
        revision=state.revision,
        session_ids=closure.sessions,
        evidence_ids=closure.evidence,
        claim_ids=(*closure.claims, *closure.refounded),
        dependent_claim_ids=closure.dependents,
        warnings=tuple(warnings),
    )


def _fingerprints(
    state: WorkspaceState, closure: _Closure, key: bytes, known_at: datetime, new_id: Callable[[], UUID]
) -> tuple[ExclusionRecord, ...]:
    sessions, evidence, assertions = set(closure.sessions), set(closure.evidence), set(closure.assertions)
    found: dict[tuple[str, bytes], None] = {}
    for session in state.sessions:
        if session.id in sessions:
            fingerprint = exclusions.session(key, session.agent_kind.value, session.external_session_id)
            found[(exclusions.SESSION, fingerprint)] = None
    items = [e for e in state.evidence if e.id in evidence]
    for item in items:
        if item.origin_ref and not item.is_ebrain_echo:
            found[(exclusions.ORIGIN, exclusions.origin(key, item.origin_ref))] = None
        if normalize.words(item.content):
            found[(exclusions.CONTENT, exclusions.content(key, item.content))] = None
    statements = [a for a in state.assertions if a.id in assertions]
    for phrase in exclusions.segments_of(
        [e.content for e in items], [a.excerpt for a in statements], [a.value for a in statements]
    ):
        found[(exclusions.SEGMENT, exclusions.segment(key, phrase))] = None
    existing = {(x.kind, bytes(x.fingerprint)) for x in state.exclusions}
    return tuple(ExclusionRecord(new_id(), kind, fp, known_at) for kind, fp in found if (kind, fp) not in existing)


def _refound(book: Book, claim_id: UUID, known_at: datetime, new_id: Callable[[], UUID]) -> ClaimRecord:
    """Replaces a claim whose stored labels came only from forgotten content with one built from survivors."""
    old = book.claims[claim_id]
    profile = book.profile(claim_id)
    source = profile.members[0].assertion
    keys = {
        normalize.name(t) for m in profile.members for t in (m.assertion.subject_text, *m.assertion.subject_aliases)
    }
    subject = old.subject_norm if old.subject_norm in keys else normalize.name(source.subject_text)
    claim = replace(
        old,
        id=new_id(),
        subject_norm=subject,
        subject_label=source.subject_text,
        slot_key=normalize.slot_key(old.project, subject, old.predicate, old.scope),
        value=_shown_value(profile, source.value),
    )
    book.add_claim(claim)
    if claim_id in book.held:
        book.held[claim.id] = book.held[claim_id]
    for member in profile.members:
        book.add_support(claim.id, member.assertion.id, SupportRole.SUPPORTS, member.counted)
    for edge in [r for r in book.active_dependencies() if claim_id in (r.from_claim_id, r.to_claim_id)]:
        if book.member(edge.assertion_id) is not None:
            source_id = claim.id if edge.from_claim_id == claim_id else edge.from_claim_id
            target_id = claim.id if edge.to_claim_id == claim_id else edge.to_claim_id
            book.add_relation(
                RelationRecord(new_id(), source_id, target_id, RelationType.DEPENDS_ON, edge.assertion_id, book.seq)
            )
        book.end_relation(edge.id, book.seq)
    book.slots[old.slot_key].pop(claim_id, None)
    book.owned.pop(claim_id, None)
    book.claims[claim_id] = purge_claim(old, known_at)
    return claim


def forget(
    state: WorkspaceState,
    plan: ForgetPlan,
    *,
    known_at: datetime,
    new_id: Callable[[], UUID],
    fingerprint_key: bytes,
) -> ChangeSet:
    if known_at.tzinfo is None:
        raise ValueError("known_at needs a timezone")
    if not fingerprint_key:
        raise ValueError("a fingerprint key is required")
    if plan.revision != state.revision:
        raise RevisionConflict("the workspace changed since the preview")
    closure = _closure(state, plan.target_kind, plan.target_id)
    forgotten_claims = (*closure.claims, *closure.refounded)
    if (set(plan.evidence_ids), set(plan.claim_ids)) != (set(closure.evidence), set(forgotten_claims)):
        raise RevisionConflict("the preview does not match the workspace")
    new_exclusions = _fingerprints(state, closure, fingerprint_key, known_at, new_id)

    sessions, evidence, assertions = set(closure.sessions), set(closure.evidence), set(closure.assertions)
    gone = set(closure.claims)
    purged = replace(
        state,
        sessions=tuple(purge_session(s, known_at) if s.id in sessions else s for s in state.sessions),
        evidence=tuple(purge_evidence(e, known_at) if e.id in evidence else e for e in state.evidence),
        assertions=tuple(purge_assertion(a, known_at) if a.id in assertions else a for a in state.assertions),
        claims=tuple(purge_claim(c, known_at) if c.id in gone else c for c in state.claims),
        supports=tuple(s for s in state.supports if s.assertion_id not in assertions and s.claim_id not in gone),
    )
    book = Book(purged, state.revision + 1)
    slots = dict.fromkeys(closure.slots)
    for claim_id in closure.refounded:
        slots[_refound(book, claim_id, known_at, new_id).slot_key] = None
    all_gone = set(forgotten_claims)
    for record in list(book.relations.values()):
        if record.ended_seq is not None:
            continue
        # A survivor's dependency on forgotten knowledge stays: its premise is no longer available.
        if (
            record.assertion_id in assertions
            or record.from_claim_id in all_gone
            or (record.type is not RelationType.DEPENDS_ON and record.to_claim_id in all_gone)
        ):
            book.end_relation(record.id, book.seq)

    outcome = finalize(
        book,
        Book(state, state.revision + 1),
        slots,
        known_at=known_at,
        new_id=new_id,
        event_type=EventType.FORGOTTEN,
        payload={
            "target_kind": plan.target_kind.value,
            "target_id": str(plan.target_id),
            "session_ids": [str(i) for i in closure.sessions],
            "evidence_ids": [str(i) for i in closure.evidence],
            "assertion_ids": [str(i) for i in closure.assertions],
            "forgotten_claim_ids": [str(i) for i in forgotten_claims],
        },
        session_id=None,
        forgotten_claims=forgotten_claims,
    )
    return replace(
        outcome.changes,
        new_exclusions=new_exclusions,
        forgotten_session_ids=closure.sessions,
        forgotten_evidence_ids=closure.evidence,
        forgotten_assertion_ids=closure.assertions,
        forgotten_claim_ids=forgotten_claims,
    )
