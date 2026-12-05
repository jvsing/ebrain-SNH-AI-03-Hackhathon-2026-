"""Serve the React app locally with a disposable database and a stand-in for sign-in."""

import argparse
import os
import re
import secrets
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit

import psycopg
import uvicorn
from psycopg import sql
from starlette.requests import Request
from starlette.responses import PlainTextResponse, RedirectResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from fake_auth import FakeAuth  # noqa: E402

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
    database: DatabaseSettings, app_url: str, port: int, *, fake: FakeAuth | None = None, mode: str = "react"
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
    auth = fake if fake is not None else FakeAuth(LocalAuth)
    auth.revoke_on_logout = True

    async def local_sign_in(request: Request) -> Response:
        target = request.query_params.get("redirect_to", "")
        prefix = f"{app_url}{CALLBACK_PATH}?flow="
        if not target.startswith(prefix) or not re.fullmatch(r"[\w-]{22}", target.removeprefix(prefix), re.ASCII):
            return PlainTextResponse("Callback unavailable.", status_code=400)
        return RedirectResponse(f"{target}&code=dev", status_code=303, headers={"Cache-Control": "no-store"})

    settings = Settings(app_url, port, True, auth.client.settings, database, secrets.token_bytes(32))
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
        app = create_dev_app(database, options.origin, options.port)
        uvicorn.run(app, host="127.0.0.1", port=options.port, access_log=False)


if __name__ == "__main__":
    main()
