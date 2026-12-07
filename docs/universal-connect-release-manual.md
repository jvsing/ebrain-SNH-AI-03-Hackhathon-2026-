# Universal Connect and Import: release manual

One session, in this order, ending in **one** production release. This replaces the per-phase gates of the
[implementation plan](ebrain_ingestion_implementation_plan.md) and the owner steps of the
[Phase 1 manual](phase-1-remote-mcp-manual.md).

**Time:** about 2 to 3 hours, plus waiting for a chat export email. Ask for the export first (step 0).

**Rules.** Sign in to GitHub only in your normal browser, by hand. Never paste a secret, token or sign-in code into
chat, a document or Git. If a step does not show what it says, stop, keep the flags off and report it.

State when this was written: code is merged into `develop`; `main` and production are unchanged; the hosted
database is at baseline `0002`.

## 0. Before the session

1. Request your ChatGPT export (Settings → Data controls → Export) and your Claude export (Settings → Privacy →
   Export). The email can take hours.
2. On this computer, in the repository: if `docs/ebrain_ingestionspec.md` or
   `docs/ebrain_ingestion_implementation_plan.md` are untracked there, move them out of the folder first (`develop`
   now holds both). Then `git switch develop`, `git pull`, and set up the environment as in the
   [development guide](development.md).
3. In GitHub, check that CI on the latest `develop` commit is green.
4. Pull request #33 (conflict screens) is **not** part of this release and now conflicts with `develop`. To include
   it, have its author or an agent merge `develop` into it, regenerate the API files and pass CI before step 3.

## 1. Hosted security verification (before production)

Purpose: prove on a real Supabase project that a banned or deleted account loses remote access. Local tests use a
stand-in and cannot prove this.

1. Create a second free Supabase project (test only), with GitHub as its only provider (its own GitHub OAuth app).
   Add `http://127.0.0.1:8000/auth/web/callback` to its redirect URLs.
2. Set up its database as in [deploy/README.md](../deploy/README.md) §1, then run `deploy/sql` batches for the
   missing baselines: first `python scripts/render_sql.py 0001:0002` (paste the output), then
   [0003.sql](../deploy/sql/0003.sql), then [0004.sql](../deploy/sql/0004.sql).
3. Start a local server against it (see [development](development.md#run-the-server)) with
   `EBRAIN_REMOTE_MCP=on` and `EBRAIN_FINGERPRINT_KEY` set to a random 32+ character test value.
4. Open `http://127.0.0.1:8000/new/`, sign in with a **disposable second GitHub account**, accept the notice.
5. Connect a tool on this computer: `codex mcp add ebrain-test --url http://127.0.0.1:8000/mcp`, then
   `codex mcp login ebrain-test`. Press **Allow**. Say `Using E-BRAIN, call get_context.`
6. In the test project: Authentication → Users → ban that account. Repeat the sentence.
   **Expect:** refused. A new sign-in or token refresh is refused too.
7. Unban only after running the revocation SQL in [known limitations](known-limitations.md#k-mcp-1-remote-account-revalidation).
8. Connect again, then **delete** the account. **Expect:** refused. A second account still works.

**Pass:** steps 6 and 8 refuse. **Fail:** keep `EBRAIN_REMOTE_MCP` off in production and report it.

## 2. Database backup and migration (production)

1. Backup. Install the PostgreSQL 17 command-line tools if `pg_dump` is missing. Use the **session pooler**
   connection string from Supabase → Connect, and save outside the repository and outside OneDrive:
   `pg_dump "<connection string>" --schema=ebrain --format=custom --file "$env:USERPROFILE\.ebrain\before-0003.dump"`
   **Expect:** a file with a size above zero. Do not continue without it.
2. Read-only snapshot:
   `.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\release-before.json" --agent codex`
   (use `claude-code` if that is your working connection). Save no new memory until step 4.6.
3. Supabase → SQL Editor: `select value from ebrain.app_meta where key = 'baseline';` **Expect:** `0002`.
4. Paste the whole of [deploy/sql/0003.sql](../deploy/sql/0003.sql), run once. **Expect:** success.
5. Paste the whole of [deploy/sql/0004.sql](../deploy/sql/0004.sql), run once. **Expect:** success.
6. Run `select value from ebrain.app_meta where key = 'baseline';` **Expect:** `0004`.

The old application keeps working with the new schema. **Do not release the code before both batches succeed:**
the new code reads columns that do not exist at `0002`.

## 3. GitHub release promotion

1. Open a pull request `develop` → `staging`, titled `chore(release): [MVP 2] Promote universal connect and import`,
   filling all nine template sections. Merge with a merge commit when checks pass.
2. Open `staging` → `main` the same way. **Before merging**, do step 4.1.
3. Merge into `main` with a merge commit **without** `[skip render]`. Render deploys when checks pass.
4. Fast-forward the permanent branches as in [CONTRIBUTING.md](../CONTRIBUTING.md).

## 4. Render configuration and deployment

1. Render → ebrain → Environment, before the merge in step 3.3: make sure `EBRAIN_REMOTE_MCP`, `EBRAIN_IMPORT`
   and `EBRAIN_VERIFIED_TOOLS` are **absent or empty**. The first deploy must have everything off.
2. After the deploy, check the deployed commit in Render equals the `main` merge commit.
3. `.\.venv\Scripts\python.exe scripts\preflight.py --url https://ebrain-uplb.onrender.com` **Expect:** all pass,
   baseline `0004`.
4. Open `https://ebrain-uplb.onrender.com/.well-known/oauth-protected-resource/mcp` **Expect:** Not found.
5. Ask your existing local Claude Code or Codex: `Using E-BRAIN, call get_context.` **Expect:** a normal answer
   with no reinstall.
6. `.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\release-after.json" --agent codex --compare "$env:USERPROFILE\.ebrain\release-before.json"`
   **Expect:** `Identical by ID.`
7. Set `EBRAIN_REMOTE_MCP` = `on` and save. After the restart:
   `.\.venv\Scripts\python.exe scripts\preflight.py --url https://ebrain-uplb.onrender.com --remote-mcp`
   **Expect:** all pass.

## 5. Real AI connector testing

Sign in at `https://ebrain-uplb.onrender.com/new/` first. The address for every tool is
`https://ebrain-uplb.onrender.com/mcp`. For a tool that is not yet listed, use the **Other tool** card.

For each of Claude.ai, ChatGPT, Cursor, Hermes, Codex, Claude Code (the client steps are in the
[Phase 1 manual §4](phase-1-remote-mcp-manual.md#4-run-spike-1-from-real-clients)):

1. Add the address, sign in, press **Allow**. **Expect:** six tools.
2. `Using E-BRAIN, call get_context.` **Expect:** an answer.
3. `Save this in E-BRAIN for the project spike-test: we decided the spike uses <tool name>. Quote my words.`
   **Expect:** the Connect page shows **Working** for that tool, and Sources shows its name. Note the minutes taken
   for one tool (the target is under 3).
4. Record pass or fail in [the spike worksheet](evidence/spike-1-remote-mcp.md).

Then also check:

- **Reconnect after sleep.** Leave the site untouched for 20 minutes, then repeat sentence 2 in one tool.
  **Expect:** the tool asks you to sign in and Allow again, and the Connect page showed **Needs reconnect**. This
  is the intended behaviour (decision DR-4). If a tool cannot recover without being removed and added again,
  record that.
- **Disconnect** one tool on the page. **Expect:** its next call is refused.

Finally set `EBRAIN_VERIFIED_TOOLS` in Render to the tools that passed, comma separated, from: `claude`, `chatgpt`,
`cursor`, `hermes`, `codex`, `claude-code`. Add `cursor-link` only after the **Add to Cursor** button opened Cursor
with the right address (set `cursor,cursor-link`, test the button, remove `cursor-link` if it fails). **Expect:**
only the listed web tools have cards. Gemini stays "Coming soon". No code change or release is needed.

If both Claude.ai and ChatGPT fail, set `EBRAIN_REMOTE_MCP=off` and report; do not start another design without
approval.

## 6. End-to-end import testing

1. Set `EBRAIN_IMPORT` = `on` in Render. Wait for the restart; sign in again. **Expect:** **Import** in the menu.
2. Automated check with synthetic data, undone at the end (uses your local agent sign-in):
   `.\.venv\Scripts\python.exe tests\local\live_acceptance.py --agent codex --import`
   **Expect:** 0 failed.
3. Unzip your ChatGPT export. Import `conversations.json` into the project `import-test`. **Expect:** "Waiting for
   your agent". "Format not recognised" means the vendor format differs from what was built: report it.
4. In a tool connected through the website (not an old command-line install, see below), say
   `Process my pending E-BRAIN import.` **Expect:** part counts rise, then **Review before saving**.
5. Read the preview: quotes are really yours; nothing is stored yet (Memory shows nothing for `import-test`).
   Untick one item, Save. **Expect:** the rest appear.
6. Press **Undo import**. **Expect:** they are gone from Memory and Mesh. Note: the same text cannot be imported
   again afterwards.
7. Repeat 3 to 6 with the Claude export, using a different small set if possible.
8. Import one of your own public repositories. **Expect:** quotes from its README or docs. Then Undo or keep.
9. With a second account (disposable), open Import. **Expect:** no trace of your imports.

A command-line install made before this release keeps working, but processes website imports only after it is
reinstalled ([testing manual §0](testing-manual.md)).

## 7. Production acceptance

1. `.\.venv\Scripts\python.exe tests\local\live_acceptance.py --agent codex --import` **Expect:** 0 failed.
2. In the browser: Home, Connect, Import, Mesh and Conflicts load in light and dark.
3. `https://ebrain-uplb.onrender.com/api/ready` shows `"storage":"ok"`.
4. Forget the `spike-test` and `import-test` sessions you no longer want.
5. Record the deployed commit, the connector table and this run's results in [PROGRESS.md](../PROGRESS.md).

Accept the release only if 1 to 3 pass. Otherwise roll back.

## 8. Rollback

**Switch a feature off (preferred):** in Render set `EBRAIN_IMPORT=off` and/or `EBRAIN_REMOTE_MCP=off`. Staged
import text expires within 24 hours of staging. Saved memories stay.

**Roll the application back:** switch both flags off first. Then in the SQL Editor, so the old code can read every
session:

```sql
begin;
update ebrain.memory_session set agent_kind = 'WEB' where agent_kind = 'MCP';
update ebrain.mcp_grant set revoked_at = now() where revoked_at is null;
update ebrain.mcp_token set revoked_at = now() where revoked_at is null;
commit;
```

Then Render → Events → Rollback to the previous deploy, and revert the release merge on `main` with a pull request.
Keep the new tables and columns. Compare with `workspace_snapshot.py` before and after. Restore the backup of step
2.1 only if data was damaged, and only after discussing it: it discards everything saved since.

## 9. Pilot end and deletion

Import and remote connections follow the existing dates: shutdown 26 Dec 2026, deletion 9 Jan 2027 08:00 IST
([deletion steps](frontend-migration/owner-release-manual.md#pilot-data-deletion-on-9-jan-2027)). At shutdown set
both flags off.
