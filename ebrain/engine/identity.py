"""Which subject a statement is about: aliases, ambiguity, and the targets of dependencies."""

from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import ClaimRecord
from ebrain.contracts.submission import SlotRef
from ebrain.contracts.vocabulary import ClaimStatus, Polarity

from . import intervals, normalize, rules
from .book import Book
from .projection import Profile


def _facts(book: Book, project: str) -> list[tuple[ClaimRecord, Profile]]:
    found = []
    for claim in book.live_claims():
        if claim.id in book.held or normalize.name(claim.project) != project:
            continue
        profile = book.profile(claim.id)
        if profile.members:
            found.append((claim, profile))
    return found


def resolve_subject(book: Book, project: str, primary: str, aliases: list[str], scope: normalize.Scope) -> str | None:
    """The canonical subject, or None when the name fits several entities and context cannot decide.

    A declared alias joins an existing entity only through that entity's own name. A shared nickname never
    merges two entities (E3-7).
    """
    canonical: dict[str, None] = {}
    known_as: dict[str, dict[str, None]] = {}
    attributes: dict[str, set[tuple[str, str]]] = {}
    for claim, profile in _facts(book, project):
        subject = claim.subject_norm
        canonical[subject] = None
        attributes.setdefault(subject, set()).update([*claim.scope, (claim.predicate, profile.value)])
        for member in profile.members:
            if member.level == 0 or member.echo:
                continue  # unverified input never establishes an alias
            for raw in (member.assertion.subject_text, *member.assertion.subject_aliases):
                key = normalize.name(raw)
                if key != subject:
                    known_as.setdefault(key, {})[subject] = None

    if primary in canonical:
        options = {primary: None, **known_as.get(primary, {})}
    elif primary in known_as:
        options = dict(known_as[primary])
    else:
        options = dict.fromkeys(a for a in aliases if a in canonical)
        if not options:
            return primary
    if len(options) == 1:
        return next(iter(options))
    matching = [o for o in options if scope and set(scope) <= attributes.get(o, set())]
    return matching[0] if len(matching) == 1 else None


def context_is_ambiguous(book: Book, project: str, subject: str, predicate: str, value: str, eval_at: datetime) -> bool:
    """An unscoped statement while knowledge exists only for several distinct contexts or entities."""
    claims = [(c, p) for c, p in _facts(book, project) if c.subject_norm == subject and not p.idea]
    same = [(c, p) for c, p in claims if c.predicate == predicate]
    if any(not c.scope for c, _ in same):
        return False
    for key in rules.ENTITY_SCOPE_KEYS:
        if len({dict(c.scope)[key] for c, _ in claims if key in dict(c.scope)}) > 1:
            return True
    current: dict[normalize.Scope, set[str]] = {}
    for claim, profile in same:
        row = book.project(claim.slot_key, eval_at).rows.get(claim.id)
        if row is not None and row.status in (ClaimStatus.ACCEPTED, ClaimStatus.DISPUTED):
            current.setdefault(claim.scope, set()).add(profile.value)
    return len(current) > 1 and any(v != value for values in current.values() for v in values)


def dependency_target(book: Book, project_label: str, ref: SlotRef, at: datetime, eval_at: datetime) -> UUID | None:
    """The claim a declared dependency rests on: the one holding in that slot at the stated time."""
    project = normalize.name(project_label)
    predicate = normalize.name(ref.predicate)
    scope = normalize.scope(ref.scope)
    subject = resolve_subject(book, project, normalize.name(ref.subject), [], scope)
    if subject is None:
        return None
    slot = normalize.slot_key(project_label, subject, predicate, scope)
    if not book.slots.get(slot):
        # A project is only a label: fall back to the same slot under exactly one other label.
        elsewhere = dict.fromkeys(
            c.slot_key
            for c in book.live_claims()
            if c.subject_norm == normalize.name(ref.subject) and c.predicate == predicate and c.scope == scope
        )
        if len(elsewhere) != 1:
            return None
        slot = next(iter(elsewhere))
    projection = book.project(slot, eval_at)
    candidates = [
        p
        for p in projection.profiles.values()
        if p.id not in book.held and not p.idea and p.polarity is Polarity.POSITIVE
    ]
    if not candidates:
        return None

    def preference(profile: Profile) -> tuple[bool, bool, bool, object]:
        row = projection.rows[profile.id]
        start, end = intervals.span(row.valid_from, row.valid_to)
        true = row.status in (ClaimStatus.ACCEPTED, ClaimStatus.HISTORICAL)
        known_period = not (row.status is ClaimStatus.HISTORICAL and row.valid_to is None)
        return (
            true and known_period and start <= at < end,
            row.status is ClaimStatus.ACCEPTED,
            row.status is not ClaimStatus.RETRACTED,
            (profile.order, str(profile.id)),
        )

    return max(candidates, key=preference).id
