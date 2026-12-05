# 01 — Master architecture (supporting note)

The presentation artefact is `ebrain_architecture.pptx`: one editable 16:9 slide, HLD on white (top 40%), LLD on black (bottom 60%). This note explains the decisions the slide cannot show without becoming unreadable.

## C4 abstraction decisions

| C4 level | How E-BRAIN maps to it |
|---|---|
| Level 1 — context | Developer or reviewer (each signs in and gets a private Personal workspace; there is no separate reviewer role), Claude Code / Codex agent harness, Claude Web / ChatGPT Web (planned), GitHub, Supabase, Render, user BYOK provider (planned) |
| Level 2 — containers | Website (Streamlit), FastAPI backend, CLI + local stdio MCP bridge, Supabase Auth, Supabase Postgres. **The memory engine is not a container** — it is an in-process Python library inside FastAPI (`ebrain/engine/engine.py:16-46`). |
| Level 2 — deployment | Render (public HTTPS, one ASGI process: website + sign-in + installer + `/api`), with the CLI and agent harness on the user's machine. Deployment boundaries are not external systems. |
| Level 3 — components | Grouped by owning container on the slide: memory engine components, website modules, API/service modules, CLI/bridge modules, data model concepts. The slide states it is a coordinated set of component views, not one canonical L3 diagram. |
| Level 4 — code | Deliberately excluded from the slide. Function names that matter (`submit()`, `rules mvp-1`, `intervals`, `commit.finalize`, `query.memories_at`, `forget`) appear only where they explain a capability. |

## Why this stack (trade-offs, not a feature list)

| Choice | Architectural reason | Cost accepted |
|---|---|---|
| Streamlit | Fastest way to ship 10 reviewable pages with honest state rendering in an MVP | Session in memory; a page reload signs the user out; custom 3D component needed for the Mesh |
| FastAPI | Typed contracts, request validation, one ASGI process shared by website, sign-in, installer and API | Single process means the in-process worker shares the API's fate; Render free sleeps |
| PostgreSQL via Supabase | Transactions, 16 relational tables, forced RLS, one ordered event stream per workspace | Free-plan quotas; backups/restore unverified; no pgvector on this build |
| MCP (stdio bridge first) | Standard tool interface for agents already present in the user's codebase; no hosted inference purchased by E-BRAIN | Remote MCP endpoint and web connectors are planned, not shipped; stdio needs local install |
| Modular monolith | Low operational overhead, atomic commits across events/projections, one place to enforce authorization | No independent scaling of ingestion vs retrieval; no microservice isolation |
| Deterministic rule set `mvp-1` | Reproducible, explainable conflict decisions; replay without inference | Values compared as text; agreement needs independent evidence; rules versioned, not learned |
| Event log + derived projections | Authoritative history, surgical Forget, historical reconstruction, efficient current view | Projections computed at query time (`ebrain/engine/query.py`), not a stored table; replay harness still planned |

## The differentiator in one sentence

Other memory products commonly **buy an API key to run inference that maintains memory**. E-BRAIN instead runs a local MCP bridge on the user's machine and lets **the coding agents the user already uses** (Claude Code, Codex) call `get_context`, `ask`, `get_evidence`, `submit`, `restore_history` and `save_history`. E-BRAIN owns the deterministic decision layer, not the model. BYOK is an optional, still-planned execution source; no key is supplied by the platform.

Evidence: `ebrain/mcp/server.py:133-204` (stdio tools), `ebrain/cli/instructions.py`, `docs/evidence/t4-agent-continuity.md` (real bidirectional agent continuity), `docs/archive/scr/SCR-008-adaptive-intelligence-execution.md` (BYOK/BYOI design; not implemented).

## Honest status summary

- **Working:** GitHub sign-in, tenant isolation, persistent memory/sessions, five conflict decisions, dispute/quarantine, confidence, provenance, temporal history, self-healing, Ask, Evidence on Demand, Forget, the web pages (Add Memory and Ask Memory are locked in the menu), 3D Mesh V2, stdio MCP bridge, one-command connect, public HTTPS deployment.
- **Planned/co-located on the slide:** 2D map (Website), remote MCP + BYOK worker (FastAPI), pgvector (data layer), Google OAuth + BYOK provider (auth/execution), web connectors (agent context), replay harness (engine).
- **Not verified:** rollback, cold start, Mesh server memory, second-person one-command sign-in, macOS/non-Chromium/mobile/screen readers, retention deletion.

Full inventory: `architecture_evidence.md`. Deep dives: `02`–`05` in this directory.
