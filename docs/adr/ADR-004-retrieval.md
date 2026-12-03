# ADR-004 — Retrieval: keyword baseline and user-owned embeddings
Status: accepted — owner approved 3 Dec 2026 (clarifications: SCR-011)
Date: 2026-12-03 | Records: D-27, D-29, D-30; SCR-009 | Related: ADR-001, ADR-002, ADR-003

## Context
SCR-009 (owner approved 3 Dec 2026) added semantic retrieval to a stack (ADR-001) that had no vector store or embedding model. `02-architecture.md` §§2 (rows 11, 15, 16), 7, 10 flag retrieval and user-owned embeddings as hard to reverse (`WARNING` → ADR-004). This ADR records the approved decisions; it decides nothing new. Constraints: no platform LLM and no cloud-side embedding inference (BR-026, D-27); no extra API purchase; nothing deterministic may block on embeddings; FR-027, FR-031, FR-032, FR-034, FR-038, FR-053, NFR-001, NFR-003, NFR-009, NFR-013, NFR-015, BR-016, BR-018, BR-019, EX-18–EX-21.

## Options considered
- A: FTS + aliases only. Simplest; meets the FR-031 gate; no semantic recall.
- B: Cloud-side embeddings in E-BRAIN, or an external vector DB. Rejected: violates no cloud inference (BR-026, D-27); adds a second store and cost.
- C (chosen): PostgreSQL FTS + stored aliases + structured filters as the mandatory gated baseline, plus optional pgvector re-ranking with user-owned embeddings.

## Decision
**Pipeline order (architecture §7)**
1. Authorize scope from the principal (ADR-003 layer).
2. Choose the context (project, entity, environment). Ambiguity → ask for context.
3. Apply Valid-at and Known-at clocks (FR-027).
4. Status policy: Pending, Quarantined, Disputed and Needs review are never returned as Accepted (BR-016); Disputed and Historical are returned only with their labels.
5. Candidates by FTS + aliases.
6. Optional vector re-rank.
7. Answer with record IDs and the mode label `Keyword` / `Hybrid`.
- Retrieval is read-only, reads only committed projections and never waits on jobs. It shows a pending warning and a "may be incomplete" partial-retrieval notice (FR-031).

**Keyword baseline (mandatory, gated; D-30)**
- PostgreSQL FTS + stored entity aliases (alias-resolved subjects) + scope/time/status filters. Deterministic; no inference.
- Must pass FR-031 / E3-1 with no embedding source (EX-18).

**Evidence-backed retrieval**
- Every answer item cites a stored record ID (FR-034, NFR-009). Context and evidence are separate capabilities.
- Evidence on Demand is an answer-time snapshot with supporting / opposing / missing evidence, kept separate from current state (FR-032, BR-018). Missing stays Missing.
- Snapshot links re-check grants, the forget ledger and revocation (ADR-003).

**Permission filtering**
- The ADR-003 permission filter runs before FTS, alias resolution, vector ranking, counts and snippets (NFR-001).
- Vectors never widen the candidate set (EX-21).

**Vectors (optional, non-gating)**
- pgvector is a derived, non-authoritative index under the same isolation (authorization layer + RLS).
- Vectors only re-rank permission-filtered candidates. They never decide truth, conflicts, confidence or status.

**Embedding sources (user-owned only, priority per SCR-009)**
- (a) Local CLI runtime: fastembed + all-MiniLM-L6-v2 (384-d, CPU), an optional install extra (D-29, NFR-015).
- (b) The user's authorized embedding-capable BYOK provider (SCR-008 adapter capability).
- (c) Neither → keyword only.
- E-BRAIN does not host or fund embedding inference (EX-21). Backend requests to the user's own BYOK provider are permitted (SCR-011). The CLI embeds only records its credential may read.

**Embedding profile**
- One pinned per workspace: model id, version, dimension, pooling, normalization, token limit.
- Mismatched vectors are excluded from ranking and re-embedded (EX-19). A profile change is an owner-approved re-embed.
- Truncation is recorded, never silent (SCR-009 research).

**Untrusted vectors**
- Validated for profile, dimension and the referenced record.
- A malicious member's vectors can affect only ranking within scope that member already holds.

**Query path**
- Agent/CLI Ask embeds the query locally → hybrid.
- Website Ask uses keyword unless the user's embedding API is configured.
- The UI shows which mode answered.

**Backfill and recovery**
- Missing vectors never block ingestion, retrieval or deterministic operations.
- A record is written without a vector when the embedder is unavailable.
- Both local and BYOK embedding workloads are bounded; exact limits belong to the retrieval slice spec (NFR-013, SCR-011).
- Backfill runs in deduplicated batches when an eligible source appears. Failed batches are retried row by row. The missing-vector count is shown.

**Forget**
- Vectors are purged together with content and FTS entries (FR-038, EX-20); same purge list as ADR-003.

**Gating (D-30)**
- Keyword baseline is gated. FR-053 hybrid is non-gating; its result is recorded but does not block release (RG-8).

**Open (non-blocking)**
- BYOK embedding execution details (backfill and website query-time: ADR-002 executor job or capped direct call) are **deferred to the retrieval slice spec** (owner, SCR-011). In either case: the user's own source only, bounded, caps enforced, execution source recorded.
- The hybrid merge formula and vector deletion paths are E-BRAIN-defined and must be tested (SCR-009 "not verified").
- FTS configuration, alias tables and index details → `03-data-model.md` / slice spec. API (profile read, vector upload, missing count, mode indicator) → contract stub (`docs/contracts/openapi.yaml`).

## Why
Deterministic keyword retrieval satisfies the gate with no runtime and no cost. Semantic recall improves with zero cloud inference and no extra purchase. A single database keeps isolation in one place.

## Trade-offs and consequences
- Keyword recall is weaker for paraphrase.
- The model is English-only (A-010).
- The local runtime adds install size and RAM on user machines.
- Two retrieval modes to test.
- Vector poisoning is bounded to the submitter's own scope.
- pgvector adds an extension dependency on the free plan.
- Profile changes force a re-embed.

## Evidence and pending spikes
None recorded yet.
- pgvector on Supabase Free `[SPIKE-6] unverified`
- fastembed + all-MiniLM-L6-v2 install size, RAM, CPU and batch time on Windows 11, macOS and Linux with Python 3.12 `[SPIKE-6] unverified`
- Scoped hybrid Ask and profile match `[SPIKE-6] unverified`
- Ask/evidence p95 ≤ 3 s at ≤ 5,000 claims (NFR-003) — unverified until measured (hardening load run, SPIKE-5 stack)
- Vector deletion path `[SPIKE-6] unverified`
- Fallback (owner-approved, PRD B8): keyword-only retrieval (FR-031); FR-053 is non-gating.

### Spike note (SPIKE-6) — pending
Question: … / Result: — / Decision: — / Evidence: — / Date: —
