# 05 — Deployment, security and validation

## Deployment boundaries

```mermaid
flowchart TB
  subgraph USER[User machine — untrusted inputs]
    AG[Claude Code / Codex agent harness]
    CLI[CLI + local stdio MCP bridge + one-command install]
  end
  subgraph RENDER[Render — public HTTPS deployment boundary]
    WEB[Streamlit website]
    API[FastAPI: /api, sign-in, installer, one ASGI process]
  end
  subgraph SUPABASE[Supabase]
    AUTH[Auth: GitHub OAuth, JWT/JWKS, sessions]
    PG[(Postgres: RLS + event log)]
  end
  GH[GitHub OAuth / Actions / Releases planned]
  AG -- stdio tools --> CLI
  CLI -- HTTPS scoped credential --> API
  WEB -- HTTPS session token --> API
  API -- JWT verify + live session --> AUTH
  API -- scoped SQL, ebrain_app role --> PG
  GH -- OAuth PKCE --> AUTH
  GH -- CI checks --> RENDER
```

Render is a deployment boundary, not an external system. The CLI and agent harness stay on the user's machine; the website and API are the deployed containers.

## Security as layers

| Layer | Mechanism | Status |
|---|---|---|
| Identity | GitHub OAuth with PKCE, single use; the web flow is bound to the browser, the command-line tool uses a loopback return address | Verified live; Google OAuth planned |
| Access control | Verified JWT + live session recheck; each agent connection holds its own session, ended by `ebrain logout`; the account is checked on every call | Verified for isolation/ban/deletion checks (T5); F1: unban restores pre-ban sessions |
| Input security | Prompt-injection screening before anything is extracted, secret filtering, excerpt-must-exist validation, untrusted output treated as data | Verified in T3 live checks |
| Application | Tenant-aware memory processing; client-supplied workspace/project IDs treated as requests only; one scoped data-access layer | Verified (26/26 isolation checks) |
| Data security | Forced RLS `own_rows` on 16 tables; non-superuser `ebrain_app`; scope set per transaction; no general RLS bypass | Verified locally/live; restored backups must re-apply access reductions (restore unverified) |
| Governance | Consent notice by version, capture and restore consent, audit events, Forget with keyed exclusions, pilot retention | Forget verified; automated retention deletion not built; F2: deleting an auth account leaves E-BRAIN data until pilot deletion |

A malicious submission cannot bypass the decision engine: screening and excerpt validation run before resolution, and a rule set decides; a submitter's `ChangeHint` never forces an outcome (`BR-009`). Two verified boxes do not make an arrow verified — the slide's arrows correspond to the connections listed in `architecture_evidence.md` §4.

## Reliability and recovery

- **Idempotency:** `submission_receipt` with HMAC keys on submissions.
- **Concurrency:** an exclusive workspace lock per write; per-workspace ordered events.
- **Crash safety:** one transaction per write; there are no background jobs to recover.
- **Availability:** free Render service sleeps; cold-start time and rollback rehearsal are **not measured/verified**. The server runs no model.
- **Scale strategy today:** in-memory keyword matching over the loaded workspace, bounded context generation, paginated graph payloads; 1,000-record Mesh view cap. At 100K/1M records this is unmeasured; pgvector and vector re-ranking are planned, not a current strategy.
- **Recovery:** a replay harness and a rehearsed restore are planned, not built.

## Measured engineering validation (not targets)

| Measure | Result | Source |
|---|---|---|
| Live acceptance (4 Dec, `60918a4`, after final release) | **84/84**, median 0.28 s, max 0.88 s | `docs/archive/progress-history.md` §11 final acceptance |
| Cross-tenant unauthorized access | **26/26** isolation checks passed, 0 breaches | `docs/archive/progress-history.md` §5 T5 B1 |
| Local full suite before final release | **511 passed**, 0 skipped | `docs/archive/progress-history.md` §11 (PR #20 checkpoint) |
| Engine unit tests re-run for this architecture work | Passed, exit 0 | `python -m pytest tests/engine -q`, 5 Dec 2026 |
| Cross-agent context transfer | Claude Code → Codex → Claude Code, both directions PASS (headless CLI sessions) | `docs/evidence/t4-agent-continuity.md` |
| Mesh frame rate (synthetic, one laptop) | ≈60 fps at 1,000 nodes; occasional frames up to ~0.3 s, accepted by owner | `docs/known-limitations.md` V3 |
| Retrieval at 1K / 10K / 100K | **Not measured**; only keyword matching exists | `docs/known-limitations.md` V1/V2 |
| Monthly infrastructure cost | Not measured; target zero paid hosting for the pilot, unverified on free quotas | `docs/archive/02-architecture.md` §8 |

### Benchmark methodology (what the numbers do and do not mean)

| Question a judge would ask | Honest answer |
|---|---|
| Workload? | Synthetic/demo workspace (6 sessions in the owner's workspace after the 4 Dec live runs), not a million-record dataset. The earlier T3 run used 148 acceptance requests with synthetic data. |
| Concurrent users? | Not simulated. The live checks were sequential client scripts, not a load test; the 15-concurrent-user target remains unverified. |
| Requests measured? | T3 acceptance: 148 requests, median 0.20 s, p95 0.32 s, max 1.14 s. Final 84/84 run: median 0.28 s, max 0.88 s; its request count is not recorded in `docs/archive/progress-history.md`. |
| LLM included? | No. Ask is keyword matching; conflict decisions, history, evidence, replay and Forget are deterministic. Agent reasoning happens in the user's own agent, outside the measured API path. BYOK inference is planned, not part of these figures. |
| Infrastructure? | One Render free web service (Docker, roughly 0.1 CPU) plus one Supabase free project (PostgreSQL and Auth); every web request rechecks the auth server. Cold-start time was not measured. |
| Scaling limit? | One process only: sign-in flows and web sessions live in memory, and each request loads the whole workspace; 1K/10K/100K benchmarks do not exist. |
| Observability? | `getHealth`, `getReadiness`, `audit_event`, submission receipts and CI checks exist; no production alerting or metrics dashboard was demonstrated. Rate limiting is planned, not implemented. |

## Planned items and where they attach

| Planned capability | Intended location |
|---|---|
| 2D structured knowledge map | Website (currently a Coming Soon page) |
| Remote Streamable HTTP MCP endpoint, web connectors | FastAPI / agent context surface |
| BYOK worker, Vault key custody, provider adapters | FastAPI + execution layer |
| Google OAuth | Auth service / Supabase |
| pgvector, embeddings, semantic re-ranking | Postgres/data architecture |
| Org workspaces, roles, invitations, sharing | Scoped data-access layer |
| Rate limiting, GitHub Releases packaging, automated retention, replay harness | API / deployment / engine respectively |
