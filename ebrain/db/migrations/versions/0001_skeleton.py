"""Walking skeleton: the restricted runtime role and a readiness record.

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None

UP = [
    """
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'ebrain_app') then
    create role ebrain_app login nosuperuser nobypassrls nocreatedb nocreaterole noreplication;
  end if;
  if exists (select 1 from pg_roles where rolname = 'ebrain_app'
             and (rolsuper or rolbypassrls or rolcreaterole or rolcreatedb or rolreplication)) then
    raise exception 'role ebrain_app has more privilege than the runtime may hold';
  end if;
end $$
""",
    "revoke all on schema ebrain from public",
    "grant usage on schema ebrain to ebrain_app",
    "create table ebrain.app_meta (key text primary key, value text not null)",
    "insert into ebrain.app_meta (key, value) values ('baseline', '0001')",
    "grant select on ebrain.app_meta to ebrain_app",
]


def upgrade() -> None:
    for statement in UP:
        op.execute(statement)


def downgrade() -> None:
    raise NotImplementedError("expand/contract only: no destructive downgrade")
