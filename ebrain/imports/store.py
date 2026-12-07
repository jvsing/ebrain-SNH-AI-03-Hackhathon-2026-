"""SQL of the import staging tables. Every call runs inside the caller's own workspace transaction."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from ebrain.contracts import views as v
from ebrain.db.access import Database, Workspace

ACTIVE = ("STAGING", "WAITING_AGENT", "READY")
_JOB = "id,kind,label,project,parser_version,status,reason,session_id,counts,created_at,expires_at"
_PART = (
    "id,job_id,seq,source_label,origin_ref,source_date,item_hash,content,state,lease_grant,"
    "leased_until,attempts,candidates,skip_reason"
)


@dataclass(frozen=True)
class Job:
    id: UUID
    kind: v.ImportKind
    label: str
    project: str
    parser_version: str
    status: v.ImportStatus
    reason: str | None
    session_id: UUID | None
    counts: dict[str, Any]
    created_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class Part:
    id: UUID
    job_id: UUID
    seq: int
    source_label: str
    origin_ref: str | None
    source_date: datetime | None
    item_hash: str
    content: str
    state: str
    lease_grant: str | None
    leased_until: datetime | None
    attempts: int
    candidates: list[dict[str, Any]] | None
    skip_reason: str | None


def purge_expired(database: Database) -> None:
    """Deletes expired staged text of every account. With no workspace set, row-level security lets this
    statement reach expired parts only; it reads and returns nothing. It must never run with a workspace set."""
    with database.transaction() as db:
        db.execute("delete from ebrain.import_part")


def expire(ws: Workspace) -> None:
    rows = ws.db.execute(
        "update ebrain.import_job set status = 'EXPIRED' where workspace_id = %s and status = any(%s) "
        "and expires_at <= now() returning id",
        (ws.workspace_id, list(ACTIVE)),
    ).fetchall()
    for row in rows:
        delete_parts(ws, row[0])


def create_job(ws: Workspace, job_id: UUID, kind: str, label: str, project: str, parser_version: str) -> None:
    ws.db.execute(
        "insert into ebrain.import_job (workspace_id,id,kind,label,project,parser_version,status,expires_at) "
        "values (%s,%s,%s,%s,%s,%s,'STAGING',now() + interval '24 hours')",
        (ws.workspace_id, job_id, kind, label, project, parser_version),
    )


def job(ws: Workspace, job_id: UUID, *, lock: bool = False) -> Job | None:
    suffix = " for update" if lock else ""
    row = ws.db.execute(
        f"select {_JOB} from ebrain.import_job where workspace_id = %s and id = %s{suffix}",  # noqa: S608
        (ws.workspace_id, job_id),
    ).fetchone()
    return Job(*row) if row else None


def jobs(ws: Workspace) -> list[Job]:
    rows = ws.db.execute(
        f"select {_JOB} from ebrain.import_job where workspace_id = %s order by created_at desc, id limit 20",  # noqa: S608
        (ws.workspace_id,),
    ).fetchall()
    return [Job(*row) for row in rows]


def active_job(ws: Workspace, *, lock: bool = False) -> Job | None:
    suffix = " for update" if lock else ""
    row = ws.db.execute(
        f"select {_JOB} from ebrain.import_job where workspace_id = %s and status = any(%s){suffix}",  # noqa: S608
        (ws.workspace_id, list(ACTIVE)),
    ).fetchone()
    return Job(*row) if row else None


def jobs_today(ws: Workspace) -> int:
    row = ws.db.execute(
        "select count(*) from ebrain.import_job where workspace_id = %s and created_at > now() - interval '1 day'",
        (ws.workspace_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def update_job(
    ws: Workspace,
    job_id: UUID,
    *,
    status: str | None = None,
    reason: str | None = None,
    session_id: UUID | None = None,
    counts: dict[str, Any] | None = None,
) -> None:
    ws.db.execute(
        "update ebrain.import_job set status = coalesce(%s, status), reason = coalesce(%s, reason), "
        "session_id = coalesce(%s, session_id), counts = coalesce(%s, counts), "
        "saved_at = case when %s = 'SAVED' then now() else saved_at end where workspace_id = %s and id = %s",
        (status, reason, session_id, Jsonb(counts) if counts is not None else None, status, ws.workspace_id, job_id),
    )


def add_part(
    ws: Workspace,
    part_id: UUID,
    owner: Job,
    seq: int,
    source_label: str,
    origin_ref: str | None,
    source_date: datetime | None,
    item_hash: str,
    content: str,
    redactions: int,
) -> None:
    ws.db.execute(
        "insert into ebrain.import_part (workspace_id,id,job_id,seq,source_label,origin_ref,source_date,item_hash,"
        "content,redaction_count,state,expires_at) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'PENDING',%s)",
        (
            ws.workspace_id,
            part_id,
            owner.id,
            seq,
            source_label,
            origin_ref,
            source_date,
            item_hash,
            content,
            redactions,
            owner.expires_at,
        ),
    )


def parts(ws: Workspace, job_id: UUID) -> list[Part]:
    rows = ws.db.execute(
        f"select {_PART} from ebrain.import_part where workspace_id = %s and job_id = %s order by seq",  # noqa: S608
        (ws.workspace_id, job_id),
    ).fetchall()
    return [Part(*row) for row in rows]


def part(ws: Workspace, part_id: UUID) -> Part | None:
    row = ws.db.execute(
        f"select {_PART} from ebrain.import_part where workspace_id = %s and id = %s for update",  # noqa: S608
        (ws.workspace_id, part_id),
    ).fetchone()
    return Part(*row) if row else None


def part_states(ws: Workspace, job_id: UUID) -> dict[str, int]:
    rows = ws.db.execute(
        "select state, count(*) from ebrain.import_part where workspace_id = %s and job_id = %s group by state",
        (ws.workspace_id, job_id),
    ).fetchall()
    return {row[0]: int(row[1]) for row in rows}


def lease(ws: Workspace, part_id: UUID, holder: str) -> None:
    ws.db.execute(
        "update ebrain.import_part set state = 'LEASED', lease_grant = %s, leased_until = now() + "
        "interval '15 minutes', attempts = attempts + 1 where workspace_id = %s and id = %s",
        (holder, ws.workspace_id, part_id),
    )


def settle(
    ws: Workspace,
    part_id: UUID,
    state: str,
    *,
    candidates: list[dict[str, Any]] | None = None,
    extracted_by: str | None = None,
    skip_reason: str | None = None,
) -> None:
    ws.db.execute(
        "update ebrain.import_part set state = %s, lease_grant = null, leased_until = null, candidates = %s, "
        "extracted_by = %s, skip_reason = %s where workspace_id = %s and id = %s",
        (
            state,
            Jsonb(candidates) if candidates is not None else None,
            extracted_by,
            skip_reason,
            ws.workspace_id,
            part_id,
        ),
    )


def delete_parts(ws: Workspace, job_id: UUID) -> None:
    ws.db.execute("delete from ebrain.import_part where workspace_id = %s and job_id = %s", (ws.workspace_id, job_id))


def staging_bytes(ws: Workspace) -> int:
    row = ws.db.execute(
        "select coalesce(sum(octet_length(content)), 0) from ebrain.import_part where workspace_id = %s",
        (ws.workspace_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def seen(ws: Workspace, kind: str, hashes: list[str]) -> dict[str, datetime]:
    rows = ws.db.execute(
        "select item_hash, imported_at from ebrain.import_seen where workspace_id = %s and kind = %s "
        "and item_hash = any(%s)",
        (ws.workspace_id, kind, hashes),
    ).fetchall()
    return {row[0]: row[1] for row in rows}


def remember(ws: Workspace, owner: Job, hashes: list[str]) -> None:
    with ws.db.cursor() as cursor:
        cursor.executemany(
            "insert into ebrain.import_seen (workspace_id,kind,item_hash,job_id) values (%s,%s,%s,%s) "
            "on conflict do nothing",
            [(ws.workspace_id, owner.kind, item, owner.id) for item in hashes],
        )


def forget_seen(ws: Workspace, job_id: UUID) -> None:
    ws.db.execute("delete from ebrain.import_seen where workspace_id = %s and job_id = %s", (ws.workspace_id, job_id))


def memories_and_bytes(ws: Workspace) -> tuple[int, int]:
    """The two budgeted figures, counted from stored rows: accepted current memories and stored evidence text."""
    row = ws.db.execute(
        "select (select count(*) from ebrain.claim_version v join ebrain.claim c "
        "on c.workspace_id = v.workspace_id and c.id = v.claim_id where v.workspace_id = %s "
        "and v.known_to is null and v.status = 'ACCEPTED' and c.forgotten_at is null), "
        "(select coalesce(sum(octet_length(content)), 0) from ebrain.evidence_item "
        "where workspace_id = %s and forgotten_at is null)",
        (ws.workspace_id, ws.workspace_id),
    ).fetchone()
    assert row is not None
    return int(row[0]), int(row[1])


def has_connection(ws: Workspace) -> bool:
    row = ws.db.execute(
        "select exists (select 1 from ebrain.mcp_grant where workspace_id = %s and revoked_at is null) or "
        "exists (select 1 from ebrain.memory_session where workspace_id = %s "
        "and agent_kind in ('CLAUDE_CODE','CODEX'))",
        (ws.workspace_id, ws.workspace_id),
    ).fetchone()
    return bool(row and row[0])
