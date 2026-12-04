"""Reading memory at the given clocks, and deterministic keyword ranking over the result.

Age decay, staleness and temporary overrides are overlays computed here. Nothing is written (data model §5).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import ClaimVersionRecord, Clocks, MemoryAt, RelationRecord, WorkspaceState
from ebrain.contracts.vocabulary import ClaimLayer, ClaimStatus, RelationType

from . import intervals, normalize, rules

_OVERRIDING = (ClaimStatus.ACCEPTED, ClaimStatus.HISTORICAL, ClaimStatus.DISPUTED, ClaimStatus.NEEDS_REVIEW)
_REPLACED = (ClaimStatus.ACCEPTED, ClaimStatus.HISTORICAL, ClaimStatus.NEEDS_REVIEW)


def _relations_at(state: WorkspaceState, known_at: datetime) -> list[RelationRecord]:
    seen = [v.known_from_seq for v in state.versions if v.known_from <= known_at]
    seen += [v.known_to_seq for v in state.versions if v.known_to and v.known_to <= known_at and v.known_to_seq]
    head = max(seen, default=0)
    return [r for r in state.relations if r.created_seq <= head and (r.ended_seq is None or r.ended_seq > head)]


def memories_at(state: WorkspaceState, clocks: Clocks, project: str | None = None) -> tuple[MemoryAt, ...]:
    """Every memory that applies at valid_at, as it was known at known_at, judged for age at eval_at.

    Only status ACCEPTED is current truth; a HISTORICAL row was true for the period it covers. Forgotten
    claims never appear, whatever the clocks (BR-020).
    """
    claims = {c.id: c for c in state.claims if c.forgotten_at is None}
    history = [v for v in state.versions if v.claim_id in claims and v.known_from <= clocks.known_at]
    visible = [v for v in history if v.known_to is None or clocks.known_at < v.known_to]
    relations = _relations_at(state, clocks.known_at)

    # When a change has no effective date, the time it was learned separates old from new for reading.
    # It is never stored as a valid date (BR-015).
    unknown_end: dict[UUID, datetime] = {}
    for v in history:
        if v.status is ClaimStatus.HISTORICAL and v.valid_to is None:
            unknown_end[v.claim_id] = min(v.known_from, unknown_end.get(v.claim_id, v.known_from))
    ended_now = {v.claim_id for v in visible if v.status is ClaimStatus.HISTORICAL and v.valid_to is None}
    unknown_start: dict[UUID, datetime] = {}
    for r in relations:
        if r.type in (RelationType.SUPERSEDES, RelationType.REFINES) and r.to_claim_id in ended_now:
            learned = unknown_end[r.to_claim_id]
            unknown_start[r.from_claim_id] = max(learned, unknown_start.get(r.from_claim_id, learned))

    def covers(v: ClaimVersionRecord) -> bool:
        start, end = intervals.span(v.valid_from, v.valid_to)
        if not start <= clocks.valid_at < end:
            return False
        if v.status is ClaimStatus.HISTORICAL and v.valid_to is None and clocks.valid_at >= unknown_end[v.claim_id]:
            return False
        return v.valid_from is not None or clocks.valid_at >= unknown_start.get(v.claim_id, intervals.LOW)

    chosen: dict[UUID, ClaimVersionRecord] = {}
    for v in sorted(visible, key=lambda v: (v.known_from_seq, str(v.id))):
        if covers(v):
            chosen[v.claim_id] = v

    overridden = {
        claims[i].slot_key
        for i, v in chosen.items()
        if claims[i].layer is ClaimLayer.OVERRIDE and v.status in _OVERRIDING
    }
    chosen = {
        i: v
        for i, v in chosen.items()
        if not (claims[i].layer is ClaimLayer.BASE and claims[i].slot_key in overridden and v.status in _REPLACED)
    }

    evidence = {e.id: e for e in state.evidence if e.forgotten_at is None}

    def aged(v: ClaimVersionRecord) -> bool:
        items = [evidence[i] for i in v.evidence_ids if i in evidence and not evidence[i].is_ebrain_echo]
        fresh = [e for e in items if e.derived_from_id is None] or items
        return bool(fresh) and clocks.eval_at - max(e.observed_at for e in fresh) > rules.STALE_AFTER

    stale = dict.fromkeys(i for i, v in chosen.items() if v.status is ClaimStatus.ACCEPTED and aged(v))
    queue = list(stale)
    while queue:
        premise = queue.pop(0)
        for r in relations:
            dependent = r.from_claim_id
            if (
                r.type is RelationType.DEPENDS_ON
                and r.to_claim_id == premise
                and dependent not in stale
                and dependent in chosen
                and chosen[dependent].status is ClaimStatus.ACCEPTED
            ):
                stale[dependent] = None
                queue.append(dependent)

    wanted = normalize.name(project) if project is not None else None
    result = []
    for claim_id, version in chosen.items():
        claim = claims[claim_id]
        if wanted is not None and normalize.name(claim.project) != wanted:
            continue
        item = MemoryAt(claim, version, version.status, version.confidence, False)
        if claim_id in stale:
            item = replace(item, status=ClaimStatus.NEEDS_REVIEW, confidence=rules.DECAYED[item.confidence], stale=True)
        result.append(item)
    return tuple(
        sorted(
            result,
            key=lambda m: (
                m.claim.slot_key,
                m.claim.layer.value,
                intervals.span(m.version.valid_from, None)[0],
                str(m.claim.id),
            ),
        )
    )


_STOPWORDS = frozenset(
    "a an and are as at be been by can did do does for from has have how i in is it its my of on or our should "
    "that the their there this to us use used uses was we were what when where which who why will with you your".split()
)
_STATUS_ORDER = {
    ClaimStatus.ACCEPTED: 0,
    ClaimStatus.DISPUTED: 1,
    ClaimStatus.NEEDS_REVIEW: 2,
    ClaimStatus.HISTORICAL: 3,
    ClaimStatus.PROPOSAL: 4,
    ClaimStatus.REJECTED: 5,
    ClaimStatus.QUARANTINED: 6,
    ClaimStatus.RETRACTED: 7,
}


@dataclass(frozen=True)
class Ranked:
    memory: MemoryAt
    score: int


def _tokens(*texts: str) -> set[str]:
    return {t for text in texts for t in normalize.name(text).split() if t not in _STOPWORDS}


def rank_memories(
    memories: Sequence[MemoryAt], question: str, state: WorkspaceState | None = None
) -> tuple[Ranked, ...]:
    """Keyword ranking (FR-031). Pass the state to also match the aliases recorded for each memory.

    Statuses are not filtered: the caller must show them, and only ACCEPTED is current truth.
    """
    asked = _tokens(question)
    aliases: dict[UUID, list[str]] = {}
    if state is not None:
        assertions = {a.id: a for a in state.assertions if a.forgotten_at is None}
        for s in state.supports:
            a = assertions.get(s.assertion_id)
            if a is not None:
                aliases.setdefault(s.claim_id, []).extend((a.subject_text, *a.subject_aliases))
    ranked = []
    for m in memories:
        c = m.claim
        score = (
            3 * len(asked & _tokens(c.subject_label, c.subject_norm, *aliases.get(c.id, [])))
            + 2 * len(asked & _tokens(c.predicate))
            + len(asked & _tokens(c.value, c.project, *(item for pair in c.scope for item in pair)))
        )
        if score:
            ranked.append(Ranked(m, score))
    return tuple(
        sorted(
            ranked,
            key=lambda r: (-r.score, _STATUS_ORDER[r.memory.status], r.memory.claim.slot_key, str(r.memory.claim.id)),
        )
    )


def in_scope(memories: Sequence[MemoryAt], wanted: Mapping[str, str]) -> tuple[MemoryAt, ...]:
    """Only the memories whose scope holds every wanted entry. Nothing wanted leaves all of them."""
    required = set(normalize.scope(wanted))
    return tuple(m for m in memories if required <= set(normalize.scope(m.claim.scope)))


def contexts_needed(memories: Sequence[MemoryAt]) -> tuple[str, ...]:
    """Projects or scopes to choose from when the same question has different answers in them (E3-1)."""
    grouped: dict[tuple[str, str], list[MemoryAt]] = {}
    for m in memories:
        if m.status is ClaimStatus.ACCEPTED:
            grouped.setdefault((m.claim.subject_norm, m.claim.predicate), []).append(m)
    choices: set[str] = set()
    for group in grouped.values():
        contexts = {(normalize.name(m.claim.project), m.claim.scope) for m in group}
        if len(contexts) < 2 or len({normalize.value(m.claim.value, m.claim.predicate) for m in group}) < 2:
            continue
        if len({project for project, _ in contexts}) > 1:
            choices |= {f"project:{m.claim.project}" for m in group}
        if len({scope for _, scope in contexts}) > 1:
            choices |= {f"{key}={value}" for m in group for key, value in m.claim.scope}
    return tuple(sorted(choices))
