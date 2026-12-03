"""Screening of incoming evidence: secrets, forgotten content, injection, trust and independence."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import EvidenceRecord
from ebrain.contracts.submission import EvidenceInput, Submission
from ebrain.contracts.vocabulary import TrustClass

from . import exclusions, normalize, rules, screening
from .book import Book


@dataclass
class Incoming:
    input: EvidenceInput
    redaction: screening.Redaction
    record: EvidenceRecord | None  # None when it matches forgotten content and is not stored
    duplicate_of: EvidenceRecord | None = None


def _parents_first(submission: Submission) -> list[EvidenceInput]:
    by_ref = {item.ref: item for item in submission.evidence}
    ordered: dict[str, EvidenceInput] = {}

    def visit(item: EvidenceInput, seen: set[str]) -> None:
        if item.ref in ordered or item.ref in seen:
            return
        parent = by_ref.get(item.derived_from_evidence_id or "")
        if parent is not None:
            visit(parent, seen | {item.ref})
        ordered[item.ref] = item

    for item in submission.evidence:
        visit(item, set())
    return list(ordered.values())


def _lowest(*classes: TrustClass) -> TrustClass:
    return min(classes, key=lambda c: rules.TRUST_LEVEL[c])


def _phrase(content: str) -> str:
    return " ".join(normalize.words(content))


def _same_source(
    book: Book, session_id: UUID, origin_ref: str | None, phrase: str, phrases: dict[UUID, str]
) -> tuple[EvidenceRecord | None, bool]:
    """Evidence of another session that this one re-reads (same origin) or repeats verbatim."""
    others = sorted(
        (e for e in book.evidence.values() if not e.forgotten_at and e.session_id != session_id),
        key=lambda e: (e.observed_at, str(e.id)),
    )
    if origin_ref is not None:
        wanted = normalize.text(origin_ref)
        for other in others:
            if other.origin_ref is not None and normalize.text(other.origin_ref) == wanted:
                return other, False
    if len(phrase) >= rules.COPY_MIN_CHARS:
        padded = f" {phrase} "
        for other in others:
            if other.id not in phrases:
                phrases[other.id] = _phrase(other.content)
            earlier = phrases[other.id]
            if len(earlier) >= rules.COPY_MIN_CHARS and not other.injection_flagged and f" {earlier} " in padded:
                return other, True
    return None, False


def screen(
    book: Book,
    submission: Submission,
    matcher: exclusions.Matcher,
    *,
    session_id: UUID,
    session_root: UUID,
    known_at: datetime,
    new_id: Callable[[], UUID],
) -> dict[str, Incoming]:
    screened: dict[str, Incoming] = {}
    phrases: dict[UUID, str] = {}
    for item in _parents_first(submission):
        redaction = screening.redact(item.content)
        label = screening.redact(item.source_label).text
        origin = screening.redact(item.origin_ref).text if item.origin_ref else None

        parent: EvidenceRecord | None = None
        parent_gone = unknown_parent = False
        reference = item.derived_from_evidence_id
        if reference:
            if reference in screened:
                parent = screened[reference].record
                parent_gone = parent is None
            else:
                try:
                    parent = book.evidence.get(UUID(reference))
                except ValueError:
                    parent = None
                parent_gone = parent is not None and parent.forgotten_at is not None
                unknown_parent = parent is None
        if parent_gone or matcher.origin(origin) or matcher.text(redaction.text) or matcher.text(label):
            screened[item.ref] = Incoming(item, redaction, None)
            continue

        flagged = (
            screening.looks_like_injection(item.content)
            or screening.looks_like_injection(item.source_label)
            or (parent is not None and parent.injection_flagged)
        )
        trust = rules.SOURCE_TRUST[item.source_kind]
        if item.declared_trust is not None:
            trust = _lowest(trust, item.declared_trust)
        if parent is not None:
            trust = _lowest(trust, parent.trust_class)
        if unknown_parent or flagged:
            trust = TrustClass.UNVERIFIED
        echo = item.is_ebrain_echo or (parent is not None and parent.is_ebrain_echo)

        derived_from = parent.id if parent else None
        root = parent.independence_root_id if parent else session_root
        if parent is None and not echo:
            other, verbatim = _same_source(book, session_id, origin, _phrase(redaction.text), phrases)
            if other is not None:
                root = other.independence_root_id
                if verbatim and rules.TRUST_LEVEL[trust] <= rules.TRUST_LEVEL[other.trust_class]:
                    derived_from = other.id

        digest = exclusions.content_hash(redaction.text)
        duplicate = next(
            (
                e
                for e in book.evidence.values()
                if e.session_id == session_id
                and not e.forgotten_at
                and (e.content_hash, e.source_kind, e.origin_ref, e.is_ebrain_echo, e.trust_class)
                == (digest, item.source_kind, origin, echo, trust)
            ),
            None,
        )
        record = EvidenceRecord(
            id=new_id(),
            session_id=session_id,
            source_kind=item.source_kind,
            source_label=label,
            trust_class=trust,
            content=redaction.text,
            content_hash=digest,
            origin_ref=origin,
            derived_from_id=derived_from,
            independence_root_id=root,
            observed_at=known_at,
            is_ebrain_echo=echo,
            injection_flagged=flagged,
            redaction_count=redaction.count,
        )
        screened[item.ref] = Incoming(item, redaction, record, duplicate)
    return screened
