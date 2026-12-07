"""Serve the React app locally with a disposable database and a stand-in for sign-in."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit

import httpx
import psycopg
import uvicorn
from psycopg import sql
from starlette.requests import Request
from starlette.responses import PlainTextResponse, RedirectResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from fake_auth import FakeAuth, github_identity  # noqa: E402

from ebrain.auth.supabase import SupabaseAuth  # noqa: E402
from ebrain.auth.web_session import CALLBACK_PATH  # noqa: E402
from ebrain.runtime import build  # noqa: E402
from ebrain.server import create_app  # noqa: E402
from ebrain.settings import DatabaseSettings, Settings  # noqa: E402


def local_database_url(url: str) -> str:
    parts = urlsplit(url)
    if (
        parts.scheme != "postgresql"
        or parts.hostname not in ("localhost", "127.0.0.1")
        or parts.query
        or parts.fragment
        or "," in parts.netloc
    ):
        raise ValueError("EBRAIN_TEST_DB_URL must be a PostgreSQL URL for a disposable loopback database")
    # Pin libpq to IPv4 loopback, including when PGHOSTADDR exists in the parent environment.
    return urlunsplit(parts._replace(query="hostaddr=127.0.0.1"))


class LocalAuth(SupabaseAuth):
    def authorize_url(self, redirect_to: str, challenge: str) -> str:
        return f"/dev/sign-in?{urlencode({'redirect_to': redirect_to})}"


class BrowserAuth(FakeAuth):
    """Two synthetic accounts on one local provider, including scoped provider logout."""

    def __init__(self):
        super().__init__(LocalAuth)
        self.accounts = {"dev": self.user_id, "dev-secondary": str(uuid.uuid4())}
        self.access = {}
        self.refresh = {}

    def handle(self, request):
        if self.fail_with:
            return super().handle(request)
        path = request.url.path.rsplit("/", 1)[-1]
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if path == "token":
            body = json.loads(request.content)
            if request.url.params.get("grant_type") == "refresh_token":
                identity = self.refresh.pop(body.get("refresh_token"), None)
            else:
                user_id = self.accounts.get(body.get("auth_code"))
                identity = (user_id, uuid.uuid4().hex) if user_id else None
            if not identity:
                return httpx.Response(400)
            user_id, session_id = identity
            access = self.token(sub=user_id, session_id=session_id, jti=uuid.uuid4().hex)
            refresh = uuid.uuid4().hex
            self.access[access] = self.refresh[refresh] = identity
            return httpx.Response(200, json={"access_token": access, "refresh_token": refresh, "expires_in": 600})
        identity = self.access.get(token)
        if not identity:
            return httpx.Response(401)
        user_id, _ = identity
        if path == "user":
            login = "synthetic-dev" if user_id == self.user_id else "synthetic-secondary"
            return httpx.Response(200, json={"id": user_id, "identities": [github_identity(user_name=login)]})
        if path == "logout":
            if self.revoke_on_logout and self.logout_status == 204:
                global_scope = request.url.params.get("scope") == "global"
                for tokens in (self.access, self.refresh):
                    for key, owner in list(tokens.items()):
                        if owner == identity or (global_scope and owner[0] == user_id):
                            tokens.pop(key, None)
            return httpx.Response(self.logout_status)
        return httpx.Response(404)


@contextmanager
def disposable_settings(admin: str) -> Iterator[DatabaseSettings]:
    admin = local_database_url(admin)
    parts = urlsplit(admin)
    name = f"ebrain_ui_{secrets.token_hex(8)}"
    with psycopg.connect(admin, autocommit=True) as db:
        db.execute(sql.SQL("create database {}").format(sql.Identifier(name)))
        try:
            migration = urlunsplit(parts._replace(path=f"/{name}"))
            env = {**os.environ, "EBRAIN_MIGRATION_URL": migration}
            subprocess.run(  # noqa: S603
                [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True
            )
            # The local PostgreSQL test container trusts connections from this computer.
            yield DatabaseSettings(
                f"postgresql://ebrain_app@127.0.0.1:{parts.port or 5432}/{name}?hostaddr=127.0.0.1", ""
            )
        finally:
            db.execute(sql.SQL("drop database {} with (force)").format(sql.Identifier(name)))


def create_dev_app(
    database: DatabaseSettings,
    app_url: str,
    port: int,
    *,
    fake: FakeAuth | None = None,
    mode: str = "react",
    remote_mcp: bool = False,
    imports: bool = False,
) -> ASGIApp:
    parts = urlsplit(app_url)
    if (
        parts.scheme not in ("https", "http")
        or parts.hostname not in ("127.0.0.1", "localhost")
        or parts.username is not None
        or parts.path
        or parts.query
        or parts.fragment
    ):
        raise ValueError("The browser origin must be a loopback address")
    db = urlsplit(database.url)
    expected_user = f"ebrain_app@127.0.0.1:{db.port}" if db.port else "ebrain_app@127.0.0.1"
    if db.scheme != "postgresql" or db.netloc != expected_user or db.query != "hostaddr=127.0.0.1" or db.fragment:
        raise ValueError("The React test app must use a local restricted database")
    auth = fake if fake is not None else BrowserAuth()
    auth.revoke_on_logout = True

    async def local_sign_in(request: Request) -> Response:
        target = request.query_params.get("redirect_to", "")
        prefix = f"{app_url}{CALLBACK_PATH}?flow="
        if not target.startswith(prefix) or not re.fullmatch(r"[\w-]{22}", target.removeprefix(prefix), re.ASCII):
            return PlainTextResponse("Callback unavailable.", status_code=400)
        code = "dev-secondary" if request.headers.get("x-ebrain-test-account") == "secondary" else "dev"
        return RedirectResponse(f"{target}&code={code}", status_code=303, headers={"Cache-Control": "no-store"})

    settings = Settings(
        app_url,
        port,
        True,
        auth.client.settings,
        database,
        secrets.token_bytes(32),
        remote_mcp=remote_mcp,
        remote_allow=frozenset({"*"}),
        import_enabled=imports,
    )
    return create_app(
        build(settings, auth.client),
        mode=mode,
        dist=ROOT / "frontend" / "dist",
        extra_routes=(Route("/dev/sign-in", local_sign_in),),
    )


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--port", type=int, default=8000)
    args.add_argument("--origin", default="http://127.0.0.1:5173")
    options = args.parse_args()
    with disposable_settings(os.environ.get("EBRAIN_TEST_DB_URL", "")) as database:
        app = create_dev_app(
            database,
            options.origin,
            options.port,
            remote_mcp=os.environ.get("EBRAIN_REMOTE_MCP") == "on",
            imports=os.environ.get("EBRAIN_IMPORT") == "on",
        )
        uvicorn.run(app, host="127.0.0.1", port=options.port, access_log=False)


if __name__ == "__main__":
    main()
