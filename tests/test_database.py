"""Migrations on a real PostgreSQL, and isolation as the restricted runtime role.

Needs EBRAIN_TEST_DB_URL: a superuser URL of a DISPOSABLE database server. Skipped otherwise.
"""

import os
import secrets
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
ADMIN = os.environ.get("EBRAIN_TEST_DB_URL", "")
pytestmark = pytest.mark.skipif(not ADMIN, reason="EBRAIN_TEST_DB_URL not set")
APP_PASSWORD = secrets.token_hex(16)  # generated per run; nothing fixed to leak


def database_url(name, user=None, password=None):
    parts = urlparse(ADMIN)
    netloc = parts.netloc if user is None else f"{user}:{password}@{parts.hostname}:{parts.port or 5432}"
    return urlunparse(parts._replace(netloc=netloc, path="/" + name))


@pytest.fixture(scope="module")
def database():
    if urlparse(ADMIN).hostname not in ("127.0.0.1", "localhost"):
        pytest.fail("EBRAIN_TEST_DB_URL must point at a local disposable server")
    name = "ebrain_test_" + uuid.uuid4().hex[:10]
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute(f'create database "{name}"')
    env = dict(os.environ, EBRAIN_MIGRATION_URL=database_url(name))
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True)
    with psycopg.connect(database_url(name), autocommit=True) as admin:
        admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
    yield name
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute(f'drop database "{name}" with (force)')


def app(database):
    return psycopg.connect(database_url(database, "ebrain_app", APP_PASSWORD))


def scope(db, user, workspace):
    db.execute(
        "select set_config('app.user_id', %s, true), set_config('app.workspace_id', %s, true)",
        (str(user), str(workspace)),
    )


def make_owner(database):
    user, workspace, session = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    with app(database) as db:
        scope(db, user, workspace)
        db.execute("insert into ebrain.user_profile values (%s,'synthetic','v1',now())", (user,))
        db.execute("insert into ebrain.workspace (workspace_id, owner_user_id) values (%s,%s)", (workspace, user))
        db.execute(
            "insert into ebrain.memory_session (workspace_id,id,agent_kind,external_session_id,project,"
            "independence_root_id,submitted_at) values (%s,%s,'WEB',%s,'general',%s,now())",
            (workspace, session, str(session), session),
        )
    return user, workspace, session


def test_runtime_role_is_restricted(database):
    with app(database) as db:
        row = db.execute(
            "select rolsuper, rolbypassrls, rolcreaterole, rolcreatedb from pg_roles where rolname = current_user"
        ).fetchone()
        assert row == (False, False, False, False)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("select * from ebrain.alembic_version")


def test_every_table_has_forced_row_level_security(database):
    with psycopg.connect(database_url(database)) as db:
        rows = db.execute(
            "select relname, relrowsecurity, relforcerowsecurity "
            "from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'ebrain' and relkind = 'r' and relname not in ('app_meta', 'alembic_version')"
        ).fetchall()
    assert len(rows) == 16
    assert all(enabled and forced for _, enabled, forced in rows), rows


def test_one_owner_cannot_see_change_or_plant_anothers_rows(database):
    alice = make_owner(database)
    bob = make_owner(database)
    with app(database) as db:
        scope(db, bob[0], bob[1])
        assert db.execute("select id from ebrain.memory_session").fetchall() == [(bob[2],)]
        assert db.execute("select user_id from ebrain.user_profile").fetchall() == [(bob[0],)]
        assert db.execute("update ebrain.memory_session set title = 'x' where id = %s", (alice[2],)).rowcount == 0
        assert db.execute("delete from ebrain.memory_session where id = %s", (alice[2],)).rowcount == 0
    with pytest.raises(psycopg.errors.InsufficientPrivilege), app(database) as db:
        scope(db, bob[0], bob[1])
        db.execute(
            "insert into ebrain.memory_session (workspace_id,id,agent_kind,external_session_id,project,"
            "independence_root_id,submitted_at) values (%s,%s,'WEB','planted','general',%s,now())",
            (alice[1], uuid.uuid4(), uuid.uuid4()),
        )


def test_no_scope_means_no_rows(database):
    make_owner(database)
    with app(database) as db:
        assert db.execute("select count(*) from ebrain.memory_session").fetchone() == (0,)


def test_a_reference_cannot_cross_workspaces(database):
    alice = make_owner(database)
    bob = make_owner(database)
    with pytest.raises(psycopg.errors.ForeignKeyViolation), app(database) as db:
        scope(db, bob[0], bob[1])
        db.execute(
            "insert into ebrain.evidence_item (workspace_id,id,session_id,source_kind,source_label,trust_class,content,"
            "content_hash,independence_root_id,observed_at) values (%s,%s,%s,'LOG','x','TRUSTED','x','x',%s,now())",
            (bob[1], uuid.uuid4(), alice[2], uuid.uuid4()),
        )


def test_audit_and_exclusions_are_append_only(database):
    user, workspace, _ = make_owner(database)
    for statement in ("delete from ebrain.audit_event", "update ebrain.forget_exclusion set kind = 'ORIGIN'"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), app(database) as db:
            scope(db, user, workspace)
            db.execute(statement)
