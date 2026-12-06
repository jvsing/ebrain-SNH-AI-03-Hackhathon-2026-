# React release evidence

Draft PR [#25](https://github.com/jvsing/ebrain/pull/25) targets `main`. The release branch starts from `18053eb`.
**Production decision pending.** The live deployment, owner sign-in, independent onboarding and production rollback
are gated checks. The entries below describe local evidence only unless a check explicitly says otherwise.

## Baseline and verification

The baseline ran on Windows 11 with Python 3.12.10, disposable PostgreSQL 17 and Playwright Chromium.
There were **580 pytest passes, 0 failures and 0 skips**, plus **84 of 84** local API acceptance checks.
Ruff, formatting, mypy and the contract check passed.

### Final R5 verification (6 Dec 2026, 00:09 to 00:18 IST, commit `600be53`)

| Check | Where | Result |
|---|---|---|
| Full suite, PostgreSQL 17, browser tests required (`EBRAIN_REQUIRE_UI=1`) | fresh clone, Windows 11, Chromium | **672 passed, 0 failed, 0 skipped** |
| `live_acceptance.py --local` | fresh clone | **84 passed, 0 failed** |
| ruff check, ruff format, mypy (91 files) | fresh clone | pass |
| TypeScript, ESLint, Vitest **12 passed**, generated API types, contract, five fixture checks, `npm audit` (0), gitleaks (95 commits, no leaks) | fresh clone at `fd0af4b`; only a Python test changed after it | pass |
| GitHub `checks`, `frontend`, `image`, `secrets`, GitGuardian | `600be53` | all pass |
| Image from a fresh clone, both modes at 512 MiB and 0.1 CPU | at `f47eccd`; no file copied into the image changed after it; the CI `image` job passed on `600be53` | pass |

Two earlier full runs were **not** green, and their causes were test defects, not product defects:
at `f47eccd`, 669 passed and 2 failed (a React test browser stayed open and broke a later browser test; a leftover
in-process Streamlit runtime refused a second app); at `fd0af4b`, 671 passed and 1 failed, as did the GitHub
`frontend` job (a date counted in UTC while the page reads IST, wrong after 18:30 UTC). All three are fixed in
tests only. Added since `f47eccd`: `scripts/workspace_snapshot.py` (read-only ID comparison for G1 and G4) with its
test, and the [owner manual](owner-release-manual.md).

[Legacy parity map](parity.md) accounts for 103 test functions.
`npm audit --audit-level=high` reported zero vulnerabilities for the pinned frontend dependency graph.

The first R1 CI run failed during collection because two test modules shared a filename. The React suite is
now a Python package and the R2, R3 and R4 PR runs passed. R4 corrected a Mesh panel reset during pin refresh
and added a matching regression check. The React shadow host uses the renderer's existing dark background so its
zoom percentage has sufficient contrast on a light page. The shared Mesh JS and CSS remain byte-identical to `18053eb`.

The clean-clone Vitest run under the Windows sandbox could not spawn its workers (`EPERM`). Running the
same locked script outside the child-process restriction passed. An earlier Windows browser run hit two sign-in
setup timeouts after a large synthetic Mesh trial. The wait now has a 20-second bound.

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
The locked production build produced 109.21 kB gzip of entry JavaScript. The separate Mesh chunk was 25.27 kB gzip.

### Still to verify

- Owner Claude Code sign-in and tool call, database password reset, manual backup availability and existing workspace IDs or counts.
- Real Supabase and GitHub sign-in and both sign-out scopes, including whether the provider refuses the old token.
- Render deploy and preflight, both production sites, live security headers, anonymous refusal, and installer and package equality.
- The owner’s browser walkthrough, any approved live synthetic acceptance, and preservation of existing workspace IDs.
- Independent Windows onboarding with a verified second GitHub account and the mentor's own agent, two-way isolation,
  save and recall across agents where available, editor panels, capture off, approval-gated restore and both demos.
- The production root switch, agent record link handling, timed rollback and roll-forward, final capture check, and handover.
- Safari, macOS end to end and Linux end to end. Phones and tablets remain outside the release scope.

## Approval gates

**State on 6 Dec: G0 approved, G1 and G2 complete, G3 (merge and deploy) approved.** G4 to G8 are not approved.

**G3, 6 Dec:** PR #25 merged at 01:49 IST as `9cb09b6` (merge commit, no skip marker). The first `checks` run on `main` failed: five command-line sign-in tests found port 53682 taken on the runner (seen once before on 4 Dec; cause not established). The rerun of the same commit passed (601 passed, 71 skipped; browser tests ran in the `frontend` job), and `image`, `secrets`, `frontend` had passed. Render deployment of `9cb09b6`: success at 02:04 IST. `EBRAIN_UI` was not set by this release. The live service had not been checked at that point.

**G4 read-only checks, 6 Dec (approved):** deployment `9cb09b6`; 27 of 27 live checks passed (main address Streamlit, React at `/new/`, security headers and content security policy, private reads and writes refused without sign-in, forged and made-up credentials refused, both sign-in starts, installer scripts, downloadable client equal to the source, 31 files); hosted preflight passed (sign-ups open, baseline `0002`); a clean install of the live client lists six tools and refuses without a sign-in. The public checks sent no credentials. A read-only ID comparison with the G1 snapshot, using the owner's agent sign-in: **identical by ID** (18 sessions, 19 memory and 15 evidence nodes, 63 edges). No data written. **Waiting for the owner:** browser tests; the data-writing run is not approved.

**Before G4 review, 6 Dec.** The 27/27 read-only checks above and the 17 owner-reported browser checks apply to `9cb09b6`. PR #26 implements the revised React UI. Owner screenshot approval, a new approved deployment window, and the affected re-checks are pending. Live GitHub sign-in on the revised UI, macOS, and the revised live deployment remain unverified. [PR #26](https://github.com/jvsing/ebrain/pull/26) · [Screenshot review](before_g4/screenshots/README.md)

**G2 (owner-reported, image built at `1de4ec8`, real GitHub sign-in on the owner's computer, Forget key empty): all seven checks passed:** real GitHub authentication; sign-in kept after refresh; existing records and evidence; Memory Mesh; Agent Setup; Forget refused; sign-out. The owner removed the temporary redirect; the local container was removed.

| G1 item | State |
|---|---|
| Claude Code sign-out and GitHub sign-in | done by the owner; `whoami` shows both agents signed in; a Claude Code `get_context` call answered |
| Capture | `capture off` run; status off, 0 waiting; no capture hook in Claude Code settings |
| Record IDs before release | saved outside the repository: 18 sessions; graph: 19 memory, 15 evidence, 13 session and 11 subject nodes, 63 edges |
| Database password reset | done (owner-reported) |
| Backup | done (owner-reported): 222,967 bytes; `pg_restore --list` showed 18 table data entries. Restore not rehearsed |

Observed: `capture-status.json`, `history.json` and the `capture-queue` folder in the owner's E-BRAIN folder, all
older than this release, still answer "Access is denied". They do not affect sign-in, the agent tools or the
snapshot. The cause is unproven. They were not changed.

Earlier note: Step-by-step commands and YES/NO checks: [owner manual](owner-release-manual.md). Its G2 command replaces the one below: it leaves the Forget key empty so a local run cannot write memory to the real database.

Each gate needs the owner's yes before it starts. Production verification uses the existing Supabase project and
database baseline `0002`. The release adds no migration.

| Gate | Action and evidence | Recovery |
|---|---|---|
| G0 | Review fresh-clone results, parity, PR checks and items still unverified. | Keep the PR in draft if a required check fails. |
| G1 | The owner repairs Claude Code sign-in, confirms the database password reset, takes a manual backup if available, and records existing workspace IDs or counts for comparison. | Keep the current deployment active. |
| G2 | The owner temporarily allows the local React callback in Supabase and runs the release image. The owner signs in and tests with their account. Any writes are labelled synthetic and separately approved. | Stop the local container and remove the temporary redirect. |
| G3 | Merge PR #25 with a merge commit without `[skip render]`. Render deploys after checks. Streamlit remains at `/` and React starts at `/new/`. | Owner selects the `2c6abae` build in Render. Revert on `main` as a separate approved action. |
| BG4 review | Review PR checks and paired screenshots. The owner approves screenshots, a new deployment window and the affected G4 re-checks. | Keep G4 paused while approvals are pending. |
| G4 | Confirm the deployed merge SHA, run preflight, and verify response headers, both sites, anonymous refusal, scripts and package. Repeat sign-in, refresh, notice, deep links, privacy and sign-out, Home, Connect, Mesh, Sources, Conflicts, History and Evidence locally first, then live with the owner's manual GitHub sign-in. The synthetic live acceptance and following ID comparison require their own approval. | Roll back if the deployed release harms the live site. |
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
