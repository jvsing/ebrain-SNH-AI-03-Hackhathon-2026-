# Release manual: remote MCP and Connect page (Phase 1 and 2)

Only the steps **you** must do. Follow them in order, in one sitting of about 2 hours.
Import (Phase 3) is in the code but stays **off**.

**Where things stand (7 Dec 2026).**

| Thing | Now | After this manual |
|---|---|---|
| Live site `https://ebrain-uplb.onrender.com` | `main` at `52c1e03` (conflict screens) | The new `main` merge commit |
| Hosted database | baseline `0002` | `0004` |
| Remote MCP | not in production | on |
| Import | not in production | present, off |

**Rules**

- Sign in to GitHub only by hand, in your normal browser.
- Never paste a password, key, token or connection string into chat, a document or Git.
- If a result differs from **Expect**, stop. Do what **If not** says, or report it. Never skip a check.
- Run commands in **PowerShell**, in the repository folder, unless the step says otherwise.

## Step 0. Prepare your computer (10 minutes)

```powershell
cd "$HOME\OneDrive\Desktop\memorymesh"
git stash push -u -m "old copies" -- docs/ebrain_ingestionspec.md docs/ebrain_ingestion_implementation_plan.md
git switch staging
git pull
.\.venv\Scripts\python.exe -c "import ebrain.imports, ebrain.remote; print('code ok')"
```

**Expect:** `code ok`.
**If not:** `git stash` saying there is nothing to save is fine. If `git switch` refuses, send the message to your
agent. If Python reports a missing module, run `.\.venv\Scripts\python.exe -m pip install -r requirements.lock`.

Check that your command-line connection works (steps 3 and 6 need it):

```powershell
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$HOME\.ebrain\check.json" --agent claude-code
```

**Expect:** a line of counts such as `sessions: 12, ...`.
**If not:** sign in again, then repeat:

```powershell
.\.venv\Scripts\python.exe -m ebrain.cli logout --agent claude-code
.\.venv\Scripts\python.exe -m ebrain.cli login --server https://ebrain-uplb.onrender.com --agent claude-code
```

Install the backup tool (once):

```powershell
winget install -e --id PostgreSQL.PostgreSQL.17
& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" --version
```

**Expect:** `pg_dump (PostgreSQL) 17...`. In the installer, "Command Line Tools" is enough.

## Step 1. Security test on a separate test project (mandatory, 45 minutes)

This proves that a **banned or deleted** account loses remote access. Local tests cannot prove it. Production is not
touched.

### 1.1 Create the test project

1. [supabase.com/dashboard](https://supabase.com/dashboard) → **New project** → name `ebrain-test`, Free plan.
2. [github.com/settings/developers](https://github.com/settings/developers) → **OAuth Apps** → **New OAuth App**.
   Name `ebrain-test`, homepage `http://127.0.0.1:8000`, callback
   `https://<test-project-ref>.supabase.co/auth/v1/callback`. Create a client secret.
3. Test project → **Authentication** → **Sign In / Providers** → **GitHub**: enter that client ID and secret, save.
   Turn **Email** off.
4. **Authentication** → **URL Configuration** → **Redirect URLs** → add `http://127.0.0.1:8000/auth/web/callback`.

### 1.2 Set up the test database

```powershell
New-Item -ItemType Directory -Force "$HOME\.ebrain-test" | Out-Null
Copy-Item .env.example "$HOME\.ebrain-test\ebrain.env"
notepad "$HOME\.ebrain-test\ebrain.env"
```

Fill only these three lines with the **test** project's values and save. Leave `DATABASE_PASSWORD=` empty.
The pooler host is under **Connect** → **Session pooler**.

```text
SUPABASE_URL=https://<test-project-ref>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<publishable key>
DATABASE_URL=postgresql://ebrain_app.<test-project-ref>@<pooler-host>:5432/postgres?sslmode=require
```

```powershell
$env:EBRAIN_SECRETS_DIR = "$HOME\.ebrain-test"
.\.venv\Scripts\python.exe scripts\hosted_setup.py
Get-Content -Raw -Encoding UTF8 "$HOME\.ebrain-test\hosted-setup.sql" | Set-Clipboard
```

In the **test** project's **SQL Editor**, paste and press **Run**. Then run these three the same way, one at a time:

```powershell
.\.venv\Scripts\python.exe scripts\render_sql.py 0001:0002 | Out-String | Set-Clipboard
Get-Content -Raw -Encoding UTF8 deploy\sql\0003.sql | Set-Clipboard
Get-Content -Raw -Encoding UTF8 deploy\sql\0004.sql | Set-Clipboard
```

**Expect:** "Success" four times.
**If not:** delete the test project, create it again and restart 1.2.

### 1.3 Start a local server against the test project

Use a **new** PowerShell window in the repository folder. Keep it open.

```powershell
cd frontend; npm ci; npm run build; cd ..
Get-Content "$HOME\.ebrain-test\ebrain.env" | Where-Object { $_ -match '^\s*[A-Z_]+=.' } |
  ForEach-Object { $name, $value = $_.Trim() -split '=', 2; Set-Item "env:$name" $value }
$env:EBRAIN_ENV = "local"; $env:APP_URL = "http://127.0.0.1:8000"; $env:EBRAIN_UI = "react"
$env:EBRAIN_REMOTE_MCP = "on"; $env:EBRAIN_IMPORT = "off"
$env:EBRAIN_FINGERPRINT_KEY = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
.\.venv\Scripts\python.exe -m uvicorn ebrain.server:app --port 8000 --no-access-log
```

Open `http://127.0.0.1:8000/` in Chrome or Edge, sign in with GitHub, accept the notice.
**Expect:** Home, with **Connect** in the menu and **no Import**.

### 1.4 Ban and delete

In another window:

```powershell
claude mcp add --transport http ebrain-test http://127.0.0.1:8000/mcp
claude
```

In Claude Code type `/mcp`, choose `ebrain-test`, authenticate and press **Allow** in the browser. Then say
`Using the ebrain-test connection, call get_context.` **Expect:** an answer.

1. Test project → **Authentication** → **Users** → your user → **Ban user**.
2. Say the sentence again. **Expect: refused.** Try `/mcp` → authenticate again. **Expect: refused.**
3. Before lifting the ban, run this in the test SQL Editor (it ends every remote connection of the test database),
   then unban:

   ```sql
   begin;
   update ebrain.mcp_grant set revoked_at = now() where revoked_at is null;
   update ebrain.mcp_token set revoked_at = now() where revoked_at is null;
   commit;
   ```

4. Ask one other person to sign in at the same local address in a **private window** and connect nothing else.
   (Use their own GitHub account; do not create an extra account for this.)
5. Sign in again yourself, connect again as above, then **Delete user** (your user) in the test project.
6. Say the sentence. **Expect: refused.** The other person's window still loads Home.

**Pass:** steps 2 and 6 refuse, and the other account still works.
**If it does not pass: do not release.** Report which step answered.

Afterwards: stop the server with `Ctrl+C`, run `claude mcp remove ebrain-test`, delete the `ebrain-test` Supabase
project and OAuth app, close both PowerShell windows and open a fresh one.

## Step 2. Back up production (10 minutes)

Production project → **Connect** → **Session pooler** shows a host and a user like `postgres.<ref>`. Run, replacing
the two values. It asks for the **database password** (reset it under Project Settings → Database if forgotten;
E-BRAIN does not use that password).

```powershell
& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" -h <pooler-host> -p 5432 -U postgres.<ref> -d postgres -W `
  --schema=ebrain --format=custom --file "$HOME\.ebrain\before-0003.dump"
Get-Item "$HOME\.ebrain\before-0003.dump" | Select-Object Length
```

**Expect:** no error and a size above 0.
**If not:** do not continue. Send the error text (it holds no password) to your agent.

Record what exists now:

```powershell
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$HOME\.ebrain\release-before.json" --agent claude-code
```

**Save no new memory until step 5 is done.**

## Step 3. Update the production database (5 minutes)

Production project → **SQL Editor**.

1. Run `select value from ebrain.app_meta where key = 'baseline';` **Expect:** `0002`.
2. `Get-Content -Raw -Encoding UTF8 deploy\sql\0003.sql | Set-Clipboard`, paste, **Run**. **Expect:** Success.
3. `Get-Content -Raw -Encoding UTF8 deploy\sql\0004.sql | Set-Clipboard`, paste, **Run**. **Expect:** Success.
4. Run the query of 1 again. **Expect:** `0004`.

`0004` is needed even though Import is off: the new code expects it. The old site keeps working meanwhile.
**If not:** each file is one transaction, so a failed file changes nothing. Stop and report the error.
If 1 already shows `0003` or `0004`, run only the files after that number.

## Step 4. Release (15 minutes)

1. Render → **ebrain** → **Environment**. Make sure `EBRAIN_REMOTE_MCP`, `EBRAIN_VERIFIED_TOOLS` are absent or
   empty, and `EBRAIN_IMPORT` is `off` (add it with the value `off`). Leave every other value as it is.
2. GitHub → [open pull requests](https://github.com/jvsing/ebrain/pulls) → the one titled
   **Promote universal connect to production** (`staging` → `main`). Check that every check is green.
3. Press **Merge pull request** → **Create a merge commit**. Do **not** write `[skip render]`.
4. Render → **Events**: wait until the deploy of that merge commit is **Live** (it starts after CI on `main`).

**If the deploy fails:** the old site stays up. Report the log.

```powershell
.\.venv\Scripts\python.exe scripts\preflight.py --url https://ebrain-uplb.onrender.com
```

**Expect:** every line `[PASS]`, baseline `0004`.

## Step 5. Check with remote MCP still off (10 minutes)

1. Open `https://ebrain-uplb.onrender.com/.well-known/oauth-protected-resource/mcp`. **Expect:** `Not found.`
2. Sign in on the site. **Expect:** no **Import** in the menu, and `https://ebrain-uplb.onrender.com/import` shows
   **Page not found**. **Activity** → **Conflicts** loads.
3. In your normal Claude Code: `Using E-BRAIN, call get_context.` **Expect:** an answer, with no reinstall.
4. Compare:

```powershell
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$HOME\.ebrain\release-after.json" --agent claude-code --compare "$HOME\.ebrain\release-before.json"
```

**Expect:** `Identical by ID.`
**If not:** roll back (below).

## Step 6. Turn remote MCP on (5 minutes)

Render → **Environment** → add `EBRAIN_REMOTE_MCP` = `on` → save. Wait for the restart.

```powershell
.\.venv\Scripts\python.exe scripts\preflight.py --url https://ebrain-uplb.onrender.com --remote-mcp
```

**Expect:** every line `[PASS]`.
**If not:** wait one minute and repeat. Still failing: set it to `off` and report.

## Step 7. Test real AI tools (30 minutes)

Sign in on the site first. The address for every tool is `https://ebrain-uplb.onrender.com/mcp`.
Test the tools you have. A tool you do not test stays hidden or "unverified", which is fine.

| Tool | Where to add the address |
|---|---|
| Claude.ai | **Customize** → **Connectors** → **Add custom connector** |
| ChatGPT | **Settings** → **Apps** or **Plugins** → create a custom one with OAuth. Saving may need a Business plan |
| Claude Code | `claude mcp add --transport http ebrain-remote https://ebrain-uplb.onrender.com/mcp`, then `/mcp` |
| Cursor | MCP settings → add a remote server with the address |
| Codex | `codex mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp`, then `codex mcp login ebrain-remote` |
| Hermes | `hermes mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp --auth oauth` |

For each one:

1. Add the address, sign in, press **Allow**. **Expect:** six tools.
2. Say `Using E-BRAIN, call get_context.` **Expect:** an answer.
3. Say `Save this in E-BRAIN for the project spike-test: we decided the spike uses <tool name>. Quote my words.`
   **Expect:** **Connect** shows **Working** for the tool, and **Activity** → **Sources** shows its name.
4. Write pass or fail in [the worksheet](evidence/spike-1-remote-mcp.md).

Then check two behaviours:

- **After sleep.** Do not touch the site or tools for 20 minutes, then repeat sentence 2. **Expect:** the tool asks
  you to sign in and Allow again, and **Connect** showed **Needs reconnect**. This is accepted for the pilot
  ([DR-4](decision-register.md#dr-4-reconnecting-after-sleep-or-restart)). Report any tool that cannot recover
  without being removed and added again.
- **Disconnect** one tool on **Connect**. **Expect:** its next call is refused.

**If both Claude.ai and ChatGPT fail:** set `EBRAIN_REMOTE_MCP=off` and report.

## Step 8. Show the tools that passed

Render → **Environment** → `EBRAIN_VERIFIED_TOOLS` = the passed tools, comma separated, from `claude`, `chatgpt`,
`claude-code`, `cursor`, `codex`, `hermes`. Example: `claude,claude-code`.
**Expect:** after the restart, **Connect** shows cards for the listed web tools.
To test the Cursor button, use `cursor,cursor-link`; remove `cursor-link` if the button does not open Cursor.

## Step 9. Final acceptance (10 minutes)

```powershell
.\.venv\Scripts\python.exe tests\local\live_acceptance.py --agent claude-code
```

It writes labelled synthetic data and forgets it. **Do not add `--import`.** **Expect:** `0 failed`.

Then:

- `https://ebrain-uplb.onrender.com/api/ready` shows `"schema_baseline":"0004"` and `"storage":"ok"`.
- Home, Connect, Mesh and Conflicts load in light and dark.
- Forget the `spike-test` sessions you do not want to keep.

Send your agent: the deployed commit, this result, and the worksheet. It records them in `PROGRESS.md` and brings
`staging` and `develop` level with `main`.

## If something goes wrong

**Switch the feature off (try this first).** Render → `EBRAIN_REMOTE_MCP` = `off`. Your local Claude Code
connection and saved memories stay.

**Go back to the old site.**

1. Set `EBRAIN_REMOTE_MCP` to `off`.
2. Production **SQL Editor** (so the old code can read every session):

   ```sql
   begin;
   update ebrain.memory_session set agent_kind = 'WEB' where agent_kind = 'MCP';
   update ebrain.mcp_grant set revoked_at = now() where revoked_at is null;
   update ebrain.mcp_token set revoked_at = now() where revoked_at is null;
   commit;
   ```

3. Render → **Events** → **Rollback** on the deploy of `52c1e03`.
4. Ask your agent to revert the release merge on `main` with a pull request.

Keep the new tables. Restore the backup of step 2 only if data was damaged, and only after discussing it: it loses
everything saved since.

## Later

- **Pilot end:** on 26 Dec 2026 set `EBRAIN_REMOTE_MCP=off`; delete data on 9 Jan 2027 08:00 IST
  ([deletion steps](frontend-migration/owner-release-manual.md#pilot-data-deletion-on-9-jan-2027)).
- **Turning Import on** needs its own test round and the decision on its 200-claim limit
  ([DR-10](decision-register.md)). Do not set `EBRAIN_IMPORT=on` before that.
