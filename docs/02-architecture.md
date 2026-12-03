# E-BRAIN — System Architecture (Stage 1.2)

**Status:** Proposed high-level architecture with owner decisions through the final D-51 / SCR-022 Option A approval (3 Dec 2026). **All 30 audit findings are resolved in specification; foundation gate: PASS. Runtime behavior and all six spikes remain unverified.** Amended by SCR-023 (identity lookup, browser-bound sign-in, live sessions); SPIKE-2 is open. See [canonical audit](foundation-audit.md). · **Inputs:** `00-brief.md`, `01-prd.md` (Rev 7), `adr/ADR-001-stack.md`, `acceptance-scenarios.md`, `ebrain-original-edge-cases.md`, SCR-001…023, page specs P01–P14.
**Nature:** Every section here is a design proposal, **not** a verified implementation. Items marked `[SPIKE-n]` are unverified until that spike records evidence (PRD B8). `WARNING` marks a hard-to-reverse decision; each points to a proposed ADR (§10). There are no API contracts, no tables and no numeric thresholds here. They belong to `docs/contracts/openapi.yaml`, `03-data-model.md` and the memory-engine slice spec.

---

## 1. System context

**Actors**
- **Developer users.** Personal workspace owners, and Org Owners, Admins and Members with project grants.
- **Reviewers.** Invited or registered users.
- **Operator.** The project owner. Deploys, rolls back and restores.

**Connected agents**
- Claude Code and Codex: terminal agents using a skill plus the local bridge or remote MCP.
- Claude Web and ChatGPT Web: a connector where the plan allows it, otherwise a context pack plus transcript import.
- Other agents: transcript import only.

**E-BRAIN surfaces**
- Streamlit website: 13 MVP 1 pages + P09 (MVP 2).
- `ebrain` CLI: bridge, import/sync and an optional local embedding runtime.

**External services**
- Supabase: PostgreSQL, Auth, Vault.
- GitHub: OAuth, Releases, Actions.
- Google OAuth.
- The user's BYOK LLM provider (optional).

**Trust boundaries**
- **TB-1 (user machine):** the CLI, agents and local files. Everything sent from here is untrusted input.
- **TB-2 (browser):** the Streamlit session. It holds a user token only.
- **TB-3 (E-BRAIN backend):** the only business-logic and authorization authority.
- **TB-4 (database):** reached only by the backend through a non-superuser role.
- **TB-5 (third parties):** Auth, LLM providers and GitHub.

```mermaid
flowchart LR
  subgraph TB1[User machine - untrusted input]
    DEV[Developer]
    AG[Claude Code / Codex + E-BRAIN skill]
    CLI[ebrain CLI: stdio bridge, import, sync, local embedder]
    REPO[(Local Git repo + docs)]
  end
  subgraph TB2[Browser]
    WEBUSER[Web user] --> ST[Streamlit website]
  end
  WEBAI[Claude Web / ChatGPT Web]
  subgraph TB3[Render - E-BRAIN backend]
    API[FastAPI app services + MCP endpoint + in-process worker]
  end
  subgraph TB4[Supabase]
    PG[(PostgreSQL + RLS + pgvector)]
    AUTH[Supabase Auth]
    VAULT[Vault]
  end
  LLM[User BYOK provider]
  GH[GitHub OAuth / Releases / Actions]
  DEV --> AG --> CLI
  CLI --> REPO
  CLI -- HTTPS scoped credential --> API
  AG -. remote MCP if SPIKE-1 passes .-> API
  WEBAI -. connector or context pack .-> API
  ST -- HTTPS user token --> API
  ST --> AUTH
  API --> PG
  API --> AUTH
  API --> VAULT
  API -- user key, never stored in logs --> LLM
  AUTH --> GH
  GH -- CI deploy --> API
```

## 2. Components and responsibilities

E-BRAIN is a **modular monolith**: one FastAPI deployable with internal modules. There are no microservices. Streamlit, the CLI, MCP and the bridge are thin clients over the same application services (ADR-001).

| # | Component | Responsibility | Boundary |
|---|---|---|---|
| 1 | **Streamlit frontend** | Pages P01–P14. Holds the Supabase user session and sends the verified token to the API. Renders states honestly. | No DB credentials and no business rules. Clears scoped state on a scope switch or revoke (FR-005). |
| 2 | **FastAPI backend** | Hosts every application service; validates input; rate limits; request IDs. | Sole authority (ADR-001). |
| 3 | **MCP server + local bridge** | Scoped tools: get context, get evidence, submit, claim/complete job. The **stdio bridge** inside the CLI is built first (D-19). The remote Streamable HTTP MCP endpoint is mounted in the API and promoted only if SPIKE-1 passes. | Both call the same services and use per-connection credentials. No unauthenticated remote MCP. |
| 4 | **CLI + agent skills** | Install, device-code login (D-20), repo attach, import/export, sync, capture hooks, in-session extraction skill (D-17), optional local embedder. | Runs at TB-1. Holds only its own credential. |
| 5 | **Identity and authorization** | Verifies Supabase tokens, confirms the web session is live and obtains the caller's own identities from the auth server (SCR-023), and verifies E-BRAIN connection credentials. Resolves user → workspace → project grant → role. Owns the **mandatory scoped data-access layer** (D-31). | Every data path passes through it. |
| 6 | **Import/export + sync** | Preview, consent, secret filter, manifest, ≤ 20 MB batches, idempotent incremental sync, portable bundles (FR-007–009). | Never reads source-code bodies; never expands scope. |
| 7 | **Session and evidence management** | Stores sessions and source evidence (append-only, never edited); assigns record IDs; tracks checkpoints and lineage. | Removal only via Forget or retention. |
| 8 | **LangGraph memory intelligence engine** | Orchestrates the extraction → validation → resolution → commit workflow. Calls the executor for inference steps only. | Agent output is untrusted until validated. |
| 9 | **Intelligence executor + provider adapters** | Picks the execution source (BYOK → BYOI → PENDING, D-23); capability probe; leases; records the execution source (SCR-008). | Uses only the submitter's sources (D-18). |
| 10 | **Deterministic conflict-resolution engine** | Versioned rules decide accept, replace, modify, corroborate, coexist, quarantine, reject or disputed; confidence bands; commit gate (BR-009, BR-031). | No inference. Rules are fixed in the slice spec. |
| 11 | **Retrieval engine** | Scoped FTS + aliases + filters, plus optional vector re-ranking (SCR-009); Evidence on Demand snapshots. | Read-only. Applies the permission filter first. |
| 12 | **Processing jobs** | Durable job records, states per PRD B0, leases, attempts, idempotency, recovery sweep, the BYOK worker loop (D-28). | No request-only background work is claimed durable. |
| 13 | **Replay and dependency re-evaluation** | Rebuilds projections from the ordered event log; transitive re-evaluation jobs; revision conflicts (FR-028, FR-052). | No inference, no new events during replay. |
| 14 | **Knowledge organization + graph projection** | Deterministic grouping (D-24); P03 preview and P09 payloads; FR-047 review actions. | Derived state only. Never invents relations. |
| 15 | **PostgreSQL persistence** | Authoritative records, projections, jobs, FTS and vector indexes, RLS, Vault secrets. | Backend role only. |
| 16 | **Local embedding runtime** (CLI extra) | fastembed + all-MiniLM-L6-v2, embedding authorized records and queries on the user's CPU (D-29). | Optional. Non-gating. Its vectors are untrusted. |

`WARNING` The modular monolith plus in-process worker (rows 2, 12) → proposed ADR-002.

## 3. Core end-to-end data flows

### A. Signup and terminal authentication
```mermaid
sequenceDiagram
  actor U as User
  participant W as Streamlit
  participant A as Supabase Auth
  participant B as Backend
  participant C as CLI
  U->>W: Open site, see retention notice
  W->>A: GitHub OAuth (Google fallback), PKCE bound to this browser, single use
  A-->>W: Session token (managed-auth metadata only)
  U->>W: Acknowledge current notice version
  W->>B: Bootstrap with token and acknowledged version
  B->>A: Confirm live session and get own identities (user token)
  B->>B: Verify signature, issuer, audience, expiry. Create profile and Personal workspace once
  U->>C: ebrain login
  C->>U: Show notice, ask acknowledgment
  C->>B: Request device code with acknowledged version
  B-->>C: Code + approval URL
  U->>W: Enter code on P08
  W->>B: Inspect code (rate limited)
  B-->>W: Requesting agent, label, scope
  U->>W: Acknowledge notice, choose workspace and project, approve
  W->>B: Approve (user token)
  C->>B: Poll
  B-->>C: Per-connection scoped, expiring credential
```

### B. Project adoption, import preview, consent and incremental sync
```mermaid
sequenceDiagram
  participant C as CLI
  participant B as Backend
  participant DB as PostgreSQL
  C->>C: Scan local repo: docs, README, Git metadata, consented transcripts
  C->>C: Classify import, secret-skipped, excluded, too-large
  C->>B: Preview manifest, no content stored yet
  B-->>C: Manifest id, scope check
  Note over C: User approves in terminal or on P08
  loop each batch up to 20 MB
    C->>B: Batch with idempotency key
    B->>DB: Store evidence and events, mark batch done
  end
  C->>B: Later sync sends only changed items by content hash
  B-->>C: Items processed, duplicates skipped
```

### C. Claude Code session capture, extraction, validation and commit
```mermaid
sequenceDiagram
  participant AG as Claude Code + skill
  participant C as CLI bridge
  participant B as Backend
  participant E as Engine
  AG->>C: Checkpoint extraction proposal with excerpts
  C->>B: Submit, scoped credential, capture consent checked
  B->>B: Screen for injection before anything else, flagged content goes no further
  B->>E: Validate schema, scope, excerpt exists
  E->>E: Deterministic resolution and commit gate
  E-->>B: Events committed, projections updated in same transaction
  AG->>C: Session end hook
  C->>B: Upload transcript
  B->>B: Extraction job for segments no accepted checkpoint covered, summary job for the session
  Note over B: Dispatched jobs wait for the submitter's eligible source (flow E)
```

A checkpoint proposal is the user's own agent submitting under capture consent. It is not a dispatched job and does not follow the BYOK → BYOI order. All evidence of one session shares one independence root (BR-047).

### D. Fresh Codex session retrieves the committed context
```mermaid
sequenceDiagram
  participant CX as Codex + skill
  participant C as CLI bridge
  participant B as Backend
  participant R as Retrieval
  CX->>C: get context for project P
  C->>C: Optional local query embedding
  C->>B: Query with credential bound to P
  B->>R: Scope from credential, never from client ids
  R-->>B: Accepted claims, Historical and Disputed labelled, record ids
  B-->>CX: Labelled answer plus source session from Claude Code
```

### E. Website job: BYOK, BYOI or durable Pending
```mermaid
sequenceDiagram
  actor U as User
  participant W as Streamlit
  participant B as Backend + executor
  participant K as User BYOK provider
  participant AG as User's agent
  U->>W: Add Memory on P05
  W->>B: Submit with idempotency key
  B-->>W: Receipt, job PENDING
  alt Submitter has healthy BYOK
    B->>K: Call with Vault key, caps enforced
    K-->>B: Proposal, untrusted
  else Submitter's agent is active for this project
    AG->>B: Claim job, lease granted to one claimant
    AG-->>B: Complete with proposal
  else No eligible source
    B-->>W: PENDING waiting for active runtime, action required
  end
  B->>B: Validate, resolve, commit, record execution source
  W->>B: Refresh shows COMPLETED only after commit
```

### F. Conflict, temporal correction and dependency re-evaluation
```mermaid
sequenceDiagram
  participant B as Backend
  participant E as Rules engine
  participant J as Jobs
  B->>E: New claim, Server A Python 3.12, valid from T2
  E->>E: Alias-resolve subject, compare scope and valid time
  E-->>B: Replace. Close 3.10 at T2 as Historical. 3.12 Accepted
  B->>B: One transaction: event, projections and all transitive dependents marked Needs review, known time = commit time
  B->>J: Enqueue dependency re-evaluation
  J->>J: Evaluate each dependent once
  J-->>B: Outcome re-confirmed, changed, or still Needs review with reason
```

### G. Evidence on Demand → authorized website view
```mermaid
sequenceDiagram
  participant AG as Agent
  participant B as Backend
  participant W as Streamlit
  actor V as Viewer
  AG->>B: get evidence for an answer
  B->>B: Snapshot supporting, opposing, missing with record ids
  B-->>AG: Labelled summary plus link with snapshot id only
  V->>W: Open link
  W->>B: Fetch snapshot with viewer token
  B->>B: Re-check grants, forget ledger, revocation
  B-->>W: Records or Unavailable, no counts or hints
```

### H. Retraction, deterministic replay and surgical forget
```mermaid
sequenceDiagram
  actor O as Owner or Admin with project write
  actor F as Org Owner with project grant, or Personal owner
  participant B as Backend
  participant RP as Replay
  participant L as Forget ledger mirror
  O->>B: Retract source with reason
  B->>B: Append retraction event, belief becomes Retracted
  B->>RP: Recompute dependents from surviving eligible evidence
  F->>B: Forget target after preview and confirm, sealed projects included
  B->>B: Re-check authority and preview revision
  B->>B: One transaction: block all affected content, write ledger entries, create purge job
  B->>B: Purge job removes content, extracts, summaries, quotes, FTS, vectors, caches, retried until done
  B->>L: Content-free entries: record ids and keyed fingerprints
  B->>B: Verification pass finds no content for any ledger record
  L-->>B: Mirror confirmed, only now is the Forget reported completed
  RP->>RP: Replay at any cutoff skips forgotten ids and keeps identity seeds
```

## 4. Adaptive intelligence architecture (SCR-008)

- **Three states, never merged (BR-034).**
  - *Connected*: a valid, unrevoked credential.
  - *Active*: an eligible source that can execute right now.
  - *Pending job*: input that is preserved and waiting.
  The UI shows connection state and runtime activity as separate fields.
- **Execution order per dispatched job** (in-session proposals: BR-047).
  1. The submitter's BYOK: configured, probed healthy, and capable of the operation.
  2. Otherwise the submitter's BYOI agents bound to the job's project.
  3. Otherwise `PENDING — waiting for active runtime — action required`.

  Another member's runtime or key is never used (D-18). E-BRAIN never supplies a key and does **not** host or fund LLM or embedding inference. Backend requests to external providers using the user's own BYOK credentials are permitted (SCR-011).
- **Capability negotiation.**
  - BYOK providers declare capabilities through the adapter interface (Anthropic, OpenAI, OpenAI-compatible; D-26). A probe confirms them before assignment.
  - BYOI agents advertise what their skill supports when they claim a job.
  - **MCP sampling is not assumed.** It is used only if a client advertises it and it is verified.
  - The server never calls into an agent. Agents *pull* jobs through the bridge or MCP while they are running.
  - Installing tools gives no access to agent chat histories.
- **Job execution boundary.**
  - A claim grants one time-bounded lease to exactly one claimant.
  - The claimant returns a structured proposal. The backend validates it, resolves it deterministically and commits it in one transaction.
  - Lease expiry, revoke or key deletion → no partial commit; the job returns to `PENDING` while it is still eligible for retry, otherwise `FAILED`. Any late result is discarded (EX-03, EX-06, EX-17; SCR-011).
  - Forgotten input → the job terminates permanently as `FAILED` / `INPUT_FORGOTTEN`. It is never re-queued, and the error record holds no sensitive content (SCR-011).
- **BYOK worker (D-28).**
  - A loop inside the API process drains BYOK-eligible jobs. A submission wakes the service.
  - The startup sweep reclaims expired leases.
  - While Render Free sleeps, jobs wait. The UI says so honestly. `[SPIKE-3/5]`
- **Key custody (D-25).**
  - Keys are stored in Supabase Vault, are write-only, and are decrypted only for the duration of a call. All provider keys are purged or invalidated at pilot shutdown (BR-046).
  - Keys are never sent to agents, logs, exports, memory or other users.
  - Session-only keys are supported. `[SPIKE-3: Vault on Free]`
- **Provenance.** Every inference-derived record stores its execution source (kind, provider or agent, reported model, connection or key reference, time). Session summaries and accepted semantic reviews are stored records that replay reads and never regenerates.
- **Outbound calls (BR-042).** One guarded client carries user keys: HTTPS only, validated public addresses pinned for the connection, no redirects, bounded time and size, no raw response bodies in errors, keys sent only to their approved endpoint. The generic adapter is limited to allow-listed endpoints until this is demonstrated `[SPIKE-3]`.
- **Reprocessing and stops.** Eligible terminal failures can be explicitly reprocessed as new jobs (BR-048). All inference stops at pilot end (BR-046).
- **Deterministic operations need no inference.** This covers Ask (FTS), history, evidence, conflict rules over stored claims, replay and forget.

`WARNING` The executor contract and the job-lease model → ADR-002.

## 5. Multi-tenancy and security

- **Tenant model.**
  - A *workspace* is the tenant: either Personal (exactly one per user) or an Organization.
  - A *project* belongs to one workspace.
  - Personal and Org are fully isolated. The only crossing is a confirmed Share that makes a sanitized copy (BR-001, BR-021).
  - "My Work" is a filtered Org view.
- **Authentication vs authorization.**
  - Authentication proves identity: Supabase-verified tokens for the web, and E-BRAIN-issued per-connection credentials for the CLI and MCP.
  - A web token must also belong to a session the auth server confirms as active, checked on every request; if that cannot be confirmed the request is refused. This adds an auth-server dependency and latency to each web call (SCR-023, EX-68).
  - Accounts that are banned, deleted or carry an unverified identity are denied on web and agent surfaces, fail closed (D-55, D-56). A trigger-synchronized account state is under test and not accepted (D-57, SCR-023 Q3).
  - Web sign-in is PKCE with browser-bound, single-use state and verifier; only GitHub or Google OAuth sessions are accepted (SCR-023, EX-67, EX-69).
  - Authorization is decided on every call from current memberships, roles and project grants (BR-003 matrix). Role titles alone grant no knowledge access (BR-005).
- **Enforcement (D-31).**
  - All data access goes through one scoped data-access layer. It derives workspace and project from the verified principal and grant records.
  - **Client-supplied tenant or project IDs are treated only as requests**, and are always authorized before use.
  - PostgreSQL RLS adds defense in depth, with the scope set per transaction. The backend uses a non-superuser role.
  - Parameterized isolation tests cover every endpoint and MCP tool (NFR-001).
  - The same filter runs before FTS, vector ranking, counts, aliases, edges, errors and exports.
  - Operations the user context cannot perform (pre-auth, credential lookup, invitations, membership and grant administration, sealed recovery and Forget, job discovery, cross-workspace share) use narrow audited database functions that clients cannot call; there is no general RLS bypass (`03-data-model.md` §4).
  - `WARNING` → ADR-003.
- **Project management.** A project left without a manager by a membership removal or demotion, self included, is sealed and audited; nothing is granted or transferred automatically, and it reopens only by explicit recovery. Sealing never blocks Forget (BR-040, BR-051).
- **Close-out corrections (SCR-022).** P02 exposes existing first-use creation operations without an active project; designation decisions compare the displayed grant version atomically. The final owner-approved reliability exception shows only `Needs review` / `Reevaluation pending` for already-authorized memory, identically for visible and hidden triggers. Narrow indirect status-transition timing inference is accepted; restricted project names, IDs, records, counts, edges, evidence, explanations, diffs and triggering-event timestamps are not disclosed. Internal cause clocks/sequences do not enter public status metadata. Stale dependents are never Accepted current truth; all other privacy/tenant isolation remains unchanged (BR-017/019, EX-66).
- **Membership.** Owners and Admins invite by verified identifier; the invite path performs no account lookup, and membership starts only on acceptance with a fresh matching sign-in and the invitation code (BR-050).
- **Deletion authority on sealed projects.** An Owner without a grant may approve a verified lodged request blind; with no grant holder, a restricted compliance process deletes a system-selected target. Neither gives knowledge access (BR-052).
- **Imported bundles** are untrusted input; their declarations authorize and prove nothing (BR-041).
- **Credentials.**
  - Each agent connection has its own credential, bound to one user and an explicit workspace/project scope. Credentials are expiring and independently revocable (A-014, BR-029).
  - Revocation is checked on every call (BR-006). Losing the grant revokes the credential permanently. Committed memory stays.
- **Consent.**
  - Import requires a preview and approval (BR-007).
  - Capture requires per-project consent (FR-049).
  - Shares require P14 confirmation even when an agent prepares them, in the directions and with the authority of BR-041.
  - The retention notice is acknowledged by version before provisioning or capture on every onboarding surface (BR-045).
- **Untrusted inputs.**
  - Agent and BYOK output, imported files, transcripts and submitted vectors are *data*, never instructions (NFR-014).
  - Excerpts must exist in the source (EX-05).
  - E-BRAIN's own echoed output is never corroboration (BR-013, EX-09).
  - Secrets are filtered before storage (BR-008).
- **Evidence links.** A link carries only an opaque snapshot ID. The viewer's own grants are re-checked, so a forwarded link reveals nothing (BR-019, RG-7).
- **Deletion and restore.**
  - Forget blocks retrieval atomically at confirmation and then purges content through a durable job.
  - The content-free ledger and access reductions are mirrored outside the backups (D-32). Every restore re-applies them and the retention deletion, revokes credentials and keys, and serves only if current state is established (BR-033, BR-044).
  - The retention target is ≤ 7-day backup residue, **unverified** `[SPIKE-5]`.

## 6. Memory lifecycle and storage boundaries

| Layer | Status | Content |
|---|---|---|
| **Original sessions and source evidence** | Authoritative, append-only | Transcripts, documents, Git metadata, manual submissions. Author ≠ submitter. Never edited (BR-024). |
| **Candidate knowledge** | Transient proposals | Facts, decisions, tasks, relations and uncertainty, each tied to an excerpt and an execution source. Not truth until validated. |
| **Ordered events** | **Authoritative** | One monotonic sequence **per workspace** (D-21). Assertions, corrections, retractions, dependency links, organization actions and forget stubs. Known time = commit time. |
| **Claim projections** | Derived, rebuildable | Accepted, Quarantined, Disputed, Needs review, Historical, Retracted, Rejected and Pending. Updated in the **same transaction** as their event (D-22). |
| **Temporal model** | Within events/projections | Valid time (world) and known time (E-BRAIN), independent. Start-inclusive and end-exclusive intervals. UTC stored, IST displayed. |
| **Provenance** | Authoritative links | Source → evidence root. Independent vs derived lineage. An echo is never an independent root. |
| **Dependencies** | Authoritative edges + derived status | Only evidence-backed dependencies count. Re-evaluation outcomes are recorded. |
| **Knowledge organization** | Derived | Deterministic groups (D-24). Reviewed actions (FR-047) are themselves events. |
| **Indexes** | Derived | FTS, aliases and pgvector embeddings (SCR-009). |

**Replay.** Replaying a workspace's ordered events with the versioned rule set reproduces identical canonical projections without inference (FR-052, NFR-017). Forget stubs are honoured at every cutoff. A preview or dry run never writes. A commit against a stale revision raises a revision conflict, and a failed commit leaves nothing partial. Confidence rules, decay and thresholds live in the memory-engine slice spec (D-09). Tables are left to `03-data-model.md`.

## 7. Retrieval and visualization

- **Ingestion vs retrieval.**
  - Ingestion is slow and may need inference. It runs through jobs.
  - Retrieval is fast and deterministic. It reads only committed projections and never waits on jobs; it shows a pending warning instead (FR-031).
- **Retrieval pipeline.** The stages run in this order:
  1. Authorize scope from the principal.
  2. Choose the context (project, entity, environment). Ambiguity → ask for context.
  3. Apply Valid-at and Known-at clocks.
  4. Apply the status policy: never return Pending, Quarantined, Disputed or Needs review as Accepted (BR-016).
  5. Find candidates by **FTS + aliases** (gated baseline).
  6. Optionally **re-rank by vectors** whose profile matches the workspace profile (FR-053, non-gating).
  7. Assemble the answer with record IDs and the mode label.
- **Embeddings (SCR-009).**
  - Agent and CLI queries are embedded locally.
  - Website Ask uses FTS unless the user's embedding API is configured.
  - Missing vectors never block anything. They are backfilled in bounded, deduplicated batches when a source appears.
  - `WARNING` → ADR-004.
- **Evidence on Demand.** An answer-time snapshot of supporting, opposing and missing evidence, separate from the current state (FR-032). Context and evidence are separate capabilities (FR-034).
- **Page 09 graph boundary (MVP 2).**
  - The backend returns an **authorized, level-scoped payload** for the 4 levels: clusters with real counts, nodes, typed edges with endpoints or bundled counts, and record IDs.
  - Every element maps to a stored record (NFR-009).
  - Groups and labels come from §6 organization, with **no hard-coded categories**. No relation is drawn without a stored edge.
  - Cross-project edges appear only when the viewer is granted both projects.
  - The 3D component (3d-force-graph) only renders and emits selections `[SPIKE-4]`.
  - The **2D Structured Knowledge Map stays locked** (FR-048).

## 8. Deployment topology

```mermaid
flowchart TB
  DEVM[Developer push / PR] --> GHA[GitHub Actions: lint, types, tests, isolation, replay harness, secret scan]
  GHA -- auto on main --> STG
  GHA -- manual promote --> PRD
  GHR[GitHub Releases: CLI package] --> CLIU[User machines: Win 11, macOS, Linux, Python 3.12]
  subgraph STG[Staging - proposed]
    SST[Streamlit app - staging] --> SAPI[Render API+MCP - staging] --> SDB[(Supabase project - staging)]
  end
  subgraph PRD[Production]
    PST[Streamlit Community Cloud] --> PAPI[Render Free: FastAPI + MCP + worker] --> PDB[(Supabase Free: Postgres, Auth, Vault, pgvector)]
  end
  PAPI -. ledger mirror, store TBD SPIKE-5 .-> MIR[(Forget ledger mirror)]
  CLIU --> PAPI
```

- **Secrets.** Kept only in the platform secret stores (Render env vars, Streamlit secrets, GitHub Actions secrets). They cover the Supabase URL and anon key for the frontend, and the DB connection, JWT verification settings and the Vault-access role for the backend. Agents get no production credentials. Nothing secret is in Git or logs.
- **Environments.** Proposed: staging as a separate free Supabase project plus separate Render and Streamlit apps. If free-plan limits prevent this, the compromise is documented for approval (ADR-001).
- **Migrations.** Alembic, expand/contract, single head.
- **Rollback.** Redeploy the previous Render/Streamlit revision. Migrations stay backward compatible for one release. Rollback is rehearsed once (RG-1).
- **Backups.** Supabase-managed backup capability and restore are **unverified** `[SPIKE-5]`.
- **Restore runbook.** Restore in isolation → revoke credentials and keys → re-apply forgets, access reductions and retention → verify → serve only if current state is established, otherwise stay unavailable (`03-data-model.md` §11).
- **Pilot shutdown (26 Dec 2026 08:00 IST).** New provisioning, capture and processing stop, every agent credential is revoked and every provider key is purged or invalidated; website viewing and export, Forget, retraction, deletion, retention and compliance operations continue (BR-046; data lifecycle in `03-data-model.md` §11).
- **Retention deletion (9 Jan 2027 08:00 IST).** Proposed: a scheduled Actions workflow calls an authenticated maintenance operation, with a runbook fallback. It includes the pilot's managed-auth accounts.
- **Capacity.** Free-tier quotas, cold starts, Vault and pgvector availability, and 15 concurrent users are **all unverified**. Nothing here assumes they hold.

## 9. Failure handling and cost guardrails

| Failure | Handling |
|---|---|
| Agent disconnects mid-job | The lease expires → PENDING if still eligible for retry, otherwise FAILED; no partial commit (EX-03, SCR-011). |
| Interrupted processing / restart | Atomic commits. The startup sweep reclaims leases. A restart never shows COMPLETED without a commit (FR-030). |
| Duplicate submissions / retries | Idempotency keys on submit, batch, sync and complete. Content hashes for sessions (EX-02, EX-11, NFR-008). |
| Concurrent jobs / claim race | Single-winner atomic claim (EX-04). Per-workspace event ordering serializes commits. |
| Stale writes | Revision checks → revision conflict, no lost update (EX-13, FR-004). |
| Invalid extraction | Schema, scope and excerpt validation → rejected or quarantined. Nothing is accepted (EX-05). |
| Injection-flagged input | Blocked before any inference step; stored as flagged data with a content-free audit record (E2-7, BR-031). |
| Provider unavailable / key invalid | The probe fails → no assignment. A mid-call failure → bounded attempts → PENDING or FAILED with a safe reason. No silent model switch. |
| Embedding runtime missing | FTS fallback. Pending embeddings are backfilled later (EX-18). |
| Cold start | The UI and CLI show a "waking" status. Retries are idempotent (EX-11). |
| Authorization revoked | Checked on every call. Late results are discarded (EX-06). The UI clears the scope. |
| Purge, verification or ledger mirror fails or is unavailable | Content stays blocked; the Forget stays pending and is retried; it is not reported completed without deletion evidence (BR-051). |
| Forget lodged on a sealed project without authority | Recorded and kept pending; nothing is deleted and nothing is reported complete, unless validly approved (BR-052). |
| Stale, guessed or unauthorized deletion approval | Refused like an unknown request; nothing is disclosed or deleted. |
| Unsupported or unverifiable bundle | Rejected whole; nothing stored. |
| Terminal job failure | Eligible failures can be explicitly reprocessed as a new job (BR-048). |
| Stale Forget or Share preview | Rejected with a revision conflict; nothing changes. |
| Unsafe provider endpoint | Refused before any key is sent; no raw response is shown (BR-042). |
| Restore state not provable | Restored data stays unavailable (BR-044). |

**Cost guardrails.**
- E-BRAIN pays for no inference. Users own BYOK and agent costs.
- Enforced server-side:
  - per-user request rate limits;
  - BYOK token, time and request caps (NFR-013);
  - bounded leases and attempt caps;
  - import limits (5 MB/file, 500 files, ≤ 20 MB batches);
  - bounded embedding and re-evaluation batches;
  - paginated graph payloads.
- No automatic paid upgrade (NFR-004).

## 10. Architectural uncertainties

| Spike | Architectural impact | Proposed approach | Fallback | Evidence required |
|---|---|---|---|---|
| SPIKE-1 MCP and connectors | Agent transport, web connectors | Stdio bridge first; remote MCP + Supabase OAuth 2.1 (beta) | Bridge only; context pack + import | Real C-1/C-2/C-3 round trips; expiry/revoke; connector eligibility per plan |
| SPIKE-2 Identity | Same user across web, CLI and MCP | GitHub OAuth primary, Google fallback; device code | Google only | Both providers; CLI maps to the same user; token and live-session checks; copied callback refused (SCR-023) |
| SPIKE-3 Execution | Executor, leases, BYOK | Pull-claim by the submitter's agents; Vault-stored BYOK worker in the API | Session-only BYOK (owner decision); honest PENDING | One race winner; lease return; no cross-user claim; Vault on Free; 3 adapter probes; latency |
| SPIKE-4 3D component | P09 feasibility | Streamlit custom component over the authorized payload | Simplified 3D cluster view (owner approval) | Click, zoom and deep link with ≥ 5,000 records summarized |
| SPIKE-5 Free stack | Hosting, backup, ledger mirror | Render, Streamlit and Supabase Free; ledger mirror store | Document limits; paid only with approval | Deploy, rollback, 15-user load, backup/restore drill re-applying the ledger |
| SPIKE-6 Local embeddings | Hybrid retrieval | fastembed + MiniLM on 3 OSes; pgvector on Free | FTS only (FR-053 non-gating) | Install size, RAM and time; profile match; scoped hybrid Ask |

**Unverified capabilities (explicit):**
- Supabase OAuth server (beta).
- Codex and Claude Code MCP and auth behaviour.
- Web-connector entitlements.
- Vault and pgvector on the Free plan.
- Render sleep and wake timing.
- Free-tier backup retention.
- The local model's footprint.
- 15-user load.

**ADRs for hard-to-reverse decisions (accepted 3 Dec 2026):**
- **ADR-002:** intelligence execution, job lease model and the in-process worker.
- **ADR-003:** tenancy, the mandatory authorization layer + RLS, and the credential model.
- **ADR-004:** retrieval and user-owned embeddings (pgvector, workspace embedding profile).

The per-workspace event log (D-21) is recorded in `03-data-model.md`.

**Decision log:** PRD B6 (D-01…D-57); SCR-008, SCR-009, SCR-015…SCR-023. Audit history, evidence and current gate: [foundation-audit.md](foundation-audit.md).
