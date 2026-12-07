"""Migrations on a real PostgreSQL, and isolation as the restricted runtime role.

Needs EBRAIN_TEST_DB_URL: a superuser URL of a DISPOSABLE database server. Skipped otherwise.
"""

import os
import secrets
import subprocess
import sys
import uuid
from contextlib import contextmanager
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


def migrate(name, revision):
    env = dict(os.environ, EBRAIN_MIGRATION_URL=database_url(name))
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", revision], cwd=ROOT, env=env, check=True)


@contextmanager
def disposable_database():
    if urlparse(ADMIN).hostname not in ("127.0.0.1", "localhost"):
        pytest.fail("EBRAIN_TEST_DB_URL must point at a local disposable server")
    name = "ebrain_test_" + uuid.uuid4().hex[:10]
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute(f'create database "{name}"')
    try:
        yield name
    finally:
        with psycopg.connect(ADMIN, autocommit=True) as admin:
            admin.execute(f'drop database "{name}" with (force)')


@pytest.fixture(scope="module")
def database():
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield name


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
    assert len(rows) == 22
    assert all(enabled and forced for _, enabled, forced in rows), rows


def app_meta_state(name):
    with psycopg.connect(database_url(name)) as db:
        flags = db.execute(
            "select relrowsecurity, relforcerowsecurity from pg_class where oid = 'ebrain.app_meta'::regclass"
        ).fetchone()
        found = db.execute(
            "select policyname, cmd, roles::text[], qual, with_check from pg_policies "
            "where schemaname = 'ebrain' and tablename = 'app_meta'"
        ).fetchall()
    return flags, found


APP_META_STATE = ((True, False), [("app_meta_read", "SELECT", ["ebrain_app"], "true", None)])


def test_runtime_role_reads_but_cannot_write_app_meta(database):
    assert app_meta_state(database) == APP_META_STATE
    with app(database) as db:
        assert db.execute("select key, value from ebrain.app_meta").fetchall() == [("baseline", "0004")]
    for statement in (
        "insert into ebrain.app_meta (key, value) values ('planted', 'x')",
        "update ebrain.app_meta set value = 'x'",
        "delete from ebrain.app_meta",
        "truncate ebrain.app_meta",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), app(database) as db:
            db.execute(statement)


def test_memory_migration_accepts_the_hand_made_hosted_policy(database):
    """The hosted project at 0001 already has RLS on app_meta and the owner's policy."""
    with disposable_database() as name:
        migrate(name, "0001")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute("alter table ebrain.app_meta enable row level security")
            admin.execute("create policy app_meta_read on ebrain.app_meta for select to ebrain_app using (true)")
        migrate(name, "head")
        assert app_meta_state(name) == APP_META_STATE
        with app(name) as db:
            assert db.execute("select value from ebrain.app_meta").fetchall() == [("0004",)]


def test_phase1_sql_preserves_existing_rows_and_isolates_new_tables(database):
    with disposable_database() as name:
        migrate(name, "0002")
        alice, bob = make_owner(name), make_owner(name)
        with psycopg.connect(database_url(name), autocommit=True) as db:
            before = db.execute("select to_jsonb(s) from ebrain.memory_session s order by id").fetchall()
            sql = (ROOT / "deploy/sql/0003.sql").read_text(encoding="utf-8")
            db.execute(sql, prepare=False)
            assert (
                db.execute("select to_jsonb(s) - 'agent_label' from ebrain.memory_session s order by id").fetchall()
                == before
            )
            assert db.execute("select version_num from ebrain.alembic_version").fetchone() == ("0003",)
            db.execute((ROOT / "deploy/sql/0004.sql").read_text(encoding="utf-8"), prepare=False)
            assert db.execute("select version_num from ebrain.alembic_version").fetchone() == ("0004",)
            db.execute(
                "insert into ebrain.mcp_client (client_id,client_name,label,redirect_uris,info,registration_key) "
                "values ('synthetic-client','tool','tool','[]','{}','synthetic-test')"
            )
            db.execute(
                "insert into ebrain.mcp_token (token_hash,kind,user_id,client_id,resource,expires_at) "
                "values ('hash-a','CODE',%s,'synthetic-client','https://example.test/mcp',now()+interval '1 minute')",
                (alice[0],),
            )
            job_id, part_id = uuid.uuid4(), uuid.uuid4()
            db.execute(
                "insert into ebrain.mcp_grant (user_id,workspace_id,label,client_id,github_login) "
                "values (%s,%s,'tool','synthetic-client','synthetic')",
                (alice[0], alice[1]),
            )
            db.execute(
                "insert into ebrain.import_job (workspace_id,id,kind,label,project,parser_version,status,expires_at) "
                "values (%s,%s,'CHATGPT','synthetic','synthetic','1','STAGING',now()+interval '1 hour')",
                (alice[1], job_id),
            )
            db.execute(
                "insert into ebrain.import_part (workspace_id,id,job_id,seq,source_label,item_hash,content,state) "
                "values (%s,%s,%s,1,'synthetic','hash','synthetic content','PENDING')",
                (alice[1], part_id, job_id),
            )
            db.execute(
                "insert into ebrain.import_seen (workspace_id,kind,item_hash,job_id) values (%s,'CHATGPT','hash',%s)",
                (alice[1], job_id),
            )
        with app(name) as db:
            scope(db, bob[0], bob[1])
            assert db.execute("select count(*) from ebrain.mcp_grant").fetchone() == (0,)
            assert db.execute("select count(*) from ebrain.import_job").fetchone() == (0,)
            assert db.execute("select count(*) from ebrain.import_part").fetchone() == (0,)
            assert db.execute("select count(*) from ebrain.import_seen").fetchone() == (0,)
            assert db.execute("select token_hash from ebrain.mcp_token").fetchall() == []
        with app(name) as db:
            db.execute("select set_config('app.token_hash', 'wrong-hash', true)")
            assert db.execute("select token_hash from ebrain.mcp_token").fetchall() == []
            db.execute("select set_config('app.token_hash', 'hash-a', true)")
            assert db.execute("select token_hash from ebrain.mcp_token").fetchall() == [("hash-a",)]
        with app(name) as db:
            scope(db, alice[0], alice[1])
            assert db.execute("select token_hash from ebrain.mcp_token").fetchall() == [("hash-a",)]
            assert db.execute("select content from ebrain.import_part").fetchone() == ("synthetic content",)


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
