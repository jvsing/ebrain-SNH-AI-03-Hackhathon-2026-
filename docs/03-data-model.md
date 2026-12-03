# E-BRAIN — Data Model (Stage 1.3)

**Status:** Accepted — owner approved 3 Dec 2026 after the focused review corrections (owner decisions recorded in SCR-012); amended at Stage 1.5 by SCR-013/SCR-014 (3 Dec 2026) · **Date:** 3 Dec 2026 · **Inputs:** `00-brief.md`, `01-prd.md` (Rev 5), `02-architecture.md`, ADR-001…004, `acceptance-scenarios.md`, `ebrain-original-edge-cases.md`, SCR-001…014.
**Nature:** Logical model for PostgreSQL on Supabase. No migrations, ORM models or API contracts (those come in contract PRs and `docs/contracts/openapi.yaml`). Confidence rules, decay, trust values, lease lengths, attempt caps and token caps live in the memory-engine and retrieval slice specs (D-09, ADR-002, ADR-004). `[SPIKE-n]` = unverified until that spike records evidence.

**Conventions.** All IDs are UUIDs. Every tenant table carries `workspace_id`; every content table also carries `project_id`. Timestamps are `timestamptz` in UTC. Intervals are `tstzrange` `[start, end)`. Enumerations are text with CHECK constraints. Tables live in a dedicated `ebrain` schema that the Supabase Data API does not expose; `anon` and `authenticated` get no grants (TB-4, NFR-005). Every reference between tenant rows is a **composite foreign key** that carries the tenant columns (§3), so a cross-tenant or cross-project reference cannot be created by accident.

## 1. Entities

**A = authoritative.** Never edited in place. The only permitted mutations are the Forget/retention mark (`forgotten_at`) and the purge itself (BR-024/BR-030). **D = derived.** Rebuildable by replay from A rows only, or recomputable. **C = control.** Mutable operational state, with version checks. A table marked A/C has immutable content columns plus named mutable lifecycle columns.

**Table count: 35** in the `ebrain` schema. Supabase-managed `auth.users` and `vault.secrets` are referenced, not owned.

| Group | Entity | Kind | Purpose and key fields | Cardinality |
|---|---|---|---|---|
| Identity | `user_profile` | C | `id` = Supabase `auth.users.id`; display name | 1 user : 1 Personal workspace (FR-002) |
| | `workspace` | C | `kind` PERSONAL\|ORG; `personal_owner_id`; `is_demo` (FR-051); `event_head_seq` (revision); `active_embedding_profile_id` | 1 : N projects, N events |
| | `membership` | C | (`workspace_id`, `user_id`) PK; `role` OWNER\|ADMIN\|MEMBER; `version` | user N : M workspace |
| | `project` | C | `workspace_id`; name. No special Unclassified project (SCR-012). Created together with the creator's READ_WRITE `project_grant` in one transaction (BR-037, SCR-013) | 1 workspace : N |
| | `project_grant` | C | (`project_id`, `user_id`) PK; `access` READ\|READ_WRITE; `version` | user N : M project |
| | `idempotency_record` | C | `principal_user_id`, `operation` (CREATE_ORGANIZATION\|CREATE_PROJECT), `scope_workspace_id` (NULL for Organization creation), `idempotency_key`, `request_fingerprint` (hash of the canonical request), `resource_kind`, `resource_id`, `response_status`, `created_at`, `expires_at`. No response body or content (SCR-014) | 1 per (principal, operation, scope, key) |
| | `repo_attachment` | C | `project_id`; `repo_fingerprint` (hash of the repo identity); allowed branches | 1 project : N |
| Agents | `agent_connection` | C | `user_id`, `workspace_id`, `project_id` (one explicit scope, BR-029); `agent_kind`; `transport` STDIO_BRIDGE\|REMOTE_MCP\|IMPORT_ONLY; `credential_hash`; `expires_at`; `revoked_at`; `capture_consent_at` / `capture_revoked_at` (FR-049); `label`; `connection_state`; `last_active_at` | 1 user : N; exactly 1 project each (SCR-012) |
| | `device_authorization` | C | `device_code_hash`, `user_code`, `expires_at`, approved scope, resulting `connection_id` (D-20) | short-lived |
| | `byok_key` | C | `user_id`; `provider` ANTHROPIC\|OPENAI\|OPENAI_COMPATIBLE; `base_url`; `storage` VAULT\|SESSION; `vault_secret_id`; `capabilities`; `probe_status`, `probed_at`; `deleted_at` | ≤ 1 active per user |
| Evidence | `source` | A | Logical origin shown on P06: `kind` (DOC, GIT, TRANSCRIPT, MANUAL, AGENT, IMPORT); `trust_class` (policy input); author label | 1 project : N |
| | `session` | A/C | Immutable: `agent_kind`, `connection_id`, `external_session_id`, repo/branch, `content_hash`. Lifecycle (C): `state` OPEN\|COMPLETE\|INCOMPLETE, `last_checkpoint_at`. Content lives only in its evidence items | 1 : N evidence items |
| | `evidence_item` | A | Immutable content unit: `content` (after secret filtering), `content_hash`, `origin_ref` (path, commit sha), `observed_at` (source time), `author_user_id`/`author_label`, `submitter_user_id`, `derived_from_id`, `independence_root_id`, `is_ebrain_echo`, `redaction_count`, `injection_flagged`, `manifest_item_id`, `share_id`, `forgotten_at` | 1 source : N |
| | `assertion` | A | One validated extracted statement, immutable: `subject_text`, `predicate`, `value`, `object_text`, `scope_key` (environment, component, repo, context), `modality` FACT\|DECISION\|TASK\|PLAN\|PREFERENCE\|ENTITY_DEF (entity registration and aliases), `polarity`, asserted `valid_range`, `temporal_kind` BASE\|OVERRIDE, `correction_target_id`, `excerpt` + offsets, execution source (`exec_kind` BYOK\|BYOI\|MANUAL, provider/agent, model, `exec_connection_id`/`exec_byok_key_id`, `exec_at`), `forgotten_at`. Entity binding is **not** stored here: it is derived (§5) | 1 evidence item : N |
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
| Removal | `forget_operation`, `forget_ledger_entry` | A | §11 | operation 1 : N entries |
| | `share` | A | `source_workspace_id`/`source_project_id`, `dest_workspace_id`/`dest_project_id`, requester, preparing connection, preview/confirm times, state (BR-021). The only row allowed to span workspaces | — |
| Audit | `audit_event` | A | Content-free: actor, action, target kind/ID, request ID, reason code (grant changes BR-005, revocations, keys, shares, injection blocks E2-7) | — |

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
```

## 3. Keys, constraints and indexes that matter

**Uniqueness and integrity**
- `workspace`: partial unique on `personal_owner_id` where `kind = 'PERSONAL'` (exactly one Personal, FR-002).
- `membership`, `project_grant`: composite PKs; `version` for optimistic checks; a stale edit is rejected (FR-004). The last-Owner rule (BR-004) and the last-project-manager rule (BR-038: every project keeps ≥ 1 Owner or Admin with READ_WRITE) are checked in the same transaction under a `workspace` row lock, for grant changes, role changes and member removal (SCR-013).
- `agent_connection`: unique `credential_hash`. Only the hash of the high-entropy credential is stored; plaintext is shown once at issue (NFR-005).
- `byok_key`: partial unique on `user_id` where `deleted_at IS NULL` (one active key keeps execution order deterministic). Never a plaintext column (§8).
- **Every deduplication key is project-scoped.** Identical content in two projects never collides. A collision would leak existence across a project boundary, because unique constraints are checked regardless of RLS.
  - `session`: unique (`project_id`, `agent_kind`, `external_session_id`) and unique (`project_id`, `content_hash`). Hook + import of one session → one record (EX-02).
  - `evidence_item`: unique (`project_id`, `origin_ref`, `content_hash`) (re-sync/re-import dedupe, NFR-008). `independence_root_id` is NOT NULL (self when independent).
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
- **Three execution contexts.** Trusted computation is kept separate from what a user may see.

| Context | DB role and scope | May read | May return to a user |
|---|---|---|---|
| **User** (web, CLI, MCP) | Backend role; `app.project_ids` = the principal's grants | Granted projects only | Its own reads |
| **Engine** (commit, deterministic jobs, replay) | Dedicated engine role (non-superuser, no `BYPASSRLS`), taken with `SET LOCAL ROLE` only by the engine module. Its policies admit exactly one `app.workspace_id`, never across workspaces. The user path cannot take it | All projects of that workspace, because cross-project dependencies need it | Nothing directly |
| **Maintenance** (retention deletion, restore re-application) | Separate maintenance role with no client path; started only by the authenticated maintenance operation or runbook | All workspaces | Content-free receipts only |

- **Engine output to users.** Anything the engine produces for a user is filtered through that user's scope before it leaves the backend: a replay preview, a dry-run diff, a revision conflict, a commit outcome or a re-evaluation reason. Hidden records are omitted with no counts, totals or "N hidden" hints (FR-033, NFR-001).
  - A revision conflict carries no detail.
  - A dependent visible to the user whose triggering change sits in a project the user lacks shows `Needs review` with reason `Unavailable`.
- **Credential and secret tables.** The user-context policies on `agent_connection`, `device_authorization` and `byok_key` allow a user only their own rows. Hash columns (`credential_hash`, `device_code_hash`) and `vault_secret_id` are never selected into a response. They are read only by the identity and executor modules.
  - Vault is reached only through `SECURITY DEFINER` functions owned by a dedicated role. EXECUTE is granted to the backend role alone, and the backend role has no direct grant on the `vault` schema.
- `[SPIKE-5]` RLS with `SET LOCAL` under the Supabase connection pooler is unverified.

## 5. Evidence, provenance, entities and time

- **Session → evidence item → assertion.** Author ≠ submitter is stored on every evidence item (FB S2: author Karan, submitter Dev). An E-BRAIN context pack or answer pasted back is stored with `is_ebrain_echo = true` and never counts as corroboration (EX-09, BR-013).
- **Independence.** `derived_from_id` keeps the lineage; `independence_root_id` is the original root. Confidence counts distinct roots only, so an echo chain adds nothing (E2-4, FB S4).
- **Validation before storage.** Secrets are removed before insert (`redaction_count`, EX-08). Injection-flagged items are stored as data and audited, and their assertions cannot pass the commit gate (E2-7, BR-031). Excerpt offsets must match `evidence_item.content`, otherwise nothing is written (EX-05).
- **Entities and aliases (derived).** Assertions keep only `subject_text`/`object_text`. Binding to an entity is a derived step that the engine repeats on replay: aliases as of that `seq`, plus any `CONTEXT_RESOLVED` event (payload: assertion ID → entity ID). An ambiguous alias that maps to more than one entity produces no claim until context resolves it (E3-7). Paraphrases resolve through `entity_alias` to one canonical claim with two supports (E1-6).
- **Mutable lifecycle vs immutable content.** `session.state` and `last_checkpoint_at` are control columns; a crash leaves INCOMPLETE with the last checkpoint's evidence intact (FR-021). Statuses, entity bindings and confidence live only in D tables. A rows change only by the `forgotten_at` mark and the purge.
- **Bitemporal claims.** `claim` holds one value episode for a slot; `claim_version` holds its projection rows. A change closes the current row (`known_to = commit time`) and inserts successors; nothing is overwritten.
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
- **Event types:** ASSERTION_ADDED, CORRECTION, RETRACTION (target evidence item or source + reason, BR-022), ENTITY_REGISTERED and ALIAS_ADDED (each referencing an ENTITY_DEF assertion), CONTEXT_RESOLVED, DEPENDENCY_LINKED (referencing its backing assertion), REEVALUATED, ORG_ACTION (FR-047, including validated group-label proposals and their execution source), FORGOTTEN (stub). Payloads hold IDs, ranges and reason codes. The only exception is an organization label, which is purged with its members. Content stays in `evidence_item` and `assertion`, so Forget leaves the sequence intact.
- **Dependencies.** Only DEPENDS_ON relations backed by an assertion count (BR-017).
  - The commit that changes a claim marks its direct dependents NEEDS_REVIEW in the same transaction and enqueues a deterministic REEVALUATION job.
  - The job walks `relation` transitively with a visited set: cycles terminate and each claim is evaluated once per change. It then commits a REEVALUATED event; its `seq` is the known-time point of the outcome.
  - The outcome (RECONFIRMED / CHANGED / STILL_NEEDS_REVIEW + reason) is stored in `claim_version.reason_code` (E1-7, E3-3, FR-028).
  - On replay the outcome is **recomputed** at that `seq`. The recorded payload is only a determinism check and is never trusted as input.
- **Revision.** `workspace.event_head_seq` is the revision. Preview-based commits (retraction, FR-047 review) carry the expected revision; a mismatch → revision conflict, nothing written.
- **Replay (FR-052, NFR-017).**
  - **Inputs are A rows only:** `memory_event`, `assertion`, `evidence_item` (lineage, echo flag, `observed_at`), `source.trust_class`, and the `forgotten_at` marks. No D table is read. Entities, aliases, claims, versions, supports, relations and groups are all rebuilt.
  - **Procedure.** Read events with `seq ≤ cutoff`. Skip forgotten events and any assertion or evidence item with `forgotten_at` set. Apply each event's `rule_set_version` and clocks (§5).
  - **Determinism.** Stable IDs are UUIDv5 of the founding events. Canonical output excludes wall-clock fields. The result is computed in memory, with no inference and no new events.
  - **Writes.** A dry run writes nothing. A commit replaces the workspace's D tables atomically, under the workspace lock and in the Engine context (§4). Its preview or diff reaches a user only through that user's scope.

## 7. Processing jobs (ADR-002)

`processing_job`: `workspace_id`, `project_id`, `submitter_user_id` (fixed), `kind` (EXTRACTION, SUMMARY, SEMANTIC_REVIEW, GROUP_LABEL need inference; REEVALUATION, ORGANIZATION are deterministic), input refs (`evidence_item_id` / `session_id`), `state` PENDING\|RUNNING\|COMPLETED\|FAILED, `pending_reason` QUEUED\|WAITING_FOR_RUNTIME, `failure_reason` (safe code: INPUT_FORGOTTEN, ATTEMPTS_EXHAUSTED, CAP_EXCEEDED, VALIDATION_REJECTED, PROVIDER_ERROR, SCOPE_REVOKED; never free text from content), `attempt_count`, `max_attempts`, `lease_token`, `lease_expires_at`, `lease_connection_id` \| `lease_byok_key_id`, execution-source columns (as on `assertion`), `result_seq_from`/`result_seq_to` (links to committed results), `idempotency_key`, `version`.

- **Atomic claim.** One conditional transition PENDING → RUNNING guarded by `state`, submitter ownership of the claiming source (D-18, EX-16), project grant and connection scope, which sets a fresh `lease_token`. Exactly one winner (EX-04). The exact statement is in the slice spec.
- **Complete.** Accepted only if `lease_token` matches, the lease is unexpired, the state is RUNNING, the input is not forgotten, the source is not revoked or deleted, and grants still hold. Otherwise the result is discarded (EX-03, EX-06, EX-17). COMPLETED is set in the same transaction as the commit (FR-030).
- **Loss.** The startup sweep and lease expiry → PENDING if `attempt_count < max_attempts`, otherwise FAILED (SCR-011). Forget of the input → FAILED / INPUT_FORGOTTEN, input refs nulled, never re-queued.
- No manual retry or cancel column (PRD B5).

## 8. Connections, credentials and BYOK

- `agent_connection` keeps connection state and runtime activity as separate fields (BR-034, FR-010). Revocation sets `revoked_at` and is checked on every call; committed memory stays (BR-006). Captures go only to the connection's single `workspace_id`/`project_id` and an attached repo/branch (EX-14). Any unauthorized or out-of-scope capture is **rejected**, nothing is stored and a content-free audit event is written (EX-01, SCR-012). Removing a member from an Organization deletes their `project_grant` rows there and sets `revoked_at` on their connections bound to it, in the same transaction; their Personal workspace and other Organizations are untouched (BR-039, SCR-013).
- `device_authorization` stores only a hash of the device code. The short `user_code` is single-use and rate-limited. The row is deleted after expiry or use and is never readable by another user.
- `byok_key` holds **no key material**. `storage = VAULT` → `vault_secret_id` references `vault.secrets`, written and read only by a backend function at call time; delete removes the Vault secret and sets `deleted_at`. `storage = SESSION` → no secret is persisted; the key lives in backend memory for the web session and stops at sign-out. Execution-source references survive deletion and never include the secret (ADR-002). `[SPIKE-3/5]` Vault on Supabase Free is unverified; the owner-approved fallback is session-only.

## 9. Import, sync, snapshots and organization

- **Import.** `import_manifest` (`kind` ATTACH\|SYNC\|TRANSCRIPT\|BUNDLE; state PREVIEWED → APPROVED → IN_PROGRESS → COMPLETED\|PARTIAL; `approved_by`/`approved_at`; `idempotency_key`). `manifest_item` records classification (IMPORT, SECRET_SKIPPED, EXCLUDED, TOO_LARGE, UNSUPPORTED, FORGOTTEN_EXCLUDED), size, `content_hash`, batch and resulting evidence. Nothing is stored before approval (BR-007, FR-007). Each `manifest_batch` (≤ 20 MB) commits atomically; a failed batch commits nothing, is reported and resumes from the manifest (EX-12).
- **Incremental sync.** Only items whose (`origin_ref`, `content_hash`) are new are sent. Duplicates hit the project-scoped `evidence_item` uniqueness and are marked DUPLICATE (FR-009).
- **Forget exclusion on ingest (SCR-012).** Before storing, every import, sync, transcript and share item is checked against the destination project's `forget_ledger_entry.content_hmac`. A match is classified FORGOTTEN_EXCLUDED and is not stored; it is reported only to that project's authorized users. MVP 1 has no path that lifts an exclusion. Reintroduction needs a separate, explicit, authorized decision.
- **Evidence snapshots (FR-032, BR-018).** `evidence_snapshot` (opaque ID, `workspace_id`, scope, requester, connection, question, `valid_at`, `known_at`, `eval_at`, `rule_set_version`, `as_of_seq`, retrieval `mode` KEYWORD\|HYBRID, labelled summary, `redacted_at`). `evidence_snapshot_item` (`role` SUPPORTING\|OPPOSING\|MISSING; claim / claim_version / evidence IDs; MISSING items carry only a description). Viewing re-checks grants and the forget ledger item by item → `Unavailable` (RG-7).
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
| Free-text content (may contain people, addresses, opinions) | `evidence_item.content`, `assertion.value`/`excerpt`, `claim` value + FTS, `entity`/`entity_alias` names | Primary Forget target |
| Derived content | `record_embedding.embedding`, `knowledge_group.proposed_label`, `evidence_snapshot.question`/summary | Purged with their sources |
| Work metadata | `session` repo/branch, `manifest_item.item_key` (paths), `source` author label, `agent_connection` label | |
| Secrets (not PII) | Vault only (`byok_key`); credential and device-code **hashes** only | Never in content, logs or exports |
| Not stored | IP addresses, request bodies in logs (NFR-010) | |

**Retention.** Every row is deleted at **9 Jan 2027 08:00 IST** (FR-050) by the maintenance role, Vault secrets included (NFR-006). The only exception is the content-free `forget_operation` row of kind RETENTION, which with its mirror is the receipt. `device_authorization`, expired `idempotency_record` rows (retention set in the S01 slice spec, SCR-014) and expired leases are cleared continuously. Target ≤ 7-day backup residue after deletion, **unverified** `[SPIKE-5]`.

**Forget (FR-038, BR-020, BR-030).**
- `forget_operation`: `workspace_id`, `project_id`, target (session, evidence item, source or episode), `kind` FORGET\|RETENTION, requester, `previewed_at`, `confirmed_at`, `purged_at`, `mirrored_at`; content-free. Authority per BR-003: Org → Owner with a grant on that project; Personal → its owner (SCR-010).
- **Closure.** The forgotten set is the target evidence items (a whole session or episode when selective removal is unsafe) plus their **descendants**: items whose `derived_from_id` chain leads to a target (echoes, derived copies). Ancestors and other independent roots are **not** in the closure, and they survive (E2-6, W-1).
- **At confirmation** (same transaction): set `forgotten_at` on the closure's evidence items and their assertions. Retrieval, replay and snapshots skip them from that moment (BR-020).
- **Purge.** Every content-bearing record tied to the closure is removed:

| Record | Action |
|---|---|
| `evidence_item.content`, `assertion` rows, a fully forgotten `session` | Deleted |
| `claim_support` rows of closure assertions | Deleted |
| `claim` and its versions, relations, group members and embeddings | Deleted when **no** surviving support remains. Otherwise the claim is recomputed from survivors and its history is rebuilt by replay, so explanations cite no forgotten IDs |
| `entity_alias` rows backed by closure assertions; `entity` with no surviving ENTITY_DEF | Deleted; aliases backed by survivors stay |
| `relation` touching a deleted claim, in any project | Deleted |
| `evidence_snapshot_item` citing the closure | Deleted. The snapshot's `question` and `summary` are cleared and `redacted_at` is set, because both may quote the content |
| `knowledge_group.proposed_label` and ORG_ACTION labels of affected groups | Cleared; the group falls back to its neutral name |
| `record_embedding`, FTS (generated columns go with their rows), caches | Deleted |
| `manifest_item` of closure items | `item_key` and `content_hash` cleared; `evidence_item_id` nulled |
| `memory_event` of closure assertions | `payload` cleared, type → FORGOTTEN, `seq` kept |
| `processing_job` with closure input | FAILED / INPUT_FORGOTTEN, input refs nulled |

  - A REEVALUATION job then runs on the surviving dependents (FR-028).
- **Shared copies across workspaces.** A share makes a sanitized copy with no live link (BR-021). The copy is an independent record governed by its destination's authority, like an export (BR-020).
  - Forgetting the origin never silently deletes a copy in a workspace where the requester lacks Forget authority.
  - The preview lists copies **only** in destination projects where the requester holds Forget authority (BR-003). The requester may include them, and each included destination gets its own `forget_operation` and ledger entries.
  - Every other copy stays, and the preview says that shared or exported copies outside the requester's authority are not recalled. It shows no destination names or counts.
- `forget_ledger_entry`: (`operation_id`, `workspace_id`, `project_id`, `record_kind`, `record_id`, `content_hmac`).
  - The HMAC uses a server secret held outside the database, so low-entropy PII cannot be brute-forced from the stub.
  - Exclusions apply within that project to sync, import, transcript upload and incoming shares (§9), and on replay and restore (SCR-012).

**Backup restoration (D-32, BR-033).** The ledger is mirrored to a store outside the database backups (`[SPIKE-5]`, location TBD). Restore order, in the Maintenance context (§4): restore → re-run the purge for every ledger operation and apply the retention cutoff → mark affected jobs INPUT_FORGOTTEN → re-derive D tables by replay → verify that no ledger ID resolves and no surviving evidence item's content HMAC matches an exclusion → serve. Drill on isolated data only (BR-035).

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

## 13. Resolved decisions, table introduction and pending spikes

**Resolved by the owner (SCR-012).**
1. Each agent connection has exactly one explicit project scope; a user may hold several connections.
2. Unauthorized or out-of-scope captures are rejected. Unclassified is a group inside a granted project only.
3. Forgotten content never reappears automatically through sync, import, replay or restore. Reintroduction needs a separate, explicit, authorized decision.

**Incremental introduction.** The walking skeleton (S00) creates none of these tables beyond what its health check needs. Each table arrives, with its RLS policies and composite FKs, in the slice that first uses it:

| Capability slice | Tables |
|---|---|
| Identity, workspaces, grants | `user_profile`, `workspace`, `membership`, `project`, `project_grant`, `idempotency_record`, `audit_event` |
| Agent bridge and BYOK | `agent_connection`, `device_authorization`, `byok_key`, `repo_attachment` |
| Capture and import | `source`, `session`, `evidence_item`, `import_manifest`, `manifest_batch`, `manifest_item` |
| Memory engine and replay | `assertion`, `memory_event`, `entity`, `entity_alias`, `claim`, `claim_version`, `claim_support`, `relation` |
| Jobs and execution | `processing_job` |
| Retrieval and evidence | `evidence_snapshot`, `evidence_snapshot_item`; `embedding_profile`, `record_embedding` (non-gating) |
| Share and Forget | `share`, `forget_operation`, `forget_ledger_entry` |
| Organization (P03 preview, P09) | `knowledge_group`, `group_member` |

**Unverified (pending spikes).**
- Vault on Supabase Free `[SPIKE-3/5]`.
- Ledger mirror store and free-tier backup retention `[SPIKE-5]`.
- RLS with `SET LOCAL` under the pooler `[SPIKE-5]`.
- pgvector on Supabase Free `[SPIKE-6]`.
- `btree_gist` availability is assumed (a standard Supabase extension). It is checked when the memory-engine slice introduces `claim_version`; the §3 fallback keeps the same guarantee.
