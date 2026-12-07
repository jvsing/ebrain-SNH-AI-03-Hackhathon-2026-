"""API response and request models of the deadline MVP. All data is scoped to the caller's own workspace."""

import base64
import json
from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from .submission import MAX_CANDIDATES, MAX_CONTENT, CandidateClaim, ShortText, ValueText
from .vocabulary import (
    AgentKind,
    ClaimLayer,
    ClaimStatus,
    Confidence,
    EvidenceRole,
    ForgetTargetKind,
    RelationType,
    ResolutionAction,
    SourceKind,
    SupportRole,
    TrustClass,
)


class View(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Problem(View):
    """Every non-2xx response, as application/problem+json. Safe text only."""

    type: str
    title: str
    status: int
    code: str
    request_id: str


class Health(View):
    status: Literal["ok"]
    version: str


class Readiness(View):
    sign_in: Literal["ok", "not_configured"]
    database: Literal["ok", "unavailable", "not_configured", "over_privileged"]
    schema_baseline: str | None
    storage: Literal["ok", "paused", "warning", "full", "unavailable"] | None = None


class NoticeView(View):
    version: str
    text: str


def is_publishable_key(key: str) -> bool:
    """True only for a key that is meant to be public: a publishable key or the legacy anon key."""
    if key.startswith("sb_publishable_"):
        return True
    parts = key.split(".")
    if len(parts) != 3:
        return False
    try:
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except ValueError:
        return False
    return isinstance(payload, dict) and payload.get("role") == "anon"


class Features(View):
    remote_mcp: bool
    import_: bool = Field(default=False, alias="import")
    verified_tools: list[str] = Field(
        default_factory=list, description="Tools the operator has tested against this server."
    )


class ClientConfig(View):
    """What the command-line tool needs to start its own sign-in (D-62). Public values only."""

    supabase_url: str = Field(description="Address of the authentication project.")
    publishable_key: str = Field(description="The publishable or legacy anon key. A privileged key is never returned.")
    features: Features | None = None
    mcp_url: str | None = None

    @field_validator("supabase_url")
    @classmethod
    def _plain_address(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme not in ("https", "http") or not parts.hostname or "@" in parts.netloc:
            raise ValueError("not a plain web address")
        if parts.query or parts.fragment:
            raise ValueError("not a plain web address")
        return value

    @field_validator("publishable_key")
    @classmethod
    def _public_key(cls, value: str) -> str:
        if not is_publishable_key(value):
            raise ValueError("not a publishable key")
        return value


class AcknowledgeNotice(View):
    version: str


class Me(View):
    user_id: UUID
    github_login: str
    notice_acknowledged: bool
    workspace_id: UUID | None = Field(description="Null until the current notice is acknowledged.")


class SessionView(View):
    me: Me
    csrf_token: str
    expires_at: datetime
    idle_expires_at: datetime


class LogoutResult(View):
    confirmed: bool


class AgentStatus(View):
    agent_kind: Literal[AgentKind.CLAUDE_CODE, AgentKind.CODEX]
    session_count: int
    last_received_at: datetime | None


class AgentStatusList(View):
    items: list[AgentStatus]
    server_time: datetime


class PlatformCommands(View):
    windows: list[str]
    unix: list[str]


class ManualInstall(View):
    windows: str
    unix: str


class SetupInfo(View):
    server: str
    windows_command: str
    unix_command: str
    restore_windows_command: str
    restore_unix_command: str
    restore_periods: list[int]
    restore_min: int
    restore_max: int
    restore_prompt: str
    demo_save_prompt: str
    demo_ask_prompt: str
    manage_commands: PlatformCommands
    disconnect_commands: PlatformCommands
    manual_install: ManualInstall
    package_path: str
    package_file: str


class DecisionView(View):
    candidate_index: int | None
    action: ResolutionAction
    reason_code: str
    explanation: str
    memory_id: UUID | None = None
    affected_memory_ids: list[UUID] = Field(default_factory=list)


class SubmissionNotice(View):
    code: str
    evidence_ref: str | None = None
    candidate_index: int | None = None


class SubmissionResult(View):
    session_id: UUID | None = Field(description="Null for a dry run.")
    dry_run: bool
    revision: int
    decisions: list[DecisionView]
    notices: list[SubmissionNotice]


class MemorySummary(View):
    memory_id: UUID
    project: str
    subject: str
    predicate: str
    value: str
    scope: dict[str, str]
    layer: ClaimLayer
    status: ClaimStatus
    confidence: Confidence
    stale: bool
    reason_code: str
    explanation: str
    valid_from: datetime | None
    valid_to: datetime | None
    in_effect: bool = Field(
        default=True,
        description="False when a record shown as of now is not what applies now: it starts later, ended, or a "
        "temporary override applies. Such a record is not current truth, whatever its status.",
    )


class Origin(View):
    """Where a memory last got its support, so that a list can say what a value is about."""

    quote: str
    session_id: UUID
    session_title: str | None
    agent_kind: AgentKind
    observed_at: datetime


class MemoryList(View):
    items: list[MemorySummary]
    origins: dict[str, Origin] = Field(default_factory=dict, description="Keyed by memory ID.")
    valid_at: datetime
    known_at: datetime
    revision: int


class MemoryVersionView(View):
    status: ClaimStatus
    confidence: Confidence
    valid_from: datetime | None
    valid_to: datetime | None
    known_from: datetime
    known_to: datetime | None
    reason_code: str
    explanation: str


class EvidenceView(View):
    evidence_id: UUID
    session_id: UUID
    agent_kind: AgentKind
    agent_label: str | None = None
    source_kind: SourceKind
    source_label: str
    trust_class: TrustClass
    author_label: str | None
    origin_ref: str | None
    observed_at: datetime
    excerpt: str
    role: SupportRole
    independent: bool
    is_ebrain_echo: bool


class RelationView(View):
    type: RelationType
    direction: Literal["OUT", "IN"]
    memory_id: UUID
    label: str
    status: ClaimStatus


class MemoryDetail(View):
    memory: MemorySummary
    versions: list[MemoryVersionView]
    evidence: list[EvidenceView]
    relations: list[RelationView]


class SessionSummary(View):
    session_id: UUID
    agent_kind: AgentKind
    agent_label: str | None = None
    title: str | None
    project: str
    author_label: str | None
    submitted_at: datetime
    evidence_count: int
    highlights: list[str] = Field(default_factory=list, description="Up to three memories this session supports.")
    memory_count: int = 0
    preview: str | None = Field(default=None, description="Start of the first evidence item.")


class SessionList(View):
    items: list[SessionSummary]


class ConnectionView(View):
    id: UUID
    label: str
    created_at: datetime
    last_used_at: datetime | None
    last_write_at: datetime | None
    state: Literal["connected", "working", "reconnect", "disconnected"]


class ConnectionList(View):
    items: list[ConnectionView]


class SessionEvidence(View):
    evidence_id: UUID
    source_kind: SourceKind
    source_label: str
    trust_class: TrustClass
    content: str
    observed_at: datetime
    injection_flagged: bool
    redaction_count: int


class SessionDetail(View):
    session: SessionSummary
    evidence: list[SessionEvidence]


class AskRequest(View):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    project: str | None = None
    scope: dict[ShortText, ShortText] = Field(
        default_factory=dict,
        max_length=8,
        description="Answer only from records whose scope holds every one of these entries.",
    )
    valid_at: datetime | None = None
    known_at: datetime | None = None


class AskResult(View):
    question: str
    answers: list[MemorySummary] = Field(description="Statuses are always shown; only ACCEPTED is current truth.")
    needs_context: list[str] = Field(
        default_factory=list, description="Projects or scopes the caller must choose from."
    )
    unknown: bool
    snapshot_id: UUID | None
    evidence_path: str | None = Field(description="Web path that opens the stored evidence snapshot.")
    valid_at: datetime
    known_at: datetime
    retrieval: Literal["KEYWORD"] = "KEYWORD"


class ContextPack(View):
    """Accepted, current knowledge for an agent. Carries no evidence content (FR-034). Echo it back as an echo."""

    project: str | None
    items: list[MemorySummary]
    disputed_or_review: int
    generated_at: datetime


class SnapshotItem(View):
    role: EvidenceRole
    memory: MemorySummary | None
    evidence: EvidenceView | None
    description: str | None


class Snapshot(View):
    snapshot_id: UUID
    question: str | None = Field(description="Null when part of the contributing content is no longer available.")
    created_at: datetime
    valid_at: datetime
    known_at: datetime
    rule_set_version: str
    items: list[SnapshotItem]
    unavailable: bool = Field(description="Some content is gone. No count or position is disclosed (BR-043).")


class ConflictSide(View):
    memory: MemorySummary
    evidence: list[EvidenceView]


class Conflict(View):
    subject: str
    predicate: str
    scope: dict[str, str]
    sides: list[ConflictSide]
    kind: Literal["DISPUTED", "QUARANTINED", "NEEDS_REVIEW"]


class ResolvedConflict(View):
    """A conflict the owner decided, as long as the decision still stands."""

    memory_id: UUID
    kind: Literal["DISPUTED", "QUARANTINED", "NEEDS_REVIEW"]
    project: str
    subject: str
    predicate: str
    scope: dict[str, str]
    chosen: str | None = Field(description="Null when the owner only rejected a claim.")
    set_aside: list[str]
    note: str
    decided_at: datetime
    session_id: UUID


class ConflictList(View):
    items: list[Conflict]
    resolved: list[ResolvedConflict] = Field(default_factory=list)


class ResolveRequest(View):
    """The owner's decision about one conflict. Only the answer changes memory; the note is stored as text."""

    memory_id: UUID = Field(description="The claim chosen or rejected, or any claim of the conflict for an own answer.")
    choice: Literal["KEEP", "OWN_ANSWER", "REJECT"]
    value: ValueText | None = None
    evidence: Annotated[str, StringConstraints(max_length=20_000)] = ""
    dry_run: bool = False
    idempotency_key: Annotated[str, StringConstraints(min_length=8, max_length=100)]


class ResolveResult(View):
    dry_run: bool
    settled: bool = Field(description="False when something on this topic is still unsettled afterwards.")
    current: str | None
    set_aside: list[str]
    problem: str | None = Field(default=None, description="Why the decision could not be recorded.")


class ForgetRequest(View):
    target_kind: ForgetTargetKind
    target_id: UUID


class ForgetPreview(View):
    target_kind: ForgetTargetKind
    target_id: UUID
    revision: int
    sessions: int
    evidence_items: int
    memories: int
    dependents: int
    warnings: list[str]


class ForgetConfirm(View):
    target_kind: ForgetTargetKind
    target_id: UUID
    expected_revision: int
    confirm: Literal[True]


class ForgetReceipt(View):
    operation_id: UUID
    completed_at: datetime
    revision: int
    purged_evidence_items: int
    purged_memories: int


class DemoLoadResult(View):
    sessions_submitted: int
    decisions: list[DecisionView]
    synthetic: Literal[True] = True


ImportKind = Literal["CHATGPT", "CLAUDE_AI", "GITHUB"]
ImportStatus = Literal["STAGING", "WAITING_AGENT", "READY", "SAVED", "UNDONE", "DISCARDED", "EXPIRED", "FAILED"]
ImportGroup = Literal["new", "confirmed", "replaced", "conflict", "rejected", "excluded"]


class ImportCreate(View):
    kind: ImportKind
    label: ShortText
    project: ShortText
    parser_version: ShortText


class ImportPartInput(View):
    source_label: ShortText
    origin_ref: ShortText | None = None
    source_date: datetime | None = None
    content: Annotated[str, StringConstraints(min_length=1, max_length=MAX_CONTENT)]


class ImportParts(View):
    parts: list[ImportPartInput] = Field(min_length=1, max_length=20)


class ImportRepository(View):
    repository: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=140)]


class ImportBudget(View):
    memories_used: int
    memories_limit: int
    bytes_used: int
    bytes_limit: int


class ImportJobView(View):
    id: UUID
    kind: ImportKind
    label: str
    project: str
    status: ImportStatus
    reason: str | None
    created_at: datetime
    expires_at: datetime
    parts_total: int
    parts_done: int
    skipped_injection: int
    already_imported: int
    already_imported_on: datetime | None
    redactions: int
    over_limit: int
    rejected_claims: int
    skipped_files: list[str]
    saved: dict[str, int]


class ImportList(View):
    items: list[ImportJobView]
    paused: bool
    has_connection: bool
    budget: ImportBudget


class ImportPreviewItem(View):
    key: str
    subject: str
    predicate: str
    value: str
    quote: str
    source_label: str
    group: ImportGroup
    explanation: str


class ImportPreview(View):
    job: ImportJobView
    counts: dict[str, int]
    items: list[ImportPreviewItem]
    total: int
    page: int
    pages: int
    before: ImportBudget
    after: ImportBudget
    fits: bool


class ImportSelection(View):
    excluded: list[Annotated[str, StringConstraints(max_length=20)]] = Field(default_factory=list, max_length=1000)
    page: int = Field(default=1, ge=1, le=1000)


class ImportEvidence(View):
    ref: str
    source_kind: str
    source_label: str
    content: str


class ImportNextPart(View):
    status: Literal["part", "finished", "nothing_pending", "already_being_processed"]
    part_id: str | None = None
    progress: str | None = None
    project: str | None = None
    source_date: datetime | None = None
    evidence: list[ImportEvidence] = Field(default_factory=list)
    existing_names: list[dict[str, str]] = Field(default_factory=list)
    instructions: str | None = None
    note: str | None = None


class ImportExtraction(View):
    candidates: list[CandidateClaim] = Field(max_length=MAX_CANDIDATES)
    dry_run: bool = False


class ImportExtractionResult(View):
    status: Literal["saved", "checked", "rejected", "already_saved"]
    accepted: int
    rejected: int


class ImportPending(View):
    note: str | None
