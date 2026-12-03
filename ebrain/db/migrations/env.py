"""Alembic environment.

Migrations need a privileged setup connection (EBRAIN_MIGRATION_URL) and are never run by the service.
For the hosted project, SQL is rendered offline (scripts/render_sql.py) and pasted into the SQL Editor, so
no administrative credential is ever stored.
"""

import os

from alembic import context
from sqlalchemy import create_engine, text

SCHEMA = "ebrain"
OPTIONS = {"version_table": "alembic_version", "version_table_schema": SCHEMA}


def offline() -> None:
    context.configure(dialect_name="postgresql", literal_binds=True, **OPTIONS)
    with context.begin_transaction():
        context.execute(f"create schema if not exists {SCHEMA}")
        context.run_migrations()


def online() -> None:
    url = os.environ.get("EBRAIN_MIGRATION_URL")
    if not url:
        raise SystemExit("EBRAIN_MIGRATION_URL (a setup connection) is required for online migrations.")
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.connect() as connection:
        connection.execute(text(f"create schema if not exists {SCHEMA}"))
        connection.commit()
        context.configure(connection=connection, **OPTIONS)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    offline()
else:
    online()
