# E-BRAIN — Data Model (Stage 1.3)

**Status:** Accepted foundation model, amended through the owner's final SCR-022 Option A approval (3 Dec 2026). All 30 audit findings are resolved in specification; the bounded reliability-status presentation below preserves all other isolation requirements. **Foundation gate: PASS in specification; runtime verification pending.** Amended by SCR-023 (identity lookup). See [canonical audit](foundation-audit.md). · **Date:** 3 Dec 2026 · **Inputs:** `00-brief.md`, `01-prd.md` (Rev 7), `02-architecture.md`, ADR-001…004, `acceptance-scenarios.md`, `ebrain-original-edge-cases.md`, SCR-001…023.
**Nature:** Logical model for PostgreSQL on Supabase. No migrations, ORM models or API contracts (those come in contract PRs and `docs/contracts/openapi.yaml`). Confidence rules, decay, trust values, lease lengths, attempt caps and token caps live in the memory-engine and retrieval slice specs (D-09, ADR-002, ADR-004). `[SPIKE-n]` = unverified until that spike records evidence.

**Conventions.** All IDs are UUIDs. Every tenant table carries `workspace_id`; every content table also carries `project_id`. Timestamps are `timestamptz` in UTC. Intervals are `tstzrange` `[start, end)`. Enumerations are text with CHECK constraints. Tables live in a dedicated `ebrain` schema that the Supabase Data API does not expose; `anon` and `authenticated` get no grants (TB-4, NFR-005). Every reference between tenant rows is a **composite foreign key** that carries the tenant columns (§3), so a cross-tenant or cross-project reference cannot be created by accident.

## 1. Entities

**A = authoritative.** Never edited in place. The only permitted mutations are the Forget/retention mark (`forgotten_at`) and the purge itself (BR-024/BR-030). **D = derived.** Rebuildable by replay from A rows only, or recomputable. **C = control.** Mutable operational state, with version checks. A table marked A/C has immutable content columns plus named mutable lifecycle columns.

**Table count: 39** in the `ebrain` schema. Supabase-managed `auth.users` and `vault.secrets` are referenced, not owned.

| Group | Entity | Kind | Purpose and key fields | Cardinality |
|---|---|---|---|---|
| Identity | `user_profile` | C | `id` = Supabase `auth.users.id`; display name; `notice_version`, `notice_acknowledged_at` (BR-045) | 1 user : 1 Personal workspace (FR-002) |
| | `workspace` | C | `kind` PERSONAL\|ORG; `name` ("Personal" for Personal); `personal_owner_id`; `is_demo` (FR-051); `event_head_seq` (revision); `active_embedding_profile_id` | 1 : N projects, N events |
| | `membership` | C | (`workspace_id`, `user_id`) PK; `role` OWNER\|ADMIN\|MEMBER; `version` | user N : M workspace |
| | `project` | C | `workspace_id`; name; `sealed_at` (set when a membership removal or demotion leaves an Org project without a manager; cleared only by an accepted recovery, BR-040). No special Unclassified project (SCR-012). Created together with the creator's READ_WRITE `project_grant` in one transaction (BR-037, SCR-013) | 1 workspace : N |
| | `project_grant` | C | (`project_id`, `user_id`) PK; `access` READ\|READ_WRITE; `recovery_designated_by`, `recovery_designated_at` (set when a manager flags this Owner's or Admin's grant), `recovery_accepted_at` (the designee's explicit acceptance), `recovery_write_authorized` (the designating manager explicitly authorized raising this grant at recovery) (BR-040); `version` | user N : M project |
| | `invitation` | C | `workspace_id`; `identifier_kind` GITHUB_LOGIN\|VERIFIED_EMAIL; `identifier_hmac` (keyed, secret outside the database), `key_version`; `identifier_hint` (masked); `acceptance_code_hash`; `role`; `invited_by`; `status` PENDING\|ACCEPTED\|CANCELLED\|EXPIRED; invitee-side `declined_at`, `voided_at` (never shown to the inviter); `accepted_user_id`; `expires_at` (BR-050) | 1 workspace : N |
| | `idempotency_record` | C | `principal_user_id`, `operation` (CREATE_ORGANIZATION\|CREATE_PROJECT), `scope_workspace_id` (NULL for Organization creation), `idempotency_key`, `request_fingerprint` (hash of the canonical request), `resource_kind`, `resource_id`, `response_status`, `created_at`, `expires_at`. No response body or content (SCR-014) | 1 per (principal, operation, scope, key) |
| | `repo_attachment` | C | `project_id`; `repo_fingerprint` (hash of the repo identity); allowed branches | 1 project : N |
| Agents | `agent_connection` | C | `user_id`, `workspace_id`, `project_id` (one explicit scope, BR-029); `agent_kind`; `transport` STDIO_BRIDGE\|REMOTE_MCP\|IMPORT_ONLY; `credential_hash`; `expires_at`; `revoked_at`; `capture_consent_at` / `capture_revoked_at` (FR-049); `label`; `connection_state`; `failure_reason` (safe code, NULL unless FAILED); `notice_version`, `notice_acknowledged_at`; `last_active_at` | 1 user : N; exactly 1 project each (SCR-012) |
| | `device_authorization` | C | `device_code_hash`, `user_code`, `agent_kind`, `transport`, `label`, `notice_version` (acknowledged in the CLI), `created_at`, `expires_at`, `approved_by`, approved scope, resulting `connection_id` (D-20) | short-lived |
| | `byok_key` | C | `user_id`; `provider` ANTHROPIC\|OPENAI\|OPENAI_COMPATIBLE; `base_url` (OPENAI_COMPATIBLE only, validated per BR-042); `approved_origin` (the only destination the key may be sent to); `storage` VAULT\|SESSION; `vault_secret_id`; `capabilities`; `probe_status`, `probed_at`; `deleted_at` | ≤ 1 active per user |
| Evidence | `source` | A | Logical origin shown on P06: `kind` (DOC, GIT, TRANSCRIPT, MANUAL, AGENT, IMPORT); `trust_class` (policy input); author label | 1 project : N |
| | `session` | A/C | Immutable: `agent_kind`, `connection_id`, `external_session_id`, repo/branch, `content_hash`, `independence_root_id` (§5). Lifecycle (C): `state` OPEN\|COMPLETE\|INCOMPLETE, `last_checkpoint_at`, `checkpoint_covered_through` (last segment covered by an accepted checkpoint). Content lives only in its evidence items | 1 : N evidence items |
| | `evidence_item` | A | Immutable content unit: `content` (after secret filtering), `content_hash`, `origin_ref` (path, commit sha), segment range within a session, `observed_at` (source time), `ingested_at` (local), `author_user_id`/`author_label`, `submitter_user_id`, `derived_from_id`, `independence_root_id`, `is_ebrain_echo`, `redaction_count`, `injection_flagged`, `manifest_item_id`, `share_id`, `forgotten_at`. **Submission metadata** (manual, upload and event entries): `source_reference`, `submission_context`, `effective_date_input`, `effective_timezone`, `correction_target_assertion_id`, `metadata_hash`. **Import metadata:** `origin_record_id`, `origin_workspace_kind` | 1 source : N |
| | `assertion` | A | One validated extracted statement, immutable: `subject_text`, `predicate`, `value`, `object_text`, `scope_key` (environment, component, repo, context), `modality` FACT\|DECISION\|TASK\|PLAN\|PREFERENCE\|ENTITY_DEF (entity registration and aliases), `polarity`, asserted `valid_range`, `temporal_kind` BASE\|OVERRIDE, `correction_target_id`, `excerpt` + offsets, execution source (`exec_kind` BYOK\|BYOI\|MANUAL\|IMPORTED, `exec_initiated_by` DISPATCHED\|AGENT, provider/agent, model, `exec_connection_id`/`exec_byok_key_id`, `exec_at`), `origin_provenance` (imports only: original known-time intervals, statuses, execution source and source labels), `forgotten_at`. Entity binding is **not** stored here: it is derived (§5) | 1 evidence item : N |
| | `inference_record` | A | One accepted non-claim inference output: `kind` SESSION_SUMMARY\|SEMANTIC_REVIEW; `session_id` (summary); `content` (summary text or review explanation); `outcome_code` and reviewed assertion IDs (review); execution source; `job_id`; `forgotten_at`. Never evidence and never corroboration | 1 session : N |
| | `inference_record_input` | A | Inputs of an `inference_record`: `evidence_item_id` or `assertion_id` (exactly one) | N : M |
| | `retraction_note` | A | The user's typed retraction reason: retraction `event_id`, `reason_text` (after secret filtering), `author_user_id`, `forgotten_at`. The event itself holds only a reason code | 1 retraction : ≤ 1 |
| Events | `memory_event` | A | (`workspace_id`, `seq`) PK; `event_id`; `type`; `project_id`; `known_at`; actor, connection, job; `rule_set_version`; `idempotency_key`; `payload` (IDs, ranges, reason codes; the only text allowed is an organization label from ORG_ACTION); `forgotten_at` | 1 workspace : N, totally ordered |
| Memory | `entity` | D | `project_id`, canonical name, `kind`, founding `assertion_id` (ENTITY_DEF) | 1 project : N |
| | `entity_alias` | D | `project_id`, `entity_id`, `alias_norm`, display alias, backing `assertion_id`: one row per backing assertion, so an alias survives while any backing remains | 1 entity : N |
| | `claim` | D | Stable logical memory identity: `project_id`, `subject_entity_id`, `object_entity_id`, `slot_key` = hash(subject entity, predicate, scope_key); value; `layer` BASE\|OVERRIDE; `single_valued`; deterministic ID (UUIDv5 of the founding event) | 1 slot : N claims (value episodes) |
| | `claim_version` | D | Bitemporal projection row: `workspace_id`, `project_id`, `claim_id`, plus immutable copies of `slot_key`, `layer` and `single_valued` (for the §3 constraint); `status` (PRD B0), `valid_range`, `known_from`/`known_to` (+ `known_from_seq`/`known_to_seq`), `confidence_band` H\|M\|L\|UNKNOWN, `reason_code`, explanation (evidence IDs), `caused_by_seq` | 1 claim : N |
| | `claim_support` | D | (`claim_id`, `assertion_id`) PK; `role` SUPPORTS\|OPPOSES; `independent` (by `independence_root_id`) | claim N : M assertion |
| | `relation` | D | Claim→claim edge: `from_claim_id`, `to_claim_id`; `type` SUPERSEDES\|REFINES\|CONTRADICTS\|DEPENDS_ON\|RELATED; `from_project_id`, `to_project_id`; backing `assertion_id` (required for DEPENDS_ON, BR-017); `created_seq`, `ended_seq` | N : M claims, may cross projects in one workspace |
| Jobs | `processing_job` | C | §7 | 1 submitter : N |
| Import | `import_manifest`, `manifest_batch`, `manifest_item` | C | §8 | manifest 1 : N batches 1 : N items |
| Answers | `evidence_snapshot`, `evidence_snapshot_item` | A | §9 | snapshot 1 : N items |
| Organization | `knowledge_group`, `group_member` | D | §9 | group 1 : N members; groups nest (4 levels) |
| Embeddings | `embedding_profile`, `record_embedding` | C / D | §10 | workspace 1 : N profiles (1 active); record 1 : ≤1 vector per profile |
| Removal | `forget_operation`, `forget_ledger_entry` | A/C (operation), A (entry) | §11. The operation's target is immutable; its state and evidence stamps are lifecycle columns | operation 1 : N entries |
| | `share` | A | `source_workspace_id`/`source_project_id`, `dest_workspace_id`/`dest_project_id`, requester, preparing connection, preview/confirm times, `source_revision`, `dest_revision`, `preview_digest`, state (BR-021, BR-041). The only row allowed to span workspaces | — |
| Audit | `audit_event` | A/C | Immutable and insert-only: actor, action, target kind/ID, `project_id`, `subject_user_id`, request ID, reason code (grant, role and membership changes BR-005, member removals and demotions, each resulting sealing, designations, acceptances, declines, recovery attempts and recoveries, revocations, keys, shares, invitations, privileged calls, refused imports, injection blocks E2-7). Content-free. The only later write is the delivery stamp `mirrored_at` (§11). No role may change a record or delete it before retention deletion | — |

Rows that Forget can block (`claim`, `claim_version`, `entity`, `entity_alias`, `relation`, `group_member`, `knowledge_group`, `record_embedding`, `manifest_item`) carry `blocked_at` (§11).

## 2. ER diagram

```mermaid
erDiagram
  USER_PROFILE ||--|| WORKSPACE : "owns Personal"
  USER_PROFILE ||--o{ MEMBERSHIP : has
  WORKSPACE ||--o{ MEMBERSHIP : has
  WORKSPACE ||--o{ PROJECT : contains
  PROJECT ||--o{ PROJECT_GRANT : grants
  USER_PROFILE ||--o{ PROJECT_GRANT : receives
  PROJECT ||--o{ REPO_ATTACHMENT : binds
  USER_PROFILE ||--o{ AGENT_CONNECTION : holds
  PROJECT ||--o{ AGENT_CONNECTION : "scopes"
  USER_PROFILE ||--o{ BYOK_KEY : owns
  PROJECT ||--o{ SOURCE : has
  SOURCE ||--o{ EVIDENCE_ITEM : yields
  SESSION ||--o{ EVIDENCE_ITEM : contains
  EVIDENCE_ITEM |o--o{ EVIDENCE_ITEM : "derived from"
  EVIDENCE_ITEM ||--o{ ASSERTION : "excerpted into"
  WORKSPACE ||--o{ MEMORY_EVENT : "orders (seq)"
  MEMORY_EVENT ||--o{ ASSERTION : records
  ENTITY ||--o{ ENTITY_ALIAS : "known as"
  ENTITY ||--o{ CLAIM : "subject of"
  CLAIM ||--o{ CLAIM_VERSION : "bitemporal rows"
  CLAIM ||--o{ CLAIM_SUPPORT : "backed by"
  ASSERTION ||--o{ CLAIM_SUPPORT : supports
  CLAIM ||--o{ RELATION : from
  CLAIM ||--o{ RELATION : to
  USER_PROFILE ||--o{ PROCESSING_JOB : submits
  PROCESSING_JOB }o--o| EVIDENCE_ITEM : "input"
  IMPORT_MANIFEST ||--o{ MANIFEST_BATCH : splits
  MANIFEST_BATCH ||--o{ MANIFEST_ITEM : holds
  MANIFEST_ITEM |o--o| EVIDENCE_ITEM : stores
  EVIDENCE_SNAPSHOT ||--o{ EVIDENCE_SNAPSHOT_ITEM : lists
  EVIDENCE_SNAPSHOT_ITEM }o--o| CLAIM : cites
  KNOWLEDGE_GROUP ||--o{ GROUP_MEMBER : groups
  KNOWLEDGE_GROUP |o--o{ KNOWLEDGE_GROUP : parent
  WORKSPACE ||--o{ EMBEDDING_PROFILE : pins
  EMBEDDING_PROFILE ||--o{ RECORD_EMBEDDING : validates
  FORGET_OPERATION ||--o{ FORGET_LEDGER_ENTRY : records
  WORKSPACE ||--o{ FORGET_OPERATION : "forgets in"
  USER_PROFILE ||--o{ DEVICE_AUTHORIZATION : approves
  DEVICE_AUTHORIZATION |o--o| AGENT_CONNECTION : issues
  PROJECT ||--o{ SESSION : captures
  PROJECT ||--o{ ENTITY : scopes
  PROJECT ||--o{ IMPORT_MANIFEST : receives
  PROJECT ||--o{ PROCESSING_JOB : scopes
  PROJECT ||--o{ KNOWLEDGE_GROUP : organizes
  GROUP_MEMBER }o--o| CLAIM : places
  CLAIM ||--o{ RECORD_EMBEDDING : "re-ranked by"
  WORKSPACE ||--o{ EVIDENCE_SNAPSHOT : answers
  PROJECT ||--o{ SHARE : "source / destination"
  SHARE |o--o{ EVIDENCE_ITEM : "copies into destination"
  WORKSPACE ||--o{ AUDIT_EVENT : logs
  SESSION |o--o{ INFERENCE_RECORD : "summarized by"
  INFERENCE_RECORD ||--|{ INFERENCE_RECORD_INPUT : "derived from"
  EVIDENCE_ITEM |o--o{ INFERENCE_RECORD_INPUT : "input to"
  ASSERTION |o--o{ INFERENCE_RECORD_INPUT : "input to"
  MEMORY_EVENT |o--o| RETRACTION_NOTE : "explained by"
  WORKSPACE ||--o{ INVITATION : offers
  USER_PROFILE ||--o{ INVITATION : sends
```

## 3. Keys, constraints and indexes that matter

**Uniqueness and integrity**
- `workspace`: partial unique on `personal_owner_id` where `kind = 'PERSONAL'` (exactly one Personal, FR-002).
- `membership`, `project_grant`: composite PKs; `version` for optimistic checks; a stale edit is rejected (FR-004). The last-Owner rule (BR-004) and project manager state are evaluated in the same transaction under a `workspace` row lock for grant changes, role changes, member removal, invitation acceptance, project creation and recovery. A grant change that would leave no manager is rejected (BR-038). A membership removal or demotion, self included, is never rejected for that reason: it sets `project.sealed_at`, revokes every connection bound to the sealed project, turns capture consent off and writes the audit records. `sealed_at` is cleared only by an accepted recovery (§4); nothing else, including a later role change, clears it.
- `invitation`: partial unique (`workspace_id`, `identifier_kind`, `identifier_hmac`, `role`) where `status = 'PENDING'`, so a repeated invitation returns the same record whether or not any account matches. Sending it again replaces `acceptance_code_hash` and clears `voided_at` (a new offer after a removal) but never `declined_at` (BR-050). Identifier normalization is fixed in the S01 slice spec.
- `agent_connection`: unique `credential_hash`. Only the hash of the high-entropy credential is stored; plaintext is shown once at issue (NFR-005).
- `byok_key`: partial unique on `user_id` where `deleted_at IS NULL` (one active key keeps execution order deterministic). Never a plaintext column (§8).
- **Every deduplication key is project-scoped.** Identical content in two projects never collides. A collision would leak existence across a project boundary, because unique constraints are checked regardless of RLS.
  - `session`: unique (`project_id`, `agent_kind`, `external_session_id`) and unique (`project_id`, `content_hash`). Hook + import of one session → one record (EX-02).
  - `evidence_item`: unique (`project_id`, `origin_ref`, `content_hash`, `metadata_hash`) (re-sync/re-import dedupe, NFR-008; `metadata_hash` is constant except for user submissions, so a different effective date or target is not silently merged). `independence_root_id` is NOT NULL (self when independent; §5).
  - `import_manifest`: unique (`project_id`, `idempotency_key`). `manifest_batch`: unique (`manifest_id`, `batch_no`). `manifest_item`: unique (`manifest_id`, `item_key`).
  - `memory_event`: PK (`workspace_id`, `seq`); unique `event_id`; unique (`workspace_id`, `project_id`, `idempotency_key`).
  - `processing_job`: unique (`submitter_user_id`, `project_id`, `idempotency_key`) (FR-023 double submit → 1 job).
  - `idempotency_record`: unique (`principal_user_id`, `operation`, `scope_workspace_id` with NULL treated as one value, `idempotency_key`). It is inserted in the same transaction as the resource it creates. A replay with a different `request_fingerprint` is rejected. A replay re-reads the resource through the caller's current authorization (SCR-014). User-context RLS allows a user only their own rows.
  - `forget_ledger_entry` exclusions match only within the forgotten project (§11). They never reveal the content of another project.
  - A duplicate is reported only to a caller who already holds the project.
- **Composite tenant foreign keys.** `project` has unique (`workspace_id`, `id`). Every project-scoped table has unique (`workspace_id`, `project_id`, `id`). Children reference their parent through (`workspace_id`, `project_id`, `parent_id`), so a child can never point into another project or workspace. Workspace-level rows (membership, events, profiles, forget operations) use (`workspace_id`, `id`).
- **Explicitly allowed crossings, each with its own constraint:**
  - `relation`: two composite FKs, (`workspace_id`, `from_project_id`, `from_claim_id`) and (`workspace_id`, `to_project_id`, `to_claim_id`). The projects may differ; the workspace may not. Reading requires both projects (§4).
  - `evidence_snapshot_item`: composite FK on the snapshot's workspace plus its own `project_id`. Reading requires that project.
  - `share`: two composite FKs to `project` (source and destination). It is the only row spanning workspaces (BR-001). A shared copy's `evidence_item.share_id` references (`dest_workspace_id`, `dest_project_id`, `share_id`), so a copy can exist only in the destination the share names.
- **Polymorphic references are avoided.** `record_embedding`, `group_member` and `evidence_snapshot_item` use nullable typed columns (`claim_id`, `evidence_item_id`, `entity_id`, `claim_version_id`), each with a composite FK and a CHECK that exactly the required ones are set.
- `claim_version` **exclusion constraint** (btree_gist): (`workspace_id`, `slot_key` =, `layer` =, `valid_range` &&) where `known_to IS NULL AND status = 'ACCEPTED' AND single_valued`.
  - No two current Accepted values of a single-valued slot overlap within one layer (E1-3).
  - Contextual coexistence is outside it, because the scope is part of `slot_key` (E1-5, E3-1, E3-7).
  - A temporary OVERRIDE lives in its own layer and may overlap the BASE value. Retrieval prefers OVERRIDE wherever its range contains the valid-time clock (E3-4).
  - Disputed rows are outside it, so E2-3 keeps both sides. Multi-valued predicates are outside it.
- **If `btree_gist` is unavailable:** every projection write happens only inside a commit that holds the workspace row lock (§6), and no other role may write D tables. The same overlap check therefore runs as a query inside that transaction with no race. That keeps the transactional guarantee, and a dedicated concurrency test covers it.
- `record_embedding`: unique (`claim_id` or `evidence_item_id`, `profile_id`); CHECK at write that `vector_dims` equals the profile dimension.

**Indexes that matter**
- FTS (gated baseline, ADR-004): generated `tsvector` columns (`english`, A-010) with GIN on `claim` (subject + predicate + value) and on `assertion` (`subject_text` + `predicate` + `value` + `object_text`). Every value episode, Historical and Retracted included, keeps its own `claim` row, and paraphrased supporting statements match through `claim_support`. Historical answers therefore never depend on current text. The valid-time and known-time clocks then pick the version. `entity_alias (workspace_id, project_id, alias_norm)` btree. Evidence-text FTS for P09 Find is optional and stays in the slice spec.
- Bitemporal: GiST on `claim_version (slot_key, valid_range)`; btree on (`claim_id`, `known_from`). Retrieval filters by `known_from ≤ K < known_to` and `valid_range @> V`.
- Jobs: partial (`submitter_user_id`, `project_id`, `created_at`) where `state = 'PENDING'` (claim lookup); partial (`lease_expires_at`) where `state = 'RUNNING'` (recovery sweep).
- Replay: the PK (`workspace_id`, `seq`) is the scan order. Dependents: `relation (to_claim_id)` where `type = 'DEPENDS_ON' AND ended_seq IS NULL`.
- Lineage: `evidence_item (independence_root_id)` (echo grouping, cascade purge).
- Vectors: **no ANN index**. Vectors only re-rank the permission-filtered FTS candidate set (≤ 5,000 claims per workspace, A-009), so an exact comparison over candidates is enough and mixed dimensions across profiles are fine.

## 4. Tenancy, grants and RLS (ADR-003)

- The workspace is the tenant. The project is the unit of knowledge access; roles grant no knowledge (BR-005). Entities, aliases and groups are **project-scoped**, so the same name in two projects or workspaces is never merged and no alias leaks (E3-6, FB assertion 1).
- The scoped data-access layer resolves the principal → membership → grants and sets, per transaction, `SET LOCAL app.user_id`, `app.workspace_id` and `app.project_ids` (readable) and `app.write_project_ids`. Client IDs are requests only (D-31).
- RLS is enabled and **forced** on every tenant table. The backend connects as a non-superuser role without `BYPASSRLS`. Content policy: `workspace_id = app.workspace_id AND project_id = ANY(app.project_ids)`. Write policies use `app.write_project_ids`. `relation` needs **both** endpoint projects in scope (FB assertion 3); a snapshot item needs its own project. Personal workspaces have exactly one member, the owner, so an Org Owner or Admin can never read them (FB assertion 6).
- Counts, aliases, edges, FTS and vector re-rank all read through the same policies, so hidden records cannot be counted or hinted at (BR-019).
- **Four execution contexts.** Trusted computation is kept separate from what a user may see.

| Context | DB role and scope | May read | May return to a user |
|---|---|---|---|
| **User** (U: web, CLI, MCP) | Backend role; `app.project_ids` = the principal's grants, **excluding sealed projects** | Granted, unsealed project content, plus the control rows below | Its own reads |
| **Engine** (E: commit, deterministic jobs, replay compute) | Dedicated engine role (non-superuser, no `BYPASSRLS`), taken with `SET LOCAL ROLE` only by the engine module, after the caller's authorization. Its policies admit exactly one `app.workspace_id`, never across workspaces. The user path cannot take it | All projects of that workspace, because cross-project dependencies need it | Nothing directly |
| **Maintenance** (M: purge jobs, ledger and access mirroring, retention deletion, restore, workspace-wide rebuild) | Separate maintenance role with no client path; started only by a confirmed `forget_operation`, the mirror outbox, the authenticated maintenance operation or the runbook, never from client-supplied scope | What that one task needs | Content-free receipts only |
| **Privileged function** (P: one function per operation below) | `SECURITY DEFINER` with a fixed `search_path` and typed parameters, no dynamic SQL; owned by a dedicated non-login, non-superuser role **without `BYPASSRLS`** whose own policies admit only the tables and rows that function needs. EXECUTE is granted to the backend role alone; `anon` and `authenticated` have none | Only what the function declares | Only the declared result |

- **Rules for P.** Each function re-checks authorization itself from the acting principal that the identity module set, writes a content-free `audit_event`, and cannot be reached by any client directly. There is no general RLS bypass and no function that accepts arbitrary tables, filters or SQL.

**Operation-to-context matrix**

| Operation | Context | Authorization checked | May touch | Returns |
|---|---|---|---|---|
| Resolve a principal's memberships and grants | U | verified `app.user_id` | own `membership`, `project_grant` rows | own rows |
| Bootstrap identity | P | verified identity; current notice version | `user_profile`, its Personal `workspace` | profile, workspace |
| Create Organization | P | bootstrapped user; idempotency key | `workspace`, `membership`, `idempotency_record` | workspace |
| Create project with creator grant | P | Owner/Admin or Personal owner | `project`, `project_grant`, `idempotency_record` | project |
| Create, list, cancel invitations | P | Owner, or Admin for Member invitations; rate limits and pending caps | `invitation` of that workspace. **No read of any user or auth table** | the inviter's view: hint, role, status, times; identical for every identifier |
| List, accept, decline my invitations | P | signed-in bootstrapped user | the identity module obtains the caller's own verified identities from the auth server with the caller's token and computes their keyed hashes; the function receives only hashes, reads no auth-schema table, and matches (SCR-023); accept needs a fresh sign-in, a match on the identity used at that sign-in and the acceptance code, re-checks the sender's authority, then inserts `membership` with no grant | own pending invitations; the workspace on accept |
| Change role; remove member (self included) | P | BR-003, BR-004, expected version | `membership`; **all** of the target's grants and connections in that workspace, including projects hidden from the caller; `project.sealed_at`; connections of sealed projects; invitations sent by or voided for the target | the target member, or nothing |
| Set or revoke a grant, or a designation flag with its write authorization | P | caller manages that project (BR-037); project not sealed; BR-038 | that project's grants; the target's connections there | the grant |
| Accept or decline a recovery designation | P | caller's own Owner/Admin grant (flag required for acceptance); expected grant version under the workspace lock | `recovery_accepted_at` or the flag; increment `version` when changed; stale decisions mutate nothing; current-version decline of an absent flag is a no-op | the project and caller's current grant version |
| Accept recovery of a sealed project | P | explicit acceptance; caller is a current Owner/Admin who holds READ_WRITE on it, or its accepted designee; raising a READ grant needs `recovery_write_authorized` and a separate acceptance | that grant; `sealed_at` | the project |
| List own submissions in a sealed project, to lodge a request | P | current grant on it | records the caller authored or submitted | identifiers, kinds, dates; no content |
| Lodge a Forget request on a sealed project | P | current grant on it; every named record belongs to that project; rate limit | insert `forget_operation` in state REQUESTED with target digest and revision | a receipt |
| List lodged requests awaiting Owner approval | P | current Owner of the Organization | verified lodged requests of that workspace | opaque reference, lodging time, revision; nothing else |
| Approve a lodged request without a grant | P, then E and M | current Owner; exact reference and revision; explicit confirmation; requester still entitled (§11) | the stored target's closure only | request state |
| Compliance deletion when no grant holder remains | M, restricted | requester's signed-in confirmation; runbook operator | records the system selects as authored or submitted by that account in such projects | reference and state; no content, names or counts |
| Preview and confirm Forget on a sealed project | P, then E | BR-003 Forget authority; expected revision | the chosen target's closure | identifiers, kinds, dates and counts for that target, never content; receipt |
| List pending lodged requests | P | a manager of the project, or its Forget authority | that project's `forget_operation` rows | content-free requests |
| Look up a connection credential | P | hash of the presented credential | the one matching `agent_connection` | that principal and scope |
| Start a device authorization (pre-auth) | P | rate limit; current notice version | insert `device_authorization` | the codes |
| Inspect, approve a device code | P | signed-in bootstrapped user; rate limit; approve also needs a grant on an unsealed project | the one pending row by `user_code`; approve creates the caller's connection | request details; the connection |
| Poll for a credential (pre-auth) | P | `device_code` hash | that row; sets `credential_hash` | the credential, once |
| Own consent, own connection revoke | U | own row; write to enable | own `agent_connection` | connection |
| BYOK key management | U + Vault P | own row | `byok_key`, Vault | masked reference |
| Forget-exclusion check on ingest | P | caller may write the destination project | that project's `forget_ledger_entry` | match or no match per item |
| Find eligible jobs and expired leases across workspaces | P | system only | `processing_job` state and lease columns | job, workspace, project and submitter IDs; no content |
| Run a BYOK job | U as the submitter (read input), then E (commit) | current grants at claim and commit | one job's project | — |
| Claim and complete a BYOI job | U, then E | submitter, grant, lease | one job | job input; result status |
| Share preview and confirm (may span two workspaces) | P | BR-041 on both sides; revisions; destination exclusions | the selected source rows; the sanitized destination rows and events, under both workspace locks | preview; receipt |
| Forget preview and confirm | E after authorization | BR-003; expected revision | one workspace | preview; receipt |
| Purge job; mirroring; retention deletion (incl. pilot auth accounts); restore; workspace-wide rebuild | M | confirmed operation, outbox, maintenance operation or runbook | as each task needs | content-free receipt |

**User-context policies on control records**

| Table | U may read | U may write |
|---|---|---|
| `user_profile` | own row; display name of co-members | own display name |
| `workspace` | workspaces the caller belongs to | none (P) |
| `membership` | own rows; all rows of a workspace where the caller is Owner or Admin | none (P) |
| `invitation` | **none** (P only) | **none** |
| `project` | projects the caller holds a grant on, sealed ones included | none (P) |
| `project_grant` | own rows; all rows of a project the caller manages | none (P) |
| `idempotency_record` | own rows | none (P) |
| `agent_connection` | own rows | own consent and revocation |
| `device_authorization` | **none** | **none** (P only) |
| `byok_key` | own rows | own rows |
| `repo_attachment`, `import_manifest`, `manifest_batch`, `manifest_item`, `processing_job` | content policy of their project | content write policy; job state changes only through claim, E, P or M |
| `share`, `forget_operation` | rows the caller requested | none (E, P) |
| `forget_ledger_entry` | **none** | **none** |
| `audit_event` | none | insert only, through the paths above |

- **Engine output to users.** Anything the engine produces for a user is filtered through that user's scope before it leaves the backend: a replay preview, a dry-run diff, a revision conflict, a commit outcome or a re-evaluation reason. Hidden records are omitted with no counts, totals or "N hidden" hints (FR-033, NFR-001).
  - A revision conflict carries no detail.
  - **Approved reliability-status exception (SCR-022 Option A, D-51):** an already-readable dependent pending reevaluation has `Needs review` status and `Reevaluation pending` reason (`REEVALUATION_PENDING`), identically for visible and hidden triggering changes. No hidden-specific `Unavailable` marker or public cause details are emitted by this status path. Only narrow indirect timing inference from the visible memory's status transition is accepted.
  - Never return restricted project names, IDs, records, counts, edges, evidence, explanations or diffs, or triggering-event timestamps. Cause IDs, event sequences and internal status-version clocks that would expose a triggering timestamp remain internal, including on history, evidence, graph, exports, replay previews/diffs, errors, CLI and MCP. Ordinary authorized memory content retains its existing access rules and is never presented as Accepted current truth while stale. No other isolation rule is relaxed (EX-66); see [canonical audit §3](foundation-audit.md#3-round-2--five-findings).
- **Credential and secret columns.** Hash columns (`credential_hash`, `device_code_hash`) and `vault_secret_id` are never selected into a response. They are read only by the identity and executor modules.
  - Vault is reached only through `SECURITY DEFINER` functions owned by a dedicated role. EXECUTE is granted to the backend role alone, and the backend role has no direct grant on the `vault` schema.
- **Sealing and recovery process (BR-040).**
  1. A removal or demotion leaves a project without a manager: it is sealed, connections bound to it are revoked, consent is off, and the removal and each sealing are audited. Nothing is granted to anyone.
  2. Grant holders see it marked Sealed. Normal operations are refused, including grant changes by a person who has become eligible but has not accepted. Forget stays available (§11).
  3. **Route A:** a grant holder with READ_WRITE asks an Owner to promote them; the Owner changes only the role; that person then accepts recovery.
  4. **Route B:** an accepted recovery designee accepts recovery. A READ grant becomes READ_WRITE only if `recovery_write_authorized` was set at designation and the designee separately accepts that change now; otherwise recovery is refused. A designation made before sealing may be accepted before or after it; changing its authorization requires a new acceptance.
      Acceptance or decline carries the version of the holder's grant that was displayed. The privileged path compares it under the workspace lock, rejects a mismatch atomically and increments the grant version only on a changed decision (SCR-022, EX-63). Repeating the current decision with the current version is a no-op.
  5. Recovery clears `sealed_at` in one audited transaction. Revoked connections stay revoked and consent stays off.
  6. With neither route the project stays sealed until retention deletion.
- `[SPIKE-2/5]` RLS with `SET LOCAL` under the Supabase connection pooler, forced RLS with `SECURITY DEFINER` owner roles are unverified. No function or role holds a privilege on the auth schema for identity matching (SCR-023); hosted identity lookup through the auth server is `[SPIKE-2]` unverified.

## 5. Evidence, provenance, entities and time

- **Session → evidence item → assertion.** Author ≠ submitter is stored on every evidence item (FB S2: author Karan, submitter Dev). An E-BRAIN context pack or answer pasted back is stored with `is_ebrain_echo = true` and never counts as corroboration (EX-09, BR-013).
- **Independence.** `derived_from_id` keeps the lineage; `independence_root_id` is the original root. Confidence counts distinct roots only, so an echo chain adds nothing (E2-4, FB S4).
  - Every evidence item of one session (checkpoints, final transcript, resumed uploads, re-imports) carries the session's single root, and anything quoting or echoing it derives from that root (BR-047).
  - An item keeps its own root only when it is separately obtained, verified evidence with its own origin, ingested through its own authorized path (for example a document, commit or test record). A new chunk, upload or restatement never creates a root (E1-6 still counts two origins).
- **Validation before storage and before inference.** Secrets are removed before insert (`redaction_count`, EX-08). Injection screening runs at ingest, before any inference: a flagged evidence item is stored as flagged data and audited, is never given to an extraction, summary or review step, and gets no assertion. An in-session proposal whose excerpt lies in a flagged item is rejected (E2-7, BR-031). A job whose whole input is flagged ends FAILED / INPUT_BLOCKED; otherwise flagged items are left out and the rest is processed. Screening rules live in the memory-engine slice spec; detection of every injection is not promised. Excerpt offsets must match `evidence_item.content`, otherwise nothing is written (EX-05).
- **Submissions.** A manual entry, upload or event record stores its source reference, context, effective date as entered with its timezone, and correction target on the evidence item at submission. They stay unchanged while the job is pending and are inputs to extraction (FR-023, FR-054). The correction target is revalidated at commit.
- **Imported history.** Bundle content is untrusted (BR-041). A bundle import creates new local records whose `known_at` is the local commit. The original valid time becomes the asserted `valid_range`; original known-time intervals, statuses, execution source and labels are kept in `origin_provenance` (`exec_kind` IMPORTED). Two views exist (BR-032): **local known time**, which never shows imported knowledge before the import; and **imported history**, a read-only display of `origin_provenance`, labelled as reported by the bundle and not verified here, which never feeds resolution, confidence or replay outcomes. Imported claims pass the normal commit gate with an unverified-import trust class. All records of one bundle import share one local independence root: declared origins, authors, trust and roots are claims and never add corroboration or authority.
- **Inference records.** A summary or accepted semantic review is stored as an `inference_record` with its inputs and execution source, and committed with an event. Replay reads it and never re-infers. A review outcome is an input that the deterministic rules may weigh; it never sets a status itself (BR-009).
- **Entities and aliases (derived).** Assertions keep only `subject_text`/`object_text`. Binding to an entity is a derived step that the engine repeats on replay: aliases as of that `seq`, plus any `CONTEXT_RESOLVED` event (payload: assertion ID → entity ID). An ambiguous alias that maps to more than one entity produces no claim until context resolves it (E3-7). Paraphrases resolve through `entity_alias` to one canonical claim with two supports (E1-6).
- **Mutable lifecycle vs immutable content.** `session.state` and `last_checkpoint_at` are control columns; a crash leaves INCOMPLETE with the last checkpoint's evidence intact (FR-021). Statuses, entity bindings and confidence live only in D tables. A rows change only by the `forgotten_at` mark and the purge.
- **Bitemporal claims.** `claim` holds one value episode for a slot; `claim_version` holds its projection rows. A change closes the current row (`known_to = commit time`) and inserts successors; nothing is overwritten.
  - Internal ordered clocks/sequences remain replay inputs. The public pending-status presentation never serializes its triggering event's timestamps/sequences or exposes them through status-version metadata; it follows the bounded §4 exception. This does not remove the stored clocks or authorize hidden evidence in historical views (SCR-022, EX-66).
  - Replace: the old row becomes HISTORICAL with `valid_range` closed at the new start, plus a SUPERSEDES relation (E1-1, BR-012).
  - Out-of-order history is inserted clipped and does not change earlier known-time answers (E1-2, BR-032). A retroactive correction versions both neighbours (E1-3). A rollback is a **new** claim with the same value (E1-4).
  - Scope in `slot_key` gives coexistence across environments or workers (E1-5, E3-7 prod/staging, BR-011). `temporal_kind = OVERRIDE` produces a claim in the OVERRIDE layer with a bounded range. It wins only inside that range, and the BASE claim is untouched, so expiry needs no re-ingestion (E3-4).
  - `polarity = NEGATIVE` closes a positive interval (E3-5 run A). MODIFY → REFINES (E3-2). `modality = PLAN` is never a completed action (FB S5).
- **Contradictions.** Equal standing in the same slot and time → both rows DISPUTED + CONTRADICTS (E2-3, BR-010). Weak claims → QUARANTINED, never promoted (E2-1, E2-2). A corrected false report → RETRACTED, not HISTORICAL (E2-2 fixture 2).
- **Deterministic evaluation clocks.** Every evaluation is a pure function of (A rows with `seq ≤ cutoff`, `rule_set_version`, `valid_at`, `known_at`, `eval_at`). None of them reads the wall clock.
  - **Commit time.** Status and confidence stored in `claim_version` are evaluated with `eval_at` = the event's `known_at` and the event's `rule_set_version`. Replay therefore reproduces them exactly.
  - **Query time.** Age decay and the stale flag (E2-5) are overlays computed at `eval_at` and never written. `eval_at` defaults to the request time for live Ask and to `known_at` for a historical query. Override expiry depends only on `valid_at`.
  - **Recorded inputs.** Each evidence snapshot records `valid_at`, `known_at`, `eval_at` and `rule_set_version`, so the same inputs, policy version and evaluation time always give the same bands and labels (FR-026, NFR-017). Fixtures inject all three clocks.

## 6. Events, dependencies and replay

- **One ordered log per workspace (D-21).** A commit locks `workspace` (`UPDATE … SET event_head_seq = event_head_seq + 1 RETURNING`). It then writes the event(s) and all projection changes in **the same transaction** (D-22). This serializes concurrent commits deterministically (EX-13). `known_at` = commit clock (injectable for fixtures).
- **Event types:** ASSERTION_ADDED, CORRECTION, RETRACTION (target evidence item or source + reason code, BR-022; the typed reason is in `retraction_note`), ENTITY_REGISTERED and ALIAS_ADDED (each referencing an ENTITY_DEF assertion), CONTEXT_RESOLVED, DEPENDENCY_LINKED (referencing its backing assertion), SUMMARY_RECORDED and REVIEW_RECORDED (referencing an `inference_record`), REEVALUATED, ORG_ACTION (FR-047, including validated group-label proposals and their execution source), FORGOTTEN (stub). Payloads hold IDs, ranges and reason codes. The only exception is an organization label, which is purged with its members. Content stays in the content tables, so Forget leaves the sequence intact.
- **Identity seeds.** At commit, an event records the content-free claim and entity IDs it founded or joined. A forgotten event keeps its `event_id`, `seq` and these seeds, so a surviving claim or entity keeps the same ID on every replay even when its founding event is gone (SCR-017). A seed only names an identity; binding is still derived.
- **Dependencies.** Only DEPENDS_ON relations backed by an assertion count (BR-017).
  - The commit that changes a claim walks `relation` with a visited set and marks **every transitive dependent** NEEDS_REVIEW in the same transaction, then enqueues a deterministic REEVALUATION job. No stale dependent can be read as Accepted in between (BR-017).
  - The job walks `relation` transitively with a visited set: cycles terminate and each claim is evaluated once per change. It then commits a REEVALUATED event; its `seq` is the known-time point of the outcome.
  - The outcome (RECONFIRMED / CHANGED / STILL_NEEDS_REVIEW + reason) is stored in `claim_version.reason_code` (E1-7, E3-3, FR-028).
  - On replay the outcome is **recomputed** at that `seq`. The recorded payload is only a determinism check and is never trusted as input.
- **Revision.** `workspace.event_head_seq` is the revision. Preview-based commits (retraction, FR-047 review) carry the expected revision; a mismatch → revision conflict, nothing written.
- **Replay (FR-052, NFR-017).**
  - **Inputs are A rows only:** `memory_event` (with its identity seeds), `assertion`, `evidence_item` (lineage, echo and injection flags, submission metadata, `observed_at`), `inference_record` and its inputs, `source.trust_class`, and the `forgotten_at` marks. No D table is read. Entities, aliases, claims, versions, supports, relations and groups are all rebuilt.
  - **Procedure.** Read events with `seq ≤ cutoff`. Skip forgotten events and any assertion or evidence item with `forgotten_at` set. Apply each event's `rule_set_version` and clocks (§5).
  - **Determinism.** Stable IDs are UUIDv5 of the founding events. Canonical output excludes wall-clock fields. The result is computed in memory, with no inference and no new events.
  - **Writes.** A dry run writes nothing. A commit replaces D rows atomically under the workspace lock. Its preview or diff reaches a user only through that user's scope.
  - **Who may replay (BR-049).** A user-level preview or commit exists only for an authorized change (retraction), with that change's authority and the expected revision. A workspace-wide rebuild is started only in the Maintenance context, runs the engine for one workspace and returns a content-free receipt.

## 7. Processing jobs (ADR-002)

`processing_job`: `workspace_id`, `project_id`, `submitter_user_id` (fixed), `kind` (EXTRACTION, SUMMARY, SEMANTIC_REVIEW, GROUP_LABEL need inference; REEVALUATION, ORGANIZATION, PURGE are deterministic), input refs (`evidence_item_id` / `session_id`, plus the uncovered segment range for session extraction; `forget_operation_id` for PURGE), `reprocess_of_job_id` (BR-048), `state` PENDING\|RUNNING\|COMPLETED\|FAILED, `pending_reason` QUEUED\|WAITING_FOR_RUNTIME, `failure_reason` (safe code: INPUT_FORGOTTEN, INPUT_BLOCKED, ATTEMPTS_EXHAUSTED, CAP_EXCEEDED, VALIDATION_REJECTED, PROVIDER_ERROR, SCOPE_REVOKED, PILOT_ENDED; never free text from content), `attempt_count`, `max_attempts`, `lease_token`, `lease_expires_at`, `lease_connection_id` \| `lease_byok_key_id`, execution-source columns (as on `assertion`), `result_seq_from`/`result_seq_to` (links to committed results), `idempotency_key`, `version`.

- **Atomic claim.** One conditional transition PENDING → RUNNING guarded by `state`, submitter ownership of the claiming source (D-18, EX-16), project grant and connection scope, which sets a fresh `lease_token`. Exactly one winner (EX-04). The exact statement is in the slice spec.
- **Complete.** Accepted only if `lease_token` matches, the lease is unexpired, the state is RUNNING, the input is not forgotten, the source is not revoked or deleted, and grants still hold. Otherwise the result is discarded (EX-03, EX-06, EX-17). COMPLETED is set in the same transaction as the commit (FR-030).
- **Loss.** The startup sweep and lease expiry → PENDING if `attempt_count < max_attempts`, otherwise FAILED (SCR-011). Forget of the input → FAILED / INPUT_FORGOTTEN, input refs nulled, never re-queued.
- No cancel, and no retry of a pending or running job (PRD B5).
- **Session end (BR-047).** The extraction job covers only segments after `checkpoint_covered_through`, plus segments of rejected checkpoints; with none left, no extraction job is created. The summary job covers the whole session.
- **Reprocessing (BR-048).** An explicit request by the original submitter, holding READ_WRITE now, after ATTEMPTS_EXHAUSTED, CAP_EXCEEDED, PROVIDER_ERROR or VALIDATION_REJECTED, creates a new job with `reprocess_of_job_id` over the same input. At most one live job per input and kind; the total per input is bounded (limit in the jobs slice spec). Forgotten, retracted, flagged, revoked or sealed inputs are refused.
- **Sealed project and pilot shutdown.** Jobs of a sealed project cannot be claimed or committed and stay PENDING; PURGE and the deterministic jobs of confirmed Forget operations still run, including on sealed projects. At pilot shutdown, pending and running inference jobs become FAILED / PILOT_ENDED; PURGE and the REEVALUATION jobs of Forget and retraction continue (BR-046). A dependent that could only be settled by inference stays Needs review.
- **PURGE (§11).** Runs in the Maintenance context, is exempt from `max_attempts` and never becomes FAILED. After an error it returns to PENDING with a safe code and alerts the operator. It is COMPLETED only after the purge, the verification pass and the ledger mirror are all confirmed.

## 8. Connections, credentials and BYOK

- `agent_connection` keeps connection state and runtime activity as separate fields (BR-034, FR-010). Revocation sets `revoked_at` and is checked on every call; committed memory stays (BR-006). Captures go only to the connection's single `workspace_id`/`project_id` and an attached repo/branch (EX-14). Any unauthorized or out-of-scope capture is **rejected**, nothing is stored and a content-free audit event is written (EX-01, SCR-012). Removing a member from an Organization deletes their `project_grant` rows there and sets `revoked_at` on their connections bound to it, cancels invitations they sent and voids invitations addressed to them there, in the same transaction; their Personal workspace and other Organizations are untouched (BR-039, SCR-013). Revoking a single grant likewise sets `revoked_at` on that user's connections bound to the project, permanently; a new grant needs a new device authorization. Downgrading a grant to READ sets `capture_revoked_at` on them. Sealing revokes every connection bound to the project (BR-006, BR-040).
- Enabling capture requires the current notice version acknowledged on the connection, and captures are accepted only while that version is still current; re-sending consent with the new version records it (BR-045). At pilot shutdown every connection is revoked (`revoked_at`), consent is off, pending device authorizations are deleted and no new connection is issued (BR-046).
- Account state (D-55, D-56): an agent call is accepted only if the account is verified to exist, be unbanned and carry no unverified identity; banned, deleted or contaminated accounts have their connections revoked (`revoked_at`). A trigger-synchronized state is under test (D-57, SCR-023 Q3); no table or column is fixed until it is accepted.
- A FAILED connection carries only a safe `failure_reason` code.
- `device_authorization` stores only a hash of the device code. The short `user_code` is single-use and rate-limited. The row is deleted after expiry or use and is never readable by another user.
- `byok_key` holds **no key material**. `storage = VAULT` → `vault_secret_id` references `vault.secrets`, written and read only by a backend function at call time; delete removes the Vault secret and sets `deleted_at`. `storage = SESSION` → no secret is persisted; the key lives in backend memory for the web session and stops at sign-out. Execution-source references survive deletion and never include the secret (ADR-002). `[SPIKE-3/5]` Vault on Supabase Free is unverified; the owner-approved fallback is session-only.
- At pilot shutdown every stored key's Vault secret is deleted and `deleted_at` set, session-only keys are dropped from memory and no new key is accepted (BR-046). Execution-source references remain, without secrets.
- Every call that carries a key goes through one outbound client that enforces BR-042 and sends the key only to `approved_origin`. Changing `base_url` requires the key again and a new probe.

## 9. Import, sync, snapshots and organization

- **Import.** `import_manifest` (`kind` ATTACH\|SYNC\|TRANSCRIPT\|BUNDLE; state PREVIEWED → APPROVED → IN_PROGRESS → COMPLETED\|PARTIAL; `approved_by`/`approved_at`; `idempotency_key`). `manifest_item` records classification (IMPORT, SECRET_SKIPPED, EXCLUDED, TOO_LARGE, UNSUPPORTED, FORGOTTEN_EXCLUDED), size, `content_hash`, batch and resulting evidence. Nothing is stored before approval (BR-007, FR-007). Each `manifest_batch` (≤ 20 MB) commits atomically; a failed batch commits nothing, is reported and resumes from the manifest (EX-12).
- **Incremental sync.** Only items whose (`origin_ref`, `content_hash`) are new are sent. Duplicates hit the project-scoped `evidence_item` uniqueness and are marked DUPLICATE (FR-009).
- **Forget exclusion on ingest (SCR-012, SCR-017).** Before storing, every submission, upload, import, sync, transcript, checkpoint and share item is checked against the destination project's exclusions (§11): origin, session, content and segment fingerprints. A match is classified FORGOTTEN_EXCLUDED and the whole item is not stored; it is reported only to that project's authorized users. MVP 1 has no path that lifts an exclusion. Reintroduction needs a separate, explicit, authorized decision.
- **Bundles and shares (BR-041).** A bundle is untrusted input. It declares its source workspace kind, which can only cause a rejection: a cross-kind or undeclared bundle, an unknown format or version, a failed schema, size or internal-reference check, or a claim without its quoted evidence rejects the whole bundle before preview; nothing is stored and a content-free audit event is written. Authority comes only from write access on the destination. No bundle signing exists. A share is previewed with `source_revision`, `dest_revision` and a digest of the sanitized selection; confirm re-checks authority and both revisions in one privileged transaction and rejects a stale preview.
- **Evidence snapshots (FR-032, BR-018).** `evidence_snapshot` (opaque ID, `workspace_id`, `project_id` (scope), requester, connection, question, `valid_at`, `known_at`, `eval_at`, `rule_set_version`, `as_of_seq`, retrieval `mode` KEYWORD\|HYBRID, labelled summary, `contributing_project_ids`, `redacted_at`). `evidence_snapshot_item` (`role` SUPPORTING\|OPPOSING\|MISSING; claim / claim_version / evidence IDs; MISSING items carry only a description).
- **Snapshot viewing (BR-043).** Only through one read path. Without a grant on the snapshot's project the whole snapshot is `Unavailable`. Question, summary and MISSING descriptions are returned only if the viewer may read every contributing project and no contributing record is forgotten or blocked. Otherwise they are withheld, hidden items are omitted and a single generic `Unavailable` flag is returned, with no count, role, position or total (RG-7).
- **Organization (D-24, FR-029).** `knowledge_group` (`project_id`, `parent_group_id`, `level`, deterministic `stable_key`, `algorithm_version`, `neutral_name`, optional `proposed_label` with execution source, `pinned`, `is_unclassified`). Unclassified is a group **inside a granted project** for authorized but not yet placed items. It is never a separate scope (SCR-012, BR-025). `group_member` (`group_id`, `claim_id` or `entity_id`). Review actions are ORG_ACTION events (FR-047, MVP 2).

## 10. Optional embeddings (ADR-004, non-gating)

- `embedding_profile`: `model_id`, `model_version`, `dimension`, `pooling`, `normalization`, `token_limit`, `pinned_by`, `pinned_at`. `workspace.active_embedding_profile_id` selects one; a change is an owner-approved re-embed.
- `record_embedding`: `workspace_id`, `project_id`, `claim_id` \| `evidence_item_id` (exactly one), `profile_id`, `embedding vector`, `embedded_text_hash`, `truncated`, `source` LOCAL_CLI\|BYOK, `submitted_by`, `connection_id`. Rows whose profile ≠ active, or whose text hash is stale, are excluded from ranking and counted as missing (EX-19). Vectors are untrusted, validated on write, and re-rank only RLS-filtered candidates (EX-21).
- Keyword retrieval never reads this table, so ingestion and Ask work with it empty (EX-18). `[SPIKE-6]` pgvector on Supabase Free is unverified.

## 11. PII, retention, Forget and restore

**PII inventory**

| Data | Where | Notes |
|---|---|---|
| Email, OAuth identifiers | Supabase `auth.users` (managed) | Never copied into E-BRAIN tables or logs |
| Display name | `user_profile`, `membership` (via user) | Visible to co-members |
| Invited identifier (may belong to a non-user) | `invitation.identifier_hmac` and masked `identifier_hint` | Never the plain value; expired and closed invitations are cleared continuously (period in the S01 slice spec) |
| Free-text content (may contain people, addresses, opinions) | `evidence_item.content` and submission metadata, `assertion.value`/`excerpt`/`origin_provenance`, `claim` value + FTS, `entity`/`entity_alias` names, `inference_record.content`, `retraction_note.reason_text` | Primary Forget target |
| Derived content | `record_embedding.embedding`, `knowledge_group.proposed_label`, `evidence_snapshot.question`/summary | Purged with their sources |
| Work metadata | `session` repo/branch, `manifest_item.item_key` (paths), `source` author label, `agent_connection` label | |
| Secrets (not PII) | Vault only (`byok_key`); credential and device-code **hashes** only | Never in content, logs or exports |
| Not stored | IP addresses, request bodies in logs (NFR-010) | |

**Retention.** Every row is deleted at **9 Jan 2027 08:00 IST** (FR-050) by the maintenance role, Vault secrets included (NFR-006). The same maintenance operation deletes the pilot's **managed-auth accounts**, identities and sessions in the pilot auth projects. External GitHub and Google accounts are not touched and nothing is claimed about them. The only exception is the content-free `forget_operation` row of kind RETENTION, which with its mirror is the receipt. `device_authorization`, expired `idempotency_record` rows (retention set in the S01 slice spec, SCR-014) and expired leases are cleared continuously. Target ≤ 7-day backup residue after deletion, **unverified** `[SPIKE-5]`. Auth-account deletion on the free plan is unverified `[SPIKE-5]`. Audit records are immutable until this deletion removes them.

**Pilot shutdown (BR-046): lifecycle of existing data.** At 26 Dec 2026 08:00 IST a maintenance operation performs the shutdown and audits it; every refusal is also enforced by the clock, so a delayed run opens nothing.

| Data or capability | From 26 Dec to 9 Jan | At 9 Jan |
|---|---|---|
| Sessions, evidence, claims, history, snapshots, summaries | Readable on the website under current grants; exportable on the website (P08, P14) by those authorized, sealed projects only after recovery; subject to Forget and retraction | Deleted |
| New accounts, Organizations, projects, connections, invitations | Disabled, including sign-up at the auth provider; pending invitations cancelled | Deleted |
| Agent connection credentials; device authorizations | Revoked; deleted | Deleted |
| Capture consent | Off | Deleted |
| Capture, ingestion, share, organization review | Refused | — |
| Pending and running inference jobs; embeddings | FAILED / PILOT_ENDED; no new inference or embedding; keyword retrieval continues | Deleted |
| BYOK keys | Stored keys purged and session-only keys invalidated at shutdown; no new key accepted | Nothing left to purge; retention verifies |
| PURGE and REEVALUATION jobs of Forget and retraction | Run | Complete or superseded by deletion |
| Membership removal, demotion, grant changes, sealing, recovery | Continue among existing members | Deleted |
| Audit records, forget ledger and external mirror | Continue | Only the content-free retention receipt and its mirror remain |
| Managed-auth accounts | Existing users can sign in | Deleted in the pilot auth projects |
| Backups | Unchanged | Target ≤ 7 days residue, unverified `[SPIKE-5]` |

**Forget (FR-038, BR-020, BR-030).**
- `forget_operation`: `workspace_id`, `project_id`, target (sessions, evidence items, sources or an episode; for COMPLIANCE, the records one account authored or submitted), `kind` FORGET\|RETENTION, `origin` DIRECT\|LODGED\|COMPLIANCE, `target_digest`, `request_revision`, `approved_by`, `verification_ref` (content-free), `state` REQUESTED\|PREVIEWED\|BLOCKED\|COMPLETED, requester, `authorized_by`, `requested_at`, `previewed_at`, `expected_revision`, `confirmed_at`, `confirmed_seq`, `purged_at`, `verified_at`, `mirrored_at`, `completed_at`, safe `pending_reason`; content-free. Authority per BR-003: Org → Owner with a grant on that project; Personal → its owner (SCR-010). **Sealing changes none of this** (BR-051). The only additions are the sealed-project paths of BR-052.
- **Sealed projects and requests (BR-051, BR-052).** The authority holder's Forget runs exactly as below; its preview returns no content. A grant holder without authority may lodge a REQUESTED operation: it blocks and deletes nothing and stays pending. It proceeds only by (a) preview and confirm by a person holding Forget authority; (b) approval by an Organization Owner without a grant, bound to `request_revision` and `target_digest`, valid only while the requester holds a grant or authored or submitted every target; or (c) when no grant holder remains, the restricted compliance process on a system-selected target. A valid approval runs the confirm transaction below at once, then PURGE. Otherwise it stays pending with `pending_reason` AUTHORITY_NOT_ESTABLISHED until retention, and is never reported complete. Every step is audited.
- **Pending.** If anything required is unavailable (purge execution, verification, mirror), the operation stays in its state with a safe `pending_reason` and is retried; content already blocked stays blocked. A preview or confirm that cannot finish leaves the recorded operation in its prior state, pending, with the safe reason. Only if the database itself is unavailable can nothing be recorded; the caller then sees a failure, never a success.
- **Closure.** The forgotten set is the target evidence items (a whole session or episode when selective removal is unsafe) plus their **descendants**: items whose `derived_from_id` chain leads to a target (echoes, derived copies). Ancestors and other independent roots are **not** in the closure, and they survive (E2-6, W-1). The preview lists other records in the same project that match the target's fingerprints, so the requester can add them; none is removed silently.
- **Confirm** re-checks authority and `expected_revision` under the workspace lock; a stale preview is rejected with nothing changed. Then, **in one transaction**:
  - set `forgotten_at` on the closure's evidence items, assertions, inference records, retraction notes and fully forgotten sessions;
  - set `blocked_at` on every derived or answer row that cites the closure: claims and their versions, entities, aliases, relations, group members and labels, embeddings, manifest items; and `redacted_at` on citing snapshots;
  - append the FORGOTTEN event, mark transitive dependents NEEDS_REVIEW, fail affected jobs as INPUT_FORGOTTEN;
  - write the ledger entries and create the PURGE job.
- **Block (BR-020).** Every retrieval surface (Ask, FTS, vectors, evidence, snapshots, history, replay, graph, export, share, jobs, pages and tools) excludes forgotten and blocked rows from the moment of commit, whether or not the purge has run.
- **Purge** (PURGE job, §7; deterministic and repeatable). Every content-bearing record tied to the closure is removed. A blocked row with surviving independent support is rebuilt from the survivors and only then unblocked:

| Record | Action |
|---|---|
| `evidence_item.content` and submission metadata, `assertion` rows (with `origin_provenance`), a fully forgotten `session` | Deleted |
| `inference_record` with any input in the closure, and its inputs | Deleted (never partially redacted) |
| `retraction_note` whose retraction target is in the closure, or that is itself targeted | Deleted |
| `claim_support` rows of closure assertions | Deleted |
| `claim` and its versions, relations, group members and embeddings | Deleted when **no** surviving support remains. Otherwise the claim is recomputed from survivors and its history is rebuilt by replay, so explanations cite no forgotten IDs |
| `entity_alias` rows backed by closure assertions; `entity` with no surviving ENTITY_DEF | Deleted; aliases backed by survivors stay |
| `relation` touching a deleted claim, in any project | Deleted |
| `evidence_snapshot_item` citing the closure | Deleted. The snapshot's `question` and `summary` are cleared and `redacted_at` is set, because both may quote the content |
| `knowledge_group.proposed_label` and ORG_ACTION labels of affected groups | Cleared; the group falls back to its neutral name |
| `record_embedding`, FTS (generated columns go with their rows), caches | Deleted |
| `manifest_item` of closure items | `item_key` and `content_hash` cleared; `evidence_item_id` nulled |
| `memory_event` of closure assertions | `payload` cleared except the content-free identity seeds, type → FORGOTTEN, `event_id` and `seq` kept (§6) |
| `processing_job` with closure input | FAILED / INPUT_FORGOTTEN, input refs nulled |

  - A REEVALUATION job then runs on the surviving dependents (FR-028).
- **Shared copies across workspaces.** A share makes a sanitized copy with no live link (BR-021). The copy is an independent record governed by its destination's authority, like an export (BR-020).
  - Forgetting the origin never silently deletes a copy in a workspace where the requester lacks Forget authority.
  - The preview lists copies **only** in destination projects where the requester holds Forget authority (BR-003). The requester may include them, and each included destination gets its own `forget_operation` and ledger entries.
  - Every other copy stays, and the preview says that shared or exported copies outside the requester's authority are not recalled. It shows no destination names or counts.
- `forget_ledger_entry`: (`operation_id`, `workspace_id`, `project_id`, `record_kind`, `record_id`, `fingerprint_kind` ORIGIN\|SESSION\|CONTENT\|SEGMENT, `fingerprint`, `key_version`, `normalization_version`).
  - Every fingerprint is an HMAC under a server secret held outside the database, so low-entropy PII cannot be brute-forced from the stub. No user context can read the ledger; ingest receives only match or no match (§4).
  - **Origin identity** blocks every later version: repository fingerprint plus path (documents), plus commit (Git), upload source and file name (P06), or origin workspace and record ID (bundles). A manual source label is not an identity.
  - **Session identity** (agent kind and external session ID) blocks re-capture or re-import of that session.
  - **Content** fingerprints block identical normalized content; **segment** fingerprints block incoming items containing a matching normalized segment above a minimum size. Normalization, segmentation and minimum size are versioned and set in the privacy slice spec.
  - Limits: paraphrased, translated or transformed information may not be detected. This is stated in the Forget preview and is not promised (SCR-017).
  - Exclusions apply within that project to every ingest path (§9), and on replay and restore (SCR-012).
- **Completion and deletion evidence (BR-051).** After the purge, a verification pass confirms that no ledger record ID resolves to content (`verified_at`). `completed_at` is set, and the operation is reported fully completed, only when `purged_at`, `verified_at` and `mirrored_at` are all set. Until then it is shown as pending. Completion makes no claim that backup copies are already gone (BR-033). A request still pending at retention deletion is not reported as a completed Forget.

**External mirror (D-32, SCR-017).** Forget ledger entries, lodged Forget requests and access reductions (membership removal, role demotion, grant revocation or downgrade, connection revocation, consent off, key deletion, sealing, recovery-designation removal; as content-free `audit_event` rows) are mirrored to a store outside the database backups (`[SPIKE-5]`, location TBD). Access reductions take effect at commit and never wait for the mirror; `mirrored_at` NULL is a durable outbox that is retried.

**Backup restoration (BR-033, BR-044).** In the Maintenance context (§4), on an instance that serves no requests:
1. Restore.
2. Revoke every restored agent credential; delete restored device authorizations; delete restored BYOK Vault secrets and mark the keys deleted; discard restored web sessions; cancel every restored pending invitation.
3. Re-apply, from trustworthy surviving records (the external mirror, and the failed database if readable), every forget and access reduction after the backup point; apply the retention cutoff.
4. Re-run the purge for every ledger operation, re-record mirrored lodged requests, mark affected jobs INPUT_FORGOTTEN, seal every project left without a manager, keep every mirrored sealing (a restore never unseals), and re-derive D tables by replay.
5. Verify: no ledger record ID resolves; no record ingested after a Forget's confirmation matches its fingerprints (independent records that predate it and were outside its closure survive); every mirrored reduction holds.
6. Serve only if current authorization and deletion state is **established**: the mirror verifies, and surviving records show no unapplied forget or access reduction between the backup point and the loss point. If that cannot be shown, the restored data stays unavailable.

Drill on isolated data only (BR-035). Backup capability, mirror durability, how completeness is proven and restore feasibility are all **unverified** `[SPIKE-5]`.

## 12. Traceability

| Case | Satisfied by |
|---|---|
| E1-1 / E1-2 / E1-3 / E1-4 | `claim_version` bitemporal rows, exclusion constraint, SUPERSEDES; known-time filter; new claim per episode (§5) |
| E1-5 · E3-7 | `scope_key` in `slot_key`; ambiguous subject held, `CONTEXT_RESOLVED` (§5) |
| E1-6 | `entity_alias` + `claim_support` with distinct roots |
| E1-7 · E3-3 | DEPENDS_ON + REEVALUATION job, visited set, REEVALUATED outcome (§6) |
| E2-1 / E2-2 | `source.trust_class` → QUARANTINED / RETRACTED statuses |
| E2-3 | DISPUTED rows + CONTRADICTS, outside the exclusion constraint |
| E2-4 · EX-09 | `independence_root_id`, `is_ebrain_echo` |
| E2-5 | query-time decay at an explicit `eval_at` from `observed_at` (rule in slice spec) |
| E2-6 · W-1 · FB S6 | RETRACTION event, recompute from surviving roots, quarantined never promoted, old known-time rows kept |
| E2-7 · EX-05 · EX-08 | `injection_flagged`, excerpt offset check, `redaction_count`, `audit_event` |
| E3-1 | project/`scope_key` + FTS with no vectors (EX-18) |
| E3-2 / E3-4 / E3-5 A | REFINES; OVERRIDE layer outside the BASE exclusion, preferred within its range; NEGATIVE polarity |
| E3-5 B · W-3 · EX-20 | Forget closure and purge table, snapshot redaction, ledger exclusions on ingest, replay and restore (§9, §11) |
| E3-6 · FB privacy 1–7 | project-scoped entities, aliases and dedupe keys; composite FKs; forced RLS; both-project rule for relations; engine output filtered per viewer; Personal single member |
| FB S1–S5 | author ≠ submitter, PLAN modality, echo root, Platform-Restricted project grant |
| Replay contract · FR-052 | A-only inputs, per-workspace `seq`, `rule_set_version`, explicit clocks, UUIDv5 IDs, in-memory dry run, revision check (§5, §6) |
| EX-01 / EX-14 | one-project connection scope + `repo_attachment`; out-of-scope captures rejected (SCR-012) |
| EX-02 / EX-11 / EX-12 / FR-009 | session, evidence, job and batch uniqueness keys (§3, §9) |
| EX-03 / 04 / 06 / 16 / 17 | lease token, conditional claim, completion guards (§7) |
| EX-13 | workspace row lock + seq ordering; exclusion constraint or its serialized fallback |
| EX-15 | `byok_key` Vault reference + execution-source columns |
| EX-19 / EX-21 | profile mismatch exclusion; re-rank inside RLS only |
| RG-2 / RG-7 · FR-033 | RLS + snapshot re-check → `Unavailable` |
| FR-050 · BR-033 | RETENTION operation, ledger mirror, restore order |
| W-2 · FB baseline | Deferred / non-gating (SCR-007): no tables |
| EX-22…EX-30 | `project.sealed_at`, recovery designation and acceptance columns, immutable audit, privileged membership, grant and recovery functions (§3, §4) |
| EX-67…EX-71 | identity and session checks live in the identity module and auth provider; no new table or auth-schema privilege (§4, SCR-023) |
| EX-31 · EX-32 · EX-54 | execution-context matrix, control-table policies, `invitation` and its two privileged paths (§3, §4) |
| EX-33 · EX-34 | submission metadata, `retraction_note`, `inference_record` and inputs, record events (§5, §6) |
| EX-35 · EX-36 · EX-38 | layered fingerprints, atomic block, PURGE job, completion rule, identity seeds (§6, §11) |
| EX-37 | `contributing_project_ids`, single snapshot read path (§9) |
| EX-39 · EX-53 | external mirror, fail-closed restore, auth-account deletion (§11) |
| EX-40 · EX-41 | `share` revisions, bundle kind, `approved_origin` (§8, §9) |
| EX-42…EX-44 | notice columns, credential and consent lifecycle, device metadata (§1, §8) |
| EX-45…EX-52 | session coverage and root, reprocessing, transitive marking, injection screening, import provenance, replay authority, pilot shutdown (§5–§7, §11) |
| EX-55 · EX-56 | `forget_operation` states, sealed preview and lodged requests, deletion evidence (§4, §11) |
| EX-57…EX-59 | request origin, digest, revision and approver; approval and compliance paths (§4, §11) |
| EX-60…EX-62 | `recovery_write_authorized`; invitation code and fresh identity; untrusted bundle rules (§1, §4, §5, §9) |
| EX-63…EX-65 | version-bound designation responses (§4); existing project creation with its creator grant (§3); idempotent creation replay under current membership (§3) (SCR-022) |
| EX-66 | identical generic pending-status presentation for visible/hidden causes; no restricted cause metadata or triggering-event timestamps; internal replay clocks preserved (§§4–6) (SCR-022 Option A) |

## 13. Resolved decisions, table introduction and pending spikes

**Resolved by the owner (SCR-012).**
1. Each agent connection has exactly one explicit project scope; a user may hold several connections.
2. Unauthorized or out-of-scope captures are rejected. Unclassified is a group inside a granted project only.
3. Forgotten content never reappears automatically through sync, import, replay or restore. Reintroduction needs a separate, explicit, authorized decision.

**Incremental introduction.** The walking skeleton (S00) creates none of these tables beyond what its health check needs. Each table arrives, with its RLS policies and composite FKs, in the slice that first uses it:

| Capability slice | Tables |
|---|---|
| Identity, workspaces, grants | `user_profile`, `workspace`, `membership`, `invitation`, `project`, `project_grant`, `idempotency_record`, `audit_event` |
| Agent bridge and BYOK | `agent_connection`, `device_authorization`, `byok_key`, `repo_attachment` |
| Capture and import | `source`, `session`, `evidence_item`, `import_manifest`, `manifest_batch`, `manifest_item` |
| Memory engine and replay | `assertion`, `memory_event`, `entity`, `entity_alias`, `claim`, `claim_version`, `claim_support`, `relation`, `retraction_note` |
| Jobs and execution | `processing_job`, `inference_record`, `inference_record_input` |
| Retrieval and evidence | `evidence_snapshot`, `evidence_snapshot_item`; `embedding_profile`, `record_embedding` (non-gating) |
| Share and Forget | `share`, `forget_operation`, `forget_ledger_entry` |
| Organization (P03 preview, P09) | `knowledge_group`, `group_member` |

**Unverified (pending spikes).**
- Vault on Supabase Free `[SPIKE-3/5]`.
- Ledger mirror store, free-tier backup retention, restore completeness proof and auth-account deletion `[SPIKE-5]`.
- RLS with `SET LOCAL` under the pooler, privileged functions under forced RLS, obtaining a user's own current identities from the auth server on a fresh sign-in (SCR-023), and disabling auth sign-up at shutdown `[SPIKE-2/5]`.
- Vault secret deletion and session-key invalidation at shutdown `[SPIKE-3]`.
- The privileged maintenance deletion path for sealed projects `[SPIKE-5]`.
- Outbound endpoint protections on the deployed stack `[SPIKE-3]`.
- pgvector on Supabase Free `[SPIKE-6]`.
- `btree_gist` availability is assumed (a standard Supabase extension). It is checked when the memory-engine slice introduces `claim_version`; the §3 fallback keeps the same guarantee.
