"""The owner's decision about a conflict (website only).

No text is interpreted: the topic comes from the conflicting claim, the value is the chosen one or exactly what
the owner typed, and the note is stored as evidence. The engine then decides as for any submission.
"""

import hashlib

from ebrain.contracts import views as v
from ebrain.contracts.engine import Clocks
from ebrain.contracts.submission import CandidateClaim, EvidenceInput, SessionInput, Submission
from ebrain.contracts.vocabulary import (
    AgentKind,
    ClaimStatus,
    Modality,
    Polarity,
    ResolutionAction,
    SourceKind,
    SupportRole,
)
from ebrain.db import store
from ebrain.db.access import Workspace
from ebrain.engine import Engine, apply_changes
from ebrain.engine.rules import DECISION_ORIGIN

from . import service
from .errors import ApiError, not_found
from .ids import new_id
from .present import Records, commit_clock, read_clock

_UNSETTLED = (ClaimStatus.DISPUTED, ClaimStatus.QUARANTINED, ClaimStatus.NEEDS_REVIEW)


def _submission(records: Records, request: v.ResolveRequest) -> Submission:
    claim = records.claims.get(request.memory_id)
    supports = [s for s in records.supports_now(request.memory_id) if s.record.role is SupportRole.SUPPORTS]
    if claim is None or not supports:
        raise not_found()
    said = supports[-1].assertion
    own_answer = request.choice == "OWN_ANSWER"
    if own_answer and not request.value:
        raise ApiError(422, "INVALID_REQUEST", "Write your answer.")
    value = request.value if own_answer and request.value else said.value
    # Derived from the key, so that repeating a request builds the same submission.
    mark = hashlib.sha256(request.idempotency_key.encode()).hexdigest()[:24]
    verb = "I rejected" if request.choice == "REJECT" else "I decided"
    note = request.evidence.strip() or f"{verb}: {value} (decision {mark[:8]})"
    return Submission(
        session=SessionInput(
            agent_kind=AgentKind.WEB,
            external_session_id=f"decision-{mark}",
            title="Your decision",
            project=claim.project,
        ),
        evidence=[
            EvidenceInput(
                ref="decision",
                source_kind=SourceKind.USER_STATEMENT,
                source_label="Your decision on the website",
                content=note,
                origin_ref=f"{DECISION_ORIGIN}{mark}",
            )
        ],
        candidates=[
            CandidateClaim(
                subject=claim.subject_label,
                predicate=claim.predicate,
                value=value,
                scope=dict(claim.scope),
                evidence_ref="decision",
                excerpt=note[:2000],
                polarity=Polarity.POSITIVE if own_answer else said.polarity,
                modality=Modality.REJECTED if request.choice == "REJECT" else Modality.DECISION,
                temporal_kind=said.temporal_kind,
                # An own answer keeps no dates of the claim it answers, except the bounds an override needs.
                valid_from=said.valid_from if not own_answer or said.temporal_kind == "OVERRIDE" else None,
                valid_to=said.valid_to if not own_answer or said.temporal_kind == "OVERRIDE" else None,
            )
        ],
        idempotency_key=request.idempotency_key,
        dry_run=request.dry_run,
    )


def resolve(ws: Workspace, request: v.ResolveRequest, key: bytes) -> v.ResolveResult:
    """Previews on a copy first: nothing is stored when the decision would not be recorded."""
    service.require_storable(request.model_dump())
    state = store.load_state(ws)
    now = commit_clock(state)
    submission = _submission(Records(state, read_clock(state)), request)
    trial = submission.model_copy(update={"dry_run": False})  # the engine returns no changes for a dry run
    changes = Engine().submit(state, trial, known_at=now, new_id=new_id, fingerprint_key=key)
    refused = next((d for d in changes.decisions if d.action is ResolutionAction.REJECT and d.claim_id is None), None)
    claim = next(c for c in state.claims if c.id == request.memory_id)
    after = apply_changes(state, changes)
    topic = [m for m in Engine().memories_at(after, Clocks(now, now, now)) if m.claim.slot_key == claim.slot_key]
    result = v.ResolveResult(
        dry_run=request.dry_run,
        settled=refused is None and not any(m.status in _UNSETTLED for m in topic),
        current=next((m.claim.value for m in topic if m.status is ClaimStatus.ACCEPTED), None),
        set_aside=sorted(m.claim.value for m in topic if m.version.reason_code == "SET_ASIDE_BY_DECISION"),
        problem=refused.explanation if refused else None,
    )
    if not request.dry_run and refused is None:
        service.submit(ws, submission, key, decision=True)
    return result
