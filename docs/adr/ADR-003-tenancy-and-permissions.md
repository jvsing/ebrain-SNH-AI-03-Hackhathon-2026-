# ADR-003 — Tenancy, authorization and data-removal boundaries
Status: accepted — owner approved 3 Dec 2026 (clarifications: SCR-011)
Date: 2026-12-03 | Records: D-02/D-11, D-03/D-12, D-18, D-19, D-20, D-31, D-32 | Related: ADR-001, ADR-002, ADR-004

## Context
`02-architecture.md` §§5, 10 flag tenancy, the mandatory authorization layer + RLS and the credential model as hard to reverse (`WARNING` → ADR-003). Tenancy and authorization are the costliest retrofit (playbook §5). This ADR records the approved decisions; it decides nothing new. Constraints: backend is the sole authorization authority (ADR-001, TB-3); the database is reached only by the backend (TB-4); FR-001–FR-006, FR-008, FR-010, FR-033, FR-038, FR-050, NFR-001, NFR-005, NFR-006, BR-001–BR-006, BR-019–BR-021, BR-029, BR-030, BR-033. Vectors fall under the same isolation (SCR-009).

## Options considered
- A: Application-layer filtering in each service only. Simplest; one missed filter leaks.
- B: RLS only, with client-supplied tenant/project IDs placed in session settings. Trusts client IDs; violates D-31.
- C (chosen): One mandatory scoped data-access layer that derives workspace/project from the verified principal and grant records, plus PostgreSQL RLS as defense in depth with scope set per transaction; backend on a non-superuser role.

## Decision
**Tenant model**
- A workspace is the tenant: Personal (exactly one per user, auto-created on first sign-in) or Organization (FR-002).
- A project belongs to one workspace. Personal and Org are fully isolated; the only crossing is a confirmed Share (BR-001).
- "My Work" is a filtered Org view, not a workspace (BR-002, FR-003). Same-named entities in different workspaces are never merged.

**Authentication vs authorization**
- Web: Supabase-verified tokens (issuer, audience, expiry). GitHub OAuth primary, Google fallback; verification never disabled (D-02/D-11, FR-001). **[AMENDED → SCR-023]** The session must also be confirmed live, and sign-in is browser-bound PKCE.
- CLI/MCP: E-BRAIN-issued per-connection credentials.
- Authorization is decided on every call from current memberships, roles and project grants (FR-005).

**Roles and grants (D-03/D-12)**
- The BR-003 matrix is canonical; it is not copied here.
- Roles: Owner, Admin, Member. Per-project Read or Read+Write grants.
- Role titles and AI groups grant no knowledge access; only project grants do (BR-005). An Org keeps ≥ 1 Owner (BR-004).
- Members are added by verified account identifier only; no email is sent (FR-004). Grant changes are recorded; stale grant edits are rejected. **[AMENDED → SCR-020]** Membership is by invitation and acceptance; the invite path performs no account lookup (BR-050).

**Mandatory authorization (D-31)**
- Every data path goes through one scoped data-access layer.
- Client-supplied tenant/project IDs are treated only as requests and are authorized before use.
- The same permission filter runs before FTS, vector ranking, counts, aliases, edges, errors, diffs, summaries and exports (NFR-001).
- Restricted, revoked or forgotten records show only `Unavailable`: no content, counts or hints (BR-019, FR-033).
- Inference jobs use only the submitter's sources; grants are re-checked at claim and at commit (D-18, ADR-002).

**PostgreSQL RLS**
- Defense in depth, with scope set per transaction. The backend uses a non-superuser role.
- No privileged DB credentials in clients (NFR-005); Streamlit holds no DB credentials.
- RLS compatibility with the backend's connection/pooling mode `[SPIKE-5] unverified` (ADR-001: "where compatible").

**Scoped credentials (D-19, D-20, BR-029, A-014)**
- CLI login: device code approved on P08 with a workspace/project scope choice (FR-006).
- One credential per agent connection: bound to one user and an explicit scope, expiring, independently revocable.
- Both transports (stdio bridge first; remote MCP only if SPIKE-1 passes) call the same services. No unauthenticated remote MCP.
- Captures go only to the workspace bound to the credential (EX-14). Out-of-scope submissions are rejected (EX-01).

**Revocation**
- Immediate on every surface and credential (BR-006); checked on every call.
- The UI clears scoped state and returns to P02 (FR-005). Late results are discarded (EX-06). Committed memory stays.

**Sharing**
- P14 confirmation is required even when an agent prepared the share. Needs both grants. **[AMENDED → SCR-018]** Exact role, access level and permitted directions are BR-041.
- Makes a sanitized copy with no live link (BR-021). A destination revoked during preview blocks the share (FR-038).

**Evidence links**
- A link carries only an opaque snapshot ID. The viewer's grants, the forget ledger and revocation are re-checked.
- A forwarded link reveals nothing (BR-019, FR-033).

**Forget**
- Authority per BR-003: Org project content by an Owner with a grant on that project; Personal content by its owner. **[AMENDED → SCR-021]** Sealed projects add the deletion-only paths of BR-052.
- Preview → irreversible confirm → immediate retrieval block → purge content, extracts, summaries, quotes, echoes, FTS, vectors and caches → content-free stub (FR-038, BR-030, EX-20).
- The whole episode is purged if selective removal is unsafe.
- Overrides every historical cutoff and replay (BR-020). Exported copies cannot be recalled; the user is told.

**Retention**
- Deletion at 9 Jan 2027 08:00 IST (FR-050). BYOK keys are purged (NFR-006). A receipt remains. **[AMENDED → SCR-021]** BYOK keys are already purged at pilot shutdown.

**Backup restoration boundary (D-32, BR-033)**
- A content-free forget/deletion ledger (record IDs + one-way hashes) is mirrored to a store outside the database backup.
- Every restore re-applies the ledger and the retention deletion **before** serving.
- The restore drill runs on isolated data only (BR-035).
- Target ≤ 7-day backup residue, subject to verification; no unsupported guarantee is promised.

**Open (non-blocking)**
- Membership, grant, credential and ledger tables are fixed in `03-data-model.md`; credential lifetimes in the slice spec; API shapes in `docs/contracts/openapi.yaml`.
- Resolved: the `02-architecture.md` §3H Forget actor is now aligned with BR-003 (SCR-010). Org Forget requires an Owner with explicit project authorization; an Admin may Retract but not Forget.

## Amendments — Stage 1.6 (SCR-015…SCR-021; owner approved 3 Dec 2026)
- **Privileged paths.** Besides the user path, an engine role and a maintenance role, a fixed set of narrow `SECURITY DEFINER` functions handles pre-auth, credential lookup, invitations (matching on hashes supplied by the identity module; **[AMENDED → SCR-023]** no function reads the auth schema), membership and grant administration, sealed recovery and Forget, job discovery and cross-workspace share. Dedicated non-login owner roles without `BYPASSRLS`; no client can execute them; every call is audited. There is no general RLS bypass. The matrix and control-table policies are in `03-data-model.md` §4. Behaviour on Supabase is `[SPIKE-2/5] unverified`.
- **Sealed projects.** Membership removal or demotion, self included, is never blocked by project management; a project left without a manager is sealed, audited immutably and reopened only by explicit recovery (BR-038 exception, BR-040). Forget is not blocked (BR-051).
- **Credential lifecycle.** Grant removal, member removal and sealing permanently revoke the affected credentials; a downgrade to Read turns capture consent off (BR-006).
- **Sharing** follows BR-041; Organization → Personal is not permitted in MVP.
- **Forget** blocks atomically at confirmation, purges through a durable job and completes only on deletion evidence: purge, verification and ledger mirror.
- **Pilot shutdown** revokes every connection credential, purges or invalidates every provider key and stops provisioning, capture and processing; Forget, retraction and compliance operations continue (BR-046).
- **Deletion-only exception.** On sealed projects an Organization Owner may approve a verified lodged request without a grant, and a restricted compliance process serves cases with no grant holder. Both are narrow audited maintenance paths that give no knowledge access (BR-052). Exclusions use keyed origin, session, content and segment fingerprints.
- **Restore fails closed** (BR-044): access reductions are mirrored with the forget ledger; restored credentials and BYOK keys are invalidated; data stays unavailable if current state cannot be established.

**Close-out — final SCR-022 Option A, D-51 (3 Dec 2026).** The owner's explicit approval supersedes the earlier strict-zero-disclosure choice. Already-authorized memory pending dependency reevaluation has only generic `Needs review` status and `Reevaluation pending` reason, identically for visible/hidden triggers. Narrow indirect reliability-status transition timing inference is accepted; restricted project names, IDs, records, counts, edges, evidence, explanations, diffs and triggering-event timestamps remain prohibited. Internal cause clocks/sequences remain private. Stale dependents are never Accepted current truth; all other isolation remains enforced. Designation responses are bound to the displayed grant version and checked atomically. Admin/Member grant holders may lodge verified sealed-project Forget requests but cannot approve them; lodging deletes nothing. No knowledge access is granted. The [canonical foundation audit](../archive/foundation-audit.md) records all 30 findings resolved and specification PASS; no runtime verification is claimed.

## Amendment — SCR-023 (3 Dec 2026; D-52…D-54)
- **Identity lookup.** The backend obtains the caller's own identities from the auth server with the caller's token. No database privilege on the auth schema.
- **Sessions.** Signature, issuer, audience and expiry are necessary, not sufficient: the auth server must confirm the session, disabled accounts are refused, and an unconfirmable session is refused.
- **Sign-in.** PKCE with browser-bound, single-use state and verifier; GitHub or Google OAuth only.
- **Account state (D-55, D-56).** Accounts carrying an unverified identity are denied on every surface, with audited non-destructive recovery. Banned or deleted accounts keep no usable agent connection, automatically; unverifiable state denies.
- Trade-off: every web call depends on the auth server. Under test, not accepted: trigger-synchronized account state (D-57); it misses changes made while triggers do not fire (SCR-023 Q3).

## Why
Two independent barriers: the scoped layer prevents leaks by construction, and RLS catches a missed filter. Deriving scope from the verified principal blocks IDOR via client-supplied IDs. A ledger kept outside the backups is the only way a restore cannot resurrect forgotten content.

## Trade-offs and consequences
- Every query path must go through the layer: discipline and tests, no shortcuts.
- RLS adds migration and policy complexity and per-transaction scope setting.
- The ledger mirror is an extra store whose location is unknown. Free-tier backup retention is unknown.
- Per-call grant re-checks cost latency.
- Parameterized isolation tests on every endpoint and MCP tool (NFR-001, RG-2, E3-6).
- Membership, grant, credential and ledger tables go in `03-data-model.md`.
- Contracts must not leak existence through errors or counts (a consequence, not a contract here).

## Evidence and pending spikes
None recorded yet.
- GitHub/Google OAuth and the same identity across web, CLI and MCP `[SPIKE-2] unverified`
- Remote MCP OAuth 2.1 via the Supabase authorization server (beta), expiry and revoke `[SPIKE-1] unverified`
- RLS with the backend role and connection pooler `[SPIKE-5] unverified`
- Ledger mirror store location `[SPIKE-5] unverified`
- Supabase Free backup retention and a restore drill re-applying the ledger `[SPIKE-5] unverified`

### Spike note (SPIKE-5) — pending
Question: … / Result: — / Decision: — / Evidence: — / Date: —
