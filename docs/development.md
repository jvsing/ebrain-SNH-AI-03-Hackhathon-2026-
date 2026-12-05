# Development guide

## Requirements

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.12 (`.python-version`) | everything |
| Docker | recent | database tests, image build |
| uv | recent | only to rewrite the lock files |
| Node.js | recent | only `scripts/benchmark_mesh_component.py` |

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
- Without a Chromium from Playwright the browser tests are skipped. They are skipped in CI too, so run them
  locally after touching `ebrain/web/`.

## Run the server

Without any configuration the server starts and answers `/api/health`; signing in is then unavailable.

```powershell
uvicorn ebrain.server:app --port 8000 --no-access-log
```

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

**Never drive the GitHub sign-in with browser automation.** GitHub restricted the account after one attempt.
Signed-in pages are tested with the stand-in auth server (`tests/fake_auth.py`).

## Database changes

Migrations are in `ebrain/db/migrations/versions/` and are expand-only. Tests apply them to a disposable
database. For the hosted database: `python scripts/render_sql.py 0001:0002` prints plain SQL to run in the
Supabase SQL editor.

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

## Git

Work on a branch; merge through a pull request with a **merge commit** (`.gitleaksignore` names commit IDs).
A push to `main` deploys after the checks pass, unless the merge commit subject contains `[skip render]`.
