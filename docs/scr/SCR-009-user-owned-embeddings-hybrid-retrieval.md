# SCR-009: User-owned embedding compute and hybrid retrieval (pgvector, local model)
Raised by: agent (Stage 1.2 architecture kickoff)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
The approved stack (ADR-001) has no vector store and no embedding model, and FR-031 does not define a retrieval method. At the Stage 1.2 kickoff (Q11, Q13, Q14), the owner required semantic retrieval:
- with no extra API purchase,
- with no embedding inference on E-BRAIN's cloud,
- without blocking any deterministic path.

This adds three new technologies, so it needs an SCR: **pgvector** (PostgreSQL extension), **fastembed** (ONNX Runtime) and the **all-MiniLM-L6-v2** model.

## Research — Claude-Mem (thedotmack/claude-mem), studied 3 Dec 2026
- **Adopt:**
  - Record a model identity with every vector; the token limit is part of that identity.
  - Define "missing" per model and backfill in keyset-paged batches under a single-writer lock.
  - Retry failed batches row by row, so one bad row does not block the others.
  - Write the record without a vector when the embedder is unavailable, then fall back to keyword search.
  - Show users the count of rows still missing vectors.
  - Make the default model all-MiniLM-L6-v2 (384-d, ONNX, CPU).
- **Reject:**
  - In-process ONNX in the server process. E-BRAIN's cloud must not run inference.
  - A Chroma sidecar launched through `uvx`, and local lock files.
  - Its local-only HTTP API without authentication. It assumes a single user and has no tenant isolation.
  - Silent truncation without a recorded flag.
- **Not verified there:** the hybrid merge formula, and vector deletion paths. E-BRAIN defines its own approach and must test both.

## Decision (owner, 3 Dec 2026)
1. **Baseline:** PostgreSQL FTS, stored entity aliases and structured scope/time/status filters. This is always available and remains the gated retrieval path.
2. **Vectors:** pgvector stores embeddings as a **derived, non-authoritative index**. It is subject to the same tenant and project isolation as other data: the mandatory authorization layer plus RLS.
3. **Embedding sources (user-owned only), in priority order:**
   - (a) A **local embedding runtime** in the E-BRAIN CLI: fastembed with all-MiniLM-L6-v2 (D-29). It is an optional install extra and uses the user's CPU and RAM.
   - (b) The user's authorized embedding-capable BYOK provider, within their cost scope (SCR-008).
   - (c) Neither available → FTS + aliases only, applied immediately.
4. **Compatibility:**
   - Each workspace pins one **embedding profile**: model id, version, dimension, pooling, normalization, token limit.
   - Memory vectors and query vectors must match the profile. Mismatched vectors are excluded from ranking and re-embedded.
   - Changing the profile is an owner-approved re-embed operation.
5. **Privacy and authorization:**
   - The CLI embeds only records its credential is authorized to read.
   - Submitted vectors are untrusted. They are validated for profile, dimension and the record they reference, and they **only re-rank permission-filtered candidates**. They never decide truth, conflicts, confidence or status.
   - A forget purges vectors together with the content.
6. **Query path:**
   - Agent/CLI Ask embeds the query locally → hybrid search.
   - Website Ask uses FTS unless the user's authorized embedding API is configured.
   - The UI states which mode answered ("Keyword" / "Hybrid").
7. **Recovery:**
   - Missing or pending embeddings never block ingestion, retrieval or deterministic operations.
   - Pending embeddings are processed when an eligible local runtime or API becomes available, using bounded and deduplicated batches.
8. **Gating (D-30):** Built in MVP 1 but **non-gating**. The FTS fallback is gated: FR-031 must pass with no embedding source.

## Feasibility and risks (unverified until SPIKE-6)
- **Model size and resources:** the model download and its RAM/CPU cost on Windows 11, macOS and Linux with Python 3.12 are not measured. The batch cost for 5,000 claims is not measured either.
- **Extension availability:** pgvector availability on Supabase Free is unverified.
- **Language:** the model is English-only, which matches A-010.
- **Vector poisoning:** in an Org, a malicious member could submit misleading vectors. The impact is limited to ranking within the scope that member is already authorized for.
- **Deadline:** moderate scope added. It is non-gating, so a slip does not block release.

## Docs updated:
Applied (specification-only change, 3 Dec 2026):
- `docs/adr/ADR-001-stack.md`
- `docs/01-prd.md`: FR-031, new FR-053, FR-038, NFR-015, B6, B8 (SPIKE-6)
- `docs/acceptance-scenarios.md` (EX-18…EX-21)
- Page specs: P04, P08, P14
- `docs/02-architecture.md`

**API contracts:** these are deferred to the contract-stub stage, which must cover:
- embedding profile read,
- vector upload with profile validation,
- the missing-vector count,
- the retrieval-mode indicator.
