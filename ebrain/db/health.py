"""Readiness: can the restricted runtime role reach the database and see the expected schema?"""

from typing import Literal

import psycopg

from ebrain.settings import DatabaseSettings

DatabaseState = Literal["ok", "unavailable", "not_configured", "over_privileged"]
SCHEMA_BASELINE = "0003"


def check(settings: DatabaseSettings | None, timeout: int = 5) -> tuple[DatabaseState, str | None]:
    if settings is None:
        return "not_configured", None
    try:
        with psycopg.connect(settings.url, password=settings.password, connect_timeout=timeout) as db:
            privileged = db.execute(
                "select rolsuper or rolbypassrls or rolcreaterole or rolcreatedb "
                "from pg_roles where rolname = current_user"
            ).fetchone()
            if privileged is None or privileged[0]:
                return "over_privileged", None
            row = db.execute("select value from ebrain.app_meta where key = 'baseline'").fetchone()
    except psycopg.Error:
        return "unavailable", None  # messages can echo connection details, so none is passed on
    return ("ok", str(row[0])) if row else ("unavailable", None)
