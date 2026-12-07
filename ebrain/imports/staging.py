"""Puts untrusted text into staging: secrets removed, injected instructions left out, nothing becomes memory."""

import hashlib
from uuid import UUID

from ebrain.api.errors import ApiError, not_found
from ebrain.api.ids import new_id
from ebrain.contracts import views as v
from ebrain.contracts.submission import MAX_CONTENT
from ebrain.db.access import Workspace
from ebrain.engine import screening
from ebrain.settings import Settings

from . import store

MAX_PARTS = 200


def create(ws: Workspace, request: v.ImportCreate, settings: Settings) -> store.Job:
    store.expire(ws)
    if store.active_job(ws) is not None:
        raise ApiError(409, "IMPORT_RUNNING", "An import is already waiting. Finish or discard it first.")
    if store.jobs_today(ws) >= settings.imports_per_day:
        raise ApiError(429, "IMPORT_DAILY_LIMIT", "You reached today's import limit. Try again tomorrow.")
    job_id = new_id()
    store.create_job(
        ws,
        job_id,
        request.kind,
        screening.redact(request.label).text[:200],
        screening.redact(request.project).text[:200],
        request.parser_version,
    )
    return required(ws, job_id)


def required(ws: Workspace, job_id: UUID, *states: str) -> store.Job:
    found = store.job(ws, job_id, lock=bool(states))
    if found is None:
        raise not_found()
    if states and found.status not in states:
        raise ApiError(409, "IMPORT_STATE", "This import has moved on. Reload the page to see its state.")
    return found


def add(ws: Workspace, job_id: UUID, parts: list[v.ImportPartInput], settings: Settings) -> store.Job:
    owner = required(ws, job_id, "STAGING")
    counts = dict(owner.counts)
    present = {part.item_hash for part in store.parts(ws, job_id)}
    sequence = max((part.seq for part in store.parts(ws, job_id)), default=0)
    used = store.staging_bytes(ws)
    prepared = []
    for given in parts:
        redaction = screening.redact(given.content)
        text = redaction.text[:MAX_CONTENT]
        label = screening.redact(given.source_label).text[:200]
        origin = screening.redact(given.origin_ref).text[:200] if given.origin_ref else None
        if screening.looks_like_injection(given.content) or screening.looks_like_injection(given.source_label):
            counts["skipped_injection"] = counts.get("skipped_injection", 0) + 1
            continue
        digest = hashlib.sha256(f"{origin or label}\x00{text}".encode()).hexdigest()
        prepared.append((given, text, label, origin, digest, redaction.count))
    earlier = store.seen(ws, owner.kind, [item[4] for item in prepared])
    for given, text, label, origin, digest, redactions in prepared:
        if digest in earlier:
            counts["already_imported"] = counts.get("already_imported", 0) + 1
            counts["already_imported_on"] = earlier[digest].isoformat()
            continue
        if digest in present:
            continue
        if len(present) >= MAX_PARTS:
            counts["over_limit"] = counts.get("over_limit", 0) + 1
            continue
        used += len(text.encode())
        if used > settings.staging_bytes:
            raise ApiError(409, "STAGING_FULL", "This is more text than one import can hold. Choose less and retry.")
        sequence += 1
        present.add(digest)
        counts["redactions"] = counts.get("redactions", 0) + redactions
        store.add_part(ws, new_id(), owner, sequence, label, origin, given.source_date, digest, text, redactions)
    store.update_job(ws, job_id, counts=counts)
    return required(ws, job_id)


def finish(ws: Workspace, job_id: UUID) -> store.Job:
    owner = required(ws, job_id, "STAGING")
    if store.part_states(ws, job_id):
        store.update_job(ws, job_id, status="WAITING_AGENT")
    else:
        reason = "ALREADY_IMPORTED" if owner.counts.get("already_imported") else "NOTHING_TO_IMPORT"
        store.update_job(ws, job_id, status="FAILED", reason=reason)
    return required(ws, job_id)


def discard(ws: Workspace, job_id: UUID) -> store.Job:
    required(ws, job_id, *store.ACTIVE)
    store.delete_parts(ws, job_id)
    store.update_job(ws, job_id, status="DISCARDED")
    return required(ws, job_id)


def view(ws: Workspace, owner: store.Job) -> v.ImportJobView:
    states = store.part_states(ws, owner.id)
    counts = owner.counts
    total = sum(states.values()) or int(counts.get("parts", 0))
    done = states.get("EXTRACTED", 0) + states.get("SKIPPED", 0)
    return v.ImportJobView(
        id=owner.id,
        kind=owner.kind,
        label=owner.label,
        project=owner.project,
        status=owner.status,
        reason=owner.reason,
        created_at=owner.created_at,
        expires_at=owner.expires_at,
        parts_total=total,
        parts_done=done if states else total,
        skipped_injection=counts.get("skipped_injection", 0),
        already_imported=counts.get("already_imported", 0),
        already_imported_on=counts.get("already_imported_on"),
        redactions=counts.get("redactions", 0),
        over_limit=counts.get("over_limit", 0),
        rejected_claims=counts.get("rejected_claims", 0),
        skipped_files=counts.get("skipped_files", []),
        saved=counts.get("saved", {}),
    )
