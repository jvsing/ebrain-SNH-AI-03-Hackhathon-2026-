"""Validates, screens and resolves one submission (FR-025, FR-026, BR-008, BR-031, BR-047)."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import (
    AssertionRecord,
    ChangeSet,
    ClaimRecord,
    Decision,
    Notice,
    RelationRecord,
    SessionRecord,
    WorkspaceState,
)
from ebrain.contracts.submission import CandidateClaim, Submission
from ebrain.contracts.vocabulary import (
    ChangeHint,
    ClaimLayer,
    ClaimStatus,
    EventType,
    Polarity,
    RelationType,
    ResolutionAction,
    SupportRole,
    TemporalKind,
)

from . import evidence, exclusions, identity, intervals, normalize, rules, screening
from .book import Book
from .commit import Outcome, finalize
from .projection import IDEA_MODALITIES, Member, Profile, SlotProjection, conflicting, may_supersede

Verdict = tuple[ResolutionAction, str]


@dataclass
class _Prepared:
    index: int
    candidate: CandidateClaim
    incoming: evidence.Incoming
    excerpt: str
    start: int
    end: int


@dataclass
class _Applied:
    index: int
    claim_id: UUID
    assertion: AssertionRecord
    candidate: CandidateClaim


def _rejected(index: int, code: str) -> Decision:
    return Decision(index, ResolutionAction.REJECT, code, rules.explain(code))


def _fields(candidate: CandidateClaim) -> list[str]:
    fields = [candidate.subject, *candidate.subject_aliases, candidate.predicate, candidate.value]
    for key, item in candidate.scope.items():
        fields += [key, item]
    for ref in candidate.depends_on:
        fields += [ref.subject, ref.predicate, *ref.scope.keys(), *ref.scope.values()]
    return fields


def _prepare(
    index: int, candidate: CandidateClaim, incoming: evidence.Incoming, matcher: exclusions.Matcher, secrets: list[str]
) -> _Prepared | tuple[Decision, list[Notice]]:
    ref = candidate.evidence_ref

    def refuse(code: str, *notices: str) -> tuple[Decision, list[Notice]]:
        return _rejected(index, code), [Notice(n, ref, index) for n in notices]

    if incoming.record is None:
        return refuse("FORGOTTEN_EXCLUDED", "FORGOTTEN_EXCLUDED")
    if incoming.record.injection_flagged:
        return refuse("INJECTION_BLOCKED", "INJECTION_BLOCKED")
    offset = incoming.input.content.find(candidate.excerpt)
    if offset < 0:
        return refuse("EXCERPT_MISMATCH", "EXCERPT_MISMATCH")
    fields = _fields(candidate)
    if any(screening.looks_like_injection(f) for f in fields):
        return refuse("INJECTION_BLOCKED", "INJECTION_BLOCKED")
    if any(screening.redact(f).count or any(len(s) >= 6 and s in f for s in secrets) for f in fields):
        return refuse("SECRET_IN_CLAIM", "SECRET_REDACTED")
    start = incoming.redaction.position(offset, end=False)
    end = incoming.redaction.position(offset + len(candidate.excerpt), end=True)
    excerpt = incoming.redaction.text[start:end]
    if matcher.text(candidate.value) or matcher.text(excerpt):
        return refuse("FORGOTTEN_EXCLUDED", "FORGOTTEN_EXCLUDED")
    return _Prepared(index, candidate, incoming, excerpt, start, end)


def _assertion(prepared: _Prepared, evidence_id: UUID, assertion_id: UUID) -> AssertionRecord:
    c = prepared.candidate
    return AssertionRecord(
        id=assertion_id,
        evidence_id=evidence_id,
        subject_text=c.subject,
        subject_aliases=tuple(c.subject_aliases),
        predicate=c.predicate,
        value=c.value,
        scope=tuple(sorted(c.scope.items())),
        polarity=c.polarity,
        modality=c.modality,
        temporal_kind=c.temporal_kind,
        valid_from=c.valid_from,
        valid_to=c.valid_to,
        excerpt=prepared.excerpt,
        excerpt_start=prepared.start,
        excerpt_end=prepared.end,
        change_hint=c.change_hint,
    )


def _statement(a: AssertionRecord) -> tuple[object, ...]:
    predicate = normalize.name(a.predicate)
    return (
        normalize.name(a.subject_text),
        predicate,
        normalize.value(a.value, predicate),
        normalize.scope(a.scope),
        a.polarity,
        a.modality,
        a.temporal_kind,
        a.valid_from,
        a.valid_to,
        a.change_hint,
        a.excerpt,
    )


def _already_recorded(book: Book, prepared: _Prepared) -> AssertionRecord | None:
    existing = prepared.incoming.duplicate_of
    if existing is None:
        return None
    wanted = _statement(_assertion(prepared, existing.id, existing.id))
    return next(
        (
            a
            for a in book.assertions.values()
            if a.evidence_id == existing.id and not a.forgotten_at and _statement(a) == wanted
        ),
        None,
    )


def _newest(profiles: list[Profile]) -> Profile | None:
    return max(profiles, key=lambda p: (p.order, str(p.id)), default=None)


def _episode(candidate: CandidateClaim, layer: ClaimLayer, same: list[Profile], pre: SlotProjection) -> Profile | None:
    """The claim a statement continues, or None when it founds a new value episode (E1-4)."""
    if candidate.modality in IDEA_MODALITIES:
        return _newest(same)
    if layer is ClaimLayer.OVERRIDE:
        wanted = intervals.span(candidate.valid_from, candidate.valid_to)
        overlapping = [p for p in same if intervals.intersect([wanted], [intervals.span(p.start, p.explicit_end)])]
        return _newest(overlapping)
    same = [p for p in same if p.id not in pre.retracted]
    if candidate.change_hint is ChangeHint.CORRECTS:
        return _newest(same)
    rivals = [
        r
        for r in pre.profiles.values()
        if r.claim.layer is layer
        and not r.idea
        and r.rank > 0
        and r.id not in pre.retracted
        and r.id not in pre.quarantined
        and (
            (r.polarity is candidate.polarity is Polarity.POSITIVE and r.value != _value_of(candidate))
            or (r.polarity is not candidate.polarity and r.value == _value_of(candidate))
        )
    ]
    stated = candidate.valid_from
    for claim in sorted(same, key=lambda p: (p.start or intervals.LOW, p.order), reverse=True):
        row = pre.rows[claim.id]
        ended = claim.id in pre.superseded and row.status is ClaimStatus.HISTORICAL
        if stated is None:
            if ended:
                continue
            return claim
        if ended and row.valid_to is None and (claim.start is None or stated > claim.start):
            continue
        if claim.start is None:
            if claim.id in pre.superseded and row.valid_to is not None and stated >= row.valid_to:
                continue
            return claim
        low, high = sorted((claim.start, stated))
        if any(r.start and (low < r.start < high or (r.start == stated != claim.start)) for r in rivals):
            continue
        return claim
    return None


def _value_of(candidate: CandidateClaim) -> str:
    return normalize.value(candidate.value, normalize.name(candidate.predicate))


def _split_episodes(book: Book, slot: str, eval_at: datetime, new_id: Callable[[], UUID]) -> None:
    """Late history can fall between two statements of one value. They then are two episodes (E1-4)."""
    while True:
        projection = book.project(slot, eval_at)
        for claim in list(projection.profiles.values()):
            if claim.idea or claim.id in book.held or claim.claim.layer is not ClaimLayer.BASE or not claim.start:
                continue
            breaks = [
                other.start
                for other in projection.profiles.values()
                if other.claim.layer is ClaimLayer.BASE
                and not other.idea
                and other.id not in book.held
                and other.id not in projection.retracted
                and other.id not in projection.quarantined
                and conflicting(other, claim)
                and may_supersede(other, claim)
                and other.start
                and other.start > claim.start
            ]
            if not breaks:
                continue
            first = min(breaks)
            later = [
                m
                for m in claim.members
                if m.assertion.valid_from
                and m.assertion.valid_from >= first
                and m.assertion.change_hint is not ChangeHint.CORRECTS
            ]
            if not later or len(later) == len(claim.members):
                continue
            episode = replace(claim.claim, id=new_id())
            book.add_claim(episode)
            for member in later:
                book.move(member.assertion.id, episode.id, member.counted)
            break
        else:
            return


def _classify(
    book: Book, claim_id: UUID, pre: SlotProjection, post: SlotProjection, candidate: CandidateClaim, independent: bool
) -> Verdict:
    action = ResolutionAction
    row = post.rows[claim_id]
    new = claim_id not in pre.profiles
    if claim_id in book.held:
        return action.QUARANTINE, book.held[claim_id]
    if candidate.modality in IDEA_MODALITIES:
        if not new and pre.rows[claim_id].status is row.status:
            return action.CORROBORATE, "NO_NEW_INDEPENDENT_SUPPORT"
        if row.status is ClaimStatus.REJECTED:
            return action.REJECT, "OPTION_REJECTED"
        return action.COEXIST, row.reason
    if row.status is ClaimStatus.RETRACTED:
        return action.REJECT, "RETRACTED_BY_CORRECTION"
    if any(source == claim_id and target not in pre.retracted for target, source in post.retracted.items()):
        return action.REPLACE, "CORRECTION_APPLIED"
    if row.status is ClaimStatus.QUARANTINED:
        return action.QUARANTINE, row.reason
    if row.status is ClaimStatus.DISPUTED:
        return action.DISPUTE, "DISPUTED_EQUAL_STANDING"
    if new and claim_id in post.superseded and row.status is ClaimStatus.HISTORICAL:
        return action.COEXIST, "HISTORICAL_INSERTED"
    changed = [
        kind
        for (source, _, kind) in post.relations
        if source == claim_id
        and kind in (RelationType.SUPERSEDES, RelationType.REFINES)
        and (source, _, kind) not in pre.relations
    ]
    if RelationType.REFINES in changed:
        return action.MODIFY, "REFINES_EARLIER"
    if changed:
        negated = post.profiles[claim_id].polarity is Polarity.NEGATIVE
        return action.REPLACE, "NEGATION_ENDED_INTERVAL" if negated else "SUPERSEDES_EARLIER"
    resolved = bool(pre.disputed - post.disputed)
    if not new:
        before = pre.rows[claim_id]
        if before.status in (ClaimStatus.QUARANTINED, ClaimStatus.REJECTED):
            return action.ACCEPT, "CONFIRMED_TO_ACCEPTANCE"
        if before.valid_from != row.valid_from:
            return action.MODIFY, "EFFECTIVE_DATE_REVISED"
        if resolved:
            return action.CORROBORATE, "CONFLICT_RESOLVED_BY_EVIDENCE"
        return action.CORROBORATE, "INDEPENDENT_SUPPORT_ADDED" if independent else "NO_NEW_INDEPENDENT_SUPPORT"
    if post.profiles[claim_id].claim.layer is ClaimLayer.OVERRIDE:
        return action.COEXIST, "TEMPORARY_OVERRIDE"
    if resolved or any(i in pre.profiles and i not in pre.quarantined for i in post.quarantined):
        return action.REPLACE, "CONFLICT_RESOLVED_BY_EVIDENCE"
    mine = book.claims[claim_id]
    value = post.profiles[claim_id].value
    for other in book.live_claims():
        if (
            other.id != claim_id
            and other.id not in book.held
            and (other.subject_norm, other.predicate) == (mine.subject_norm, mine.predicate)
        ):
            profile = book.profile(other.id)
            if profile.rank > 0 and not profile.idea and profile.value != value:
                return action.COEXIST, "DIFFERENT_CONTEXT"
    return action.ACCEPT, "NEW_KNOWLEDGE"


class _Resolver:
    def __init__(self, book: Book, project: str, known_at: datetime, new_id: Callable[[], UUID]) -> None:
        self.book = book
        self.project = project
        self.known_at = known_at
        self.new_id = new_id
        self.slots: dict[str, None] = {}
        self.applied: list[_Applied] = []

    def apply(self, prepared: _Prepared) -> Decision:
        book, candidate = self.book, prepared.candidate
        record = prepared.incoming.record
        assert record is not None
        project = normalize.name(self.project)
        primary = normalize.name(candidate.subject)
        aliases = [normalize.name(a) for a in candidate.subject_aliases]
        predicate = normalize.name(candidate.predicate)
        scope = normalize.scope(candidate.scope)
        value = _value_of(candidate)
        idea = candidate.modality in IDEA_MODALITIES
        layer = ClaimLayer.OVERRIDE if candidate.temporal_kind is TemporalKind.OVERRIDE else ClaimLayer.BASE

        held: str | None = None
        subject = identity.resolve_subject(book, project, primary, aliases, scope)
        if subject is None:
            subject, held = primary, rules.AMBIGUOUS_SUBJECT
        elif (
            not scope
            and not idea
            and identity.context_is_ambiguous(book, project, subject, predicate, value, self.known_at)
        ):
            held = rules.AMBIGUOUS_CONTEXT
        slot = normalize.slot_key(self.project, subject, predicate, scope)
        pre = book.project(slot, self.known_at)
        same = [
            p for p in pre.profiles.values() if p.polarity is candidate.polarity and p.value == value and p.idea == idea
        ]

        assertion = _assertion(prepared, record.id, self.new_id())
        parents = {
            book.owner[a.id]
            for a in book.assertions.values()
            if a.evidence_id == record.derived_from_id and a.id in book.owner
        }
        lineage = _newest([p for p in same if p.id in parents and p.id not in book.held])
        target: Profile | None
        if record.is_ebrain_echo:
            known = [p for p in same if p.id not in book.held]
            target = lineage or _newest([p for p in known if p.id not in pre.retracted]) or _newest(known)
            if target is None or held:
                return _rejected(prepared.index, "ECHO_WITHOUT_ORIGIN")
        elif held:
            target = _newest([p for p in same if p.id in book.held and book.held[p.id] == held])
        elif lineage is not None:
            target = lineage
        else:
            target = _episode(candidate, layer, [p for p in same if p.id not in book.held], pre)

        book.add_assertion(assertion)
        if target is None:
            claim = ClaimRecord(
                id=self.new_id(),
                project=self.project,
                subject_norm=subject,
                subject_label=candidate.subject,
                predicate=predicate,
                scope=scope,
                slot_key=slot,
                value=candidate.value if candidate.polarity is Polarity.POSITIVE else f"not {candidate.value}",
                layer=layer,
            )
            book.add_claim(claim)
            claim_id = claim.id
            if held:
                book.held[claim_id] = held
        else:
            claim_id = target.id
        member = Member(assertion, record, book.seq)
        independent = member.counted and member.root not in book.profile(claim_id).roots
        book.add_support(claim_id, assertion.id, SupportRole.SUPPORTS, independent)
        self.slots[slot] = None
        _split_episodes(book, slot, self.known_at, self.new_id)
        claim_id = book.owner[assertion.id]

        post = book.project(slot, self.known_at)
        action, code = _classify(book, claim_id, pre, post, candidate, independent)
        affected = tuple(
            i for i, row in post.rows.items() if i != claim_id and i in pre.rows and pre.rows[i].shape != row.shape
        )
        if not held and post.rows[claim_id].status is ClaimStatus.ACCEPTED:
            self._resolve_held(project, {primary, subject, *aliases}, predicate, value, subject, scope)
        self.applied.append(_Applied(prepared.index, claim_id, assertion, candidate))
        return Decision(prepared.index, action, code, rules.explain(code), claim_id, affected)

    def _resolve_held(
        self, project: str, names: set[str], predicate: str, value: str, subject: str, scope: normalize.Scope
    ) -> None:
        for claim_id, code in list(self.book.held.items()):
            claim = self.book.claims[claim_id]
            if (
                code in rules.HELD_CODES
                and not claim.forgotten_at
                and claim_id not in self.book.new_claims
                and normalize.name(claim.project) == project
                and claim.predicate == predicate
                and claim.subject_norm in names
                and (scope or claim.subject_norm != subject)
                and self.book.profile(claim_id).value == value
            ):
                self.book.held[claim_id] = rules.AMBIGUITY_RESOLVED
                self.slots[claim.slot_key] = None

    def link_dependencies(self) -> set[int]:
        """Records evidence-backed DEPENDS_ON edges (BR-017). Returns candidates with an unknown target."""
        book, unresolved = self.book, set()
        for item in self.applied:
            claim_id = book.owner[item.assertion.id]
            if not item.candidate.depends_on or claim_id in book.held:
                continue
            member = book.member(item.assertion.id)
            assert member is not None
            profile = book.profile(claim_id)
            # A weaker source may not add premises to stronger knowledge, which would let it degrade it.
            if member.echo or member.level < min(profile.level, 1):
                continue
            for ref in item.candidate.depends_on:
                at = item.candidate.valid_from or self.known_at
                target = identity.dependency_target(book, self.project, ref, at, self.known_at)
                if target is None or book.claims[target].slot_key == book.claims[claim_id].slot_key:
                    unresolved.add(item.index)
                    continue
                mine = [r for r in book.active_dependencies() if r.from_claim_id == claim_id]
                for edge in mine:
                    if book.claims[edge.to_claim_id].forgotten_at:
                        book.end_relation(edge.id, book.seq)  # restated on new evidence
                if not any(r.to_claim_id == target for r in mine):
                    book.add_relation(
                        RelationRecord(
                            self.new_id(), claim_id, target, RelationType.DEPENDS_ON, item.assertion.id, book.seq
                        )
                    )
                    self.slots[book.claims[claim_id].slot_key] = None
        return unresolved


def _finish_decision(decision: Decision, outcome: Outcome, unresolved: set[int], known_at: datetime) -> Decision:
    rows = outcome.rows.get(decision.claim_id, []) if decision.claim_id else []
    current = [r for r in rows if intervals.span(r.valid_from, r.valid_to)[1] > known_at]
    if any(r.status is ClaimStatus.NEEDS_REVIEW for r in current):
        code = rules.REEVAL_STILL_NEEDS_REVIEW
        decision = replace(decision, reason_code=code, explanation=rules.explain(code))
    if decision.candidate_index in unresolved:
        note = "A declared dependency was not found, so it is not tracked."
        decision = replace(decision, explanation=f"{decision.explanation} {note}")
    return decision


def submit(
    state: WorkspaceState,
    submission: Submission,
    *,
    known_at: datetime,
    new_id: Callable[[], UUID],
    fingerprint_key: bytes,
) -> ChangeSet:
    if known_at.tzinfo is None:
        raise ValueError("known_at needs a timezone")
    if not fingerprint_key:
        raise ValueError("a fingerprint key is required")
    book = Book(state, state.revision + 1)
    matcher = exclusions.Matcher(state.exclusions, fingerprint_key)
    notices: list[Notice] = []

    given = submission.session
    external = screening.redact(given.external_session_id)
    project = screening.redact(given.project)
    title = screening.redact(given.title) if given.title else None
    author = screening.redact(given.author_label) if given.author_label else None
    if any(r is not None and r.count for r in (external, project, title, author)):
        notices.append(Notice("SECRET_REDACTED"))

    if matcher.session(given.agent_kind.value, external.text):
        blocked = [Notice("FORGOTTEN_EXCLUDED", e.ref) for e in submission.evidence]
        return ChangeSet(
            decisions=tuple(_rejected(i, "FORGOTTEN_EXCLUDED") for i in range(len(submission.candidates))),
            notices=tuple(
                [*notices, *blocked]
                + [Notice("FORGOTTEN_EXCLUDED", c.evidence_ref, i) for i, c in enumerate(submission.candidates)]
            ),
        )

    session = next(
        (
            s
            for s in state.sessions
            if not s.forgotten_at and (s.agent_kind, s.external_session_id) == (given.agent_kind, external.text)
        ),
        None,
    )
    is_new_session = session is None
    if session is None:
        keep_title = title is not None and not matcher.text(title.text)
        session = SessionRecord(
            id=new_id(),
            agent_kind=given.agent_kind,
            agent_label=given.agent_label,
            external_session_id=external.text,
            title=title.text if title is not None and keep_title else None,
            project=project.text,
            author_label=author.text if author else None,
            independence_root_id=new_id(),
            submitted_at=known_at,
        )

    screened = evidence.screen(
        book,
        submission,
        matcher,
        session_id=session.id,
        session_root=session.independence_root_id,
        known_at=known_at,
        new_id=new_id,
    )
    secrets = [s for item in screened.values() for s in item.redaction.secrets]
    for item in screened.values():
        ref = item.input.ref
        if item.record is None:
            notices.append(Notice("FORGOTTEN_EXCLUDED", ref))
            continue
        if item.redaction.count:
            notices.append(Notice("SECRET_REDACTED", ref))
        if item.record.injection_flagged:
            notices.append(Notice("INJECTION_BLOCKED", ref))

    decisions: dict[int, Decision] = {}
    prepared: list[_Prepared] = []
    for index, candidate in enumerate(submission.candidates):
        result = _prepare(index, candidate, screened[candidate.evidence_ref], matcher, secrets)
        if isinstance(result, _Prepared):
            prepared.append(result)
        else:
            decisions[index] = result[0]
            notices += result[1]

    # Resent evidence is reused only when everything said about it is already known; evidence is never edited.
    repeats: dict[int, AssertionRecord] = {}
    for entry in prepared:
        known = _already_recorded(book, entry)
        if known is not None:
            repeats[entry.index] = known
    reused = {
        ref: item
        for ref, item in screened.items()
        if item.duplicate_of is not None
        and all(p.index in repeats for p in prepared if p.candidate.evidence_ref == ref)
    }
    for ref in reused:
        notices.append(Notice("DUPLICATE", ref))
    stored = [i.record for ref, i in screened.items() if i.record is not None and ref not in reused]
    if stored and is_new_session:
        book.add_session(session)
    for record in stored:
        book.add_evidence(record)

    resolver = _Resolver(book, project.text, known_at, new_id)
    # Parents are applied before the text derived from them.
    order = {ref: position for position, ref in enumerate(screened)}
    for entry in sorted(prepared, key=lambda p: (order[p.candidate.evidence_ref], p.index)):
        known = repeats.get(entry.index)
        if known is not None:
            notices.append(Notice("DUPLICATE", entry.candidate.evidence_ref, entry.index))
            decisions[entry.index] = Decision(
                entry.index,
                ResolutionAction.CORROBORATE,
                "ALREADY_RECORDED",
                rules.explain("ALREADY_RECORDED"),
                book.owner.get(known.id),
            )
            continue
        decisions[entry.index] = resolver.apply(entry)
    unresolved = resolver.link_dependencies()

    ordered = [decisions[i] for i in sorted(decisions)]
    if not stored and not book.new_assertions:
        return ChangeSet(decisions=tuple(ordered), notices=tuple(notices))
    outcome = finalize(
        book,
        Book(state, state.revision + 1),
        resolver.slots,
        known_at=known_at,
        new_id=new_id,
        event_type=EventType.ASSERTION_ADDED,
        payload={
            "evidence_ids": [str(e.id) for e in stored],
            "assertion_ids": [str(i) for i in book.new_assertions],
            "decisions": [[d.candidate_index, d.action.value, d.reason_code] for d in ordered],
            "flagged_evidence_ids": [str(e.id) for e in stored if e.injection_flagged],
        },
        session_id=session.id,
    )
    final = [_finish_decision(d, outcome, unresolved, known_at) for d in ordered]
    if submission.dry_run:
        return ChangeSet(decisions=(*final, *outcome.changes.decisions), notices=tuple(notices))
    return replace(outcome.changes, decisions=(*final, *outcome.changes.decisions), notices=tuple(notices))
