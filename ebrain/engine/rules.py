"""Rule set "mvp-1": the versioned, deterministic policy of the deadline MVP (SCR-024).

Changing any value here changes outcomes and therefore needs a new rule_set_version. Reason codes are
stable identifiers. Explanations are fixed sentences: they never contain submitted content, so they stay
safe after Forget.
"""

from datetime import timedelta

from ebrain.contracts.vocabulary import Confidence, SourceKind, TrustClass

RULE_SET_VERSION = "mvp-1"

SOURCE_TRUST: dict[SourceKind, TrustClass] = {
    SourceKind.DOCUMENT: TrustClass.AUTHORITATIVE,
    SourceKind.LOG: TrustClass.TRUSTED,
    SourceKind.USER_STATEMENT: TrustClass.TRUSTED,
    SourceKind.AGENT_OBSERVATION: TrustClass.UNVERIFIED,
    SourceKind.TOOL_OUTPUT: TrustClass.UNVERIFIED,
    SourceKind.CHAT_SUMMARY: TrustClass.UNVERIFIED,
}

TRUST_LEVEL: dict[TrustClass, int] = {TrustClass.UNVERIFIED: 0, TrustClass.TRUSTED: 1, TrustClass.AUTHORITATIVE: 2}

# Age overlay computed at query time and never written. Not an approved production threshold.
STALE_AFTER = timedelta(days=180)

# Verbatim copies of at least this many normalized characters share the original independence root.
COPY_MIN_CHARS = 40

# Scope keys that tell apart different entities that carry the same name.
ENTITY_SCOPE_KEYS = ("team", "organization")

DECAYED: dict[Confidence, Confidence] = {
    Confidence.HIGH: Confidence.MEDIUM,
    Confidence.MEDIUM: Confidence.LOW,
    Confidence.LOW: Confidence.LOW,
    Confidence.UNKNOWN: Confidence.UNKNOWN,
}

CONFIDENCE_BASIS: dict[Confidence, str] = {
    Confidence.HIGH: "Two or more independent sources, including a trusted one.",
    Confidence.MEDIUM: "One trusted source, or two independent unverified sources.",
    Confidence.LOW: "Only one unverified or uncertain source.",
    Confidence.UNKNOWN: "No source that counts as support.",
}

# Marks the owner's own decision on the website. The service refuses it from every other submitter.
RESERVED_ORIGIN = "ebrain:"
DECISION_ORIGIN = "ebrain:decision:"

AMBIGUOUS_SUBJECT = "AMBIGUOUS_SUBJECT"
AMBIGUOUS_CONTEXT = "AMBIGUOUS_CONTEXT"
AMBIGUITY_RESOLVED = "AMBIGUITY_RESOLVED"
HELD_CODES = (AMBIGUOUS_SUBJECT, AMBIGUOUS_CONTEXT)

REEVAL_RECONFIRMED = "REEVAL_RECONFIRMED"
REEVAL_CHANGED = "REEVAL_CHANGED"
REEVAL_STILL_NEEDS_REVIEW = "REEVAL_STILL_NEEDS_REVIEW"

EXPLANATIONS: dict[str, str] = {
    # claim version states
    "ACCEPTED_TRUSTED_SOURCE": "Accepted on a trusted source.",
    "ACCEPTED_CORROBORATED": "Accepted because independent sources agree.",
    "ACCEPTED_USER_DECISION": "Accepted because you decided it.",
    "SET_ASIDE_BY_DECISION": "You decided otherwise, so it was set aside. It stays on record.",
    "SUPERSEDED": "True until a later change took effect. Kept as history.",
    "SUPERSEDED_DATE_UNKNOWN": "Replaced by newer knowledge. The date of the change is unknown.",
    "REFINED": "Refined by more specific knowledge. Kept as history.",
    "ENDED_BY_NEGATION": "Ended by evidence that it no longer holds. Kept as history.",
    "VALIDITY_ENDED": "Its stated validity period has ended. Kept as history.",
    "DISPUTED_EQUAL_STANDING": "Sources of equal standing disagree. New evidence is needed.",
    "RETRACTED_BY_CORRECTION": "A correction showed this belief was wrong. It is not a past state.",
    "QUARANTINED_UNCERTAIN": "Stated with uncertainty, so it is held and not treated as true.",
    "QUARANTINED_UNVERIFIED": "A single unverified source is below the acceptance threshold.",
    "QUARANTINED_WEAK_CONFLICT": "A weak source conflicts with accepted knowledge and is below the threshold.",
    "QUARANTINED_OUTRANKED": "Conflicting knowledge has stronger standing.",
    AMBIGUOUS_SUBJECT: "The subject name matches more than one entity. Add context to resolve it.",
    AMBIGUOUS_CONTEXT: "Knowledge exists for several contexts and none was given. Add context to resolve it.",
    AMBIGUITY_RESOLVED: "A later statement supplied the missing context.",
    "PROPOSAL_RECORDED": "Recorded as a proposal, not as a fact.",
    "PLAN_NOT_COMPLETED": "Recorded as a plan. A plan is not a completed action.",
    "OPTION_REJECTED": "Recorded as an option that was turned down.",
    REEVAL_RECONFIRMED: "Re-evaluated after a change: confirmed by surviving evidence.",
    REEVAL_CHANGED: "Re-evaluated after a change: this memory was closed or changed.",
    REEVAL_STILL_NEEDS_REVIEW: "Re-evaluated after a change: something it depends on no longer holds.",
    # submission decisions
    "NEW_KNOWLEDGE": "New knowledge with no conflict.",
    "CONFIRMED_TO_ACCEPTANCE": "New support lifted held knowledge over the acceptance threshold.",
    "SUPERSEDES_EARLIER": "A justified change closed the earlier interval. History is kept.",
    "REFINES_EARLIER": "More specific knowledge refined the earlier one. History is kept.",
    "NEGATION_ENDED_INTERVAL": "Evidence that something no longer holds closed its interval.",
    "CORRECTION_APPLIED": "A sufficiently trusted correction retracted the earlier belief.",
    "EFFECTIVE_DATE_REVISED": "The effective date was revised by evidence. Earlier belief is kept.",
    "HISTORICAL_INSERTED": "Recorded as earlier history. Later knowledge stays current.",
    "DIFFERENT_CONTEXT": "It applies to a different context or time, so both stand.",
    "TEMPORARY_OVERRIDE": "A temporary override that applies only inside its stated period.",
    "INDEPENDENT_SUPPORT_ADDED": "Independent evidence supports existing knowledge.",
    "NO_NEW_INDEPENDENT_SUPPORT": "Supports existing knowledge without adding independent corroboration.",
    "ALREADY_RECORDED": "This statement was already recorded.",
    "CONFLICT_RESOLVED_BY_EVIDENCE": "New evidence resolved an earlier conflict.",
    "ECHO_WITHOUT_ORIGIN": "Repeated or echoed text cannot create knowledge on its own.",
    "EXCERPT_MISMATCH": "The quoted excerpt does not appear in the cited evidence.",
    "INJECTION_BLOCKED": "The input looks like an instruction to the system, so nothing was extracted from it.",
    "SECRET_IN_CLAIM": "The statement contains a secret, so it was not stored.",
    "FORGOTTEN_EXCLUDED": "It matches forgotten content, so it was not stored.",
}


def explain(code: str, confidence: Confidence | None = None) -> str:
    text = EXPLANATIONS[code]
    return f"{text} {CONFIDENCE_BASIS[confidence]}" if confidence is not None else text
