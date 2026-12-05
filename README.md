# E-BRAIN (MemoryMesh)

A private memory shared between coding agents. An agent (or a person) submits what happened, with the exact
quote behind it. A deterministic engine decides what is accepted, keeps history, shows conflicts instead of
guessing, and can forget. Claude Code and Codex read and write the same memory through a local MCP server.

- **Live pilot:** https://ebrain-uplb.onrender.com (sign in with GitHub; the free server sleeps when idle)
- **State and open risks:** [PROGRESS.md](PROGRESS.md)
- **Try it:** [first ten minutes](docs/onboarding.md) · [two demonstrations](docs/demo-guide.md)
- **React release:** [mentor guide](docs/mentor-guide.md) · [platform verification](docs/compatibility.md) · [release checklist](docs/frontend-migration/release-checklist.md)

## What it does

| Capability | How |
|---|---|
| Cross-agent memory | MCP tools `get_context`, `ask`, `get_evidence`, `submit`, `restore_history`, `save_history` |
| Conflict decisions | Accept, Replace, Modify, Coexist, Corroborate, Reject, Quarantine, Dispute (rule set `mvp-1`) |
| Temporal reasoning | "Valid at" (the world) and "known at" (what E-BRAIN had recorded) |
| Self-healing | A declared dependent is flagged *Needs review* when what it relies on changes |
| Provenance | Every memory keeps its exact quotes, sources and versions |
| Forget | Removes content and refuses to store it again |
| 3D Memory Mesh | Stored records only, grouped by source, with keyword Find and evidence |

The website's **Add Memory** and **Ask Memory** are locked ("Coming soon") for now: both are done through a
connected agent. The server API for them is unchanged.

## Architecture

```text
Claude Code / Codex ── stdio ── ebrain/mcp ── HTTPS ──┐
                                (ebrain/cli: sign-in, install)
Browser ── HTTPS ── React (served by FastAPI) ─────────┤
                                                      ▼
                    ebrain/api (FastAPI) ── ebrain/engine (pure rules)
                          │                      ebrain/contracts (shared types)
                    ebrain/db ── PostgreSQL (row-level security)     Supabase Auth (GitHub)
```

One process serves the website, sign-in and API: `uvicorn ebrain.server:app`. Details:
[architecture](docs/architecture/README.md) · [repository structure](docs/repository-structure.md).

The release image serves Streamlit at `/` and React at `/new/` by default. `EBRAIN_UI=react` serves React at `/`.
React sign-in survives a reload. A server restart, sleep or redeploy signs people out. The first visit after idle
can take about a minute. The [release record](PROGRESS.md) shows which version is live.

## Quick start for a developer

Python **3.12**, Node **24.23.0** for React and Docker for PostgreSQL tests.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps -e .
docker run -d --name ebrain-test-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55471:5432 postgres:17-alpine
$env:EBRAIN_TEST_DB_URL = "postgresql://postgres@127.0.0.1:55471/postgres"
cd frontend
npm ci
npm run build
npm run build:harness
cd ..
python -m playwright install chromium
pytest
```

macOS or Linux, running the server, browser tests, Docker and checks: [development guide](docs/development.md).

## Documents

| Document | For |
|---|---|
| [docs/development.md](docs/development.md) | Set up, test, run, change dependencies |
| [deploy/README.md](deploy/README.md) | Hosting, database, release and rollback |
| [docs/api-and-mcp.md](docs/api-and-mcp.md) | HTTP API, MCP tools, command line |
| [docs/reviewer-notes.md](docs/reviewer-notes.md) | What to try as a reviewer |
| [docs/testing-manual.md](docs/testing-manual.md) | Manual acceptance tests |
| [docs/known-limitations.md](docs/known-limitations.md) | Security, retention and memory limits; roadmap |
| [docs/archive/](docs/archive/README.md) | Earlier design, decisions and history (not current) |

## Pilot terms

The pilot ends 26 Dec 2026, 08:00 IST; its data is deleted on 9 Jan 2027, 08:00 IST (a manual step). Do not store
secrets or other people's personal data. No licence file is included: all rights reserved by the owner.
