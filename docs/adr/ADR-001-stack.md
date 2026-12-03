# ADR-001 — E-BRAIN technology stack
Status: Revised proposal — owner approved
Date: 2026-12-02 | Release deadline: 2026-12-05 08:00 IST

## Context
Approved product brief: `docs/00-brief.md`. Ship MVP 1 (multi-user, tenant-scoped memory, developer adoption, 13 pages) and MVP 2 (Page 09 evidence visualization). Prefer Python, low operational complexity and public HTTPS access with private data.

## Options considered
- A: FastAPI + Streamlit + SQLite on persistent single-instance disk. Simplest locally; concurrent writes, disk persistence and backup/restore constrain hosted multi-user use.
- B (recommended): FastAPI + Streamlit + managed PostgreSQL/Auth. Two application deployables; managed persistence and identity. Retains Python-first development.
- C: FastAPI + React/TypeScript. More flexible UI; additional learning and integration overhead before deadline.

## Proposed decision
Python 3.12; FastAPI, Pydantic, LangGraph, SQLAlchemy, Alembic; Streamlit frontend; Supabase PostgreSQL (same engine in development/CI using isolated databases) and Supabase Auth; HTTPX; Typer CLI; official Python MCP SDK with Streamable HTTP; 3d-force-graph in a small Streamlit custom component for Page 09; pytest, Playwright, Ruff, mypy and contract validation; GitHub Actions; Streamlit Community Cloud for frontend, Render Free for API/MCP, Supabase Free for DB/Auth. Distribute CLI through GitHub Releases/installable Python package. No platform-funded LLM provider or shared API key: E-BRAIN does not host or fund LLM or embedding inference; backend requests to external providers using the user's own BYOK credentials are permitted (SCR-011). **[SUPERSEDED in part → D-23, SCR-008, ADR-002]** "use agent-first inference and optional BYOK" is replaced by Adaptive Intelligence Execution (BYOK → BYOI → PENDING). **[AMENDED → SCR-009, ADR-004]** pgvector, fastembed and all-MiniLM-L6-v2 were added.

- Backend is sole business-logic and authorization authority. Streamlit and MCP/CLI call the same application services; neither bypasses tenant/project grants. Database holds session evidence, claims, history, relationships and durable processing state; use relational graph tables rather than a second database. Scope every query; test tenant isolation and add RLS where compatible with the selected DB access role. **[REFINED → D-31, ADR-003]** A mandatory scoped data-access layer plus RLS as defense in depth on a non-superuser role. Privileged DB roles must not be exposed to clients.
- Contract-first `docs/contracts/openapi.yaml` is canonical; compare FastAPI generated schema against it and generate Python client/models for Streamlit/CLI. No parallel prose API contract. MCP tool schemas separately map to authorized services.
- Managed auth with external-user sign-in (Google/GitHub OAuth proposed); backend verifies tokens, expiry, issuer and audience. MCP OAuth 2.1 via Supabase authorization server is a spike (beta); CLI fallback is local stdio bridge with expiring, scoped, revocable credentials only if approved and tested. **[SUPERSEDED → D-19, D-20, ADR-003]** The stdio bridge is built first as the guaranteed path; remote MCP is promoted only if SPIKE-1 passes; CLI login uses a device code approved on P08. Never ship unauthenticated remote MCP. No automatic web-history access; export/import fallback where platform restricts connectors.
- Consent-based import; preserve existing agent configurations; skip secrets, enforce project/workspace scopes and idempotency. No custom password/crypto implementation. Store credentials securely; no tokens in Git or logs.
- Deploy two HTTPS services (web on Streamlit Community Cloud and API with MCP mounted on Render Free); no separate worker service initially. Persistent job table and recoverable processing inside backend, subject to spike; no request-only background work claimed durable. CI tests and staging/prod smoke, promotion and rollback before feature shipping; confirm free-plan constraints and document any staging compromise before approval. Platform secrets, no production credentials for agents. Docker optional for reproducibility, not a prerequisite for Render native deployment.

## Why / trade-offs
Python-first and managed persistence reduce implementation/ops work. PostgreSQL adds migration and access-policy complexity but avoids ephemeral SQLite loss and reduces concurrent-writer contention. Streamlit limits custom UI flexibility; Page 09 needs a small JS component and proof of interaction. Supabase OAuth server beta and hosted web connector eligibility are not verified in E-BRAIN. Managed free plans have limits and may pause; backups/restore and quotas must be tested. This is a pilot, not enterprise-scale readiness.

## Agent-first intelligence (mandatory MVP 1)
- **[SUPERSEDED in part → D-23, SCR-008, ADR-002]** A configured, healthy BYOK provider is primary; the connected agent (BYOI) is the default when no BYOK is configured. The rest of this bullet stands. A connected Claude Code or Codex runtime is the primary inference provider, regardless of whether the user visits E-BRAIN's website. Use agent skills and scoped MCP tools to extract/summarize/analyze approved information and return structured results. Session hooks are opt-in and must be tested per client; hooks alone do not guarantee inference. No platform LLM key, no scraping/reusing agent subscription tokens, no mandatory BYOK.
- The website and terminal share the same backend. Website tasks needing fresh inference may be submitted as scoped jobs for an authorized active agent to claim and complete via its supported workflow; an installed MCP connection alone does not make the agent callable remotely. Verify the pull/claim workflow in a spike. A user may optionally supply their own supported provider API key for direct processing independent of an agent. Existing memory and deterministic operations do not require either.
- If no authorized runtime can execute, durably retain input and expose pending/action-required or failed status. Do not silently switch to a platform model. Validate agent-produced proposals against the same LangGraph business rules and schema; E-BRAIN owns permissions, confidence, conflict decisions, provenance, temporal state, dependency reevaluation and storage. Semantic reevaluation requiring inference follows the same job path.
- BYOK keys are isolated per user, never sent to agents or placed in memories, logs, exports or Git. Prefer session-only keys in MVP unless encrypted persistent storage, deletion and revocation are approved and tested. **[SUPERSEDED → D-25, SCR-008, ADR-002]** Keys are Vault-encrypted, write-only, rotatable and deletable; session-only remains an option. Enforce quotas, token/time limits and per-user cost controls. Agent-generated output is untrusted data.

## Cost and owner decisions
Target INR 0 hosting for a 2–3 week pilot: Streamlit Community Cloud, Render Free and Supabase Free, with generated HTTPS URLs. Verify free quotas, cold starts, service eligibility, durable DB storage, backups/restore and 15 concurrent users using representative traffic. No automatic paid upgrade; any spending or hosting substitution requires approval. Hostinger is an alternative only if a suitable existing entitlement or free offer is verified. User owns any agent subscription or optional BYOK inference costs. Owner approval required for this stack, PostgreSQL replacing SQLite and the proposed Google/GitHub OAuth sign-in. No resource provisioned by this ADR.

## Evidence / required spikes
1. Public HTTPS MCP auth and real Claude Code/Codex cross-agent round trip; verify OAuth discovery, client support, revocation, expiry and isolation. Web connector entitlement/fallback separately.
2. External user sign-in and same verified identity for web/CLI/MCP; default Supabase SMTP cannot serve arbitrary external signup emails without configuration.
3. Real Claude/Codex agent-powered extraction with no platform key; website-initiated job claim/completion through an authorized active agent; optional BYOK, no-runtime pending state, extraction/conflict/retrieval latency and duplicate/restart safety. MCP sampling only if the client advertises and supports it.
4. Page 09 custom component click/zoom/evidence deep-link and authorized graph payload.
5. Stage 3 deployed DB-backed hello world, CI, external account smoke and rollback; hardening load smoke with 15 concurrent users, including cold starts and isolation.

## Owner decisions recorded 2 Dec 2026 (SCR-003)
- **Sign-in (D-02, D-11):** Supabase Auth with **GitHub OAuth primary** and **Google OAuth as verified fallback**. Identity/email verification is never disabled. No SMTP provider is needed for this path. Spike 2 verifies both providers and the same identity across web, CLI and MCP. This resolves the "proposed Google/GitHub OAuth" approval item above.
- **BYOK (D-05):** session-only, never persisted, Anthropic and OpenAI only. No platform-owned key, ever. **[SUPERSEDED → D-25, D-26, SCR-008, ADR-002]** Vault-encrypted storage and provider-neutral adapters (Anthropic, OpenAI, OpenAI-compatible). "No platform-owned key, ever" stands.
- **Retention (D-08, D-13, D-16):** pilot ends 26 Dec 2026 08:00 IST; data is deleted 9 Jan 2027 08:00 IST. **Target** ≤ 7-day backup retention after deletion, **subject to verification** of the free-tier backup capability (Spike 5). No unsupported deletion guarantee is promised. Every restore re-applies permanent forget exclusions.
- **Replay (SCR-007):** deterministic replay and recomputation from stored, ordered evidence (no inference) is verified by backend functionality plus a CI regression harness. No replay admin UI.
- **Pending-spike register (PRD B8; updated 3 Dec 2026, SCR-011):** SPIKE-1 MCP and connectors · SPIKE-2 identity · SPIKE-3 execution, Vault and adapters · SPIKE-4 Page 09 3D visualization · SPIKE-5 free stack, backup/restore and ledger mirror · SPIKE-6 local embeddings and pgvector. All six are pending; no evidence has been recorded yet.

## Owner decisions recorded 3 Dec 2026 (Stage 1.2 kickoff; SCR-008, SCR-009)
- **Adaptive Intelligence Execution (D-23, SCR-008):** one executor for all inference. Priority: the submitter's BYOK (if configured, healthy and capable) → the submitter's own BYOI agents bound to the project → `PENDING — waiting for active runtime — action required`. Only the submitter's own sources may run the job (D-18). The execution source is recorded in provenance. No platform key, ever.
- **BYOK custody and providers (D-25, D-26):**
  - Keys are encrypted in Supabase Vault, write-only, and decrypted only in the backend at call time.
  - Keys can be rotated or deleted, and are purged at retention. Session-only use remains an option. **[AMENDED → SCR-021]** Keys are purged or invalidated at pilot shutdown (BR-046).
  - A provider-neutral adapter interface with a capability probe. MVP adapters: Anthropic, OpenAI, generic OpenAI-compatible.
  - Vault on Supabase Free is **unverified** (SPIKE-3/5).
- **Worker host (D-28):**
  - The BYOK worker loop runs inside the Render FastAPI process. A submission wakes the service, and a startup recovery sweep runs on wake.
  - There is still no separate worker service. Sleep delays are disclosed.
- **Retrieval stack (D-27, D-29, SCR-009):**
  - PostgreSQL FTS + aliases is the gated baseline.
  - **pgvector** holds a derived vector index.
  - Embeddings are computed only by the user's **local CLI runtime (fastembed + all-MiniLM-L6-v2, 384-d, optional extra)** or the user's own embedding-capable API.
  - E-BRAIN's cloud runs **no** embedding inference. There is one pinned embedding profile per workspace.
  - Non-gating (D-30). pgvector on Supabase Free and the local runtime on the three OSes are **unverified** (SPIKE-6).
- **Agent transport (D-19):**
  - The local stdio bridge, holding a scoped per-connection credential and calling the HTTPS API, is built first as the guaranteed path.
  - Remote Streamable HTTP MCP with OAuth is promoted only if SPIKE-1 passes.
  - CLI login uses a device code approved on P08 (D-20).
- **Authorization (D-31):**
  - A mandatory authorization/scoped data-access layer derives tenant/project from the verified identity and grants, never from client IDs.
  - PostgreSQL RLS is added as defense in depth.
  - The backend uses a non-superuser role.
- **Forget vs restore (D-32):**
  - A content-free forget/deletion ledger is mirrored to a store outside the database backup. The target store is unverified (SPIKE-5).
  - Every restore re-applies the ledger before serving.
- **Event and projection model (D-21, D-22):**
  - There is one authoritative ordered event sequence per workspace.
  - Claim projections update in the same transaction as the event.
  - Transitive re-evaluation and organization run as durable deterministic jobs.
- **Follow-on ADRs (accepted 3 Dec 2026):**
  - `ADR-002-job-execution.md`: intelligence execution and jobs.
  - `ADR-003-tenancy-and-permissions.md`: tenancy, authorization and RLS.
  - `ADR-004-retrieval.md`: retrieval and embeddings.

References: Playbook §§4 Stage 0, 6, 11.4; https://docs.streamlit.io/deploy/streamlit-community-cloud ; https://render.com/pricing ; https://render.com/docs/free ; https://supabase.com/pricing ; https://supabase.com/docs/guides/auth/oauth-server/mcp-authentication ; https://supabase.com/docs/guides/auth/auth-smtp ; https://py.sdk.modelcontextprotocol.io/ ; https://github.com/vasturiano/3d-force-graph . MCP runtime capability reference: https://ts.sdk.modelcontextprotocol.io/v2/servers/sampling ; https://developers.openai.com/plugins/build/skills ; https://code.claude.com/docs/en/overview . No integration, load test or deployment executed.
