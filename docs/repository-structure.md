# Repository structure

```text
frontend/              React with lazy routes, browser session gates and generated API types
  src/features/       pages, including a shadow-root host for the existing Mesh scripts
ebrain/                 the application (one Python package)
  web/                  Streamlit rollback website and shared Mesh sources
    streamlit_app.py      entry: notice, sign-in, session check
    ui/                   one module per page; shared pieces in common.py
    mesh/                 3D Memory Mesh component (Python + frontend/*.js, *.css)
    client.py             the website's HTTP client of the API
    logic.py              page logic without Streamlit
    installer.py          public connect scripts and package download
    cli_package.py        builds the downloadable wheel from a listed set of files
  api/                  BACKEND: FastAPI routes (app.py), orchestration (service.py), presentation
  engine/               CORE: pure memory rules; no database, web or network code
  db/                   DATABASE: scoped access, persistence, migrations/
  auth/                 Supabase client, PKCE flows and React process-local sessions
  contracts/            SHARED CONTRACTS: submission, views, graph, vocabulary, API shape
  mcp/                  MCP SERVER that agents start (stdio)
  cli/                  CLI AND INSTALLATION: sign-in, connect, capture, restore, credential storage
  server.py, spa.py     ASGI entry, UI switch, React assets, sign-in, installer and /api
  setup_info.py        shared installer commands and prompts
  runtime.py settings.py  shared objects and environment configuration
tests/                  engine/ api/ web/ mesh/ cli/ and root tests; ui/ covers built React with Playwright
scripts/                contract export, dependency lock, hosting checks, demo fallback, mesh benchmark
deploy/                 hosting guide
docs/                   current documentation; contracts/, demos/, architecture/, adr/, evidence/, archive/
Dockerfile render.yaml  deployment
.github/workflows/      checks that must pass before Render deploys
```

## Dependency rules

| Package | May import | Must not import |
|---|---|---|
| `contracts` | nothing else of this project | everything else |
| `engine` | `contracts` | `api`, `db`, `web`, `cli`, `mcp` |
| `db` | `contracts`, `engine` types, `auth`, `settings` | `api`, `web` |
| `api` | `engine`, `db`, `auth`, `contracts`, `runtime` | `web` pages |
| `web` | `contracts`, `auth`, `runtime`; reaches data **only over HTTP** (`web/client.py`) | `engine`, `db` |
| `cli`, `mcp` | each other, `contracts`, `auth`, `settings`; reach data only over HTTP | `api`, `db`, `engine`, `web` |

The website shows the install commands and therefore imports a few constants from `cli.connect`.
`tests/web/test_cli_package.py` fails if the downloadable client starts to need any server code.

## Conventions

- Python names: `snake_case` modules and functions, `PascalCase` classes. Type hints everywhere in `ebrain/`
  (`mypy --strict`). Module docstrings say what the module is responsible for.
- Format and lint: `ruff format`, `ruff check` (line length 120).
- Stored text reaches a page only through `plain()` or `block()`; only text written in this package goes into
  Streamlit markdown or HTML. In React, stored text is rendered as text nodes. The Mesh sources compile from the
  same files in both websites.
- Logs name error types, never memory content, tokens or sign-in codes.
- IDs such as `D-63`, `BR-009` or `SCR-027` in comments refer to decisions in [archive/](archive/README.md).
