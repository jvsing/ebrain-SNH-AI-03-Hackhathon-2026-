<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/ebrain-logo-dark.png">
  <img src="docs/assets/ebrain-logo-light.png" alt="E-BRAIN" width="320">
</picture>

### One memory for every AI coding agent.

Evidence-backed, conflict-aware memory that Claude Code and Codex read and write through the same private workspace.

![Release](https://img.shields.io/badge/release-MVP%201-111111?style=flat-square)
![Stage](https://img.shields.io/badge/stage-private%20pilot-555555?style=flat-square)
![Python](https://img.shields.io/badge/python-3.12-777777?style=flat-square)
![Node](https://img.shields.io/badge/node-24.23-777777?style=flat-square)
![Licence](https://img.shields.io/badge/licence-all%20rights%20reserved-999999?style=flat-square)

**[Live product](https://ebrain-uplb.onrender.com)** · [How it works](#how-e-brain-works) · [Architecture](#system-architecture) · [Features](#current-features) · [Get started](#get-started) · [Develop](#developer-onboarding) · [Roadmap](#roadmap) · [Contribute](#engineering-workflow)

</div>

---

## Context

Every AI coding session starts from zero. A decision made on Monday in one agent is unknown to a different agent on
Tuesday, and to the same agent in a new chat. People paste the same background again and again, and when the
background is stale the agent follows it with confidence. Memory features that do exist usually keep a pile of
notes: they cannot say where a statement came from, they quietly overwrite a fact that changed, and they cannot
forget on request. Many also depend on a paid model call that decides what to keep.

## What E-BRAIN is

E-BRAIN is a private memory layer for people who work with AI coding agents. An agent saves what happened together
with the exact quote that proves it. E-BRAIN decides what becomes knowledge, keeps the history, shows conflicts
instead of hiding them, and forgets when asked. Claude Code and Codex use the same memory through a local MCP
server, and a website lets a person inspect it.

## Why it is needed

- **Continuity across agents and sessions.** What one agent learned is available to the next, with its source.
- **Trust.** Every memory keeps its quotes, sources and versions. Nothing is accepted without evidence.
- **Honesty about change.** A new value that disagrees with an old one becomes a replacement, a refinement or a
  visible dispute, never a silent overwrite.
- **Control.** A person can open the evidence behind any answer and permanently forget it.

## How E-BRAIN works

1. **Connect.** One command links Claude Code and Codex to your workspace. Each agent signs in with its own session.
2. **Save with evidence.** An agent submits a claim and the exact excerpt that supports it.
3. **Decide by rules.** A deterministic engine (rule set `mvp-1`) screens the input, compares it with what is known and
   records a decision: accept, replace, modify, coexist, corroborate, reject, quarantine or dispute. Its reasons are
   written in plain words. No model call is needed to maintain the memory.
4. **Recall and inspect.** Any agent asks, and gets answers with status, confidence and an evidence link. The
   website shows the same records as a 3D Memory Mesh, a conflict list and the quotes behind each memory.

## Product demonstration

The guided walkthrough with two invented demonstration datasets is in the [demo guide](docs/demo-guide.md), and the
[first ten minutes](docs/onboarding.md) show the real flow. A recorded video demonstration is not part of this
repository yet.

| Sign in | Home |
|---|---|
| ![Sign-in page](docs/assets/screenshots/01-sign-in.png) | ![Home](docs/assets/screenshots/04-home.png) |

*Screenshots come from a local build with a stand-in sign-in provider and synthetic records.*

## System architecture

The diagrams follow the [C4 model](https://c4model.com) for structure (context, containers, components) and UML
notation for behaviour (sequence, entity relationship). They are written as [Mermaid](https://mermaid.js.org) so that
GitHub renders them and they can be edited as text. The sources are in
[docs/architecture/diagrams/](docs/architecture/diagrams/) and are checked against this page by a test.

**Legend.** Solid border: implemented and verified. Dotted grey fill: implemented, with an unverified part (the
Streamlit path is the rollback target and the rollback was never rehearsed). Dashed grey: planned, not built.

### High-level design

<!-- diagram: hld -->
```mermaid
flowchart TB
  person(["Person: developer or reviewer"])

  subgraph local["User's computer"]
    agents["Coding agents<br/>Claude Code, Codex"]
    bridge["ebrain command line<br/>and local MCP bridge"]
  end

  browser["Web browser"]

  subgraph service["E-BRAIN service: one process on Render"]
    react["React website<br/>/new/ today, / after gate G6"]
    streamlit["Streamlit website<br/>/ by default, rollback path"]
    installer["Installer and client download"]
    api["HTTP API /api/v1<br/>FastAPI"]
    engine["Memory engine<br/>rule set mvp-1, in-process library"]
  end

  subgraph supabase["Supabase"]
    auth["Supabase Auth"]
    db[("PostgreSQL<br/>row-level security")]
  end

  github["GitHub<br/>identity provider"]

  webassist["Claude Web, ChatGPT Web<br/>remote MCP connectors"]
  org["Organization workspaces"]
  vector["Semantic vector search"]

  person --> agents
  person --> browser
  agents -- "MCP over stdio" --> bridge
  bridge -- "HTTPS" --> api
  browser -- "HTTPS" --> react
  browser -- "HTTPS" --> streamlit
  browser -. "one command" .-> installer
  react -- "HTTPS" --> api
  streamlit -- "in process" --> api
  api -- "Python call" --> engine
  api -- "scoped SQL" --> db
  api -- "live session check" --> auth
  auth -- "OAuth" --> github

  webassist -.-> api
  org -.-> db
  vector -.-> db

  classDef implemented fill:#ffffff,stroke:#111111,color:#111111,stroke-width:1.5px
  classDef unverified fill:#f2f2f2,stroke:#555555,color:#111111,stroke-dasharray:2 3,stroke-width:1.5px
  classDef planned fill:#ffffff,stroke:#8a8a8a,color:#666666,stroke-dasharray:6 4
  classDef actor fill:#111111,stroke:#111111,color:#ffffff
  class person actor
  class agents,bridge,browser,react,installer,api,engine,auth,db,github implemented
  class streamlit unverified
  class webassist,org,vector planned
```

### Low-level design

<!-- diagram: lld-components -->
```mermaid
flowchart TB
  subgraph clients["Clients"]
    direction LR
    mcp["ebrain/mcp<br/>get_context, ask, get_evidence,<br/>submit, restore_history, save_history"]
    cli["ebrain/cli<br/>connect, login, capture, hook,<br/>history, loopback sign-in"]
    spa["frontend (React)<br/>Home, Mesh, Activity, Connect"]
  end

  subgraph svc["ebrain service: uvicorn ebrain.server:app"]
    direction TB
    server["server.py<br/>security headers, routes,<br/>UI mode switch"]
    subgraph apilayer["ebrain/api"]
      direction LR
      routes["app.py<br/>operations of the OpenAPI contract"]
      guard["errors.py<br/>problem responses, request guard"]
      service["service.py<br/>submit, retrieve, evidence, Forget"]
      present["present.py, mesh.py<br/>views, graph payload"]
    end
    subgraph authlayer["ebrain/auth"]
      direction LR
      live["supabase.py<br/>live session check, one GitHub identity"]
      pkce["browser.py, web_session.py<br/>single-use PKCE, opaque sessions"]
    end
    subgraph enginelayer["ebrain/engine: pure, deterministic"]
      direction LR
      submit["submit.py<br/>validate, screen, resolve"]
      screening["screening.py, evidence.py<br/>secrets, injection, trust, independence"]
      rules["rules.py, identity.py, normalize.py<br/>rule set mvp-1, subjects, scopes"]
      project["projection.py, intervals.py<br/>valid time, known time"]
      commit["commit.py, apply.py<br/>relations, self-healing, events"]
      query["query.py<br/>keyword ranking, evidence"]
      forget["forget.py, exclusions.py<br/>purge, keyed fingerprints"]
    end
    subgraph datalayer["ebrain/db"]
      direction LR
      access["access.py<br/>restricted role, per-request scope"]
      store["store.py<br/>persist change sets under workspace lock"]
    end
  end

  subgraph pg["Supabase PostgreSQL, schema ebrain"]
    direction LR
    tables[("17 tables<br/>forced row-level security")]
  end

  authsrv["Supabase Auth<br/>GitHub"]

  mcp --> cli
  cli -- "HTTPS, per-agent session" --> server
  spa -- "HTTPS, browser session" --> server
  server --> routes
  routes --> guard
  routes --> live
  routes --> pkce
  routes --> service
  routes --> present
  live --> authsrv
  service --> submit
  service --> query
  service --> forget
  submit --> screening
  submit --> rules
  submit --> project
  submit --> commit
  service --> access
  access --> store
  store --> tables

  classDef implemented fill:#ffffff,stroke:#111111,color:#111111,stroke-width:1.5px
  classDef external fill:#f2f2f2,stroke:#555555,color:#111111
  class mcp,cli,spa,server,routes,guard,service,present,live,pkce,submit,screening,rules,project,commit,query,forget,access,store,tables implemented
  class authsrv external
```

More low-level views: [write pipeline](docs/architecture/diagrams/README.md#write-path), [conflict decisions](docs/architecture/diagrams/README.md#conflict-decisions),
[read path and evidence](docs/architecture/diagrams/README.md#read-path-and-evidence), [sign-in and isolation](docs/architecture/diagrams/README.md#sign-in-and-isolation),
[data model](docs/architecture/diagrams/README.md#data-model). Written decisions and trade-offs:
[architecture notes](docs/architecture/README.md) and [ADRs](docs/adr/).

## Current features

Status is taken from tests and recorded runs, not from intent. **Verified** means a recorded run exists in the
[release evidence](docs/frontend-migration/release-evidence.md), [PROGRESS.md](PROGRESS.md) or the
[agent transcripts](docs/evidence/t4-agent-continuity.md).

| Feature | What it does | Why it matters | Status |
|---|---|---|---|
| Cross-agent memory | Claude Code and Codex use six MCP tools (`get_context`, `ask`, `get_evidence`, `submit`, `restore_history`, `save_history`) | One agent's decision reaches the next | Verified with real agents on the live service; macOS not verified |
| Deterministic decisions | Rule set `mvp-1` decides accept, replace, modify, coexist, corroborate, reject, quarantine or dispute | Reproducible, explainable memory without a paid model call | Verified by engine tests and live acceptance (84 of 84 checks on 6 Dec 2026) |
| Evidence and provenance | Each memory keeps its exact quotes, sources and versions; answers carry an evidence link | You can check why E-BRAIN believes something | Verified |
| Valid and known time | Ask what was true at a date, and what E-BRAIN knew then | Decisions can be audited later | Verified by engine tests |
| Self-healing | A declared dependent is flagged *Needs review* when what it relies on changes | Stale knowledge is surfaced | Works only for dependencies an agent declares ([limit M4](docs/known-limitations.md)) |
| Forget | Removes content and refuses to store it again | Real deletion on request | Verified on the live service |
| Tenant isolation | One private workspace per account, enforced by row-level security | Other users cannot read your memory | Verified live (26 of 26 checks); two known gaps, [F1 and F2](docs/known-limitations.md) |
| 3D Memory Mesh | Stored records as clusters, with keyword Find and an evidence view | See what is known and how it connects | Verified by tests against stored records; keyword search only |
| Conflict views | Disputed, quarantined and needs-review memories with both values and quotes | Conflicts are shown, never hidden | Verified by tests; owner-reported manual checks passed |
| One-command connect | `connect.ps1` or `connect.sh` installs the client and registers both agents | A first-time user connects in minutes | Windows verified; Linux partly; macOS not verified |
| Session capture and restore | Opt-in capture for Claude Code; approved restore of earlier sessions | Existing history becomes evidence | Claude Code only; Codex capture not built |
| React website | Sign-in, Home, Mesh, Activity, Connect | Current interface | Serves at `/new/`; production still serves Streamlit at `/` until release gate G6 |

**Not available yet:** Add Memory and Ask Memory on the website (locked as "Coming soon"; both work through a
connected agent), export, Google sign-in, web assistants. See the [roadmap](#roadmap).

## Get started

For a person who has never used E-BRAIN. You need a GitHub account and Claude Code or Codex.
The first visit after a quiet period can take up to a minute because the free server sleeps. This part describes the
[first ten minutes](docs/onboarding.md) in short form.

| Step | What | Why | How |
|---|---|---|---|
| Step 1 | Sign in | Your memory is private to your account | Open the [live product](https://ebrain-uplb.onrender.com), choose **Sign in with GitHub**, then read and acknowledge the pilot notice |
| Step 2 | Open Connect | It gives you the one command for your computer | Choose **Connect**, then **Start fresh from today** (or restore earlier sessions) |
| Step 3 | Run the command | It installs the client and links Claude Code and Codex, each with its own sign-in | Paste the command into a normal PowerShell window (not "as administrator") or a terminal, type `yes` at the notice, sign in with GitHub when the browser opens, and restart your agents |
| Step 4 | Save and recall | Connecting creates no memory by itself | Tell one agent to save a decision with the E-BRAIN `submit` tool, quoting your words. In another agent ask what was decided and for the evidence link. Then open **Mesh** on the website |

| Sign-in notice | Connect |
|---|---|
| ![Pilot notice](docs/assets/screenshots/02-pilot-notice.png) | ![Connect](docs/assets/screenshots/03-connect.png) |

| Conflicts | Evidence |
|---|---|
| ![A disputed memory with both values and quotes](docs/assets/screenshots/06-conflict.png) | ![The evidence behind a memory](docs/assets/screenshots/07-evidence.png) |

If an agent says nothing is stored, that is normal for a new workspace: use `get_context` without a project to see
everything accepted. If it says the stored session cannot be read, follow the recovery steps in
[onboarding](docs/onboarding.md#if-an-agent-says-the-stored-session-cannot-be-read). The sign-in itself needs a real
GitHub account, so it was not exercised by automation (see [security](#security-and-privacy)); the steps after it
were run with synthetic data in the acceptance runs above.

## Developer onboarding

| Area | Choice |
|---|---|
| Backend | Python 3.12, FastAPI and Starlette, one ASGI process (`uvicorn ebrain.server:app`) |
| Memory engine | Pure Python library in `ebrain/engine/`, no database or network code |
| Data | PostgreSQL 17 (Supabase) with forced row-level security, Alembic migrations |
| Auth | Supabase Auth with GitHub; browser-bound single-use PKCE |
| Agents | MCP over stdio (`ebrain/mcp/`), command line in `ebrain/cli/` |
| Frontend | React 19, TypeScript, Vite, TanStack Query; legacy Streamlit kept for rollback |
| Quality | pytest and Playwright, Vitest, Ruff, mypy (strict), gitleaks |
| Delivery | Docker, GitHub Actions, Render |

**Prerequisites:** Python 3.12, Node.js 24.23.0 (`frontend/.nvmrc`), Docker (for the database tests and the image), Git.

```powershell
git clone https://github.com/jvsing/ebrain.git
cd ebrain
git switch develop

py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps -e .
python -m playwright install chromium

docker run -d --name ebrain-test-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55471:5432 postgres:17-alpine
$env:EBRAIN_TEST_DB_URL = "postgresql://postgres@127.0.0.1:55471/postgres"   # a disposable local server only

cd frontend
npm ci
npm run build
npm run build:harness
cd ..

pytest
```

macOS and Linux use `python3.12 -m venv .venv` and `. .venv/bin/activate`; the rest is the same. Without
`EBRAIN_TEST_DB_URL` the database tests are skipped, not passed.

| Task | Command |
|---|---|
| Checks CI runs | `ruff check ebrain scripts tests` · `ruff format --check ebrain scripts tests` · `mypy` · `python scripts/export_contract.py --check` |
| Run locally with a stand-in sign-in | `python scripts/dev_server.py` in one terminal, `npm run dev` in `frontend/` in another, then open `http://127.0.0.1:5173` |
| Server without configuration | `uvicorn ebrain.server:app --port 8000 --no-access-log` (health at `/api/health`; sign-in unavailable) |
| Database and migrations | Migrations are in `ebrain/db/migrations/versions/`, applied to the disposable database by the tests. Hosted: `python scripts/render_sql.py 0001:0002` |
| Local acceptance | `python tests/local/live_acceptance.py --local` |

Never put secrets in the repository. Copy [.env.example](.env.example) to `%USERPROFILE%\.ebrain\ebrain.env`, outside the
repository and outside synchronized folders. **Never drive the GitHub sign-in with browser automation**: GitHub
restricted an account after one attempt. Signed-in pages are tested with a stand-in provider.

**Where things are:** [repository structure](docs/repository-structure.md) · [development guide](docs/development.md) ·
[API contract](docs/contracts/openapi-mvp.yaml) and [API and MCP guide](docs/api-and-mcp.md) ·
[architecture](docs/architecture/README.md) · [deployment and rollback](deploy/README.md).

**Deployment.** Render builds the Docker image from `main` after CI passes (`render.yaml`). A merge that must not
deploy carries `[skip render]` in its subject. Production changes also need the owner's approval
([release manual](docs/frontend-migration/owner-release-manual.md)).

**Troubleshooting.**

| Symptom | Likely cause and fix |
|---|---|
| Database tests are skipped | `EBRAIN_TEST_DB_URL` is not set; set it to the disposable local server above |
| The test run refuses the database | The URL must be a loopback PostgreSQL server; never point it at a real database |
| Browser tests fail to start | Run `npm run build` and `npm run build:harness`, then `python -m playwright install chromium` |
| `pip` refuses a package | Install from the lock files with `--require-hashes`; do not edit them by hand (`scripts/lock.py`) |
| An agent reports "Access is denied" for its session | Windows stored-session file; `ebrain logout` then `login` ([onboarding](docs/onboarding.md)) |

## Engineering workflow

Work moves through three permanent branches, each checked by CI before the next.

```text
feature or fix branch  →  develop  →  staging  →  main  →  production
```

| Rule | Standard |
|---|---|
| Branches | `develop` (active work), `staging` (pre-production validation), `main` (stable). Merge with a merge commit; never force-push |
| Pull request title | `<type>(<scope>): [MVP <number>] <description>`, for example `feat(memory): [MVP 1] Add memory search` |
| Types | `feat` `fix` `docs` `refactor` `test` `perf` `ci` `build` `chore` `security` `style` |
| Commit message | `<type>(<scope>): <description>` |
| Feature branch | `<type>/<short-description>`, for example `feat/memory-search`, `fix/authentication` |
| Description | The nine-section [template](.github/pull_request_template.md): Purpose, What, Why, How, Changes Introduced, Testing & Validation, Impact, Dependencies, Status |
| Labels | One change type, the affected areas, and `mvp-1`, `mvp-2` or `mvp-3` |
| Ownership and review | Owner-led pull requests are assigned to `jvsing`; the owner reviews every pull request and approves promotions into `main` |
| CI | `checks`, `frontend`, `image`, `secrets` and `pr-standards` must pass |

Most of this is enforced by the `pr-standards` workflow. Details: [CONTRIBUTING.md](CONTRIBUTING.md). The full
chronological record of the 28 MVP 1 pull requests is the [development history](docs/development-history.md).

## Roadmap

| Stage | Scope | State |
|---|---|---|
| **MVP 1: current release** | Everything in [Current features](#current-features): the engine, evidence, Forget, isolation, MCP for Claude Code and Codex, the 3D Mesh, conflict views, one-command connect, opt-in capture, and the React website | **Complete in code and verified through release gate G4.** Gates G5 to G8 (second-person onboarding, switching `/` to React, rollback rehearsal, handover) are open and need the owner's approval |
| **MVP 2: expansion** | **Organization Space** (shared team memory with roles, invitations and publishing). Hardening of security and retention (revoke sessions on unban, delete data with the account, automated retention, rate limiting). Memory quality (a scope argument on the agents' `ask`, agents that declare dependencies, use of the full-text index). Codex session capture | Organization Space: **coming soon, designed, awaiting the owner's approval** ([design](docs/frontend-migration/organization-model.md)). The others: proposed in the [limitations roadmap](docs/known-limitations.md), none started |
| **MVP 3: future evolution** | The features the product lists as "Coming soon": Google sign-in, bring your own key, background AI processing, repository attachment, advanced import and export, automatic synchronization, Claude Web and ChatGPT Web, a connection list, advanced knowledge organization, a 2D Knowledge Map, semantic vector search, advanced backup and restore | Planned, not started |

The repository lists the MVP 3 items as "Coming soon" but assigns no release to them, so the split above is a planning
proposal and not a commitment. Nothing in MVP 2 or MVP 3 exists in the current release.

## Security and privacy

- Each account has one private workspace. Row-level security is enforced on every table, requests run on a restricted
  database role that cannot bypass it, and scope comes from the verified session, never from the request.
- Secrets and prompt-injection patterns are screened out of submissions. Screening matches known patterns and can miss
  sensitive material. Do not store secrets or other people's personal data.
- Forget removes content and refuses to store the same sentences again.
- Dependencies are locked with hashes. gitleaks scans the full history in CI (last full scan on 6 Dec 2026: no leaks).
- The pilot has no rate limiting. The pilot ends 26 Dec 2026, 08:00 IST; its data is deleted on 9 Jan 2027, 08:00 IST (a
  manual step).

Report a security concern to the owner privately. Do not open a public issue with details.

## Known limitations

The complete list with mitigations is in [docs/known-limitations.md](docs/known-limitations.md). The ones to know first:

- Unbanning an account restores its earlier sessions (F1). Deleting a sign-in account keeps its E-BRAIN data (F2).
- Retrieval is keyword matching, so a question that shares no word with a memory finds nothing.
- The engine compares values as text; the same fact worded differently can be recorded as a dispute.
- A server sleep, restart or redeploy ends the web session. One server process; performance beyond demonstration size is unmeasured.
- Production rollback, macOS, other browser engines, phones and screen readers are not verified.

## Documentation index

| Document | For |
|---|---|
| [docs/onboarding.md](docs/onboarding.md) | First ten minutes for a new user |
| [docs/demo-guide.md](docs/demo-guide.md) | Two guided demonstrations |
| [docs/development.md](docs/development.md) | Set up, test, run, change dependencies |
| [docs/repository-structure.md](docs/repository-structure.md) | Folders and ownership |
| [docs/api-and-mcp.md](docs/api-and-mcp.md) | HTTP API, MCP tools, command line |
| [docs/architecture/](docs/architecture/README.md) | Architecture notes and [diagrams](docs/architecture/diagrams/README.md) |
| [deploy/README.md](deploy/README.md) | Hosting, database, release and rollback |
| [docs/testing-manual.md](docs/testing-manual.md) | Manual acceptance tests |
| [docs/development-history.md](docs/development-history.md) | Every MVP 1 pull request in order |
| [PROGRESS.md](PROGRESS.md) | Current state and open risks |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branches, naming, review and CI |

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. New work goes to `develop` through a pull request that follows the
title, branch and description rules above.

## Licence

No open-source licence is granted. All rights are reserved by the owner. The bundled third-party packages keep their
own licences (see the third-party notices in the application).

## Author and acknowledgements

Built and owned by [@jvsing](https://github.com/jvsing). Developed with AI coding agents (Claude Code and Codex) under the
owner's direction. Built on FastAPI, React, PostgreSQL, Supabase, the Model Context Protocol and Render.
