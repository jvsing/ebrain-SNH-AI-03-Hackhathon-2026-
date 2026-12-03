# ADR-002 — Adaptive intelligence execution and durable jobs
Status: accepted — owner approved 3 Dec 2026 (clarifications: SCR-011)
Date: 2026-12-03 | Records: D-17, D-18, D-22, D-23, D-25, D-26, D-28, D-30; SCR-008 | Related: ADR-001, ADR-003, ADR-004

## Context
SCR-008 (owner approved 3 Dec 2026) replaced ADR-001 "agent-first" inference with Adaptive Intelligence Execution. `02-architecture.md` §§2, 4, 9, 10 flag the executor, job-lease model and in-process worker as hard to reverse. This ADR records the approved decisions; it decides nothing new. Constraints: no platform LLM key (BR-026), Render Free sleeps, no separate worker service (ADR-001), no event bus in MVP (playbook), PRD B0 job states, FR-017–FR-020, FR-030, FR-049, NFR-013, BR-034.

## Options considered
- A: Agent-only pull (original ADR-001 "agent-first", superseded by SCR-008). Simplest; nothing runs while every agent is offline.
- B: Separate worker service + external queue. Extra deployable and cost; playbook bans event buses for MVP.
- C (chosen): One intelligence executor inside the FastAPI modular monolith; BYOK → BYOI → PENDING; BYOK worker loop in the API process; durable PostgreSQL job records.

## Decision
**Execution**
- One executor for every inference operation: extraction, summarization, semantic review, optional group labels. Deterministic operations never need it (FR-020). **[AMENDED → SCR-019]** This covers every *dispatched* job. In-session agent proposals are validated submissions, not dispatched jobs (BR-047).
- Priority per job: submitter's BYOK (configured, probed healthy, capable) → submitter's BYOI agents bound to the job's project → `PENDING — waiting for active runtime — action required` (D-23).
- No platform key, ever. No silent model switch. E-BRAIN does not host or fund LLM inference. Backend requests to external providers using the user's own BYOK credentials are permitted (SCR-011).
- The server never calls into agents. Agents pull jobs via the stdio bridge, or remote MCP only if SPIKE-1 passes (D-19). MCP sampling is not assumed.
- Connected ≠ active ≠ done (BR-034).

**Ownership**
- A job's submitter is fixed at creation. Only the submitter's own sources are eligible (D-18, EX-16).
- Project scope and grants are re-checked at claim and at commit, through the ADR-003 authorization layer.

**Claiming and concurrency**
- Atomic single-winner claim grants one time-bounded lease to exactly one claimant (EX-04).
- The claim is a single atomic state transition on the durable job record in PostgreSQL; the exact mechanism is deferred to the slice spec.
- Commits are serialized by the per-workspace ordered event sequence (D-21).
- Validate → deterministic resolve → commit events + projections in one transaction (D-22).

**States** — PRD B0 exactly
- `PENDING` (reason `queued` or `waiting for active runtime — action required`); `RUNNING` (exactly one claimant); `COMPLETED` (only after validated commit); `FAILED` (safe reason).

**Idempotency and retries**
- Idempotency keys on submit, batch, sync and complete; content hashes for sessions (NFR-008, EX-11).
- Bounded leases and capped attempts (NFR-013). Failure → `PENDING` while still eligible for retry, otherwise `FAILED` with a safe reason.
- Page/API request Retry is allowed and never repeats a write (FR-040, BR-028). Manual processing-job retry or cancel is out of scope (PRD B5, SCR-011). **[AMENDED → SCR-019]** Explicit, bounded reprocessing after an eligible terminal failure creates a new job (BR-048). Cancel and retry of a live job stay out of scope.

**Loss and invalidation**
- Lease expiry, revoke or key deletion → no partial commit; the job returns to `PENDING` only while it is still eligible for retry, otherwise `FAILED` with a safe reason (SCR-011).
- Forgotten input → the job terminates permanently as `FAILED` / `INPUT_FORGOTTEN`. It is never re-queued, and the error record holds no sensitive content (SCR-011, BR-020).
- Late results are discarded (EX-03, EX-06, EX-17).

**Runtime availability and restart recovery**
- BYOK worker loop runs inside the Render FastAPI process (D-28). A submission wakes the service; a startup recovery sweep reclaims expired leases.
- While the free service sleeps, jobs wait. This is disclosed and never shown as progress.
- A restart never yields `COMPLETED` without a commit (FR-030).
- Deterministic jobs (transitive re-evaluation, organization; D-22) use the same durable job path but need no runtime.
- No request-only background work is claimed durable.

**BYOK custody (D-25)**
- Supabase Vault; write-only on every surface; decrypted only inside the backend at call time.
- Never sent to agents, memory, logs, exports, Git or other users. Rotate or delete at any time; purged at retention. **[AMENDED → SCR-021]** Purged or invalidated at pilot shutdown (BR-046).
- Session-only option remains. A session-only key stops at sign-out; its jobs then fall to BYOI or `PENDING`.
- Server-side token, time and request caps (NFR-013); over cap → safe failure.

**Providers (D-26)**
- Provider-neutral adapter declaring capabilities: chat, structured output, embeddings, context/token limits.
- Capability probe before any assignment; a failed probe assigns nothing.
- MVP adapters: Anthropic, OpenAI, generic OpenAI-compatible. No business logic depends on a provider.

**Provenance**
- Every inference result records its execution source: kind (BYOK/BYOI), provider or agent, model where reported, connection/key reference (never the secret), time.

**Output trust**
- Agent and provider output is untrusted data, validated by the same schema, scope, excerpt and injection rules (EX-05, NFR-014).

**Gating (D-30)**
- Executor, BYOI, Vault BYOK with 3 adapters, capability probe and execution-source provenance are MVP 1 release-gated (RG-8).

**Open (non-blocking)**
- BYOK embedding execution details (executor job or capped direct call) are deferred to the retrieval slice spec (owner, SCR-011; see ADR-004).

## Amendments — Stage 1.6 (SCR-017…SCR-021; owner approved 3 Dec 2026)
- **Purge jobs** are deterministic maintenance jobs on the same durable path, on sealed projects too. They have no attempt cap, never become `FAILED` and complete only after the purge, a verification pass and the forget-ledger mirror are confirmed (BR-051).
- **Injection screening** runs before any inference; flagged content is never sent to a source (BR-031).
- **Session end:** the dispatched extraction job covers only segments no accepted checkpoint covered (BR-047).
- **Pilot shutdown:** inference dispatch, claim and the BYOK worker stop, every connection credential is revoked, and pending inference jobs end `FAILED` / `PILOT_ENDED`; purge and deterministic re-evaluation jobs of Forget and retraction keep running (BR-046). Jobs of a sealed project wait unclaimed (BR-040).
- **Outbound calls** carrying a user key follow BR-042; raw provider response bodies are never surfaced. The generic adapter is limited to allow-listed endpoints until those protections are demonstrated (amends the D-30 gating for that adapter only).
- **Cross-workspace job discovery and lease recovery** use a narrow privileged function that returns IDs only (`03-data-model.md` §4).

## Why
Jobs can run while every agent is offline (BYOK) without a platform key, and BYOI remains the zero-key default. One executor gives one lease, validation and provenance path. In-process worker + PostgreSQL job records avoid an extra deployable, queue and cost on the INR 0 free stack.

## Trade-offs and consequences
- In-process worker is hard to reverse and runs only while Render is awake; latency during sleep.
- Vault adds a secret class. BYOK spend is the user's.
- A user with no BYOK and no running agent waits indefinitely (honest `PENDING`).
- Submitter-only rule means a teammate's active agent cannot help (by design, EX-16).
- Contract stub must include write-only key management, provider capability status, execution-source fields on jobs and results, and submitter-scoped claim/complete (SCR-008 consequences).
- Lease durations, attempt caps and token caps go in the slice spec. Job table goes in `03-data-model.md`. API shapes go in `docs/contracts/openapi.yaml`.

## Evidence and pending spikes
None recorded yet.
- Vault on Supabase Free `[SPIKE-3/5] unverified`
- Real Claude Code/Codex claim/complete via the bridge `[SPIKE-3] unverified`
- One-winner claim race and lease return `[SPIKE-3] unverified`
- Capability probes for the 3 adapters `[SPIKE-3] unverified`
- Render Free sleep/wake timing and in-process loop behaviour `[SPIKE-5] unverified`
- Remote MCP transport `[SPIKE-1] unverified`
- Fallback (owner-approved, PRD B8): session-only BYOK if Vault is unavailable; honest `PENDING`.

### Spike note (SPIKE-3) — pending
Question: … / Result: — / Decision: — / Evidence: — / Date: —
