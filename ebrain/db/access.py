"""Scoped data access (ADR-003, D-31).

User and workspace come only from the verified principal. Every request is one transaction, on the
restricted role, with app.user_id and app.workspace_id set for that transaction alone. Forced row-level
security enforces the scope; the queries filter by workspace as well. Parameterized SQL only.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import psycopg

from ebrain.auth.supabase import Principal
from ebrain.settings import DatabaseSettings

log = logging.getLogger(__name__)

CONNECT_TIMEOUT = 5
Connection = psycopg.Connection[Any]


class DatabaseUnavailable(Exception):
    """No usable restricted database. Carries no detail: driver messages can echo content or connection data."""


class NoticeRequired(Exception):
    """The current notice is not acknowledged, so nothing of the user's is provisioned or touched (BR-045)."""


@dataclass
class Workspace:
    db: Connection
    user_id: UUID
    workspace_id: UUID
    revision: int  # the event head, read while the workspace row is locked and advanced by writes


@dataclass(frozen=True)
class Identity:
    notice_version: str | None
    workspace_id: UUID | None


_SETUP = """
select set_config('app.user_id', %s, true),
       set_config('app.workspace_id', '', true),
       set_config('app.token_hash', '', true),
       set_config('TimeZone', 'UTC', true),
       set_config('lock_timeout', '15s', true),
       set_config('statement_timeout', '30s', true),
       (select rolsuper or rolbypassrls from pg_roles where rolname = current_user)
"""

_IDENTITY = """
select p.notice_version, w.workspace_id
  from ebrain.user_profile p
  left join ebrain.workspace w on w.owner_user_id = p.user_id
 where p.user_id = %s
"""


class Database:
    def __init__(self, settings: DatabaseSettings | None) -> None:
        self.settings = settings

    @property
    def configured(self) -> bool:
        return self.settings is not None

    @contextmanager
    def transaction(self, user_id: UUID | None = None) -> Iterator[Connection]:
        if self.settings is None:
            raise DatabaseUnavailable
        try:
            # prepare_threshold=None: a transaction-mode pooler cannot keep prepared statements.
            with psycopg.connect(
                self.settings.url,
                password=self.settings.password,
                connect_timeout=CONNECT_TIMEOUT,
                prepare_threshold=None,
            ) as db:
                row = db.execute(_SETUP, (str(user_id) if user_id else "",)).fetchone()
                if row is None or row[-1] is not False:
                    log.error("the database role may bypass row-level security; refusing to use it")
                    raise DatabaseUnavailable
                yield db  # committed when the block ends normally, rolled back on any exception
        except psycopg.Error as error:
            log.error("database error: %s %s", type(error).__name__, error.sqlstate)  # never the message
            raise DatabaseUnavailable from None

    @contextmanager
    def by_token(self, token_hash: str) -> Iterator[Connection]:
        """Enter the owner scope only after a lookup through the exact-hash RLS policy."""
        with self.transaction() as db:
            db.execute("select set_config('app.token_hash', %s, true)", (token_hash,))
            row = db.execute("select user_id from ebrain.mcp_token where token_hash = %s", (token_hash,)).fetchone()
            db.execute(
                "select set_config('app.user_id', %s, true), set_config('app.token_hash', '', true)",
                (str(row[0]) if row else "",),
            )
            yield db

    def identity(self, principal: Principal) -> Identity:
        with self.transaction(principal.user_id) as db:
            row = db.execute(_IDENTITY, (principal.user_id,)).fetchone()
        return Identity(row[0], row[1]) if row else Identity(None, None)

    def acknowledge(self, principal: Principal, notice_version: str) -> UUID:
        """Stores the acknowledgment and creates the one Personal workspace. Safe to repeat."""
        with self.transaction(principal.user_id) as db:
            before = db.execute(_IDENTITY, (principal.user_id,)).fetchone()
            db.execute(
                "insert into ebrain.user_profile as p (user_id, github_login, notice_version, notice_acknowledged_at) "
                "values (%s, %s, %s, now()) on conflict (user_id) do update set "
                "github_login = excluded.github_login, notice_version = excluded.notice_version, "
                "notice_acknowledged_at = case when p.notice_version = excluded.notice_version "
                "then p.notice_acknowledged_at else excluded.notice_acknowledged_at end",
                (principal.user_id, principal.github_login, notice_version),
            )
            db.execute(
                "insert into ebrain.workspace (owner_user_id) values (%s) on conflict (owner_user_id) do nothing",
                (principal.user_id,),
            )
            row = db.execute(
                "select workspace_id from ebrain.workspace where owner_user_id = %s", (principal.user_id,)
            ).fetchone()
            if row is None:
                raise DatabaseUnavailable
            workspace_id: UUID = row[0]
            _enter(db, workspace_id)
            if before is None or before[0] != notice_version:
                db.execute(
                    "insert into ebrain.audit_event (workspace_id, actor_user_id, action, reason_code) "
                    "values (%s, %s, 'NOTICE_ACKNOWLEDGED', %s)",
                    (workspace_id, principal.user_id, notice_version),
                )
        return workspace_id

    @contextmanager
    def workspace(self, principal: Principal, notice_version: str, *, write: bool = False) -> Iterator[Workspace]:
        """The caller's own workspace, its row locked: exclusively to write, shared to read a consistent state."""
        with self.transaction(principal.user_id) as db:
            row = db.execute(_IDENTITY, (principal.user_id,)).fetchone()
            if row is None or row[0] != notice_version or row[1] is None:
                raise NoticeRequired
            workspace_id: UUID = row[1]
            _enter(db, workspace_id)
            lock = "for update" if write else "for share"
            head = db.execute(
                "select event_head_seq from ebrain.workspace where workspace_id = %s " + lock,  # noqa: S608
                (workspace_id,),
            ).fetchone()
            if head is None:
                raise DatabaseUnavailable
            yield Workspace(db, principal.user_id, workspace_id, int(head[0]))


def _enter(db: Connection, workspace_id: UUID) -> None:
    db.execute("select set_config('app.workspace_id', %s, true)", (str(workspace_id),))
