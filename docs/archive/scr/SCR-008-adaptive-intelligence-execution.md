# SCR-008: Adaptive Intelligence Execution (BYOK + BYOI) replaces session-only, agent-primary inference
Raised by: agent (Stage 1.2 architecture kickoff)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
At the Stage 1.2 kickoff (Q7, Q9, Q10, Q12, Q2), the owner set a product-wide principle that changes these approved texts:
- **D-05 / ADR-001 / FR-019 / NFR-006.** BYOK was session-only, never persisted, and limited to Anthropic and OpenAI. A BYOK worker that must process jobs while every agent is offline needs the key stored server-side, and the owner requires that no provider be hard-coded.
- **Brief MVP cut item 2 / ADR-001 "Agent-first intelligence".** The connected agent was "the primary inference provider". The owner now makes a configured BYOK provider primary, with BYOI (the user's own agents) as the default when no BYOK is configured.
- **FR-018.** It did not say *whose* runtime may claim a job. The owner decided: only the submitter's own eligible sources.
- Provenance did not record which execution source produced an inference result.

## Decision (owner, 3 Dec 2026)
1. **One intelligence executor.** Every operation that needs LLM inference (extraction, summarization, semantic review, optional group labels) goes through a single executor and job lifecycle. Deterministic operations never need it.
2. **Execution sources and priority**, evaluated per job:
   - **BYOK** (optional): the submitter's configured third-party provider. It is the primary worker when it is configured, healthy and capable. It runs inside the backend and works while all agents are offline.
   - **BYOI** (default): the submitter's own connected agent runtimes (Claude Code, Codex, other supported integrations) bound to that project, within their existing subscriptions, claiming through their supported workflow.
   - **None eligible:** the job stays `PENDING — waiting for active runtime — action required`. There is no platform model and no silent switch.
3. **Eligibility (D-18).** Only the **submitting user's** own BYOK or agents may run that user's jobs. Another member's runtime or key never runs them. Project scope and grants are re-checked at claim time and at commit time.
4. **Key custody (D-25).**
   - Keys are encrypted at rest in Supabase Vault and are write-only on every surface (never displayed back).
   - A key is decrypted only inside the backend at call time.
   - Keys are never sent to agents, memories, logs, exports, Git or other users.
   - A user can rotate or delete a key at any time. Keys are purged at retention deletion.
   - Session-only use stays available per user.
5. **Provider neutrality (D-26).**
   - A provider adapter interface declares capabilities: chat, structured output, embeddings, context and token limits.
   - MVP adapters: **Anthropic, OpenAI, generic OpenAI-compatible endpoint**.
   - A capability probe validates a provider before any job is assigned to it.
   - No business logic depends on a specific provider.
6. **Worker host (D-28).**
   - The BYOK worker runs inside the Render FastAPI process. A job submission wakes the service.
   - A startup recovery sweep reclaims expired leases.
   - While the free service sleeps, jobs wait. This is disclosed and never shown as progress.
7. **Provenance.** Every inference result records its execution source: kind (BYOK/BYOI), provider or agent, model identifier where reported, credential/connection reference (never the secret) and time.
8. **Recovery.** Leases are bounded and attempts are capped. Idempotency keys deduplicate submissions and results. A lost lease returns the job to `PENDING` with no partial commit. A late result after a lease loss, revoke, key deletion or forget is discarded.
9. **Costs.** The user owns all inference costs. BYOK token, time and request caps are enforced server-side.
10. **Unchanged:** E-BRAIN never supplies, requires or funds an LLM key. No agent subscription tokens are reused. Agent and provider output is untrusted and validated by the same deterministic rules.

## Gating (D-30)
The executor, BYOI, Vault-stored BYOK with the three adapters, the capability probe and execution-source provenance are **MVP 1 release-gated** (RG-8).

## Consequences
- Adds a Vault-stored secret class and an in-process worker loop. Both are hard to reverse, and ADR-002 is proposed in `02-architecture.md` §10.
- Vault availability on the Supabase Free plan and the worker's behaviour during sleep are **unverified** and added to SPIKE-3 and SPIKE-5.
- **API contracts:** `docs/contracts/openapi.yaml` does not exist yet. The contract-stub stage must include key management (write-only), provider capability status, execution-source fields on jobs and results, and submitter-scoped claim operations.

## Docs updated:
Applied (specification-only change, 3 Dec 2026):
- `docs/00-brief.md`
- `docs/adr/ADR-001-stack.md` (section "Owner decisions recorded 3 Dec 2026")
- `docs/01-prd.md`: B0, FR-006, FR-017–020, FR-026, FR-049, NFR-006, NFR-013, BR-026, BR-034, B4, B6, B8
- `docs/acceptance-scenarios.md` (EX-15…EX-17)
- Page specs: P03, P05, P08, P12, P14
- `docs/02-architecture.md`
