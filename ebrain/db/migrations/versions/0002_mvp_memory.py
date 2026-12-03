"""MVP memory schema (SCR-024 C0): a subset of the data model for one Personal workspace per user.

Row-level security is enabled and forced on every table created here. The readiness record app_meta (0001) holds
no user data: it ends with row-level security enabled, not forced, and one read policy for the runtime role, the
state of the hosted project. The scoped access layer sets app.user_id and
app.workspace_id per transaction from the verified principal, never from client input (ADR-003, D-31).
Composite foreign keys keep every reference inside one workspace.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"

AGENT = "'CLAUDE_CODE','CODEX','WEB','IMPORT','DEMO'"
SOURCE = "'DOCUMENT','LOG','USER_STATEMENT','AGENT_OBSERVATION','TOOL_OUTPUT','CHAT_SUMMARY'"
TRUST = "'AUTHORITATIVE','TRUSTED','UNVERIFIED'"
STATUS = "'ACCEPTED','PROPOSAL','REJECTED','QUARANTINED','DISPUTED','NEEDS_REVIEW','HISTORICAL','RETRACTED'"
CONFIDENCE = "'HIGH','MEDIUM','LOW','UNKNOWN'"
RELATION = "'SUPERSEDES','REFINES','CONTRADICTS','DEPENDS_ON','RELATED'"

TABLES = [
    """
create table ebrain.user_profile (
  user_id uuid primary key,
  github_login text not null,
  notice_version text not null,
  notice_acknowledged_at timestamptz not null,
  created_at timestamptz not null default now()
)""",
    """
create table ebrain.workspace (
  workspace_id uuid primary key default gen_random_uuid(),
  owner_user_id uuid not null unique references ebrain.user_profile (user_id) on delete cascade,
  event_head_seq bigint not null default 0,
  created_at timestamptz not null default now()
)""",
    f"""
create table ebrain.memory_session (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null,
  agent_kind text not null check (agent_kind in ({AGENT})),
  external_session_id text not null,
  title text,
  project text not null,
  author_label text,
  independence_root_id uuid not null,
  submitted_at timestamptz not null,
  forgotten_at timestamptz,
  primary key (workspace_id, id),
  unique (workspace_id, agent_kind, external_session_id)
)""",
    f"""
create table ebrain.evidence_item (
  workspace_id uuid not null,
  id uuid not null,
  session_id uuid not null,
  source_kind text not null check (source_kind in ({SOURCE})),
  source_label text not null,
  trust_class text not null check (trust_class in ({TRUST})),
  content text not null,
  content_hash text not null,
  origin_ref text,
  derived_from_id uuid,
  independence_root_id uuid not null,
  observed_at timestamptz not null,
  is_ebrain_echo boolean not null default false,
  injection_flagged boolean not null default false,
  redaction_count integer not null default 0,
  forgotten_at timestamptz,
  primary key (workspace_id, id),
  foreign key (workspace_id, session_id) references ebrain.memory_session (workspace_id, id) on delete cascade,
  foreign key (workspace_id, derived_from_id) references ebrain.evidence_item (workspace_id, id)
)""",
    """
create table ebrain.assertion (
  workspace_id uuid not null,
  id uuid not null,
  evidence_id uuid not null,
  subject_text text not null,
  subject_aliases jsonb not null default '[]',
  predicate text not null,
  value text not null,
  scope jsonb not null default '{}',
  polarity text not null check (polarity in ('POSITIVE','NEGATIVE')),
  modality text not null check (modality in ('STATEMENT','DECISION','PLAN','PROPOSAL','REJECTED','HEDGED')),
  temporal_kind text not null check (temporal_kind in ('BASE','OVERRIDE')),
  valid_from timestamptz,
  valid_to timestamptz,
  excerpt text not null,
  excerpt_start integer not null,
  excerpt_end integer not null,
  change_hint text check (change_hint in ('SUPERSEDES','REFINES','CORRECTS')),
  forgotten_at timestamptz,
  primary key (workspace_id, id),
  foreign key (workspace_id, evidence_id) references ebrain.evidence_item (workspace_id, id) on delete cascade
)""",
    """
create table ebrain.memory_event (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  seq bigint not null,
  id uuid not null,
  type text not null check (type in ('ASSERTION_ADDED','REEVALUATED','FORGOTTEN')),
  known_at timestamptz not null,
  rule_set_version text not null,
  session_id uuid,
  payload jsonb not null default '{}',
  primary key (workspace_id, seq),
  unique (workspace_id, id)
)""",
    """
create table ebrain.claim (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null,
  project text not null,
  subject_norm text not null,
  subject_label text not null,
  predicate text not null,
  scope jsonb not null default '{}',
  slot_key text not null,
  value text not null,
  layer text not null default 'BASE' check (layer in ('BASE','OVERRIDE')),
  forgotten_at timestamptz,
  search tsvector generated always as (
    to_tsvector('english', subject_label || ' ' || predicate || ' ' || value)) stored,
  primary key (workspace_id, id)
)""",
    f"""
create table ebrain.claim_version (
  workspace_id uuid not null,
  id uuid not null,
  claim_id uuid not null,
  status text not null check (status in ({STATUS})),
  confidence text not null check (confidence in ({CONFIDENCE})),
  valid_from timestamptz,
  valid_to timestamptz,
  known_from timestamptz not null,
  known_from_seq bigint not null,
  known_to timestamptz,
  known_to_seq bigint,
  reason_code text not null,
  explanation text not null,
  evidence_ids uuid[] not null default '{{}}',
  primary key (workspace_id, id),
  foreign key (workspace_id, claim_id) references ebrain.claim (workspace_id, id) on delete cascade
)""",
    """
create table ebrain.claim_support (
  workspace_id uuid not null,
  claim_id uuid not null,
  assertion_id uuid not null,
  role text not null check (role in ('SUPPORTS','OPPOSES')),
  independent boolean not null,
  primary key (workspace_id, claim_id, assertion_id),
  foreign key (workspace_id, claim_id) references ebrain.claim (workspace_id, id) on delete cascade,
  foreign key (workspace_id, assertion_id) references ebrain.assertion (workspace_id, id) on delete cascade
)""",
    f"""
create table ebrain.claim_relation (
  workspace_id uuid not null,
  id uuid not null,
  from_claim_id uuid not null,
  to_claim_id uuid not null,
  type text not null check (type in ({RELATION})),
  assertion_id uuid not null,
  created_seq bigint not null,
  ended_seq bigint,
  primary key (workspace_id, id),
  foreign key (workspace_id, from_claim_id) references ebrain.claim (workspace_id, id) on delete cascade,
  foreign key (workspace_id, to_claim_id) references ebrain.claim (workspace_id, id) on delete cascade,
  foreign key (workspace_id, assertion_id) references ebrain.assertion (workspace_id, id) on delete cascade
)""",
    """
create table ebrain.submission_receipt (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  idempotency_key text not null,
  body_hash text not null,
  session_id uuid,
  result jsonb,  -- cleared by Forget of its session
  created_at timestamptz not null default now(),
  primary key (workspace_id, idempotency_key)
)""",
    """
create table ebrain.evidence_snapshot (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null,
  question text not null,
  valid_at timestamptz not null,
  known_at timestamptz not null,
  eval_at timestamptz not null,
  rule_set_version text not null,
  as_of_seq bigint not null,
  created_at timestamptz not null default now(),
  redacted_at timestamptz,
  primary key (workspace_id, id)
)""",
    """
create table ebrain.evidence_snapshot_item (
  workspace_id uuid not null,
  snapshot_id uuid not null,
  position integer not null,
  role text not null check (role in ('SUPPORTING','OPPOSING','MISSING')),
  claim_id uuid,
  claim_version_id uuid,
  evidence_id uuid,
  assertion_id uuid,
  description text,
  primary key (workspace_id, snapshot_id, position),
  foreign key (workspace_id, snapshot_id) references ebrain.evidence_snapshot (workspace_id, id) on delete cascade
)""",
    """
create table ebrain.forget_operation (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null,
  target_kind text not null check (target_kind in ('SESSION','EVIDENCE','MEMORY')),
  target_id uuid not null,
  requested_at timestamptz not null,
  completed_at timestamptz,
  counts jsonb not null default '{}',
  primary key (workspace_id, id)
)""",
    """
create table ebrain.forget_exclusion (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null,
  kind text not null check (kind in ('SESSION','ORIGIN','CONTENT','SEGMENT')),
  fingerprint bytea not null,
  key_version integer not null default 1,
  created_at timestamptz not null,
  primary key (workspace_id, id)
)""",
    """
create table ebrain.audit_event (
  workspace_id uuid not null references ebrain.workspace on delete cascade,
  id uuid not null default gen_random_uuid(),
  actor_user_id uuid not null,
  action text not null,
  target_kind text,
  target_id uuid,
  reason_code text,
  at timestamptz not null default now(),
  primary key (workspace_id, id)
)""",
]

INDEXES = [
    "create index claim_search on ebrain.claim using gin (search)",
    "create index claim_slot on ebrain.claim (workspace_id, slot_key)",
    "create index version_claim on ebrain.claim_version (workspace_id, claim_id, known_from_seq)",
    "create index evidence_session on ebrain.evidence_item (workspace_id, session_id)",
    "create index relation_to on ebrain.claim_relation (workspace_id, to_claim_id) where ended_seq is null",
    "create index exclusion_lookup on ebrain.forget_exclusion (workspace_id, fingerprint)",
]

WORKSPACE_SCOPED = [
    "memory_session",
    "evidence_item",
    "assertion",
    "memory_event",
    "claim",
    "claim_version",
    "claim_support",
    "claim_relation",
    "submission_receipt",
    "evidence_snapshot",
    "evidence_snapshot_item",
    "forget_operation",
    "forget_exclusion",
    "audit_event",
]
APPEND_ONLY = {"audit_event", "forget_exclusion"}  # no update or delete by the runtime

USER = "nullif(current_setting('app.user_id', true), '')::uuid"
WORKSPACE = "nullif(current_setting('app.workspace_id', true), '')::uuid"


def policies() -> list[str]:
    statements: list[str] = []
    rules = {"user_profile": f"user_id = {USER}", "workspace": f"owner_user_id = {USER}"}
    rules |= {table: f"workspace_id = {WORKSPACE}" for table in WORKSPACE_SCOPED}
    for table, rule in rules.items():
        grants = "select, insert" if table in APPEND_ONLY else "select, insert, update, delete"
        statements += [
            f"alter table ebrain.{table} enable row level security",
            f"alter table ebrain.{table} force row level security",
            f"create policy own_rows on ebrain.{table} to ebrain_app using ({rule}) with check ({rule})",
            f"grant {grants} on ebrain.{table} to ebrain_app",
        ]
    return statements


# The hosted project already has RLS on app_meta and, added by hand, this policy; a fresh database has neither.
# Dropping first makes both end in the same state. The migration owner is not subject to unforced RLS.
APP_META = [
    "alter table ebrain.app_meta enable row level security",
    "alter table ebrain.app_meta no force row level security",
    "drop policy if exists app_meta_read on ebrain.app_meta",
    "create policy app_meta_read on ebrain.app_meta for select to ebrain_app using (true)",
]


def upgrade() -> None:
    for statement in [
        *TABLES,
        *INDEXES,
        *policies(),
        *APP_META,
        "update ebrain.app_meta set value = '0002' where key = 'baseline'",
    ]:
        op.execute(statement)


def downgrade() -> None:
    raise NotImplementedError("expand/contract only: no destructive downgrade")
