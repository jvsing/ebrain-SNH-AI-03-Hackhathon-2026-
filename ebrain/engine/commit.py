"""Turns the working copy into records: relations, self-healing of dependents, claim versions and events."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import ChangeSet, ClaimVersionRecord, Decision, EventRecord, RelationRecord
from ebrain.contracts.vocabulary import ClaimLayer, ClaimStatus, EventType, RelationType, ResolutionAction, SupportRole

from . import intervals, rules
from .book import Book
from .projection import Row, SlotProjection, conflicting

_DERIVED = (RelationType.SUPERSEDES, RelationType.REFINES, RelationType.CONTRADICTS)
_HOLDING = (ClaimStatus.ACCEPTED, ClaimStatus.HISTORICAL)
_OVERRIDING = (*_HOLDING, ClaimStatus.DISPUTED, ClaimStatus.NEEDS_REVIEW)

Rows = dict[UUID, list[Row]]


@dataclass
class Outcome:
    changes: ChangeSet
    rows: Rows
    reevaluated: dict[UUID, str]


def _all_rows(book: Book, eval_at: datetime) -> tuple[Rows, dict[str, SlotProjection]]:
    rows: Rows = {}
    projections: dict[str, SlotProjection] = {}
    for slot in book.slots:
        projection = book.project(slot, eval_at)
        projections[slot] = projection
        for claim_id, row in projection.rows.items():
            rows[claim_id] = [row]
    return rows, projections


def _span_of(row: Row) -> intervals.Span | None:
    """The period a row asserts as true. An ended claim with an unknown end asserts none."""
    if row.status not in _HOLDING or (row.status is ClaimStatus.HISTORICAL and row.valid_to is None):
        return None
    return intervals.span(row.valid_from, row.valid_to)


def _coverage(book: Book, rows: Rows, target_id: UUID) -> list[intervals.Span]:
    """When the slot of the target held the target's value, taking temporary overrides into account."""
    target = book.profile(target_id)
    found: list[intervals.Span] = []
    peers = book.profiles(book.slots.get(target.claim.slot_key, {}))
    for peer in peers:
        if (peer.polarity, peer.value) != (target.polarity, target.value) or not peer.members:
            continue
        held = [s for s in (_span_of(r) for r in rows.get(peer.id, [])) if s is not None]
        if peer.claim.layer is ClaimLayer.BASE:
            overrides = [
                intervals.span(r.valid_from, r.valid_to)
                for other in peers
                if other.claim.layer is ClaimLayer.OVERRIDE and conflicting(peer, other)
                for r in rows.get(other.id, [])
                if r.status in _OVERRIDING
            ]
            held = intervals.subtract(held, overrides)
        found += held
    return intervals.union(found)


def _premises(book: Book) -> dict[UUID, dict[str, list[UUID]]]:
    """dependent -> premise group -> targets. Any value a dependent was evidenced against satisfies its group."""
    result: dict[UUID, dict[str, list[UUID]]] = {}
    for edge in sorted(book.active_dependencies(), key=lambda r: (r.created_seq, str(r.id))):
        dependent, target = book.claims.get(edge.from_claim_id), book.claims.get(edge.to_claim_id)
        if dependent is None or dependent.forgotten_at or target is None:
            continue
        group = f"forgotten:{target.id}" if target.forgotten_at else target.slot_key
        result.setdefault(dependent.id, {}).setdefault(group, []).append(target.id)
    return result


def _restrict(rows: list[Row], unsatisfied: list[intervals.Span], eval_at: datetime) -> list[Row]:
    result: list[Row] = []
    for row in rows:
        span = _span_of(row)
        bad = intervals.intersect([span], unsatisfied) if span else []
        if span is None or not bad:
            result.append(row)
            continue
        pieces: list[Row] = []
        for low, high in intervals.subtract([span], bad):
            start, end = intervals.bounds((low, high))
            ended = end is not None and end <= eval_at
            status = ClaimStatus.HISTORICAL if ended else ClaimStatus.ACCEPTED
            pieces.append(replace(row, status=status, valid_from=start, valid_to=end))
        for low, high in bad:
            start, end = intervals.bounds((low, high))
            pieces.append(
                replace(
                    row,
                    status=ClaimStatus.NEEDS_REVIEW,
                    valid_from=start,
                    valid_to=end,
                    reason=rules.REEVAL_STILL_NEEDS_REVIEW,
                )
            )
        result += sorted(pieces, key=lambda r: intervals.span(r.valid_from, r.valid_to))
    return result


def _heal(book: Book, base: Rows, eval_at: datetime) -> Rows:
    """Applies dependencies until nothing changes. Support only ever shrinks, so cycles terminate."""
    premises = _premises(book)
    floors: dict[tuple[UUID, str], datetime] = {}
    for dependent, groups in premises.items():
        for group, targets in groups.items():
            if group.startswith("forgotten:"):
                floors[(dependent, group)] = intervals.LOW
                continue
            covered = intervals.union(s for t in targets for s in _coverage(book, base, t))
            floors[(dependent, group)] = covered[0][0] if covered else intervals.LOW

    current = dict(base)
    changed = True
    while changed:
        changed = False
        for dependent, groups in premises.items():
            if dependent not in base:
                continue
            unsatisfied: list[intervals.Span] = []
            for group, targets in groups.items():
                covered = (
                    [] if group.startswith("forgotten:") else [s for t in targets for s in _coverage(book, current, t)]
                )
                unsatisfied += intervals.subtract([(floors[(dependent, group)], intervals.HIGH)], covered)
            updated = _restrict(base[dependent], intervals.union(unsatisfied), eval_at)
            if updated != current[dependent]:
                current[dependent] = updated
                changed = True
    return current


def _dependents_of(book: Book, seeds: Iterable[UUID]) -> dict[UUID, None]:
    """Every transitive dependent, each visited once."""
    reverse: dict[UUID, list[UUID]] = {}
    for edge in sorted(book.active_dependencies(), key=lambda r: (r.created_seq, str(r.id))):
        reverse.setdefault(edge.to_claim_id, []).append(edge.from_claim_id)
    found: dict[UUID, None] = {}
    queue = list(seeds)
    while queue:
        for dependent in reverse.get(queue.pop(0), []):
            if dependent not in found:
                found[dependent] = None
                queue.append(dependent)
    return found


def dependents_of_slots(book: Book, slots: Iterable[str], extra: Iterable[UUID]) -> list[UUID]:
    seeds = [claim_id for slot in slots for claim_id in book.slots.get(slot, {})]
    return list(_dependents_of(book, [*extra, *seeds]))


def _shapes(rows: list[Row]) -> list[tuple[ClaimStatus, datetime | None, datetime | None]]:
    return [r.shape for r in rows]


def _sync_relations(
    book: Book, projections: dict[str, SlotProjection], slots: Iterable[str], new_id: Callable[[], UUID]
) -> None:
    for slot in slots:
        projection = projections.get(slot)
        if projection is None:
            continue
        wanted = dict(projection.relations)
        members = book.slots.get(slot, {})
        for record in list(book.relations.values()):
            if record.type not in _DERIVED or record.ended_seq is not None or record.from_claim_id not in members:
                continue
            key = (record.from_claim_id, record.to_claim_id, record.type)
            if key in wanted and book.member(record.assertion_id) is not None:
                del wanted[key]
            else:
                book.end_relation(record.id, book.seq)
        for (source, target, kind), assertion_id in wanted.items():
            book.add_relation(RelationRecord(new_id(), source, target, kind, assertion_id, book.seq))
        for claim_id, assertion_id in projection.opposes:
            book.add_support(claim_id, assertion_id, SupportRole.OPPOSES, False)


def _row_key(
    status: ClaimStatus, start: datetime | None, end: datetime | None, confidence: str, ids: tuple[UUID, ...]
) -> tuple[ClaimStatus, datetime | None, datetime | None, str, tuple[UUID, ...]]:
    return (status, start, end, confidence, tuple(sorted(ids, key=str)))


def finalize(
    book: Book,
    before: Book,
    slots: dict[str, None],
    *,
    known_at: datetime,
    new_id: Callable[[], UUID],
    event_type: EventType,
    payload: dict[str, object],
    session_id: UUID | None,
    forgotten_claims: Iterable[UUID] = (),
) -> Outcome:
    """slots are those whose assertions changed. before is the untouched state, for comparison."""
    base, projections = _all_rows(book, known_at)
    _sync_relations(book, projections, slots, new_id)
    final = _heal(book, base, known_at)
    old_base, _ = _all_rows(before, known_at)
    gone = dict.fromkeys(forgotten_claims)

    changed_slots: list[str] = []
    for slot in slots:
        claim_ids = dict.fromkeys([*book.slots.get(slot, {}), *before.slots.get(slot, {})])
        if any(_shapes(base.get(i, [])) != _shapes(old_base.get(i, [])) for i in claim_ids):
            changed_slots.append(slot)
    # Claims whose own premises changed can change too, and so can everything that rests on them.
    relinked = dict.fromkeys(
        book.relations[i].from_claim_id
        for i in (*book.new_relations, *book.ended_relations)
        if book.relations[i].type is RelationType.DEPENDS_ON
        and book.claims[book.relations[i].from_claim_id].forgotten_at is None
    )
    changed_slots += [book.claims[i].slot_key for i in relinked]
    triggered = dict.fromkeys([*relinked, *dependents_of_slots(book, changed_slots, gone)])

    outcomes: dict[UUID, str] = {}
    for claim_id in triggered:
        claim = book.claims.get(claim_id)
        if claim is None or claim.forgotten_at or claim_id in book.held or claim_id in book.new_claims:
            continue
        rows = final.get(claim_id, [])
        if claim.slot_key in slots and _shapes(base.get(claim_id, [])) != _shapes(old_base.get(claim_id, [])):
            outcomes[claim_id] = rules.REEVAL_CHANGED
        elif any(
            r.status is ClaimStatus.NEEDS_REVIEW and intervals.span(r.valid_from, r.valid_to)[1] > known_at
            for r in rows
        ):  # a past period under review does not stop the memory being confirmed now
            outcomes[claim_id] = rules.REEVAL_STILL_NEEDS_REVIEW
        else:
            outcomes[claim_id] = rules.REEVAL_RECONFIRMED

    reeval_seq = book.seq + 1
    new_versions: list[ClaimVersionRecord] = []
    closed: list[ClaimVersionRecord] = []
    purged = {i for i, e in book.evidence.items() if e.forgotten_at}
    write = dict.fromkeys(
        [*(i for slot in slots for i in book.slots.get(slot, {})), *outcomes, *book.new_claims, *gone]
    )
    # A claim that gained support in this commit keeps the commit's own sequence: it dates that support.
    gained = {claim_id for claim_id, _ in book.new_supports}
    for claim_id in write:
        outcome = outcomes.get(claim_id)
        seq = reeval_seq if outcome and claim_id not in gained else book.seq
        rows = [] if claim_id in gone else final.get(claim_id, [])
        if outcome:
            rows = [
                replace(r, reason=rules.REEVAL_STILL_NEEDS_REVIEW if r.status is ClaimStatus.NEEDS_REVIEW else outcome)
                for r in rows
            ]
        unmatched = list(book.open_versions(claim_id))
        added: list[Row] = []
        for row in rows:
            key = _row_key(row.status, row.valid_from, row.valid_to, row.confidence, row.evidence_ids)
            same = None
            if not outcome:
                same = next(
                    (
                        v
                        for v in unmatched
                        if _row_key(v.status, v.valid_from, v.valid_to, v.confidence, v.evidence_ids) == key
                        and (claim_id not in book.held or v.reason_code == row.reason)
                    ),
                    None,
                )
            if same is None:
                added.append(row)
            else:
                unmatched.remove(same)
        for version in unmatched:
            kept = tuple(i for i in version.evidence_ids if i not in purged)
            closed.append(replace(version, known_to=known_at, known_to_seq=seq, evidence_ids=kept))
        for row in added:
            new_versions.append(
                ClaimVersionRecord(
                    id=new_id(),
                    claim_id=claim_id,
                    status=row.status,
                    confidence=row.confidence,
                    valid_from=row.valid_from,
                    valid_to=row.valid_to,
                    known_from=known_at,
                    known_from_seq=seq,
                    reason_code=row.reason,
                    explanation=rules.explain(row.reason, row.confidence),
                    evidence_ids=row.evidence_ids,
                )
            )

    events = [
        EventRecord(
            new_id(),
            book.seq,
            event_type,
            known_at,
            rules.RULE_SET_VERSION,
            session_id,
            {**payload, "claim_ids": [str(i) for i in write]},
        )
    ]
    if outcomes:
        events.append(
            EventRecord(
                new_id(),
                reeval_seq,
                EventType.REEVALUATED,
                known_at,
                rules.RULE_SET_VERSION,
                session_id,
                {"outcomes": {str(claim_id): code for claim_id, code in outcomes.items()}},
            )
        )

    actions = {
        rules.REEVAL_RECONFIRMED: ResolutionAction.CORROBORATE,
        rules.REEVAL_CHANGED: ResolutionAction.MODIFY,
        rules.REEVAL_STILL_NEEDS_REVIEW: ResolutionAction.QUARANTINE,
    }
    changes = ChangeSet(
        new_sessions=tuple(book.sessions[i] for i in book.new_sessions),
        new_evidence=tuple(book.evidence[i] for i in book.new_evidence),
        new_assertions=tuple(book.assertions[i] for i in book.new_assertions),
        new_claims=tuple(book.claims[i] for i in book.new_claims),
        new_versions=tuple(new_versions),
        closed_versions=tuple(closed),
        new_supports=tuple(book.supports[k] for k in book.new_supports),
        new_relations=tuple(book.relations[i] for i in book.new_relations),
        ended_relations=tuple(book.relations[i] for i in book.ended_relations),
        events=tuple(events),
        decisions=tuple(
            Decision(None, actions[code], code, rules.explain(code), claim_id) for claim_id, code in outcomes.items()
        ),
    )
    return Outcome(changes, final, outcomes)
