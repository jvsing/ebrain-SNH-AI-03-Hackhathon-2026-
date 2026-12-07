"""Staged import text expires for every account, not only when its owner returns (EC-70).

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision = "0004"
down_revision = "0003"

STATEMENTS = [
    "alter table ebrain.import_part add column expires_at timestamptz not null default now() + interval '24 hours'",
    # Delete only: a statement with no workspace set reaches expired parts and can read none of them.
    "create policy purge_expired on ebrain.import_part for delete to ebrain_app using (expires_at < now())",
    "update ebrain.app_meta set value = '0004' where key = 'baseline'",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    raise NotImplementedError("expand/contract only: no destructive downgrade")
