# Release manual: remote MCP and Connect page (Phase 1 and 2)

Only the steps **you** must do, in order, in one sitting of about 1 hour 30 minutes. **Agent** marks what your
agent does for you in between. Testing happens in production, behind an account allowlist
([DR-12](decision-register.md)). Import stays **off**.

| Thing | Before | After |
|---|---|---|
| Live site | `main` at `52c1e03` | the release merge commit |
| Database baseline | `0002` | `0004` |
| Remote MCP | absent | on, first for listed accounts only, then for everyone |

**You need:** the production database password; your Render and Supabase dashboards; the **test GitHub account**
("account B", used for the earlier account tests) in a private browser window. If you no longer have it, a
volunteer's own account that has never used E-BRAIN. Never create a new GitHub account for this.

**Rules**

- **Ban or delete only account B.** Never your own account, never another person's. Check the GitHub name first.
- Sign in to GitHub only by hand. Never paste a password or key into chat.
- If a result differs from **Expect**, stop and tell your agent. Never skip a check.
- Commands run in PowerShell in `$HOME\OneDrive\Desktop\memorymesh`, on branch `staging` after `git pull`.

## 1. Back up and verify (5 minutes, changes nothing)

```powershell
cd "$HOME\OneDrive\Desktop\memorymesh"; git pull
.\.venv\Scripts\python.exe scripts\release_db.py backup
```

It asks for the **database password** (nothing shows while you type). Reset it under Supabase → Project Settings →
Database if forgotten; E-BRAIN itself does not use that password. The script dumps the data, restores it into a
throwaway server on your computer and compares every table's row count.

**Expect:** a list of counts, then `BACKUP VERIFIED`.
**If not:** nothing changed. Send the `STOPPED` line to your agent.

**Agent:** saves the workspace snapshot. **From now until step 3 is done, save no new memory.**

## 2. Update the database (2 minutes)

```powershell
.\.venv\Scripts\python.exe scripts\release_db.py migrate
```

Type `MIGRATE` when asked. **Expect:** `applied 0003`, `applied 0004`, `BASELINE 0004`. The old site keeps working.
**If not:** each migration is one transaction, so a failed one changes nothing. Stop.

## 3. Release with remote access off (10 minutes)

1. Render → **ebrain** → **Environment**. Set `EBRAIN_IMPORT` = `off` and `EBRAIN_REMOTE_MCP` = `off`. Leave
   `EBRAIN_REMOTE_ALLOW` and `EBRAIN_VERIFIED_TOOLS` empty or absent. Save.
2. Tell your agent: **"merge"**.

**Agent:** merges [pull request #40](https://github.com/jvsing/ebrain/pull/40), waits for CI and the deploy, then
runs the preflight, checks that remote MCP and Import answer "not found", compares the snapshot (`Identical by
ID.`) and runs the live acceptance check, which writes labelled synthetic data and forgets it.

3. You: sign in on the site. **Expect:** no **Import** in the menu, **Activity** → **Conflicts** loads, and your
   normal Claude Code answers `Using E-BRAIN, call get_context.`

## 4. Admit only yourself (5 minutes)

1. Private window: sign in to the site as **account B** and accept the notice.
2. Supabase → **Authentication** → **Users**: copy your **User UID** and account B's. Check the GitHub names.
3. Render → Environment: `EBRAIN_REMOTE_MCP` = `on`, `EBRAIN_REMOTE_ALLOW` = **your** UID only. Save, wait for the
   restart. A restart signs both browser windows out; sign in again in both.

## 5. Security tests (25 minutes)

**Deferred by the owner on 8 Dec 2026. Not run, not passed** ([DR-13](decision-register.md)). Do them before section 7.

The probe is a tiny remote client, so you need not wait for token expiry. It prints an address; open it in the
window of the account being tested. Open two PowerShell windows in the repository folder: **P-you** and **P-B**.
In each, the command is:

```powershell
.\.venv\Scripts\python.exe scripts\remote_probe.py https://ebrain-uplb.onrender.com
```

Its output may show your memories: do not paste it into chat.

| # | Do | Expect |
|---|---|---|
| 5.1 | P-B: run the probe, open the address in B's window | "Remote connections are not open to this account yet." Then `Ctrl+C` |
| 5.2 | Render: `EBRAIN_REMOTE_ALLOW` = your UID,B's UID. Wait; sign in again in both windows | site loads for both |
| 5.3 | P-you: run, **Allow**, type `call` | `token exchange: HTTP 200`, then `HTTP 200` with your context |
| 5.4 | P-B: run, **Allow**, `call` | `HTTP 200` and **nothing of yours** (isolation) |
| 5.5 | P-B: `refresh`, then `call` | `HTTP 200` twice |
| 5.6 | Supabase → Users → **account B** → **Ban user** | B shows as banned |
| 5.7 | P-B: `call`, then `refresh` | `HTTP 401`, then `HTTP 400` |
| 5.8 | P-you: `call` | `HTTP 200` (unaffected) |
| 5.9 | SQL Editor: run the SQL below with B's UID, then unban B | success |
| 5.10 | Sign B in again. P-B: `quit`, run again, **Allow**, `call` | `HTTP 200` |
| 5.11 | Supabase → Users → **account B** → **Delete user**. P-B: `call`, `refresh` | `HTTP 401`, then `HTTP 400` |
| 5.12 | P-you: `call`, then `revoke`, `call`, `refresh` | `200`, then `200`, `401`, `400` |

If the dashboard has no **Ban user** button, run (B's UID only):
`update auth.users set banned_until = now() + interval '1 day' where id = '<B UID>';` and to unban set it to `null`.

SQL for 5.9:

```sql
begin;
update ebrain.mcp_grant set revoked_at = now() where user_id = '<B UID>' and revoked_at is null;
update ebrain.mcp_token set revoked_at = now() where user_id = '<B UID>' and revoked_at is null;
commit;
```

**Pass:** every row matches. **Any mismatch:** set `EBRAIN_REMOTE_MCP` = `off` and stop.

Then set `EBRAIN_REMOTE_ALLOW` back to **your UID only**. B's test data may stay; it holds nothing real.

## 6. Real AI tools and reconnection (20 minutes)

Follow the [connector testing manual](connector-testing-manual.md); the table below is the short form.

Sign in on the site first. The address is `https://ebrain-uplb.onrender.com/mcp`. Test the tools you have.

| Tool | Where to add it |
|---|---|
| Claude.ai | **Customize** → **Connectors** → **Add custom connector** |
| ChatGPT | **Settings** → **Apps** or **Plugins** → custom, OAuth. Saving may need a Business plan |
| Claude Code | `claude mcp add --transport http ebrain-remote https://ebrain-uplb.onrender.com/mcp`, then `/mcp` |
| Cursor | MCP settings → add a remote server |
| Codex | `codex mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp`, `codex mcp login ebrain-remote` |
| Hermes | `hermes mcp add ebrain-remote --url https://ebrain-uplb.onrender.com/mcp --auth oauth` |

For each: **Allow**; say `Using E-BRAIN, call get_context.`; then
`Save this in E-BRAIN for the project spike-test: we decided the spike uses <tool name>. Quote my words.`
**Expect:** six tools, an answer, **Connect** shows **Working**, **Sources** shows the tool's name.

- **Reconnection:** leave everything untouched for 20 minutes, repeat the first sentence. **Expect:** sign in and
  Allow again, and **Connect** showed **Needs reconnect** (accepted for the pilot,
  [DR-4](decision-register.md#dr-4-reconnecting-after-sleep-or-restart)).
- **Disconnect** one tool on **Connect**. **Expect:** its next call is refused.

**If both Claude.ai and ChatGPT fail:** set `EBRAIN_REMOTE_MCP` = `off` and report.

## 7. Open to everyone

Only if all of section 5 passed and at least one real tool passed. Render → Environment:

- `EBRAIN_REMOTE_ALLOW` = `*`
- `EBRAIN_VERIFIED_TOOLS` = the passed tools, from `claude,chatgpt,claude-code,cursor,codex,hermes`
- `EBRAIN_IMPORT` stays `off`

Tell your agent the results. **Agent:** final preflight and health check, records everything in `PROGRESS.md`, and
brings `staging` and `develop` level with `main`. Forget the `spike-test` sessions you do not want.

## If something goes wrong

**Close remote access (first choice):** `EBRAIN_REMOTE_MCP` = `off`. Local Claude Code and memories keep working.

**Go back to the old site:** close remote access, run this in the SQL Editor, then Render → **Events** →
**Rollback** on the `52c1e03` deploy, and ask your agent to revert the release merge.

```sql
begin;
update ebrain.memory_session set agent_kind = 'WEB' where agent_kind = 'MCP';
update ebrain.mcp_grant set revoked_at = now() where revoked_at is null;
update ebrain.mcp_token set revoked_at = now() where revoked_at is null;
commit;
```

Keep the new tables. The backup (`%USERPROFILE%\.ebrain\before-0003.dump`) is only for damaged data, after
discussing it: restoring loses everything saved since.

**A check fails with "Port 53682 ... is in use":** known test flake; re-run the failed job.

## Later

On 26 Dec 2026 set `EBRAIN_REMOTE_MCP` = `off`; delete data on 9 Jan 2027 08:00 IST
([steps](frontend-migration/owner-release-manual.md#pilot-data-deletion-on-9-jan-2027)). Turning Import on needs its
own test round and a decision on [DR-10](decision-register.md).
