"""Persistence for OAuth clients, credentials and a user's remote tool connections."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from psycopg.types.json import Jsonb

from ebrain.auth.supabase import Principal
from ebrain.contracts.views import ConnectionView
from ebrain.db.access import Connection, Database, Workspace

Kind = Literal["CODE", "ACCESS", "REFRESH"]
REGISTRATION_LOCK = 376202603
ACCESS_TTL = 3600
REFRESH_TTL = 30 * 24 * 3600
CODE_TTL = 300


class RegistrationLimit(Exception):
    pass


class InvalidCredential(Exception):
    pass


@dataclass(frozen=True)
class TokenRow:
    user_id: UUID
    grant_id: UUID | None
    client_id: str
    resource: str
    scopes: list[str]
    expires_at: datetime
    code_challenge: str | None
    redirect_uri: str | None
    redirect_explicit: bool | None
    web_binding: bytes | None


@dataclass(frozen=True)
class Grant:
    id: UUID
    principal: Principal
    workspace_id: UUID
    label: str


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def register_client(
    database: Database,
    client_id: str,
    name: str,
    label: str,
    redirects: list[str],
    info: dict[str, object],
    secret_hash: str | None,
    registration_key: str,
) -> None:
    with database.transaction() as db:
        db.execute("select pg_advisory_xact_lock(%s)", (REGISTRATION_LOCK,))
        db.execute("delete from ebrain.mcp_client where last_used_at is null and created_at < now() - interval '1 day'")
        count = db.execute(
            "select count(*), count(*) filter (where registration_key = %s and created_at > now() - interval '1 hour') "
            "from ebrain.mcp_client",
            (registration_key,),
        ).fetchone()
        assert count is not None
        if count[0] >= 2000 or count[1] >= 10:
            raise RegistrationLimit
        db.execute(
            "insert into ebrain.mcp_client (client_id, client_name, label, redirect_uris, info, secret_hash, "
            "registration_key) values (%s,%s,%s,%s,%s,%s,%s)",
            (client_id, name, label, Jsonb(redirects), Jsonb(info), secret_hash, registration_key),
        )


def client(database: Database, client_id: str) -> tuple[dict[str, object], str | None] | None:
    with database.transaction() as db:
        row = db.execute(
            "select info, secret_hash from ebrain.mcp_client where client_id = %s", (client_id,)
        ).fetchone()
    return (row[0], row[1]) if row else None


def _issue(
    db: Connection,
    *,
    kind: Kind,
    user_id: UUID,
    grant_id: UUID | None,
    client_id: str,
    resource: str,
    scopes: list[str],
    ttl: int,
    web_binding: bytes,
    challenge: str | None = None,
    redirect: str | None = None,
    explicit: bool | None = None,
) -> str:
    token = secrets.token_urlsafe(32)
    db.execute(
        "insert into ebrain.mcp_token (token_hash,kind,user_id,grant_id,client_id,resource,scopes,expires_at,"
        "code_challenge,redirect_uri,redirect_uri_explicit,web_binding) "
        "values (%s,%s,%s,%s,%s,%s,%s,now()+make_interval(secs=>%s),%s,%s,%s,%s)",
        (
            digest(token),
            kind,
            user_id,
            grant_id,
            client_id,
            resource,
            scopes,
            ttl,
            challenge,
            redirect,
            explicit,
            web_binding,
        ),
    )
    return token


def issue_code(
    ws: Workspace,
    client_id: str,
    resource: str,
    scopes: list[str],
    challenge: str,
    redirect: str,
    explicit: bool,
    web_binding: bytes,
) -> str:
    if not ws.db.execute("select 1 from ebrain.mcp_client where client_id = %s for key share", (client_id,)).fetchone():
        raise InvalidCredential
    return _issue(
        ws.db,
        kind="CODE",
        user_id=ws.user_id,
        grant_id=None,
        client_id=client_id,
        resource=resource,
        scopes=scopes,
        ttl=CODE_TTL,
        web_binding=web_binding,
        challenge=challenge,
        redirect=redirect,
        explicit=explicit,
    )


def token_row(db: Connection, token_hash: str, kind: Kind, resource: str) -> TokenRow | None:
    found = db.execute(
        "select user_id,grant_id,client_id,resource,scopes,expires_at,"
        "code_challenge,redirect_uri,redirect_uri_explicit,web_binding "
        "from ebrain.mcp_token where token_hash = %s and kind = %s and resource = %s "
        "and revoked_at is null and used_at is null and expires_at > now()",
        (token_hash, kind, resource),
    ).fetchone()
    return TokenRow(*found) if found else None


def active_grant(db: Connection, grant_id: UUID | None, *, lock: bool = False) -> Grant | None:
    if grant_id is None:
        return None
    statement = (
        "select id,user_id,workspace_id,label,github_login from ebrain.mcp_grant where id = %s and revoked_at is null"
    )
    row = db.execute(statement + (" for update" if lock else ""), (grant_id,)).fetchone()  # noqa: S608
    return Grant(row[0], Principal(row[1], row[4], str(row[0]), 0), row[2], row[3]) if row else None


def _connect(db: Connection, token: TokenRow, label: str) -> UUID:
    grant = db.execute(
        "insert into ebrain.mcp_grant (user_id,workspace_id,label,client_id,github_login) "
        "select p.user_id,w.workspace_id,%s,%s,p.github_login from ebrain.user_profile p "
        "join ebrain.workspace w on w.owner_user_id = p.user_id where p.user_id = %s "
        "on conflict (user_id,label) where revoked_at is null do update set "
        "client_id = excluded.client_id, github_login = excluded.github_login returning id",
        (label, token.client_id, token.user_id),
    ).fetchone()
    if grant is None:
        raise InvalidCredential
    db.execute("update ebrain.mcp_client set last_used_at = now() where client_id = %s", (token.client_id,))
    return UUID(str(grant[0]))


def exchange(
    database: Database,
    raw: str,
    kind: Kind,
    client_id: str,
    label: str,
    resource: str,
    scopes: list[str] | None = None,
) -> tuple[str, str, list[str]]:
    token_hash = digest(raw)
    with database.by_token(token_hash) as db:
        token = token_row(db, token_hash, kind, resource)
        if token is None or token.client_id != client_id or token.web_binding is None:
            raise InvalidCredential
        if kind == "CODE":
            # Serialize new grants with sign-out everywhere, including codes issued before sign-out.
            db.execute("select 1 from ebrain.user_profile where user_id = %s for no key update", (token.user_id,))
            if not db.execute(
                "select 1 from ebrain.mcp_client where client_id = %s for update", (client_id,)
            ).fetchone():
                raise InvalidCredential
            grant_id = _connect(db, token, label)
        else:
            grant = active_grant(db, token.grant_id, lock=True)
            if grant is None:
                raise InvalidCredential
            grant_id = grant.id
        changed = db.execute(
            "update ebrain.mcp_token set used_at = now() where token_hash = %s "
            "and used_at is null and revoked_at is null and expires_at > now() returning 1",
            (token_hash,),
        ).fetchone()
        if changed is None:
            raise InvalidCredential
        granted_scopes = token.scopes if scopes is None else scopes
        access = _issue(
            db,
            kind="ACCESS",
            user_id=token.user_id,
            grant_id=grant_id,
            client_id=client_id,
            resource=resource,
            scopes=granted_scopes,
            ttl=ACCESS_TTL,
            web_binding=token.web_binding,
        )
        refresh = _issue(
            db,
            kind="REFRESH",
            user_id=token.user_id,
            grant_id=grant_id,
            client_id=client_id,
            resource=resource,
            scopes=granted_scopes,
            ttl=REFRESH_TTL,
            web_binding=token.web_binding,
        )
    return access, refresh, granted_scopes


def touch(ws: Workspace, grant_id: UUID, *, wrote: bool = False) -> None:
    ws.db.execute(
        "update ebrain.mcp_grant set "
        "last_used_at = case when last_used_at is null or last_used_at <= now() - interval '1 minute' "
        "then now() else last_used_at end, "
        "last_write_at = case when %s and (last_write_at is null or last_write_at <= now() - interval '1 minute') "
        "then now() else last_write_at end where id = %s and revoked_at is null and "
        "(last_used_at is null or last_used_at <= now() - interval '1 minute' or "
        "(%s and (last_write_at is null or last_write_at <= now() - interval '1 minute')))",
        (wrote, grant_id, wrote),
    )


def list_grants(ws: Workspace, live: set[bytes]) -> list[ConnectionView]:
    """A grant whose authorizing browser session is gone cannot be used until the person reconnects."""
    rows = ws.db.execute(
        "select g.id,g.label,g.created_at,g.last_used_at,g.last_write_at,"
        "case when g.revoked_at is not null then 'disconnected' "
        "when not exists (select 1 from ebrain.mcp_token t where t.grant_id = g.id and t.revoked_at is null "
        "and t.used_at is null and t.expires_at > now() and t.web_binding = any(%s)) then 'reconnect' "
        "when g.last_write_at is not null then 'working' else 'connected' end "
        "from ebrain.mcp_grant g where g.workspace_id = %s order by g.created_at desc, g.id",
        (list(live), ws.workspace_id),
    ).fetchall()
    return [
        ConnectionView(
            id=row[0], label=row[1], created_at=row[2], last_used_at=row[3], last_write_at=row[4], state=row[5]
        )
        for row in rows
    ]


def revoke_grant(db: Connection, grant_id: UUID) -> bool:
    found = db.execute(
        "update ebrain.mcp_grant set revoked_at = coalesce(revoked_at, now()) where id = %s returning 1", (grant_id,)
    ).fetchone()
    if found is not None:
        db.execute(
            "update ebrain.mcp_token set revoked_at = now() where grant_id = %s and revoked_at is null", (grant_id,)
        )
    return found is not None


def revoke_binding(database: Database, user_id: UUID, binding: bytes) -> None:
    with database.transaction(user_id) as db:
        # Match the exchange lock order so a refresh cannot create a successor behind this revocation.
        db.execute("select 1 from ebrain.user_profile where user_id = %s for no key update", (user_id,))
        db.execute("select id from ebrain.mcp_grant where user_id = %s order by id for update", (user_id,))
        db.execute(
            "update ebrain.mcp_token set revoked_at = now() "
            "where user_id = %s and web_binding = %s and revoked_at is null",
            (user_id, binding),
        )
        db.execute(
            "update ebrain.mcp_grant g set revoked_at = now() where user_id = %s and revoked_at is null "
            "and not exists (select 1 from ebrain.mcp_token t where t.grant_id = g.id "
            "and t.revoked_at is null and t.used_at is null and t.expires_at > now())",
            (user_id,),
        )


def revoke_all(database: Database, user_id: UUID) -> None:
    with database.transaction(user_id) as db:
        db.execute("select 1 from ebrain.user_profile where user_id = %s for no key update", (user_id,))
        db.execute(
            "update ebrain.mcp_grant set revoked_at = now() where user_id = %s and revoked_at is null",
            (user_id,),
        )
        db.execute(
            "update ebrain.mcp_token set revoked_at = now() where user_id = %s and revoked_at is null",
            (user_id,),
        )
