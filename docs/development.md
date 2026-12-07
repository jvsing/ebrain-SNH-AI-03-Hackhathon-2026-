# Development guide

## Requirements

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.12 (`.python-version`) | everything |
| Docker | recent | database tests, image build |
| uv | recent | only to rewrite the lock files |
| Node.js | 24.23.0 (`frontend/.nvmrc`) | React build, unit tests and Mesh benchmarks |

## Set up

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps -e .
python -m playwright install chromium      # for the browser tests
```

macOS or Linux:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps -e .
python -m playwright install chromium
```

`.venv/` is ignored by Git. Never commit it.

## Test and check

```powershell
docker run -d --name ebrain-test-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55471:5432 postgres:17-alpine
$env:EBRAIN_TEST_DB_URL = "postgresql://postgres@127.0.0.1:55471/postgres"   # a DISPOSABLE server only
pytest
ruff check ebrain scripts tests
ruff format --check ebrain scripts tests
mypy
python scripts/export_contract.py --check
python tests/local/live_acceptance.py --local
```

- Without `EBRAIN_TEST_DB_URL` the database tests are **skipped**, not passed. The tests refuse any server that
  is not on this computer.
- Build React and its Mesh harness before the full suite. The frontend CI job installs Chromium and uses
  `EBRAIN_REQUIRE_UI=1`, which makes missing prerequisites and any skipped UI test fail that job.

```powershell
cd frontend
npm ci
npm run api:check
npm run typecheck
npm run lint
npm test
npm run build
npm run build:harness
cd ..
$env:EBRAIN_REQUIRE_UI = "1"
pytest tests/ui
```

To try another Playwright browser, install its engine and set `EBRAIN_UI_BROWSER` to `firefox` or `webkit`. For
WebKit on Windows also set `EBRAIN_UI_TEST_TLS=1` so its Secure cookies work with the loopback test service.
This uses an ephemeral local certificate in the test runner. Production uses the Render TLS endpoint.

`npm run api` regenerates React's types after `python scripts/export_contract.py`. Regenerate the browser response
shapes with `python scripts/export_response_schemas.py`. The code also has Python-generated form and Mesh fixtures
and Coming soon and compatibility exports. Their scripts support `--check` and run in frontend CI.

## Run the server

Without any configuration the server starts and answers `/api/health`; signing in is then unavailable.

```powershell
uvicorn ebrain.server:app --port 8000 --no-access-log
```

For local React development, set `EBRAIN_TEST_DB_URL` to the disposable local database above and run
`python scripts/dev_server.py` in one terminal. Run `npm run dev` within `frontend/` in another and open
`http://127.0.0.1:5173`. Both bind to loopback. The script provisions a disposable database and uses a local
stand-in for GitHub. For the built app at port 8000 pass `--origin http://127.0.0.1:8000`.

With a Supabase project: copy `.env.example` to `%USERPROFILE%\.ebrain\ebrain.env` (outside the repository and
outside synchronized folders), fill it, then load it into the shell and start:

```powershell
Get-Content "$HOME\.ebrain\ebrain.env" | Where-Object { $_ -match '^\s*[A-Z_]+=.' } |
  ForEach-Object { $name, $value = $_.Trim() -split '=', 2; Set-Item "env:$name" $value }
$env:EBRAIN_ENV = "local"; $env:APP_URL = "http://127.0.0.1:8000"
uvicorn ebrain.server:app --port 8000 --no-access-log
```

Add `http://127.0.0.1:8000/ebrain-auth/callback` to the Supabase redirect URLs for a local sign-in.
Keep `--no-access-log`: sign-in callback addresses carry one-time codes.

For a separately approved real React sign-in trial, use `/auth/web/callback` on the local address and remove the
temporary provider redirect after the trial. The release uses a single server process and process-local sessions.

**Never drive the GitHub sign-in with browser automation.** GitHub restricted the account after one attempt.
Signed-in pages are tested with the stand-in auth server (`tests/fake_auth.py`).

## Database changes

Migrations are in `ebrain/db/migrations/versions/` and are expand-only. Tests apply them to a disposable
database. `python scripts/render_sql.py 0002:0003` prints the current migration. Gate 1 uses the checked-in
[0003 SQL batch](../deploy/sql/0003.sql) and the [Phase 1 developer manual](phase-1-remote-mcp-manual.md).

## Remote MCP in development

`EBRAIN_VERIFIED_TOOLS` lists the tools you tested against this server (`claude`, `chatgpt`, `cursor`,
`cursor-link`, `hermes`, `codex`, `claude-code`). The Connect page offers a web tool only when it is listed.

Set `EBRAIN_REMOTE_MCP=on` on a disposable instance with migration `0003` and a configured test auth provider.
Use the site's origin for `APP_URL`. The endpoint is `<APP_URL>/mcp`. The hosted flag starts off.

`EBRAIN_IMPORT=on` enables import. `EBRAIN_BUDGET_MEMORIES` (1000), `EBRAIN_BUDGET_EVIDENCE_BYTES` (5000000),
`EBRAIN_STAGING_BYTES` (20000000), `EBRAIN_IMPORTS_PER_DAY` (3) and `EBRAIN_IMPORT_CONCURRENCY` (2) set its limits.

`EBRAIN_DB_LIMIT_BYTES` defaults to `500000000`. `EBRAIN_GUARD_PAUSE_PCT`, `EBRAIN_GUARD_WARN_PCT` and
`EBRAIN_GUARD_FULL_PCT` default to `80`, `90` and `95`. The guard samples size once a minute. `/api/ready`
reports its state. At `full`, new credentials and memory writes are refused. Read-only requests, disconnect
and Forget remain available. Ask writes an evidence snapshot and observes the write limit.

`python tests/local/live_acceptance.py --local` exercises OAuth and remote MCP with the stand-in auth server.

## API contract

`ebrain/contracts/api.py` is the source. `python scripts/export_contract.py` rewrites
`docs/contracts/openapi-mvp.yaml`; CI fails if it is out of date.

## Dependencies

Direct dependencies are pinned in `requirements.txt` and `requirements-dev.txt`; the client's are repeated in
`pyproject.toml` and `ebrain/web/cli_package.py` (a test keeps them equal). The server image and CI install from
`requirements.lock` and `requirements-dev.lock`, which pin **every** package with hashes.

```powershell
python scripts/lock.py              # after editing a .txt file
python scripts/lock.py --upgrade    # deliberately take newer transitive versions
```

Why: on 4 Dec an unpinned dependency (`opentelemetry-api` 1.46.0) appeared between a passing run and the merge
and made every API request fail. The command-line client installed on a user's computer still resolves its
transitive dependencies at install time.

## Image

```powershell
docker build -t ebrain:local .
docker run --rm -p 10000:10000 --memory=512m --cpus=0.1 ebrain:local    # the free plan's limits
```

The default image serves Streamlit at `/` and React at `/new/`. To test the cutover locally, pass
`-e EBRAIN_UI=react` to the local container. `/api/health`, the installer and the same wheel are served in both modes.

## Git

Work on a branch; merge through a pull request with a **merge commit** (`.gitleaksignore` names commit IDs).
A push to `main` deploys after the checks pass, unless the merge commit subject contains `[skip render]`.
