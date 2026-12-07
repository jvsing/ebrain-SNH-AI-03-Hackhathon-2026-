"""What an agent, the web form or the demo loader submits (D-61, BR-047).

The agent extracts; E-BRAIN validates and decides. Everything here is untrusted input.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .vocabulary import AgentKind, ChangeHint, Modality, Polarity, SourceKind, TemporalKind, TrustClass

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ValueText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
LocalRef = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,40}$")]

MAX_EVIDENCE = 20
MAX_CANDIDATES = 50
MAX_CONTENT = 20_000


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SessionInput(Strict):
    agent_kind: AgentKind
    agent_label: Annotated[str, StringConstraints(min_length=1, max_length=60)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    external_session_id: ShortText = Field(description="Stable per conversation. Reuse it to add to the same session.")
    title: ShortText | None = None
    project: ShortText = "general"
    author_label: ShortText | None = Field(default=None, description="Who authored the content, if not the submitter.")


class EvidenceInput(Strict):
    ref: LocalRef = Field(description="Local name used by candidates in this submission.")
    source_kind: SourceKind
    source_label: ShortText
    content: Annotated[str, StringConstraints(min_length=1, max_length=MAX_CONTENT)]
    origin_ref: ShortText | None = Field(default=None, description="File path, commit, URL or similar.")
    declared_trust: TrustClass | None = Field(default=None, description="May only lower the rule-set trust.")
    is_ebrain_echo: bool = Field(default=False, description="Text that came from E-BRAIN itself; never corroborates.")
    derived_from_evidence_id: str | None = None


class SlotRef(Strict):
    """Names another memory slot, used for evidence-backed dependencies (BR-017)."""

    subject: ShortText
    predicate: ShortText
    scope: dict[ShortText, ShortText] = Field(default_factory=dict, max_length=8)


class CandidateClaim(Strict):
    subject: ShortText
    subject_aliases: list[ShortText] = Field(default_factory=list, max_length=8)
    predicate: ShortText
    value: ValueText
    scope: dict[ShortText, ShortText] = Field(
        default_factory=dict, max_length=8, description="For example environment, component or repository."
    )
    evidence_ref: LocalRef
    excerpt: Annotated[str, StringConstraints(min_length=1, max_length=2000)] = Field(
        description="Exact quote from that evidence item; otherwise the candidate is rejected."
    )
    polarity: Polarity = Polarity.POSITIVE
    modality: Modality = Modality.STATEMENT
    temporal_kind: TemporalKind = TemporalKind.BASE
    valid_from: datetime | None = Field(default=None, description="Unknown stays blank (BR-015).")
    valid_to: datetime | None = None
    change_hint: ChangeHint | None = None
    depends_on: list[SlotRef] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def _ranges(self) -> "CandidateClaim":
        for stamp in (self.valid_from, self.valid_to):
            if stamp is not None and stamp.tzinfo is None:
                raise ValueError("timestamps need a timezone")
        if self.valid_from and self.valid_to and self.valid_to <= self.valid_from:
            raise ValueError("valid_to must be after valid_from")
        if self.temporal_kind is TemporalKind.OVERRIDE and not (self.valid_from and self.valid_to):
            raise ValueError("an override needs a bounded valid range")
        return self


class Submission(Strict):
    session: SessionInput
    evidence: list[EvidenceInput] = Field(min_length=1, max_length=MAX_EVIDENCE)
    candidates: list[CandidateClaim] = Field(default_factory=list, max_length=MAX_CANDIDATES)
    idempotency_key: Annotated[str, StringConstraints(min_length=8, max_length=100)]
    dry_run: bool = Field(default=False, description="Preview decisions; nothing is stored.")

    @model_validator(mode="after")
    def _refs(self) -> "Submission":
        refs = [e.ref for e in self.evidence]
        if len(refs) != len(set(refs)):
            raise ValueError("evidence refs must be unique")
        unknown = {c.evidence_ref for c in self.candidates} - set(refs)
        if unknown:
            raise ValueError(f"candidates cite unknown evidence refs: {sorted(unknown)}")
        return self
