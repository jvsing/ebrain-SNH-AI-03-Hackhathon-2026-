"""Shared vocabulary of the deadline MVP (SCR-024, PRD B0). Changing a value is a contract change."""

from enum import StrEnum


class AgentKind(StrEnum):
    CLAUDE_CODE = "CLAUDE_CODE"
    CODEX = "CODEX"
    WEB = "WEB"
    IMPORT = "IMPORT"
    DEMO = "DEMO"
    MCP = "MCP"


class SourceKind(StrEnum):
    DOCUMENT = "DOCUMENT"  # an authoritative document or record
    LOG = "LOG"  # deployment, test or system log
    USER_STATEMENT = "USER_STATEMENT"
    AGENT_OBSERVATION = "AGENT_OBSERVATION"
    TOOL_OUTPUT = "TOOL_OUTPUT"
    CHAT_SUMMARY = "CHAT_SUMMARY"


class TrustClass(StrEnum):
    """Policy input assigned by the rule set from the source kind; a submitter may only lower it."""

    AUTHORITATIVE = "AUTHORITATIVE"
    TRUSTED = "TRUSTED"
    UNVERIFIED = "UNVERIFIED"


class Polarity(StrEnum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"


class Modality(StrEnum):
    STATEMENT = "STATEMENT"
    DECISION = "DECISION"
    PLAN = "PLAN"  # never a completed action
    PROPOSAL = "PROPOSAL"
    REJECTED = "REJECTED"  # considered and turned down; not a conflict
    HEDGED = "HEDGED"  # "might", "I think"


class TemporalKind(StrEnum):
    BASE = "BASE"
    OVERRIDE = "OVERRIDE"  # wins only inside its bounded valid range


class ChangeHint(StrEnum):
    """What the submitter believes. The engine decides; a hint never forces an outcome (BR-009)."""

    SUPERSEDES = "SUPERSEDES"
    REFINES = "REFINES"
    CORRECTS = "CORRECTS"


class ResolutionAction(StrEnum):
    ACCEPT = "ACCEPT"  # new knowledge, no conflict
    REPLACE = "REPLACE"
    MODIFY = "MODIFY"
    COEXIST = "COEXIST"
    CORROBORATE = "CORROBORATE"
    REJECT = "REJECT"
    QUARANTINE = "QUARANTINE"
    DISPUTE = "DISPUTE"


class ClaimStatus(StrEnum):
    ACCEPTED = "ACCEPTED"
    PROPOSAL = "PROPOSAL"
    REJECTED = "REJECTED"
    QUARANTINED = "QUARANTINED"
    DISPUTED = "DISPUTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    HISTORICAL = "HISTORICAL"
    RETRACTED = "RETRACTED"


class Confidence(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


class ClaimLayer(StrEnum):
    BASE = "BASE"
    OVERRIDE = "OVERRIDE"


class RelationType(StrEnum):
    SUPERSEDES = "SUPERSEDES"
    REFINES = "REFINES"
    CONTRADICTS = "CONTRADICTS"
    DEPENDS_ON = "DEPENDS_ON"
    RELATED = "RELATED"


class SupportRole(StrEnum):
    SUPPORTS = "SUPPORTS"
    OPPOSES = "OPPOSES"


class EventType(StrEnum):
    ASSERTION_ADDED = "ASSERTION_ADDED"
    REEVALUATED = "REEVALUATED"
    FORGOTTEN = "FORGOTTEN"


class ForgetTargetKind(StrEnum):
    SESSION = "SESSION"
    EVIDENCE = "EVIDENCE"
    MEMORY = "MEMORY"


class EvidenceRole(StrEnum):
    SUPPORTING = "SUPPORTING"
    OPPOSING = "OPPOSING"
    MISSING = "MISSING"
