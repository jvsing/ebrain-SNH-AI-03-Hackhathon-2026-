# React release evidence

Draft PR [#25](https://github.com/jvsing/ebrain/pull/25) targets `main`. The release branch starts from `18053eb`.
**Production decision pending.** The live deployment, owner sign-in, independent onboarding and production rollback
are gated checks. The entries below describe local evidence only unless a check explicitly says otherwise.

## Baseline and verification

The baseline ran on Windows 11 with Python 3.12.10, disposable PostgreSQL 17 and Playwright Chromium.
There were **580 pytest passes, 0 failures and 0 skips**, plus **84 of 84** local API acceptance checks.
Ruff, formatting, mypy and the contract check passed.

R5 fresh-clone evidence is pending. [Legacy parity map](parity.md) accounts for 103 test functions.
`npm audit --audit-level=high` reported zero vulnerabilities for the pinned frontend dependency graph.

The first R1 CI run failed during collection because two test modules shared a filename. The React suite is
now a Python package and the R2, R3 and R4 PR runs passed. R4 corrected a Mesh panel reset during pin refresh
and added a matching regression check. The React shadow host uses the renderer's existing dark background so its
zoom percentage has sufficient contrast on a light page. The shared Mesh JS and CSS remain byte-identical to `18053eb`.

### Browser trials

Five Windows Playwright Firefox checks passed against the local stand-in provider. The same five WebKit checks
initially produced one failure and four setup errors with Secure cookies over plain HTTP. With ephemeral loopback
TLS, all five passed. The successful WebKit command selected five tests and deselected six other tests. Safari,
macOS end-to-end and real provider sign-in are pending.

### Local renderer comparison

Both hosts used the same computer, Chromium instance, synthetic payload, viewport and eight-second sample window.

| Nodes | Host | Median FPS | p95 frame | Worst frame | Frames over 50 ms |
|---:|---|---:|---:|---:|---:|
| 100 | Streamlit | 59.9 | 16.8 ms | 16.8 ms | 0 |
| 100 | React | 59.9 | 16.8 ms | 16.8 ms | 0 |
| 1,000 | Streamlit | 59.9 | 16.8 ms | 16.9 ms | 0 |
| 1,000 | React | 59.9 | 16.8 ms | 16.8 ms | 0 |

`python -m scripts.benchmark_mesh_react` writes the figures and synthetic screenshots under `build/mesh-benchmark/`.
The React entry bundle was 109.21 kB gzip in the R5 development build. The Mesh was a separate 25.27 kB gzip chunk.

## Approval gates

Each gate needs the owner's yes before it starts. Production verification uses the existing Supabase project and
database baseline `0002`. The release adds no migration.

| Gate | Action and evidence | Recovery |
|---|---|---|
| G0 | Review fresh-clone results, parity, PR checks and items still unverified. | Keep the PR in draft if a required check fails. |
| G1 | The owner repairs Claude Code sign-in, confirms the database password reset, takes a manual backup if available, and records existing workspace IDs or counts for comparison. | Keep the current deployment active. |
| G2 | The owner temporarily allows the local React callback in Supabase and runs the release image. The owner signs in and tests with their account. Any writes are labelled synthetic and separately approved. | Stop the local container and remove the temporary redirect. |
| G3 | Merge PR #25 with a merge commit without `[skip render]`. Render deploys after checks. Streamlit remains at `/` and React starts at `/new/`. | Owner selects the `2c6abae` build in Render. Revert on `main` as a separate approved action. |
| G4 | Confirm the deployed merge SHA, run preflight, verify response headers, both sites, anonymous refusal, scripts and package, then let the owner do the manual walkthrough. Synthetic live acceptance and ID comparison need their own approval. | Roll back if the deployed release harms the live site. |
| G5 | A second person uses a separate Windows account or computer and their own verified GitHub account and coding agent to install, save, recall, view evidence, make a conflict, use Mesh, Forget their test record, and disconnect. Check isolation in both directions and rehearse both demonstrations. | Pause cutover and keep `/new/` available for an approved fix. |
| G6 | The owner sets `EBRAIN_UI=react` in Render. Verify React at `/`, `/new` redirect, deep links, sign-in, installer, save, recall and Mesh. | Owner restores `EBRAIN_UI=streamlit`. |
| G7 | At separate approved switches, the owner selects `streamlit` and then `react` again. Time from applying each change until the checks and matching root page pass. | Return to the working mode. Switch outside the mentor's test window. |
| G8 | Confirm the owner's capture is off. Add the deployed SHA, actual verifiers and GO or NO-GO to this record and PROGRESS. Hand over the link and mentor guide. | Keep the verification record and take any further production action through its own approval. |

### Owner actions after G0

For G1, run these in a normal PowerShell window. Complete GitHub sign-in yourself.

```powershell
$eb = "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe"
& $eb -P -m ebrain.cli logout --agent claude-code
& $eb -P -m ebrain.cli login --server https://ebrain-uplb.onrender.com --agent claude-code
& $eb -P -m ebrain.cli whoami
```

The Free plan supports manual exports. During G1 use your Supabase database connection details in a private
terminal and back up to local storage outside OneDrive and the repository. Keep the password and backup private.
[Supabase backup guidance](https://supabase.com/docs/guides/platform/backups)

For an approved application-schema backup, use `pg_dump` from the PostgreSQL major version shown in Supabase.
Paste the password-free session pooler URI with TLS in the private terminal. `-W` prompts for the reset database
password without placing it in the command. The custom-format archive contains the `ebrain` schema and its rows.

```powershell
$backupDirectory = Join-Path $env:LOCALAPPDATA 'EBrainBackups'
New-Item -ItemType Directory -Path $backupDirectory -Force | Out-Null
$backupFile = Join-Path $backupDirectory ('ebrain-before-react-' + (Get-Date -Format yyyyMMdd-HHmmss) + '.dump')
$backupUri = Read-Host 'Password-free Supabase session pooler URI with sslmode=require'
pg_dump --dbname "$backupUri" -W --schema ebrain --format custom --file "$backupFile"
pg_restore --list "$backupFile" | Select-String 'TABLE DATA.*ebrain' | Measure-Object
```

For G2, the callback path is `http://127.0.0.1:10000/auth/web/callback`. Temporarily add the following
loopback redirect pattern in Supabase to allow its per-flow query string. [Supabase redirect matching](https://supabase.com/docs/guides/auth/redirect-urls)

```text
http://127.0.0.1:10000/auth/web/callback\?flow=*
```

Use your existing env file outside OneDrive. The local container uses the real database so use only your approved
account and any expressly approved synthetic writes. Remove the redirect after stopping the container.

```powershell
docker build -t ebrain:release .
docker run --rm -p 127.0.0.1:10000:10000 --memory=512m --cpus=0.1 `
  --env-file "$env:USERPROFILE\.ebrain\ebrain.env" `
  -e EBRAIN_ENV=local -e APP_URL=http://127.0.0.1:10000 -e PORT=10000 -e EBRAIN_UI=react ebrain:release
```

For G4 use `python scripts/preflight.py --url https://ebrain-uplb.onrender.com`. If the owner approves the
synthetic run, use `python tests/local/live_acceptance.py --agent claude-code`. The dashboard rollback can disable
autodeploy, and restoring that setting needs a separate owner approval. [Render rollback behavior](https://render.com/docs/rollbacks)

Before the mentor session, the owner can check active Supabase status and remaining Render free instance hours.
Plan for the first page to take about a minute after idle. [Render free limits](https://render.com/docs/free) · [Supabase project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)
