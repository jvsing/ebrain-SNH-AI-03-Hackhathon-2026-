"""Page logic without Streamlit: labels, clocks, deep links and the Add Memory form."""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from urllib.parse import parse_qs, urlparse
from uuid import UUID

from pydantic import ValidationError

from ebrain.contracts.submission import MAX_CONTENT, CandidateClaim, EvidenceInput, SessionInput, SlotRef, Submission
from ebrain.contracts.views import MemorySummary
from ebrain.contracts.vocabulary import (
    AgentKind,
    ChangeHint,
    ClaimStatus,
    Confidence,
    Modality,
    Polarity,
    ResolutionAction,
    SourceKind,
    TemporalKind,
    TrustClass,
)

IST = timezone(timedelta(hours=5, minutes=30), "IST")
MAX_QUOTE = 2000
EVIDENCE_REF = "source"

STATUS_LABELS: dict[ClaimStatus, str] = {
    ClaimStatus.ACCEPTED: "● Accepted",
    ClaimStatus.PROPOSAL: "◇ Proposal",
    ClaimStatus.REJECTED: "⊘ Rejected",
    ClaimStatus.QUARANTINED: "▢ Quarantined",
    ClaimStatus.DISPUTED: "◐ Disputed",
    ClaimStatus.NEEDS_REVIEW: "◌ Needs review",
    ClaimStatus.HISTORICAL: "◷ Historical",
    ClaimStatus.RETRACTED: "⊗ Retracted",
}

CONFIDENCE_LABELS: dict[Confidence, str] = {
    Confidence.HIGH: "Confidence: High",
    Confidence.MEDIUM: "Confidence: Medium",
    Confidence.LOW: "Confidence: Low",
    Confidence.UNKNOWN: "Confidence: Unknown",
}

ACTION_LABELS: dict[ResolutionAction, str] = {
    ResolutionAction.ACCEPT: "● Accept",
    ResolutionAction.REPLACE: "↻ Replace",
    ResolutionAction.MODIFY: "✎ Modify",
    ResolutionAction.COEXIST: "‖ Coexist",
    ResolutionAction.CORROBORATE: "＋ Corroborate",
    ResolutionAction.REJECT: "⊘ Reject",
    ResolutionAction.QUARANTINE: "▢ Quarantine",
    ResolutionAction.DISPUTE: "◐ Dispute",
}

SOURCE_LABELS: dict[SourceKind, str] = {
    SourceKind.DOCUMENT: "Authoritative document or record",
    SourceKind.LOG: "Deployment, test or system log",
    SourceKind.USER_STATEMENT: "My own statement",
    SourceKind.AGENT_OBSERVATION: "Agent observation",
    SourceKind.TOOL_OUTPUT: "Tool output",
    SourceKind.CHAT_SUMMARY: "Chat summary",
}


def words(value: str) -> str:
    """An enum value as words: NEEDS_REVIEW -> Needs review."""
    return value.replace("_", " ").capitalize()


def is_current_truth(memory: MemorySummary) -> bool:
    return memory.status is ClaimStatus.ACCEPTED and not memory.stale and memory.in_effect


def status_label(status: ClaimStatus, stale: bool = False, historical: bool = False, in_effect: bool = True) -> str:
    """Glyph and words (NFR-011). Only an accepted, fresh memory in effect today is called current."""
    if status is ClaimStatus.ACCEPTED:
        if stale:
            return "◌ Stale · Needs review (not current truth)"
        if not in_effect:
            return "◌ Accepted · not in effect now (not current truth)"
        return "● Accepted at the selected times" if historical else "● Accepted · current"
    label = STATUS_LABELS[status]
    return f"{label} · stale" if stale else label


def fmt_time(stamp: datetime | None, unknown: str = "Unknown") -> str:
    if stamp is None:
        return unknown
    if stamp.tzinfo is None:
        return stamp.strftime("%d %b %Y, %H:%M (timezone not given)")
    return stamp.astimezone(IST).strftime("%d %b %Y, %H:%M IST")


def fmt_range(start: datetime | None, end: datetime | None) -> str:
    return f"{fmt_time(start)} → {fmt_time(end, 'no end recorded')}"


def fmt_scope(scope: Mapping[str, str]) -> str:
    return ", ".join(f"{k}={val}" for k, val in sorted(scope.items())) or "none"


def clock(day: date | None, at: time | None) -> datetime | None:
    """A date without a time means 00:00 in the displayed timezone (D-15). No date means current."""
    if day is None:
        return None
    return datetime.combine(day, at or time(0, 0), tzinfo=IST)


# deep links -------------------------------------------------------------------------------------------------

TargetKind = Literal["snapshot", "memory"]
TARGET_KINDS: tuple[TargetKind, ...] = ("snapshot", "memory")


@dataclass(frozen=True)
class Target:
    kind: TargetKind
    id: UUID


def parse_uuid(raw: str) -> UUID | None:
    text = raw.strip().lower()
    try:
        value = UUID(text)
    except ValueError:
        return None
    return value if str(value) == text else None


def has_target(params: Mapping[str, str]) -> bool:
    return any(kind in params for kind in TARGET_KINDS)


def target_from(params: Mapping[str, str]) -> Target | None:
    for kind in TARGET_KINDS:
        if kind in params:
            value = parse_uuid(params[kind])
            return Target(kind, value) if value else None
    return None


def parse_link(raw: str) -> Target | None:
    """Takes only the record ID out of a pasted link. The pasted address itself is never opened."""
    try:
        query = parse_qs(urlparse(raw.strip()).query)
    except ValueError:
        return None
    return target_from({k: values[-1] for k, values in query.items()})


# Add Memory -------------------------------------------------------------------------------------------------


@dataclass
class ClaimDraft:
    subject: str = ""
    aliases: str = ""
    predicate: str = ""
    value: str = ""
    scope: str = ""
    excerpt: str = ""
    polarity: Polarity = Polarity.POSITIVE
    modality: Modality = Modality.STATEMENT
    temporal_kind: TemporalKind = TemporalKind.BASE
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    change_hint: ChangeHint | None = None
    depends_on: str = ""


@dataclass
class Draft:
    project: str = "general"
    title: str = ""
    author: str = ""
    source_kind: SourceKind = SourceKind.USER_STATEMENT
    source_label: str = ""
    origin_ref: str = ""
    content: str = ""
    unverified: bool = False
    echo: bool = False
    claims: list[ClaimDraft] = field(default_factory=list)


def parse_scope(text: str, separator: str = "\n") -> dict[str, str]:
    scope: dict[str, str] = {}
    for line in text.split(separator):
        if not line.strip():
            continue
        key, found, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not found or not key or not value:
            raise ValueError("write each scope entry as key=value")
        if key in scope:
            raise ValueError("a scope key appears twice")
        scope[key] = value
    return scope


PROJECT_CHOICE = "project:"


def with_scope_entry(text: str, entry: str) -> str:
    """The scope box after choosing `key=value`: it replaces an entry for the same key and keeps the others."""
    key = entry.partition("=")[0].strip()
    kept = [line for line in text.splitlines() if line.strip() and line.partition("=")[0].strip() != key]
    return "\n".join([*kept, entry])


def parse_dependencies(text: str) -> list[SlotRef]:
    found = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) not in {2, 3} or not parts[0] or not parts[1]:
            raise ValueError("write each dependency as: subject | predicate | key=value; key=value")
        scope = parse_scope(parts[2], ";") if len(parts) == 3 else {}
        found.append(SlotRef(subject=parts[0], predicate=parts[1], scope=scope))
    return found


def _messages(prefix: str, error: Exception) -> list[str]:
    """Field names and rules only; the submitted text is never echoed back in an error."""
    if not isinstance(error, ValidationError):
        return [f"{prefix}: {error}"]
    found = []
    for item in error.errors(include_url=False, include_input=False):
        where = " ".join(words(str(part)) for part in item["loc"] if isinstance(part, str))
        message = item["msg"].removeprefix("Value error, ")
        found.append(f"{prefix}{' · ' + where if where else ''}: {message}")
    return found


def _claim(number: int, claim: ClaimDraft, content: str) -> tuple[CandidateClaim | None, list[str]]:
    name = f"Claim {number}"
    missing = [
        label
        for label, text in (("subject", claim.subject), ("predicate", claim.predicate), ("value", claim.value))
        if not text.strip()
    ]
    if missing:
        return None, [f"{name}: enter the {', '.join(missing)}."]
    excerpt = claim.excerpt if claim.excerpt.strip() else content
    if len(excerpt) > MAX_QUOTE:
        return None, [f"{name}: quote the part of the source text that supports it (up to {MAX_QUOTE} characters)."]
    if excerpt not in content:
        return None, [f"{name}: the quote must appear exactly in the source text."]
    try:
        return (
            CandidateClaim(
                subject=claim.subject,
                subject_aliases=[a.strip() for a in claim.aliases.split(",") if a.strip()],
                predicate=claim.predicate,
                value=claim.value,
                scope=parse_scope(claim.scope),
                evidence_ref=EVIDENCE_REF,
                excerpt=excerpt,
                polarity=claim.polarity,
                modality=claim.modality,
                temporal_kind=claim.temporal_kind,
                valid_from=claim.valid_from,
                valid_to=claim.valid_to,
                change_hint=claim.change_hint,
                depends_on=parse_dependencies(claim.depends_on),
            ),
            [],
        )
    except ValueError as error:
        return None, _messages(name, error)


def build_submission(draft: Draft, nonce: str, key: str, dry_run: bool) -> tuple[Submission | None, list[str]]:
    errors: list[str] = []
    if not draft.source_label.strip():
        errors.append("Source: name the source.")
    if not draft.content.strip():
        errors.append("Source: enter the source text.")
    if len(draft.content) > MAX_CONTENT:
        errors.append(f"Source: the text is longer than {MAX_CONTENT} characters.")
    if errors:
        return None, errors

    session: SessionInput | None = None
    try:
        session = SessionInput(
            agent_kind=AgentKind.WEB,
            external_session_id=f"web-{nonce}",
            title=draft.title.strip() or None,
            project=draft.project.strip() or "general",
            author_label=draft.author.strip() or None,
        )
    except ValidationError as error:
        errors += _messages("Session", error)

    evidence: EvidenceInput | None = None
    try:
        evidence = EvidenceInput(
            ref=EVIDENCE_REF,
            source_kind=draft.source_kind,
            source_label=draft.source_label,
            content=draft.content,
            origin_ref=draft.origin_ref.strip() or None,
            declared_trust=TrustClass.UNVERIFIED if draft.unverified else None,
            is_ebrain_echo=draft.echo,
        )
    except ValidationError as error:
        errors += _messages("Source", error)

    candidates = []
    for number, claim in enumerate(draft.claims, start=1):
        candidate, found = _claim(number, claim, draft.content)
        errors += found
        if candidate:
            candidates.append(candidate)
    if errors or session is None or evidence is None:
        return None, errors
    try:
        return (
            Submission(
                session=session, evidence=[evidence], candidates=candidates, idempotency_key=key, dry_run=dry_run
            ),
            [],
        )
    except ValidationError as error:
        return None, _messages("Submission", error)


def fingerprint(submission: Submission) -> str:
    """Identifies the content of a draft, independent of keys and of preview or save."""
    data = submission.model_dump(mode="json", exclude={"idempotency_key", "dry_run"})
    data["session"].pop("external_session_id")
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def save_key(nonce: str, content_fingerprint: str) -> str:
    """The same draft saved again sends the same key, so a lost answer cannot store it twice."""
    return f"web-{nonce}-{content_fingerprint[:32]}"
