# 04 — Runtime sequences (write and read)

These are the implemented paths, named from the actual code. They are the two journeys behind the slide's WRITE and READ rows.

## Flow A — memory ingestion (WRITE)

```mermaid
sequenceDiagram
  participant AG as Claude Code / Codex (agent harness)
  participant BR as CLI + local stdio MCP bridge
  participant API as FastAPI routes + service
  participant EN as In-process Engine
  participant DB as Supabase Postgres (RLS)

  AG->>BR: submit claim + excerpt (MCP tool call / stdio)
  BR->>API: HTTPS with that agent connection's own sign-in session
  API->>API: verify token/session, resolve workspace + project, notice
  API->>EN: validated memory input (Python call)
  EN->>EN: screen injection/secrets, verify excerpt exists, normalize
  EN->>DB: scoped SQL: relevant existing claims + evidence
  EN->>EN: detect conflict; trust, confidence, valid/known time
  EN-->>API: ChangeSet (dry run) + reason codes
  API->>DB: one atomic transaction: event, claims, relations, receipt, audit
  DB-->>API: committed revision
  API-->>BR: receipt + status (JSON)
  BR-->>AG: accepted / quarantined / disputed + evidence ID
```

Dedup and concurrency: HMAC idempotency keys and receipt replay (`ebrain/api/service.py:117-143`); writes run in one transaction under an exclusive workspace lock, with per-workspace event ordering.

## Flow B — memory retrieval (READ)

```mermaid
sequenceDiagram
  participant AG as Claude Code / Codex (agent harness)
  participant BR as CLI + local stdio MCP bridge
  participant API as FastAPI routes + service
  participant EN as In-process Engine
  participant DB as Supabase Postgres (RLS)
  participant W as Website Knowledge Map

  AG->>BR: get_context / ask / get_evidence (MCP / stdio)
  BR->>API: HTTPS scoped memory request (JSON)
  API->>API: validate scope from credential, never from client IDs
  API->>DB: scoped SQL transaction (RLS context set)
  EN->>EN: keyword match + aliases, valid-at/known-at clocks, status policy
  EN->>EN: rank, bound context, attach evidence IDs
  API-->>BR: labelled context + evidence references (JSON)
  BR-->>AG: answer inputs for the agent's own reasoning
  AG->>API: get_evidence snapshot id
  W->>API: fetch snapshot with viewer token; re-check grants
  API-->>W: records or Unavailable (no counts, no hints)
```

There are no background jobs: a submission is processed when it is received. Quarantined, Disputed and Needs-review records are never returned as Accepted (`docs/archive/02-architecture.md` §7).

## Where the local MCP bridge changes the economics

The agent harness calls tools over **stdio on the user's machine**. E-BRAIN does not run or pay for inference that maintains memory: the user's agents already sitting in the codebase do the reading and reasoning. BYOK (the user's own key) is an optional, still-planned path; BYOI through the local bridge is the verified default.

Verified 4 Dec 2026 (`docs/evidence/t4-agent-continuity.md`): Claude Code saved two decisions; a fresh Codex session recalled them with status, confidence and evidence links; Codex saved a change; a fresh Claude Code session returned the new value, the old value as HISTORICAL, and Codex's quotes. Both directions passed. The interactive panels were not tried — those runs used headless command-line agents.

## Failure behaviour

| Scenario | Handling in this implementation |
|---|---|
| Same memory submitted twice | HMAC idempotency key + `submission_receipt` replay |
| Two agents update one memory | Exclusive workspace lock per write; per-workspace event ordering |
| Database unavailable | The request fails and nothing is partly written; the same call can be repeated |
| Crash during update | One transaction: no partial commit |
| Malicious evidence | Screening before inference, excerpt must exist, trust-based evaluation, quarantined outcome |
| Unauthorized evidence request | Scope check before snapshot; opaque ID; Unavailable with no counts or hints |
| Model unavailable | The server runs no model: Ask, history, evidence, conflict rules and Forget are deterministic |
| Incorrect memory replaced correct one | Historical intervals, retraction events, correction reason codes (a replay harness is planned) |
| Derived state inconsistent | Status, staleness and overrides are computed at query time from stored records |
