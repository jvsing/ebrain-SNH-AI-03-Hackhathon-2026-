"""The operations that run the engine against stored state: submit, retrieve, evidence, Forget."""

import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ebrain.contracts import views as v
from ebrain.contracts.engine import ChangeSet, Clocks, Decision, ForgetPlan, MemoryAt, SupportRecord, WorkspaceState
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ClaimStatus, EvidenceRole, ForgetTargetKind, SupportRole
from ebrain.db import store
from ebrain.db.access import Workspace
from ebrain.engine import (
    Engine,
    ForgetTargetNotFound,
    RevisionConflict,
    contexts_needed,
    in_scope,
    normalize,
    rank_memories,
    screening,
)
from ebrain.engine.rules import RESERVED_ORIGIN

from .errors import ApiError, not_found
from .ids import new_id
from .present import Records, commit_clock, evidence_view, origins, read_clock, recorded, summary

MAX_ANSWERS = 10
_YEARS = range(1000, 9000)  # outside it, time zone arithmetic can leave the range the runtime can read back


def require_storable(value: object) -> None:
    """Refuses input that could not be stored and read back: it would otherwise fail, or break later reads."""
    if isinstance(value, str):
        if "\x00" in value or any("\ud800" <= c <= "\udfff" for c in value):
            raise ApiError(422, "INVALID_REQUEST", "Text contains characters that cannot be stored.")
    elif isinstance(value, datetime):
        if value.tzinfo is None or value.year not in _YEARS:
            raise ApiError(422, "INVALID_REQUEST", "Timestamps need a timezone and a plausible year.")
    elif isinstance(value, dict):
        for key, item in value.items():
            require_storable(key)
            require_storable(item)
    elif isinstance(value, list | tuple):
        for item in value:
            require_storable(item)


def clocks_for(now: datetime, valid_at: datetime | None, known_at: datetime | None) -> Clocks:
    """Nothing is known about the future. A historical known time is also the evaluation time (data model §5)."""
    require_storable([x for x in (valid_at, known_at) if x is not None])
    known = min(known_at, now) if known_at else now
    return Clocks(valid_at=valid_at or now, known_at=known, eval_at=known)


# submissions


@dataclass(frozen=True)
class Submitted:
    result: v.SubmissionResult
    replayed: bool = False
    state: WorkspaceState | None = None  # after this write, so a series need not reload it


def _digest(key: bytes, purpose: str, item: str) -> str:
    return hmac.new(key, f"api.{purpose}\x00{item}".encode(), hashlib.sha256).hexdigest()


def _decision(decision: Decision, visible: set[UUID] | None = None) -> v.DecisionView:
    """`visible` limits identifiers to records that exist: a preview stores nothing."""

    def shown(claim_id: UUID) -> bool:
        return visible is None or claim_id in visible

    return v.DecisionView(
        candidate_index=decision.candidate_index,
        action=decision.action,
        reason_code=decision.reason_code,
        explanation=decision.explanation,
        memory_id=decision.claim_id if decision.claim_id and shown(decision.claim_id) else None,
        affected_memory_ids=[i for i in decision.affected_claim_ids if shown(i)],
    )


def _result(
    changes: ChangeSet, revision: int, session_id: UUID | None, visible: set[UUID] | None
) -> v.SubmissionResult:
    return v.SubmissionResult(
        session_id=session_id,
        dry_run=visible is not None,
        revision=revision,
        decisions=[_decision(d, visible) for d in changes.decisions],
        notices=[
            v.SubmissionNotice(code=n.code, evidence_ref=n.evidence_ref, candidate_index=n.candidate_index)
            for n in changes.notices
        ],
    )


def _session_of(state: WorkspaceState, submission: Submission, changes: ChangeSet) -> UUID | None:
    if changes.events:
        return changes.events[0].session_id
    given = submission.session
    external = screening.redact(given.external_session_id).text
    return next(
        (
            s.id
            for s in state.sessions
            if s.forgotten_at is None and (s.agent_kind, s.external_session_id) == (given.agent_kind, external)
        ),
        None,
    )


def submit(
    ws: Workspace,
    submission: Submission,
    key: bytes,
    known: WorkspaceState | None = None,
    *,
    decision: bool = False,
) -> Submitted:
    """Idempotent by key. A dry run neither stores nor consumes it. Needs the exclusive lock unless a dry run."""
    require_storable(submission.model_dump())
    if not decision and any(
        normalize.text(e.origin_ref or "").startswith(RESERVED_ORIGIN) for e in submission.evidence
    ):
        raise ApiError(422, "RESERVED_ORIGIN", "An origin starting with ebrain: is reserved.")
    key_hash = _digest(key, "idempotency", submission.idempotency_key)
    body = json.dumps(submission.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    body_hash = _digest(key, "body", body)
    if not submission.dry_run:
        receipt = store.find_receipt(ws, key_hash)
        if receipt is not None:
            if receipt.result is None:
                raise ApiError(409, "SUBMISSION_FORGOTTEN", "That submission was forgotten and cannot be repeated.")
            if not hmac.compare_digest(receipt.body_hash, body_hash):
                raise ApiError(409, "IDEMPOTENCY_KEY_REUSED", "That idempotency key was used for another submission.")
            return Submitted(v.SubmissionResult.model_validate(receipt.result), replayed=True)

    state = known if known is not None else store.load_state(ws)
    changes = Engine().submit(state, submission, known_at=commit_clock(state), new_id=new_id, fingerprint_key=key)
    if submission.dry_run:
        existing = {c.id for c in state.claims if c.forgotten_at is None}
        return Submitted(_result(changes, state.revision, None, existing))
    after = store.apply(ws, state, changes)
    session_id = _session_of(state, submission, changes)
    result = _result(changes, after.revision, session_id, None)
    store.save_receipt(ws, key_hash, body_hash, session_id, result.model_dump(mode="json"))
    if changes.events:
        store.audit(ws, "SUBMISSION", "SESSION", session_id)
    return Submitted(result, state=after)


# retrieval


def memory_list(
    state: WorkspaceState,
    *,
    q: str | None,
    project: str | None,
    status: ClaimStatus | None,
    valid_at: datetime | None,
    known_at: datetime | None,
    limit: int,
) -> v.MemoryList:
    require_storable([x for x in (q, project) if x is not None])
    clocks = clocks_for(read_clock(state), valid_at, known_at)
    found = Engine().memories_at(state, clocks, project)
    if q:
        ordered = [r.memory for r in rank_memories(found, q, state)]
    else:
        ordered = sorted(found, key=lambda m: m.version.known_from, reverse=True)
    shown = [m for m in ordered if status is None or m.status is status][:limit]
    records = Records(state, clocks.known_at)
    return v.MemoryList(
        items=[summary(m) for m in shown],
        origins=origins(records, shown, clocks.known_at),
        valid_at=clocks.valid_at,
        known_at=clocks.known_at,
        revision=state.revision,
    )


def context_pack(state: WorkspaceState, project: str | None, limit: int) -> v.ContextPack:
    require_storable(project or "")
    now = read_clock(state)
    found = Engine().memories_at(state, Clocks(now, now, now), project)
    accepted = sorted(
        (m for m in found if m.status is ClaimStatus.ACCEPTED),
        key=lambda m: (m.claim.project, m.claim.subject_norm, m.claim.predicate, str(m.claim.id)),
    )
    return v.ContextPack(
        project=project,
        items=[summary(m) for m in accepted[:limit]],
        disputed_or_review=sum(m.status in (ClaimStatus.DISPUTED, ClaimStatus.NEEDS_REVIEW) for m in found),
        generated_at=now,
    )


_GAPS = {
    ClaimStatus.DISPUTED: "Evidence that settles this dispute is missing.",
    ClaimStatus.QUARANTINED: "Independent or trusted evidence for this record is missing.",
    ClaimStatus.NEEDS_REVIEW: "Evidence confirming that this still holds is missing.",
    ClaimStatus.PROPOSAL: "Evidence that this was carried out is missing.",
}
NOTHING_MATCHED = "Nothing stored matched this question at the selected times."
NOTHING_ACCEPTED = "No accepted memory answers this question at the selected times."


def _snapshot_rows(records: Records, answers: list[MemoryAt], known_at: datetime) -> list[store.SnapshotRow]:
    rows = []
    for memory in answers:
        claim_id, version = memory.claim.id, memory.version
        rows.append(store.SnapshotRow(EvidenceRole.SUPPORTING.value, claim_id, version.id))
        for item in records.supports_of(version, known_at):
            role = EvidenceRole.SUPPORTING if item.record.role is SupportRole.SUPPORTS else EvidenceRole.OPPOSING
            rows.append(store.SnapshotRow(role.value, claim_id, version.id, item.evidence.id, item.assertion.id))
        if memory.status in _GAPS:
            gap = _GAPS[memory.status]
            rows.append(store.SnapshotRow(EvidenceRole.MISSING.value, claim_id, version.id, description=gap))
    return rows


def ask(ws: Workspace, request: v.AskRequest) -> v.AskResult:
    """Keyword retrieval. The shared lock keeps a Forget from slipping between the read and the stored snapshot."""
    require_storable(request.model_dump())
    state = store.load_state(ws)
    now = read_clock(state)
    clocks = clocks_for(now, request.valid_at, request.known_at)
    project = request.project.removeprefix("project:") if request.project else None
    engine = Engine()
    eligible = in_scope(engine.memories_at(state, clocks, project), request.scope)
    ranked = rank_memories(eligible, request.question, state)
    # Records that match far worse than the best one are noise, not an answer.
    answers = [r.memory for r in ranked if r.score * 2 >= ranked[0].score][:MAX_ANSWERS]
    unknown = not any(m.status in (ClaimStatus.ACCEPTED, ClaimStatus.HISTORICAL) for m in answers)

    rows = _snapshot_rows(Records(state, now), answers, clocks.known_at)
    if unknown:
        gap = NOTHING_ACCEPTED if answers else NOTHING_MATCHED
        rows.append(store.SnapshotRow(EvidenceRole.MISSING.value, description=gap))
    snapshot_id = new_id()
    store.save_snapshot(
        ws,
        store.Snapshot(
            id=snapshot_id,
            question=screening.redact(request.question).text,
            valid_at=clocks.valid_at,
            known_at=clocks.known_at,
            eval_at=clocks.eval_at,
            rule_set_version=engine.rule_set_version,
            created_at=now,
            items=tuple(rows),
        ),
    )
    return v.AskResult(
        question=request.question,
        answers=[summary(m) for m in answers],
        needs_context=list(contexts_needed(answers)),
        unknown=unknown,
        snapshot_id=snapshot_id,
        evidence_path=f"/?snapshot={snapshot_id}",
        valid_at=clocks.valid_at,
        known_at=clocks.known_at,
    )


def _snapshot_item(
    records: Records, row: store.SnapshotRow, as_answered: dict[UUID, MemoryAt]
) -> v.SnapshotItem | None:
    """None when any record behind the item is gone."""
    role = EvidenceRole(row.role)
    if row.claim_id is None:
        return v.SnapshotItem(role=role, memory=None, evidence=None, description=row.description)
    claim = records.claims.get(row.claim_id)
    version = next((x for x in records.versions.get(row.claim_id, []) if x.id == row.claim_version_id), None)
    if claim is None or version is None:
        return None
    if role is EvidenceRole.MISSING:
        return v.SnapshotItem(role=role, memory=None, evidence=None, description=row.description)
    if row.evidence_id is None:
        memory = as_answered.get(claim.id)
        if memory is None or memory.version.id != version.id:
            memory = recorded(claim, version)
        return v.SnapshotItem(role=role, memory=summary(memory), evidence=None, description=None)
    wanted = SupportRole.SUPPORTS if role is EvidenceRole.SUPPORTING else SupportRole.OPPOSES
    link: SupportRecord | None = next(
        (s for s in records.supports.get(claim.id, []) if s.assertion_id == row.assertion_id and s.role is wanted),
        None,
    )
    support = records.support(link) if link else None
    if support is None or support.evidence.id != row.evidence_id:
        return None
    return v.SnapshotItem(role=role, memory=None, evidence=evidence_view(support), description=None)


def snapshot(ws: Workspace, snapshot_id: UUID) -> v.Snapshot:
    """The records used then. Unknown and foreign give the same 404; forgotten content is withheld (BR-043)."""
    stored = store.load_snapshot(ws, snapshot_id)
    if stored is None:
        raise not_found()
    state = store.load_state(ws)
    records = Records(state, read_clock(state))
    clocks = Clocks(stored.valid_at, stored.known_at, stored.eval_at)
    as_answered = {m.claim.id: m for m in Engine().memories_at(state, clocks)}
    built = [_snapshot_item(records, row, as_answered) for row in stored.items]
    unavailable = stored.redacted_at is not None or any(item is None for item in built)
    items = [i for i in built if i is not None and not (unavailable and i.role is EvidenceRole.MISSING)]
    return v.Snapshot(
        snapshot_id=stored.id,
        question=None if unavailable else stored.question,
        created_at=stored.created_at,
        valid_at=stored.valid_at,
        known_at=stored.known_at,
        rule_set_version=stored.rule_set_version,
        items=items,
        unavailable=unavailable,
    )


# Forget


def _plan(state: WorkspaceState, kind: ForgetTargetKind, target_id: UUID) -> ForgetPlan:
    try:
        return Engine().plan_forget(state, kind, target_id)
    except ForgetTargetNotFound:
        raise not_found() from None


def preview_forget(state: WorkspaceState, request: v.ForgetRequest) -> v.ForgetPreview:
    plan = _plan(state, request.target_kind, request.target_id)
    return v.ForgetPreview(
        target_kind=plan.target_kind,
        target_id=plan.target_id,
        revision=plan.revision,
        sessions=len(plan.session_ids),
        evidence_items=len(plan.evidence_ids),
        memories=len(plan.claim_ids),
        dependents=len(plan.dependent_claim_ids),
        warnings=list(plan.warnings),
    )


def _stale() -> ApiError:
    return ApiError(409, "REVISION_CONFLICT", "Your memory changed since the preview. Preview again.")


def confirm_forget(ws: Workspace, request: v.ForgetConfirm, key: bytes) -> v.ForgetReceipt:
    """Blocks and purges in the caller's transaction, under the exclusive workspace lock."""
    state = store.load_state(ws)
    plan = _plan(state, request.target_kind, request.target_id)
    if request.expected_revision != state.revision:
        raise _stale()
    at = commit_clock(state)
    try:
        changes = Engine().forget(state, plan, known_at=at, new_id=new_id, fingerprint_key=key)
        after = store.apply(ws, state, changes)
    except RevisionConflict:
        raise _stale() from None
    operation_id = new_id()
    counts = {
        "sessions": len(changes.forgotten_session_ids),
        "evidence": len(changes.forgotten_evidence_ids),
        "memories": len(changes.forgotten_claim_ids),
    }
    store.record_forget(ws, operation_id, request.target_kind.value, request.target_id, at, counts)
    store.audit(ws, "FORGET", request.target_kind.value, request.target_id)
    return v.ForgetReceipt(
        operation_id=operation_id,
        completed_at=at,
        revision=after.revision,
        purged_evidence_items=counts["evidence"],
        purged_memories=counts["memories"],
    )
