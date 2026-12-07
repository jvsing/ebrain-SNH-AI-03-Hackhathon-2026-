# E-BRAIN Phase 1 developer manual

> **Superseded for release steps** by the [consolidated release manual](universal-connect-release-manual.md).
> Its client setup instructions (§4) are still used from there.

Phase 1 adds remote MCP, OAuth consent, named tool provenance and connection management. The release still needs the owner's Gate 1 decision, the hosted migration, and the connector spike using real accounts. The production flag defaults to `off`.

## What the implementation delivers

| Plan step | Implementation |
|---|---|
| 1.1 · Migration | Migration `0003` adds `memory_session.agent_label`, widens the `agent_kind` check, and creates the remote connection tables and future import tables. It enables and forces row-level security. The hosted SQL batch and a disposable PostgreSQL upgrade test are included. [Migration](../ebrain/db/migrations/versions/0003_connect_import.py) · [SQL batch](../deploy/sql/0003.sql) |
| 1.2 · Identity | Named remote tools use `AgentKind.MCP`. Known names map to fixed labels and other names are sanitized. The website's Sources and Mesh show the tool's label. Public submissions cannot set `MCP`, `IMPORT` or a tool label. |
| 1.3–1.4 · OAuth and consent | Dynamic client registration, S256 PKCE, HTTPS and loopback redirect validation, pilot-notice checks and account-specific consent. The database stores credential hashes. A five-minute code is single-use, access lasts one hour, and refresh lasts 30 days with rotation. A connection is created when the tool exchanges the code. |
| 1.5 · Tools | `/mcp` exposes the six existing tool names over stateless Streamable HTTP. Remote tools use the same memory services and run within the grant owner's workspace. Every MCP request and token exchange rechecks the original browser session with Supabase. A restart clears that session and requires reconnection. |
| 1.6 · Connections and storage | The API lists and revokes connections and records activity. **Sign out everywhere** revokes all of the account's remote connections. The storage guard reports its state on `/api/ready`, refuses writes that add data at the hard stop, and keeps reads, Forget and revocation available. Ask writes a snapshot and observes the hard stop. |
| 1.7 · Verification and evidence | The local acceptance script adds a synthetic OAuth flow with a save, read, disconnect and cleanup. The [spike worksheet](evidence/spike-1-remote-mcp.md) is ready for production results. |

`GET /api/v1/client-config?include_features=true` returns the feature flags and MCP URL. The default response keeps the shape validated by installed CLI clients. Existing bearer evidence callers can request the new provenance with `agent_labels=true`. Authorization codes are staged without a grant so an abandoned authorization leaves no connection. Each tool has a full grant-ID namespace for submissions, including caller-supplied idempotency keys. [API and MCP contract](api-and-mcp.md)

Phase 1 exposes connection activity through `GET /api/v1/connections`. The connection cards are Phase 2. The import tables are empty scaffolding for Phase 3. `restore_history` returns `nothing_pending` remotely and `save_history` refuses when there is no assigned part. The existing stdio history flow continues to work with approved local transcripts.

## Reproduce the local checks

The local acceptance run passed 92 checks on PostgreSQL 17, including the 84 existing checks and eight for remote MCP. The Chromium consent check also passed with the synthetic provider and a separate callback origin. Vendor sign-ins and the Supabase and Render changes remain part of Gate 1.

Run from the repository root in PowerShell. Use a disposable PostgreSQL 17 server on loopback, such as the one in the development guide. [Local setup](development.md)

```powershell
$env:EBRAIN_TEST_DB_URL = 'postgresql://postgres@127.0.0.1:55471/postgres'
$phaseTemp = Join-Path $env:TEMP ('ebrain-phase1-pytest-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m pytest --basetemp $phaseTemp
.\.venv\Scripts\python.exe tests\local\live_acceptance.py --local
.\.venv\Scripts\python.exe scripts\export_contract.py --check
.\.venv\Scripts\python.exe scripts\export_response_schemas.py --check
.\.venv\Scripts\ruff.exe check ebrain scripts tests
.\.venv\Scripts\ruff.exe format --check ebrain scripts tests
.\.venv\Scripts\mypy.exe
```

The PostgreSQL suite applies the checked-in `0003` SQL to an existing `0002` database and checks that old records match. It also checks the exact-hash lookup and account isolation, the OAuth flow, stored hashes, code reuse, refresh races, connection revocation, remote tool provenance and stdio compatibility. Run `npm run api:check`, `npm run typecheck`, `npm run lint`, `npm test`, `npm run build` and `npm run build:harness` in `frontend` for the frontend checks.

## Owner steps to finish Phase 1

If the feature commit is still local, publish `feat/remote-mcp` to the existing repository and open a draft PR into `develop`. Use the [PR template](../.github/pull_request_template.md), title `feat(integration): [MVP 2] Add OAuth-backed remote MCP`, and link the Actions run from the PR's **Checks** tab.

```powershell
git push -u origin feat/remote-mcp
```

### 1. Verify account revocation before approving Gate 1

Remote credentials are bound to the browser session that authorized them. E-BRAIN checks Supabase on each remote request and before exchanging a code or rotating a refresh token. A confirmed ban or deletion automatically revokes the account's grants and pending codes. An expired, replaced or missing browser session also denies its credentials. Provider outages deny access while preserving credentials for a retry. A restarted or sleeping Render instance can require another consent flow. The installed CLI uses its existing independent session.

The feature requires no new runtime credential, auth-schema grant, background job, or hosting tier. It reuses the live Supabase check already used by the website. Caching a successful response would introduce a ban window. An auth-table trigger could persist events while nobody is connected, but depends on hosted setup privileges and controls for restores and disabled triggers. [Existing trigger evaluation](archive/scr/SCR-023-identity-lookup-signin-binding-and-sessions.md#findings-that-limit-the-design)

Before enabling unrestricted use, verify the hosted flow in a separate hosted test project with disposable secondary accounts. Connect a tool, ban the account, and check that both tool use and refresh are refused. Repeat with hard deletion and confirm another account still works. Keep credentials out of the evidence. Revoke remote credentials before lifting any ban to cover bans that start and end between requests. Review the PR and CI and give **Gate 1 approved, deploy** before promoting into `main`. [Revocation SQL and limitations](known-limitations.md#k-mcp-1-remote-account-revalidation)

If the hosted checks fail or every ban event must invalidate credentials even when no request observes it, keep production remote MCP off. A temporary owner-only spike would require an explicit allowlist of a single Supabase account UUID, checked at consent, code exchange, refresh and MCP access, with missing configuration denied. Verify a second account is refused before activating that mode. This is a fallback design and requires its own implementation and approval.

**Verify.** `checks`, `frontend`, `image` and `secrets` pass. The release PRs follow `feat/remote-mcp` → `develop` → `staging` → `main`. The production step follows the database migration below. [Contribution workflow](../CONTRIBUTING.md)

### 2. Take a read-only snapshot and apply migration 0003 in Supabase

Use an already connected local Claude Code or Codex account. This script saves IDs and counts for that account in the owner-controlled `.ebrain` directory. Pick `codex` if that is your existing connection. Pause new activity in the same workspace until after the comparison.

```powershell
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\phase1-before.json" --agent codex
```

In the **production** Supabase project, open **SQL Editor**. Confirm `select value from ebrain.app_meta where key = 'baseline';` returns `0002`. Open a new query, paste the complete [migration SQL batch](../deploy/sql/0003.sql), and run it once. This must happen before merging the release into `main`, because Render can deploy as soon as the checks pass.

**Verify.** The batch commits successfully. The readiness marker and Alembic version both return `0003` using the queries below. If the batch fails, save the redacted database error and hold the release.

```sql
select value from ebrain.app_meta where key = 'baseline';
select version_num from ebrain.alembic_version;
```

### 3. Deploy with the flag off, then enable it in Render

Promote `develop` through `staging` into `main` with merge commits. The approved production merge triggers deployment when it omits `[skip render]`. Check the deployed commit in Render, then fast-forward the permanent branches as described in the contribution guide. Keep `EBRAIN_REMOTE_MCP` absent or `off` for the first check.

```powershell
$phaseUrl = 'https://ebrain-uplb.onrender.com'
.\.venv\Scripts\python.exe scripts\preflight.py --url $phaseUrl
.\.venv\Scripts\python.exe scripts\workspace_snapshot.py "$env:USERPROFILE\.ebrain\phase1-after.json" --agent codex --compare "$env:USERPROFILE\.ebrain\phase1-before.json"
```

**Verify.** Preflight passes, the snapshot prints `Identical by ID.`, and the [MCP resource metadata](https://ebrain-uplb.onrender.com/.well-known/oauth-protected-resource/mcp) returns 404. The snapshot compares the current account's latest 200 sessions and up to 1,000 Mesh records. Compare before creating spike test data.

In **Render → ebrain → Environment**, set `EBRAIN_REMOTE_MCP=on` and save. Wait for the restart and any cold start. Render uses the existing Supabase GitHub sign-in configuration. An existing `/auth/web/callback` redirect allowed by Supabase is required.

```powershell
.\.venv\Scripts\python.exe scripts\preflight.py --url $phaseUrl --remote-mcp
```

**Verify.** The MCP metadata now returns JSON with resource `https://ebrain-uplb.onrender.com/mcp`. The authorization metadata lists registration, authorization, token and revocation endpoints. An unauthenticated `/mcp` request returns `401` and its `WWW-Authenticate` header links to the resource metadata.

### 4. Run SPIKE-1 from real clients

First open the [E-BRAIN web app](https://ebrain-uplb.onrender.com/new/) in your normal browser. Sign in yourself and accept the pilot notice if prompted. Use `https://ebrain-uplb.onrender.com/mcp` for every client. Keep any existing Claude Code or Codex stdio connection and use a distinct name such as `ebrain-phase1` for the remote test. Enter account credentials only in the normal browser's sign-in page.

| Order | Client | Where to add the URL |
|---|---|---|
| 1 | Claude.ai | Open **Customize → Connectors** and choose **Add custom connector**. Free accounts can add one custom connector. [Claude instructions](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) |
| 2 | ChatGPT | In a supported workspace, open **Plugins** and create a custom plugin with OAuth and the public URL. In legacy settings use **Apps → Create**. OpenAI documents write-capable MCP for Business and Enterprise/Edu and read/fetch support for Pro. Record any permission or plan restriction in the worksheet. [ChatGPT workspace instructions](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) |
| 3 | Cursor | Open MCP settings in the installed version and add a remote HTTP server URL. Record the version and where setup stops. The plan leaves Cursor's OAuth compatibility unverified. |
| 4 | Hermes | `hermes mcp add ebrain-phase1 --url https://ebrain-uplb.onrender.com/mcp --auth oauth` and, if needed, `hermes mcp login ebrain-phase1`. [Hermes instructions](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp) |
| 5 | Codex | `codex mcp add ebrain-phase1 --url https://ebrain-uplb.onrender.com/mcp`, then `codex mcp login ebrain-phase1`. Restart the client if required to load the new server. [Codex instructions](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) |
| 6 | Claude Code | `claude mcp add --transport http ebrain-phase1 https://ebrain-uplb.onrender.com/mcp`, then open `/mcp` and authenticate. A client that requires Client ID Metadata Documents can fail this spike. [Claude Code instructions](https://code.claude.com/docs/en/mcp) |
| Optional | Gemini CLI | Use `httpUrl` in a temporary MCP server entry and `/mcp auth ebrain-phase1`. Gemini web is outside this spike. [Gemini CLI instructions](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/tools/mcp-server.md) |

For each client, complete these checks in order.

1. Add the URL and let the client open sign-in in your normal browser.
2. Check that E-BRAIN consent names the right GitHub account. Click **Allow** and confirm the client can see six tools. For a tool rename or test config, make sure the chat selects the remote connection.
3. Say `Using E-BRAIN, call get_context.` Confirm the tool returns a result.
4. Say `Save this in E-BRAIN for the project spike-test: we decided the spike uses <tool name>. Quote my words.` Confirm that the session appears under the tool's name in **Activity → Sources** or in Mesh grouped by source. In the same signed-in browser, open [Connections API](https://ebrain-uplb.onrender.com/api/v1/connections) and keep the matching `label`, `state` and `last_write_at` fields as evidence.
5. Optional refresh check. After at least 70 minutes, run step 3 again. Record whether it worked without another sign-in.

A pass requires steps 1–4. Record the connector version or date, failing step and redacted error in the [spike worksheet](evidence/spike-1-remote-mcp.md). Share a screenshot of the saved synthetic session and the three connection activity fields. Exclude credentials, callback URLs with codes, cookies and private records. The API supplies the connection activity in Phase 1 because the connection cards arrive in Phase 2.

### 5. Prove local-client continuity and report the gate

In the **existing stdio** Claude Code or Codex connection, say `Using E-BRAIN, call get_context.` Verify a normal response with the existing installation. Send the deployed commit, preflight result, snapshot comparison, each spike row, and the stdio result to the implementer. If both Claude.ai and ChatGPT fail, pause the rollout and review the Supabase OAuth alternative with the owner. If remote MCP cannot run reliably on the free service, switch the flag off. The plan keeps the existing local setup available for failed Claude Code and Codex remote tests.

After evidence is captured, use the website's Forget action on the spike sessions if you no longer need the synthetic records. To revoke a pilot tool, remove it through the tool's OAuth disconnect flow or use the site's **Sign out everywhere** to end all connections for the signed-in account.

## Switch off or roll back

For an operational stop, set `EBRAIN_REMOTE_MCP=off` in Render and wait for the restart. Verify that `/mcp` and discovery return 404. Reconnecting after the restart requires browser consent again.

For an approved rollback to code older than `0003`, switch the flag off first, then run this SQL in the hosted SQL Editor before rolling back the application. It preserves memory records and changes their source classification to web so the old code can read them. Keep the expanded schema in place. Take a read-only workspace snapshot before and after.

```sql
begin;
update ebrain.memory_session set agent_kind = 'WEB' where agent_kind = 'MCP';
update ebrain.mcp_grant set revoked_at = now() where revoked_at is null;
update ebrain.mcp_token set revoked_at = now() where revoked_at is null;
commit;
```

The pilot data deletion procedure includes the new workspace-scoped rows and the global `mcp_client` table. [Owner release manual](frontend-migration/owner-release-manual.md#pilot-data-deletion-on-9-jan-2027)
