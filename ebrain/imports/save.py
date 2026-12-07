"""Preview, Save and Undo of one import, through the one write pipeline.

Preview runs Save's engine calls on a copy in memory, so its decisions and budget figures are the real ones.
Save commits all of it or none of it in one transaction: a restart can never leave half an import, and it is
never marked saved without its commit.
"""

import re
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from ebrain.api import service
from ebrain.api.errors import ApiError
from ebrain.api.ids import new_id
from ebrain.api.present import commit_clock
from ebrain.contracts import views as v
from ebrain.contracts.engine import WorkspaceState
from ebrain.contracts.submission import CandidateClaim, EvidenceInput, SessionInput, Submission
from ebrain.contracts.vocabulary import (
    AgentKind,
    ClaimStatus,
    ForgetTargetKind,
    ResolutionAction,
    SourceKind,
    TrustClass,
)
from ebrain.db import store as memory
from ebrain.db.access import Workspace
from ebrain.engine import Engine, apply_changes, exclusions
from ebrain.mcp.tools import DATA_NOTICE
from ebrain.settings import Settings

from . import staging, store

BATCH = 20
PAGE = 20
WINDOW = 200
Outcomes = dict[str, tuple[v.ImportGroup, str]]
_ROLE = re.compile(r"^(User|Assistant): ", re.MULTILINE)
_ADR = re.compile(r"(^|/)(adr|decisions)(/|-)|(^|/)adr[-_ ]?\d", re.IGNORECASE)
GROUPS: dict[ResolutionAction, v.ImportGroup] = {
    ResolutionAction.ACCEPT: "new",
    ResolutionAction.COEXIST: "new",
    ResolutionAction.CORROBORATE: "confirmed",
    ResolutionAction.REPLACE: "replaced",
    ResolutionAction.MODIFY: "replaced",
    ResolutionAction.DISPUTE: "conflict",
    ResolutionAction.REJECT: "rejected",
    ResolutionAction.QUARANTINE: "conflict",  # held out of current knowledge; listed under Conflicts
}


@dataclass(frozen=True)
class Item:
    key: str
    candidate: CandidateClaim
    evidence: EvidenceInput
    source_date: datetime | None


def evidence_for(kind: str, part: store.Part, excerpt: str, ref: str) -> EvidenceInput:
    """Keeps only a window around the quote, and says honestly whose words it is."""
    content = part.content
    start = content.find(excerpt)
    end = start + len(excerpt)
    low, high = max(0, start - WINDOW), min(len(content), end + WINDOW)
    source, declared = SourceKind.DOCUMENT, None
    if kind == "GITHUB":
        path = (part.origin_ref or "").rpartition(":")[2]
        declared = TrustClass.TRUSTED if _ADR.search(path) else TrustClass.UNVERIFIED
    else:
        roles = list(_ROLE.finditer(content))
        before = [m for m in roles if m.start() <= start]
        after = [m for m in roles if m.start() > start]
        source = SourceKind.CHAT_SUMMARY
        if before:
            low = max(low, before[-1].start())
            if after:
                high = max(end, min(high, after[0].start()))
            inside_one = not after or after[0].start() >= end
            if before[-1].group(1) == "User" and inside_one:
                source = SourceKind.USER_STATEMENT
            else:
                source, declared = SourceKind.AGENT_OBSERVATION, TrustClass.UNVERIFIED
    label = part.source_label
    if part.source_date:
        label = f"{label[:180]} ({part.source_date.date().isoformat()})"
    return EvidenceInput(
        ref=ref,
        source_kind=source,
        source_label=label[:200],
        content=content[low:high],
        origin_ref=part.origin_ref,
        declared_trust=declared,
        is_ebrain_echo=DATA_NOTICE[:80] in content,
    )


def _items(ws: Workspace, owner: store.Job) -> list[Item]:
    found: list[Item] = []
    oldest = datetime.min.replace(tzinfo=UTC)
    for part in sorted(store.parts(ws, owner.id), key=lambda p: (p.source_date or oldest, p.seq)):
        for index, raw in enumerate(part.candidates or []):
            candidate = CandidateClaim.model_validate(raw)
            evidence = evidence_for(owner.kind, part, candidate.excerpt, "p")
            found.append(Item(f"{part.seq}:{index}", candidate, evidence, part.source_date))
    return found


def _batches(owner: store.Job, items: list[Item]) -> Iterator[tuple[list[Item], Submission]]:
    session = SessionInput(
        agent_kind=AgentKind.IMPORT,
        external_session_id=f"import:{owner.id}",
        project=owner.project,
        title=owner.label,
    )
    for number in range(0, len(items), BATCH):
        batch = items[number : number + BATCH]
        evidence: dict[str, EvidenceInput] = {}
        candidates = []
        for item in batch:
            same = item.evidence.model_dump_json(exclude={"ref"})
            held = evidence.setdefault(same, item.evidence.model_copy(update={"ref": f"e{len(evidence)}"}))
            candidates.append(item.candidate.model_copy(update={"evidence_ref": held.ref}))
        yield (
            batch,
            Submission(
                session=session,
                evidence=list(evidence.values()),
                candidates=candidates,
                idempotency_key=f"import:{owner.id.hex}:{number // BATCH}",
            ),
        )


def _note(outcomes: Outcomes, batch: list[Item], decisions: Iterable[Any]) -> None:
    for decision in decisions:
        if decision.candidate_index is not None:
            outcomes[batch[decision.candidate_index].key] = (GROUPS[decision.action], decision.explanation)


def _rest(outcomes: Outcomes, items: list[Item]) -> Outcomes:
    for item in items:
        outcomes.setdefault(item.key, ("rejected", "E-BRAIN does not keep this: it was screened out or forgotten."))
    return outcomes


def _simulate(
    state: WorkspaceState, owner: store.Job, items: list[Item], key: bytes
) -> tuple[Outcomes, WorkspaceState]:
    """The same engine calls as Save, on a copy in memory: nothing is written and no write lock is held."""
    outcomes: Outcomes = {}
    for batch, submission in _batches(owner, items):
        changes = Engine().submit(state, submission, known_at=commit_clock(state), new_id=new_id, fingerprint_key=key)
        state = apply_changes(state, changes)
        _note(outcomes, batch, changes.decisions)
    return _rest(outcomes, items), state


def _write(ws: Workspace, owner: store.Job, items: list[Item], key: bytes) -> tuple[Outcomes, UUID | None]:
    outcomes: Outcomes = {}
    session_id: UUID | None = None
    state = memory.load_state(ws)
    for batch, submission in _batches(owner, items):
        done = service.submit(ws, submission, key, state)
        state = done.state or memory.load_state(ws)
        session_id = session_id or done.result.session_id
        _note(outcomes, batch, done.result.decisions)
    return _rest(outcomes, items), session_id


def _figures(state: WorkspaceState) -> tuple[int, int]:
    """The two budgeted figures of an in-memory state, as store.memories_and_bytes counts stored rows."""
    live = {c.id for c in state.claims if c.forgotten_at is None}
    memories = sum(
        1 for v_ in state.versions if v_.known_to is None and v_.status is ClaimStatus.ACCEPTED and v_.claim_id in live
    )
    return memories, sum(len(e.content.encode()) for e in state.evidence if e.forgotten_at is None)


def _budget(figures: tuple[int, int], settings: Settings) -> v.ImportBudget:
    return v.ImportBudget(
        memories_used=figures[0],
        memories_limit=settings.budget_memories,
        bytes_used=figures[1],
        bytes_limit=settings.budget_evidence_bytes,
    )


def _fits(before: tuple[int, int], after: tuple[int, int], settings: Settings) -> bool:
    limits = (settings.budget_memories, settings.budget_evidence_bytes)
    return all(new <= limit or new <= old for old, new, limit in zip(before, after, limits, strict=True))


def preview(
    ws: Workspace, job_id: UUID, excluded: set[str], page: int, key: bytes, settings: Settings
) -> v.ImportPreview:
    owner = staging.required(ws, job_id)
    if owner.status != "READY" or owner.expires_at <= datetime.now(UTC):
        raise ApiError(409, "IMPORT_STATE", "This import has moved on. Reload the page to see its state.")
    items = _items(ws, owner)
    state = memory.load_state(ws)
    outcomes, simulated = _simulate(state, owner, [i for i in items if i.key not in excluded], key)
    before, after = _figures(state), _figures(simulated)
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    shown = items[(min(page, pages) - 1) * PAGE : min(page, pages) * PAGE]
    left_out: tuple[v.ImportGroup, str] = ("excluded", "You unticked this.")
    return v.ImportPreview(
        job=staging.view(ws, owner),
        counts={str(group): number for group, number in Counter(g for g, _ in outcomes.values()).items()},
        items=[
            v.ImportPreviewItem(
                key=item.key,
                subject=item.candidate.subject,
                predicate=item.candidate.predicate,
                value=item.candidate.value,
                quote=item.candidate.excerpt,
                source_label=item.evidence.source_label,
                group=outcomes.get(item.key, left_out)[0],
                explanation=outcomes.get(item.key, left_out)[1],
            )
            for item in shown
        ],
        total=len(items),
        page=min(page, pages),
        pages=pages,
        before=_budget(before, settings),
        after=_budget(after, settings),
        fits=_fits(before, after, settings),
    )


def commit(ws: Workspace, job_id: UUID, excluded: set[str], key: bytes, settings: Settings) -> store.Job:
    store.expire(ws)
    owner = staging.required(ws, job_id, "READY")
    items = [i for i in _items(ws, owner) if i.key not in excluded]
    if not items:
        raise ApiError(422, "NOTHING_SELECTED", "Nothing is ticked. Tick at least one item, or discard the import.")
    before = store.memories_and_bytes(ws)
    outcomes, session_id = _write(ws, owner, items, key)
    after = store.memories_and_bytes(ws)
    if not _fits(before, after, settings):
        raise ApiError(
            409,
            "BUDGET_EXCEEDED",
            "This import does not fit your free space. Untick items or forget older memories, then save again.",
        )
    processed = [p for p in store.parts(ws, job_id) if p.state == "EXTRACTED" and p.skip_reason != "IMPORT_FULL"]
    store.remember(ws, owner, [p.item_hash for p in processed])
    counts = dict(owner.counts) | {
        "parts": len(store.parts(ws, job_id)),
        "saved": dict(Counter(group for group, _ in outcomes.values())),
    }
    store.delete_parts(ws, job_id)
    store.update_job(ws, job_id, status="SAVED", session_id=session_id, counts=counts)
    memory.audit(ws, "IMPORT_SAVED", "SESSION", session_id)
    return staging.required(ws, job_id)


def undo(ws: Workspace, job_id: UUID, key: bytes) -> store.Job:
    """Everything the import added is forgotten through the ordinary Forget path."""
    owner = staging.required(ws, job_id, "SAVED")
    if owner.session_id is not None:
        state = memory.load_state(ws)
        if any(s.id == owner.session_id and s.forgotten_at is None for s in state.sessions):
            request = v.ForgetConfirm(
                target_kind=ForgetTargetKind.SESSION,
                target_id=owner.session_id,
                expected_revision=state.revision,
                confirm=True,
            )
            service.confirm_forget(ws, request, key)
    store.forget_seen(ws, job_id)
    store.update_job(ws, job_id, status="UNDONE")
    return staging.required(ws, job_id)


def drop_forgotten(ws: Workspace, key: bytes) -> None:
    """Forgotten input ends a waiting import for good (ADR-002, EC-106). Nothing sensitive is recorded."""
    owner = store.active_job(ws, lock=True)
    if owner is None:
        return
    matcher = exclusions.Matcher(memory.load_state(ws).exclusions, key)
    if any(matcher.text(p.content) or matcher.origin(p.origin_ref) for p in store.parts(ws, owner.id)):
        store.delete_parts(ws, owner.id)
        store.update_job(ws, owner.id, status="FAILED", reason="INPUT_FORGOTTEN")
