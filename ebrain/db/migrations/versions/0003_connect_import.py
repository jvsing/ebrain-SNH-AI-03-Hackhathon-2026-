"""Add remote connections, open tool identity and the import staging schema."""

from alembic import op

revision = "0003"
down_revision = "0002"

USER = "nullif(current_setting('app.user_id', true), '')::uuid"
WORKSPACE = "nullif(current_setting('app.workspace_id', true), '')::uuid"
HASH_SETTING = "current_setting('app.token_hash', true)"
TABLES = [
    """alter table ebrain.memory_session drop constraint memory_session_agent_kind_check,
       add constraint memory_session_agent_kind_check
         check (agent_kind in ('CLAUDE_CODE','CODEX','WEB','IMPORT','DEMO','MCP')),
       add column agent_label text check (char_length(agent_label) <= 60)""",
    """create table ebrain.mcp_client (
      client_id text primary key, client_name text not null, label text not null,
      redirect_uris jsonb not null, info jsonb not null, secret_hash text, registration_key text not null,
      created_at timestamptz not null default now(), last_used_at timestamptz
    )""",
    "create index mcp_client_registration on ebrain.mcp_client (registration_key, created_at)",
    """create table ebrain.mcp_grant (
      id uuid primary key default gen_random_uuid(),
      user_id uuid not null references ebrain.user_profile (user_id) on delete cascade,
      workspace_id uuid not null references ebrain.workspace on delete cascade,
      label text not null, client_id text not null, github_login text not null,
      created_at timestamptz not null default now(), last_used_at timestamptz,
      last_write_at timestamptz, revoked_at timestamptz, unique (id, user_id)
    )""",
    "create unique index mcp_grant_label on ebrain.mcp_grant (user_id, label) where revoked_at is null",
    """create table ebrain.mcp_token (
      token_hash text primary key, kind text not null check (kind in ('CODE','ACCESS','REFRESH')),
      grant_id uuid, user_id uuid not null references ebrain.user_profile on delete cascade,
      client_id text not null references ebrain.mcp_client on delete cascade,
      scopes text[] not null default '{ebrain}', resource text not null,
      code_challenge text, redirect_uri text, redirect_uri_explicit boolean,
      web_binding bytea check (octet_length(web_binding) = 32),
      expires_at timestamptz not null, used_at timestamptz, revoked_at timestamptz,
      check ((kind = 'CODE') = (grant_id is null)),
      foreign key (grant_id, user_id) references ebrain.mcp_grant (id, user_id) on delete cascade
    )""",
    "create index mcp_token_grant on ebrain.mcp_token (grant_id)",
    "create index mcp_token_client on ebrain.mcp_token (client_id)",
    "create index mcp_token_binding on ebrain.mcp_token (user_id, web_binding)",
    """create table ebrain.import_job (
      workspace_id uuid not null references ebrain.workspace on delete cascade, id uuid not null,
      kind text not null check (kind in ('CHATGPT','CLAUDE_AI','GITHUB')),
      label text not null, project text not null, parser_version text not null,
      status text not null check (status in ('STAGING','WAITING_AGENT','READY','SAVED','UNDONE',
                                           'DISCARDED','EXPIRED','FAILED')),
      reason text, session_id uuid, counts jsonb not null default '{}',
      created_at timestamptz not null default now(), expires_at timestamptz not null, saved_at timestamptz,
      primary key (workspace_id, id)
    )""",
    """create unique index import_one_active on ebrain.import_job (workspace_id)
      where status in ('STAGING','WAITING_AGENT','READY')""",
    """create table ebrain.import_part (
      workspace_id uuid not null, id uuid not null, job_id uuid not null, seq integer not null,
      source_label text not null, origin_ref text, source_date timestamptz, item_hash text not null,
      content text not null check (char_length(content) <= 20000), redaction_count integer not null default 0,
      state text not null check (state in ('PENDING','LEASED','EXTRACTED','SKIPPED')),
      skip_reason text, lease_grant text, leased_until timestamptz, attempts integer not null default 0,
      candidates jsonb, extracted_by text, primary key (workspace_id, id), unique (workspace_id, job_id, seq),
      foreign key (workspace_id, job_id) references ebrain.import_job (workspace_id, id) on delete cascade
    )""",
    """create table ebrain.import_seen (
      workspace_id uuid not null references ebrain.workspace on delete cascade, kind text not null,
      item_hash text not null, job_id uuid not null, imported_at timestamptz not null default now(),
      primary key (workspace_id, kind, item_hash)
    )""",
]


def upgrade() -> None:
    for statement in TABLES:
        op.execute(statement)
    rules = {
        "mcp_client": "true",
        "mcp_grant": f"user_id = {USER}",
        "mcp_token": f"user_id = {USER}",
        **{table: f"workspace_id = {WORKSPACE}" for table in ("import_job", "import_part", "import_seen")},
    }
    for table, rule in rules.items():
        op.execute(f"alter table ebrain.{table} enable row level security")
        op.execute(f"alter table ebrain.{table} force row level security")
        op.execute(f"create policy own_rows on ebrain.{table} to ebrain_app using ({rule}) with check ({rule})")
        op.execute(f"grant select, insert, update, delete on ebrain.{table} to ebrain_app")
    op.execute(
        f"create policy lookup_token on ebrain.mcp_token for select to ebrain_app using (token_hash = {HASH_SETTING})"
    )
    op.execute("update ebrain.app_meta set value = '0003' where key = 'baseline'")


def downgrade() -> None:
    raise NotImplementedError("expand/contract only: no destructive downgrade")
