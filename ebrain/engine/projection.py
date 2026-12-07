"""The deterministic projection of one slot: which value held when, and with what standing.

A projection is a pure function of the surviving assertions of a slot and the evaluation clock. Out-of-order
input, retroactive corrections, rollback and rebuilding after Forget therefore follow the same rules.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import cached_property
from uuid import UUID

from ebrain.contracts.engine import AssertionRecord, ClaimRecord, EvidenceRecord
from ebrain.contracts.vocabulary import (
    ChangeHint,
    ClaimLayer,
    ClaimStatus,
    Confidence,
    Modality,
    Polarity,
    RelationType,
)

from . import normalize, rules

IDEA_MODALITIES = (Modality.PLAN, Modality.PROPOSAL, Modality.REJECTED)
_CHANGE = (ChangeHint.SUPERSEDES, ChangeHint.REFINES)

Order = tuple[int, int, datetime, int, str]


@dataclass(frozen=True)
class Member:
    """One supporting assertion with its evidence and the commit sequence that recorded it."""

    assertion: AssertionRecord
    evidence: EvidenceRecord
    seq: int

    @property
    def echo(self) -> bool:
        return self.evidence.is_ebrain_echo

    @property
    def counted(self) -> bool:
        return not self.echo and self.assertion.modality is not Modality.HEDGED

    @property
    def level(self) -> int:
        return rules.TRUST_LEVEL[self.evidence.trust_class]

    @property
    def root(self) -> UUID:
        return self.evidence.independence_root_id

    @property
    def decision(self) -> bool:
        return (self.evidence.origin_ref or "").startswith(rules.DECISION_ORIGIN)

    @property
    def order(self) -> Order:
        hinted = int(self.assertion.change_hint is not None)
        return (
            self.seq,
            hinted,
            self.evidence.observed_at,
            self.assertion.excerpt_start,
            str(self.assertion.id),
        )


class Profile:
    """What the supports of one claim add up to."""

    def __init__(self, claim: ClaimRecord, members: Iterable[Member]) -> None:
        self.claim = claim
        self.members = sorted(members, key=lambda m: m.order)

    @property
    def id(self) -> UUID:
        return self.claim.id

    @cached_property
    def idea(self) -> bool:
        return bool(self.members) and all(m.assertion.modality in IDEA_MODALITIES for m in self.members)

    @cached_property
    def polarity(self) -> Polarity:
        return self.members[0].assertion.polarity if self.members else Polarity.POSITIVE

    @cached_property
    def value(self) -> str:
        if not self.members:
            return normalize.value(self.claim.value, self.claim.predicate)
        return normalize.value(self.members[0].assertion.value, self.claim.predicate)

    @cached_property
    def counted(self) -> list[Member]:
        return [m for m in self.members if m.counted]

    @cached_property
    def roots(self) -> set[UUID]:
        return {m.root for m in self.counted}

    @cached_property
    def level(self) -> int:
        return max((m.level for m in self.counted), default=0)

    @cached_property
    def confidence(self) -> Confidence:
        """SCR-024: distinct independence roots only, so echoes and restatements never add (BR-013)."""
        if len(self.roots) >= 2:
            return Confidence.HIGH if self.level > 0 else Confidence.MEDIUM
        if self.roots:
            return Confidence.MEDIUM if self.level > 0 else Confidence.LOW
        return Confidence.LOW if any(not m.echo for m in self.members) else Confidence.UNKNOWN

    @cached_property
    def rank(self) -> int:
        """0 may not become truth; 1 corroborated unverified; 2 trusted; 3 authoritative."""
        if not self.counted:
            return 0
        if self.level > 0:
            return self.level + 1
        return 1 if len(self.roots) >= 2 else 0

    @property
    def standing(self) -> tuple[int, int]:
        """Decides between claims at the same time. Unverified support never tips a tie between trusted ones."""
        trusted_roots = {m.root for m in self.counted if m.level > 0}
        return (self.rank, int(len(trusted_roots) >= 2))

    @cached_property
    def order(self) -> Order:
        """When the claim first reached its present trust level."""
        decisive = [m for m in self.counted if m.level == self.level] or self.members
        return decisive[0].order if decisive else (0, 0, datetime.min, 0, str(self.claim.id))

    @property
    def first_observed(self) -> datetime:
        return min(m.evidence.observed_at for m in (self.counted or self.members))

    @cached_property
    def start(self) -> datetime | None:
        usable = [m for m in self.counted if m.assertion.valid_from] or [
            m for m in self.members if not m.echo and m.assertion.valid_from
        ]
        if not usable:
            return None
        best = max(m.level for m in usable)
        corrections = [m for m in usable if m.assertion.change_hint is ChangeHint.CORRECTS and m.level >= best]
        if corrections:
            return corrections[-1].assertion.valid_from
        preferred = [m for m in usable if m.level > 0] or usable
        return min(m.assertion.valid_from for m in preferred if m.assertion.valid_from)

    @cached_property
    def explicit_end(self) -> datetime | None:
        usable = [m for m in self.counted if m.assertion.valid_to] or [
            m for m in self.members if not m.echo and m.assertion.valid_to
        ]
        if not usable:
            return None
        end = ([m for m in usable if m.level > 0] or usable)[-1].assertion.valid_to
        if end is not None and self.start is not None and end <= self.start:
            return None
        return end

    @cached_property
    def evidence_ids(self) -> tuple[UUID, ...]:
        return tuple(sorted({m.evidence.id for m in self.members}, key=str))

    def hinted(self, other: "Profile", hints: tuple[ChangeHint, ...]) -> list[Member]:
        """Members that state a change and were recorded after the other claim."""
        return [m for m in self.counted if m.assertion.change_hint in hints and m.order > other.order]


@dataclass(frozen=True)
class Row:
    """A claim version before it gets an identity and known-time stamps."""

    status: ClaimStatus
    valid_from: datetime | None
    valid_to: datetime | None
    confidence: Confidence
    reason: str
    evidence_ids: tuple[UUID, ...]

    @property
    def shape(self) -> tuple[ClaimStatus, datetime | None, datetime | None]:
        return (self.status, self.valid_from, self.valid_to)


@dataclass
class SlotProjection:
    profiles: dict[UUID, Profile] = field(default_factory=dict)
    rows: dict[UUID, Row] = field(default_factory=dict)
    # (from claim, to claim, type) -> backing assertion
    relations: dict[tuple[UUID, UUID, RelationType], UUID] = field(default_factory=dict)
    opposes: dict[tuple[UUID, UUID], None] = field(default_factory=dict)  # (claim, opposing assertion)
    retracted: dict[UUID, UUID] = field(default_factory=dict)  # retracted claim -> correcting claim
    superseded: dict[UUID, list[UUID]] = field(default_factory=dict)
    disputed: set[UUID] = field(default_factory=set)
    quarantined: set[UUID] = field(default_factory=set)


def conflicting(a: Profile, b: Profile) -> bool:
    """Two positive values differ, or one claim denies exactly what the other states."""
    if a.polarity is b.polarity:
        return a.polarity is Polarity.POSITIVE and a.value != b.value
    return a.value == b.value


def _overlapping(a: Profile, b: Profile) -> bool:
    for first, second in ((a, b), (b, a)):
        if first.explicit_end and second.start and first.explicit_end <= second.start:
            return False
    return True


def may_supersede(later: Profile, earlier: Profile) -> bool:
    return later.rank >= min(earlier.rank, 2) and later.rank > 0


def _correction(x: Profile, y: Profile) -> Member | None:
    """A correction retracts only if it is trusted, and either more trusted or from the same source."""
    if x.rank < 2 or not (x.start is None or (y.start is not None and x.start <= y.start)):
        return None
    for member in x.hinted(y, (ChangeHint.CORRECTS,)):
        if member.level > 0 and (member.level > y.level or (member.level == y.level and member.root in y.roots)):
            return member
    return None


def _by_standing(x: Profile, y: Profile) -> tuple[str, Profile, Profile]:
    if x.standing > y.standing:
        return ("outranks", x, y)
    if y.standing > x.standing:
        return ("outranks", y, x)
    return ("disputes", x, y)


def _verdict(x: Profile, y: Profile) -> tuple[str, Profile, Profile]:
    """How two conflicting, overlapping, eligible claims relate. x was recorded after y."""
    if x.start and y.start:
        if x.start == y.start:
            return _by_standing(x, y)  # BR-010: equal standing at the same time is a dispute
        later, earlier = (x, y) if x.start > y.start else (y, x)
        return ("supersedes", later, earlier) if may_supersede(later, earlier) else ("outranks", earlier, later)
    if x.start or y.start:
        dated, undated = (x, y) if x.start else (y, x)
        if undated.hinted(dated, _CHANGE) and may_supersede(undated, dated):
            return ("supersedes", undated, dated)
        # A later-recorded dated statement is a change only if it says so, or if its date falls after
        # the undated value had already been reported. Otherwise it may just be older history.
        if dated is x and x.start and (x.hinted(y, _CHANGE) or x.start >= y.first_observed):
            return ("supersedes", x, y) if may_supersede(x, y) else ("outranks", y, x)
        return _by_standing(x, y)
    for newer, older in ((x, y), (y, x)):
        if newer.hinted(older, _CHANGE) and may_supersede(newer, older):
            return ("supersedes", newer, older)
    return _by_standing(x, y)


def _end_of(target: Profile, superseders: list[Profile]) -> datetime | None:
    """Where a superseded claim ends. None means the date of the change is unknown."""
    dated = [s.start for s in superseders if s.start and (target.start is None or s.start > target.start)]
    if target.explicit_end:
        dated.append(target.explicit_end)
    end = min(dated) if dated else None
    # An undated change was already in effect when it was reported, so a later date no longer bounds the target.
    if end is not None and any(s.start is None and s.first_observed < end for s in superseders):
        return None
    return end


def _ended_before(replaced: Profile, end: datetime | None, x: Profile) -> bool:
    """An ended claim only matters to x when x speaks about a time before that end."""
    if end is None:  # the change is undated: only explicitly earlier history can still meet the old value
        return not (x.start and replaced.start and x.start < replaced.start)
    return (x.start or x.first_observed) >= end


def _timeline(eligible: list[Profile], result: SlotProjection) -> None:
    """Folds eligible claims in recorded order. Restarts whenever a claim turns out to be outranked."""
    while True:
        superseded: dict[UUID, list[Profile]] = {}
        disputes: list[tuple[Profile, Profile]] = []
        live: list[Profile] = []
        outranked: Profile | None = None
        for x in (p for p in eligible if p.id not in result.quarantined and p.id not in result.retracted):
            # Dated claims first: they fix when x ended before x meets claims that carry no date.
            for y in sorted(live, key=lambda p: p.start is None):
                if not conflicting(x, y) or not _overlapping(x, y):
                    continue
                if y.id in superseded and _ended_before(y, _end_of(y, superseded[y.id]), x):
                    continue
                if x.id in superseded and y.start is None and _ended_before(x, _end_of(x, superseded[x.id]), y):
                    continue  # x is already known to have ended before y was stated
                kind, first, second = _verdict(x, y)
                if kind == "supersedes":
                    superseded.setdefault(second.id, []).append(first)
                elif kind == "disputes":
                    disputes.append((first, second))
                else:
                    outranked = second
                    break
            if outranked:
                break
            live.append(x)
        if outranked is None:
            break
        result.quarantined.add(outranked.id)

    for target_id, superseders in superseded.items():
        result.superseded[target_id] = [s.id for s in superseders]
    for x, y in disputes:
        result.disputed |= {x.id, y.id}
        newer, older = (x, y) if x.order > y.order else (y, x)
        result.relations[(newer.id, older.id, RelationType.CONTRADICTS)] = _backing(newer)
        for side, other in ((x, y), (y, x)):
            for member in other.counted:
                result.opposes[(side.id, member.assertion.id)] = None


def _backing(profile: Profile, hints: tuple[ChangeHint, ...] = ()) -> UUID:
    preferred = [m for m in profile.counted if m.assertion.change_hint in hints]
    return (preferred or profile.counted or profile.members)[0].assertion.id


def _row(profile: Profile, status: ClaimStatus, reason: str, start: datetime | None, end: datetime | None) -> Row:
    return Row(status, start, end, profile.confidence, reason, profile.evidence_ids)


def _eligible_rows(eligible: list[Profile], result: SlotProjection, eval_at: datetime) -> None:
    by_id = {p.id: p for p in eligible}
    in_force = [p for p in eligible if p.id not in result.quarantined and p.id not in result.retracted]
    for profile in in_force:
        superseders = [by_id[i] for i in result.superseded.get(profile.id, [])]
        end = _end_of(profile, superseders) if superseders else profile.explicit_end
        # Two episodes of the same value never overlap (E1-3, E1-4).
        for other in in_force:
            if (
                other is not profile
                and not conflicting(other, profile)
                and (other.polarity, other.value) == (profile.polarity, profile.value)
                and profile.start
                and other.start
                and other.start > profile.start
                and (end is None or other.start < end)
                and (not superseders or end is not None)
            ):
                end = other.start

        determining: list[Profile] = []
        if superseders:
            determining = [s for s in superseders if end is not None and s.start == end]
            if not determining and end is None:
                determining = [max(superseders, key=lambda s: (s.start is None, s.order))]
        refined = False
        for superseder in determining:
            refines = bool(superseder.hinted(profile, (ChangeHint.REFINES,)))
            refined |= refines
            kind = RelationType.REFINES if refines else RelationType.SUPERSEDES
            result.relations[(superseder.id, profile.id, kind)] = _backing(superseder, _CHANGE)

        if profile.id in result.disputed:
            row = _row(profile, ClaimStatus.DISPUTED, "DISPUTED_EQUAL_STANDING", profile.start, end)
        elif superseders and (end is None or end <= eval_at):
            if any(s.polarity is not profile.polarity for s in determining):
                reason = "ENDED_BY_NEGATION"
            elif refined:
                reason = "REFINED"
            else:
                reason = "SUPERSEDED" if end else "SUPERSEDED_DATE_UNKNOWN"
            row = _row(profile, ClaimStatus.HISTORICAL, reason, profile.start, end)
        elif end is not None and end <= eval_at:
            row = _row(profile, ClaimStatus.HISTORICAL, "VALIDITY_ENDED", profile.start, end)
        else:
            reason = "ACCEPTED_TRUSTED_SOURCE" if profile.level > 0 else "ACCEPTED_CORROBORATED"
            row = _row(profile, ClaimStatus.ACCEPTED, reason, profile.start, end)
        result.rows[profile.id] = row

        # Evidence that denies a claim is shown as opposing (BR-018).
        for superseder in superseders:
            if superseder.polarity is not profile.polarity:
                for member in superseder.counted:
                    result.opposes[(profile.id, member.assertion.id)] = None


def _layer(profiles: list[Profile], result: SlotProjection, eval_at: datetime, floor: int) -> list[Profile]:
    """Projects the factual claims of one layer. floor is the standing an override must reach."""
    eligible = sorted((p for p in profiles if p.rank > 0 and p.rank >= floor), key=lambda p: p.order)
    corrections: dict[UUID, Member] = {}
    for x in reversed(eligible):
        if x.id in result.retracted:
            continue
        for y in eligible:
            if y is x or not conflicting(x, y) or not _overlapping(x, y):
                continue
            member = _correction(x, y)
            if member is not None:
                result.retracted[y.id] = x.id
                corrections[y.id] = member
    _timeline(eligible, result)
    _eligible_rows(eligible, result, eval_at)

    by_id = {p.id: p for p in profiles}
    for target_id, source_id in result.retracted.items():
        if target_id not in by_id:
            continue
        target, member = by_id[target_id], corrections.get(target_id)
        if member is None:
            continue
        result.rows[target_id] = _row(
            target, ClaimStatus.RETRACTED, "RETRACTED_BY_CORRECTION", target.start, target.explicit_end
        )
        result.relations[(source_id, target_id, RelationType.CONTRADICTS)] = member.assertion.id
        result.opposes[(target_id, member.assertion.id)] = None

    truths = [p for p in eligible if p.id not in result.quarantined and p.id not in result.retracted]
    for profile in profiles:
        if profile.id in result.rows:
            continue
        result.quarantined.add(profile.id)
        rivals = [t for t in truths if conflicting(profile, t) and _overlapping(profile, t)]
        if profile.rank == 0:
            if rivals:
                reason = "QUARANTINED_WEAK_CONFLICT"
            elif profile.members and all(m.assertion.modality is Modality.HEDGED for m in profile.members):
                reason = "QUARANTINED_UNCERTAIN"
            else:
                reason = "QUARANTINED_UNVERIFIED"
        else:
            reason = "QUARANTINED_OUTRANKED"
        result.rows[profile.id] = _row(profile, ClaimStatus.QUARANTINED, reason, profile.start, profile.explicit_end)
        for rival in rivals:
            for member in profile.members:
                result.opposes[(rival.id, member.assertion.id)] = None
    return truths


def _decided(ordered: list[Profile], result: SlotProjection, eval_at: datetime, held: dict[UUID, str]) -> set[UUID]:
    """Applies the owner's decisions, newest first. Returns the claims that made one and set something aside.

    A decision takes the competing claims recorded before it out of resolution: those that were history stay
    history, the others are set aside. A claim that gets support afterwards is judged normally again.
    """
    made = sorted(((m, p) for p in ordered for m in p.members if m.decision), key=lambda x: x[0].order, reverse=True)
    winners: set[UUID] = set()
    for member, chosen in made:
        if chosen.id in result.rows:
            continue
        rejecting = member.assertion.modality is Modality.REJECTED
        earlier = [Profile(p.claim, [m for m in p.members if m.order < member.order]) for p in ordered]
        before = project_slot(earlier, eval_at, held)
        for other in ordered:
            if other.id == chosen.id or other.id in result.rows or other.claim.layer is not chosen.claim.layer:
                continue
            if other.members[-1].order > member.order:
                continue
            if rejecting:
                matches = (other.polarity, other.value) == (chosen.polarity, chosen.value)
            else:
                matches = not other.idea and conflicting(chosen, other)
            if not matches:
                continue
            old = before.rows.get(other.id)
            if old is not None and old.status in (ClaimStatus.HISTORICAL, ClaimStatus.RETRACTED):
                result.rows[other.id] = old
                continue
            result.rows[other.id] = _row(
                other, ClaimStatus.REJECTED, "SET_ASIDE_BY_DECISION", other.start, other.explicit_end
            )
            result.opposes[(other.id, member.assertion.id)] = None
            winners.add(chosen.id)
    return winners


def project_slot(profiles: Iterable[Profile], eval_at: datetime, held: dict[UUID, str]) -> SlotProjection:
    """held maps claims kept out of resolution to their reason (ambiguity, E3-7)."""
    ordered = sorted((p for p in profiles if p.members), key=lambda p: (p.order, str(p.id)))
    result = SlotProjection(profiles={p.id: p for p in ordered})
    facts: list[Profile] = []
    winners = _decided(ordered, result, eval_at, held)
    for profile in ordered:
        if profile.id in result.rows:
            continue
        if profile.id in held:
            reason = held[profile.id]
            status = ClaimStatus.REJECTED if reason == rules.AMBIGUITY_RESOLVED else ClaimStatus.QUARANTINED
            result.rows[profile.id] = _row(profile, status, reason, profile.start, profile.explicit_end)
        elif profile.idea:
            latest = profile.members[-1].assertion.modality
            if latest is Modality.REJECTED:
                status, reason = ClaimStatus.REJECTED, "OPTION_REJECTED"
            else:
                status = ClaimStatus.PROPOSAL
                reason = "PLAN_NOT_COMPLETED" if latest is Modality.PLAN else "PROPOSAL_RECORDED"
            result.rows[profile.id] = _row(profile, status, reason, profile.start, profile.explicit_end)
        else:
            facts.append(profile)
    base = _layer([p for p in facts if p.claim.layer is ClaimLayer.BASE], result, eval_at, floor=0)
    floor = min(max((p.rank for p in base), default=0), 2)
    _layer([p for p in facts if p.claim.layer is ClaimLayer.OVERRIDE], result, eval_at, floor=floor)
    for claim_id in winners:
        row = result.rows[claim_id]
        if row.status is ClaimStatus.ACCEPTED:
            result.rows[claim_id] = replace(row, reason="ACCEPTED_USER_DECISION")
    return result
