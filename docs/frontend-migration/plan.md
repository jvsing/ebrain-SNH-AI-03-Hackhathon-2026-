# E-BRAIN: Streamlit to React migration plan

**Status: EXECUTION READY** (5 Dec 2026). One independent reviewer without project history reported 20 findings (2 blocker, 11 major, 7 minor; verdict "ready after fixes"); all are addressed here. The fixes were not reviewed a second time. The SQL of section 6.1 was then run on a disposable PostgreSQL 17 (non-superuser table owner, separate account-admin role): row visibility, revocation on ban, no revival on unban and revocation on deletion behaved as specified; hosted Supabase is still unverified (A-02). No application code of this plan exists. Planning only: nothing here is implemented.
Companions: [decisions.md](decisions.md) (why) and [organization-model.md](organization-model.md) (future design).
Owner decisions are `D-nn`, engineering recommendations `E-nn`.

## 0. Rules for the implementing agent

1. Read this file, `decisions.md`, [PROGRESS.md](../../PROGRESS.md), [repository structure](../repository-structure.md),
   [development](../development.md) and [known limitations](../known-limitations.md). Do not read `docs/archive/`.
2. Never merge into `main`, deploy, change Render or Supabase settings, run SQL on the hosted database, or call the
   live service, without the owner's explicit approval for that step. **No keep-alive requests, ever.**
3. Never automate GitHub sign-in. Signed-in tests use the stand-in auth server (`tests/fake_auth.py`).
4. Never forget or delete anyone's data. All test data is invented and labelled `SYNTHETIC`.
5. The Streamlit site stays working and tested until the removal conditions of §14 are met.
6. Do not change `ebrain/engine/`. Do not change the behaviour of existing API operations or MCP tools.
7. Report passed, failed and skipped counts exactly. Old results never count as verification of the new site.
8. Ask the owner only if a product decision is truly missing; decide engineering matters and record them in
   `decisions.md`.

## 1. Baseline

| Item | State on 5 Dec 2026 |
|---|---|
| `main` | `18053eb` (PR #24, merged with `[skip render]`, checks passed) |
| Live service | `2c6abae`, database baseline `0002`. **PR #24 has never been deployed** |
| Planning branch | `docs/frontend-migration-plan` (local on the owner's computer) holds this folder |
| Stack | Python 3.12, FastAPI, Streamlit 1.68, PostgreSQL (Supabase), Supabase Auth (GitHub), one Docker web service on Render free |

| Capability | Live verified (old site) | Locally verified at `18053eb` | Not verified / broken |
|---|---|---|---|
| Sign-in, notice, isolation, ban, deletion | yes (4 Dec) | yes | the PR #24 website on live |
| Engine, API, Forget | yes (84/84 live, 4 Dec) | 580 tests, 84/84 local | |
| Claude Code and Codex continuity | yes, command-line sessions | | interactive panels partly |
| Eight owner manual tests | owner reports passed (old website) | | not on PR #24 or any new site |
| Demonstrations A and B | | payloads proven on the engine | never run by live agents |
| Owner's local Claude Code connection | | | **broken**: session file "Access is denied" |
| Rollback, startup time budget, macOS, Linux end to end, Safari, Firefox | | | never verified |

Measured facts to design from: first request after sleep about 23 s (5 Dec); typical live request median
0.25–0.34 s (4 Dec). From the code: every private request calls the auth server and opens a new database
connection; most reads load the whole workspace; Home makes `me`, `memories`, `sessions`, `conflicts` one after
another; the web sign-in keeps only the access token, in process memory.

Known open limits that stay: command-line sessions revive after unban; deleting a sign-in account keeps its data.
**Pilot ends 26 Dec 2026 08:00 IST. Stop line: if §13's cutover criteria are not met by 18 Dec 2026, do not switch
the live site; Streamlit stays (D-01).**

## 2. Objective, scope, non-goals

**Objective:** a React website with full parity, sign-in that survives reloads and restarts, and measurably less
server work, at ₹0 (D-02, D-17).

**In scope:** the 17 decisions, delivered as 17 pull requests, plus one final test-and-fix pull request.

**Non-goals:** unlocking Add/Ask Memory; an Ask page; any organization feature; phones and tablets; terminal-free
setup; restore progress reporting; web capture switch; account or data deletion; the 2D knowledge map; engine,
retrieval or MCP changes; removing Streamlit; any paid service; server-run AI.

## 3. Architecture

```text
TODAY                                         TARGET (one process, one Docker service)
Browser ─ websocket ─ Streamlit script        Browser ─ HTTPS ─ React app (static files)
              │ HTTP (bearer, loopback)                 │ fetch /api (cookie + CSRF)
              ▼                                          ▼
        FastAPI /api ─ engine ─ PostgreSQL        FastAPI /api ─ engine ─ pool ─ PostgreSQL
CLI/MCP ─ bearer ─┘                            CLI/MCP ─ bearer (unchanged)
                                               Streamlit stays mountable as the fallback
```

Switch (D-01, E-15), environment variable `EBRAIN_UI`:

| Value | `/` | `/new` |
|---|---|---|
| `streamlit` (default, also when unset) | Streamlit | React |
| `react` | React; Streamlit is not mounted | redirects to `/` keeping the rest of the path and query |

Unchanged in both: `/api/*`, `/connect.ps1`, `/connect.sh`, `/download/<wheel>`, `/ebrain-auth/*` (Streamlit
sign-in), and `/?memory=<id>`, `/?snapshot=<id>` record links.

## 4. Repository structure

```text
frontend/                     React application (new)
  package.json  package-lock.json  vite.config.ts  tsconfig.json  eslint.config.js  index.html
  src/app/          router, providers, shell, guards
  src/features/     auth, notice, home, connect, activity, records, add, mesh, coming-soon, compatibility
  src/components/ui shadcn-style primitives (copied source, no runtime generator)
  src/lib/          api (schema.d.ts generated, client, errors), format, links, scope, session
  src/content/      compatibility.json, coming-soon.json
  src/styles/       tokens.css, index.css, mesh-theme.css
ebrain/spa.py                 serves the built app, headers, base path
ebrain/setup_info.py          commands and prompts of Agent setup, used by both websites
ebrain/auth/web_session.py    cookie, CSRF, encryption, web sign-in routes
ebrain/db/pool.py  ebrain/db/sessions.py
ebrain/db/migrations/versions/0003_web_session.py
scripts/dev_server.py         local only: app + disposable database + stand-in sign-in
scripts/perf_baseline.py      before/after measurements
scripts/export_compatibility.py   writes docs/compatibility.md from compatibility.json
tests/ui/                     Python Playwright tests of the React app
```

Naming: React components `PascalCase.tsx`, other files `kebab-case.ts`, one feature per folder, features import
`components/` and `lib/` but not each other. Python conventions as today. `ebrain/web/` stays the Streamlit site and
the Mesh sources.

## 5. Dependencies and configuration

Exact versions. They were installed, type-checked and built together in a trial on 5 Dec; its `package.json` and
`package-lock.json` are in [version-trial/](version-trial/) (trial shell: 109 KB gzip JavaScript). PR-01 must
reproduce this. Pin without `^`, commit `package-lock.json`, install with `npm ci`:

| Runtime | | Development | |
|---|---|---|---|
| react, react-dom | 19.3.1 | typescript | 5.9.3 |
| react-router | 8.5.3 | vite | 8.4.1 |
| @tanstack/react-query | 5.108.5 | @vitejs/plugin-react | 6.3.1 |
| openapi-fetch | 0.17.0 | tailwindcss, @tailwindcss/vite | 4.3.5 |
| radix-ui | 1.8.2 | openapi-typescript | 7.13.0 |
| class-variance-authority | 0.7.1 | vitest | 5.1.2 |
| clsx | 2.1.1 | jsdom | 31.0.1 |
| tailwind-merge | 3.7.3 | @testing-library/react, /dom | 16.3.3, 10.4.1 |
| lucide-react | 1.88.0 | @types/react, react-dom, node | 19.3.3, 19.3.0, 24.19.4 |
| | | eslint, typescript-eslint, eslint-plugin-react-hooks | 10.16.0, 8.74.0, 7.1.1 |
| | | axe-core | 4.14.1 |

Node **24.23.0** (`frontend/.nvmrc`, `engines: ">=22.22.0"`, image `node:24.23.0-alpine`). Python adds
`psycopg-pool==3.3.3` to `requirements.txt`, then `python scripts/lock.py`. The downloadable client keeps the same
file list and dependencies, but its **bytes change** because it bundles `auth/supabase.py`, `contracts/views.py`
and `settings.py`. Those files must never import server-only modules; run `tests/web/test_cli_package.py` and
`tests/cli` in every PR that touches them. `mcp`, `psycopg-pool` and the server packages never enter that list.

| Variable | Default | Meaning |
|---|---|---|
| `EBRAIN_UI` | `streamlit` | which website owns `/` |
| `EBRAIN_SESSION_KEY` | unset | at least 32 random characters; without it web-session sign-in answers "not configured" and Streamlit is unaffected |
| `EBRAIN_UI_DIST` | `/app/frontend-dist` (image), `frontend/dist` (local) | built app |
| `EBRAIN_DB_POOL_MAX` | `5` | pool size |

`settings.py` validates them; `.env.example` and `render.yaml` (`EBRAIN_SESSION_KEY: generateValue: true`) are
updated. No secret is ever a `VITE_*` variable: the frontend has **no** build-time configuration.

## 6. Authentication and sessions (D-11, D-12, D-13; E-02…E-06)

### 6.1 Table (migration `0003`, expand only)

```sql
create table ebrain.web_session (
  id uuid primary key default gen_random_uuid(),
  token_hash bytea not null unique,              -- SHA-256 of the cookie value
  user_id uuid not null,                          -- no FK: a session exists before the notice is accepted
  supabase_session_id text not null,
  access_token_enc bytea,                         -- null once revoked
  refresh_token_enc bytea,
  access_expires_at timestamptz not null,
  created_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now(),
  expires_at timestamptz not null,                -- created_at + 7 days, never extended
  revoked_at timestamptz,
  revoke_reason text check (revoke_reason in ('SIGNED_OUT','SIGNED_OUT_EVERYWHERE','EXPIRED','IDLE',
                                              'REFUSED','BANNED','DELETED','REFRESH_REFUSED')),
  check (revoked_at is not null or (access_token_enc is not null and refresh_token_enc is not null))
);
create index web_session_user on ebrain.web_session (user_id) where revoked_at is null;
alter table ebrain.web_session enable row level security;
alter table ebrain.web_session force row level security;
create policy own_session on ebrain.web_session to ebrain_app
  using (user_id = nullif(current_setting('app.user_id', true), '')::uuid
         or token_hash = decode(nullif(current_setting('app.web_session', true), ''), 'hex'))
  with check (user_id = nullif(current_setting('app.user_id', true), '')::uuid);
grant select, insert, update, delete on ebrain.web_session to ebrain_app;
update ebrain.app_meta set value = '0003' where key = 'baseline';
```

Ban and deletion, in the same migration. The condition is **inside the SQL**, because hosted SQL is rendered
offline (`scripts/render_sql.py`) where Python cannot look at the database:

```sql
do $do$
begin
  if to_regclass('auth.users') is null then
    return;
  end if;
  execute 'create policy owner_revoke on ebrain.web_session to current_user using (true) with check (true)';
  execute $fn$
    create function ebrain.revoke_web_sessions() returns trigger language plpgsql security definer
    set search_path = pg_catalog as $body$
    begin
      if tg_op = 'DELETE' then
        update ebrain.web_session
           set revoked_at = now(), revoke_reason = 'DELETED', access_token_enc = null, refresh_token_enc = null
         where user_id = old.id and revoked_at is null;
        return old;
      end if;
      if new.banned_until is not null and new.banned_until > now() then
        update ebrain.web_session
           set revoked_at = now(), revoke_reason = 'BANNED', access_token_enc = null, refresh_token_enc = null
         where user_id = new.id and revoked_at is null;
      end if;
      return new;
    end
    $body$
  $fn$;
  execute 'revoke all on function ebrain.revoke_web_sessions() from public';
  execute 'create trigger ebrain_revoke_on_ban after update of banned_until on auth.users '
          'for each row execute function ebrain.revoke_web_sessions()';
  execute 'create trigger ebrain_revoke_on_delete after delete on auth.users '
          'for each row execute function ebrain.revoke_web_sessions()';
end
$do$;
```

Errors in the trigger are **not** swallowed. Rollback SQL (`deploy/web-session-rollback.sql`): drop both triggers and
the function; the table may stay.

**Tests must not rely on superuser rights.** Create a minimal `auth.users(id uuid primary key, banned_until
timestamptz)` before migrating; after migrating, move ownership of `web_session` and the function to a new role
`ebrain_test_owner` (`nosuperuser nobypassrls`), recreate `owner_revoke` for it, and perform the ban and deletion as
a third role that has rights only on `auth.users`. Existing assertions to update: `tests/test_database.py:100`
(table count 16 → 17) and the baseline `"0002"` at lines 122 and 143 (→ `"0003"`, keeping an upgrade-from-`0002`
case).

**Token lifecycle.** Every revocation nulls both token columns. When a session is revoked for `EXPIRED`, `IDLE` or
replacement by a new sign-in in the same browser, first attempt `logout?scope=local` (failure is logged by type and
ignored). At each sign-in delete that user's rows revoked or expired more than 7 days ago. Add
`delete from ebrain.web_session where user_id = '<id>';` to the account-deletion steps in known limitations and the
whole table to the 9 Jan 2027 pilot deletion.

### 6.2 Keys and cookie

From `EBRAIN_SESSION_KEY`, HKDF-SHA256 derives two keys, info `ebrain/web/tokens/v1` and `ebrain/web/csrf/v1`.
Tokens: AES-256-GCM, random 12-byte nonce prefixed, associated data = session `id` plus `access` or `refresh`.
Cookie `__Host-ebsid`: 32 random bytes (url-safe), `Secure; HttpOnly; SameSite=Lax; Path=/; Max-Age` = seconds to
`expires_at`. A new value at every sign-in. Nothing else is stored in the browser (no local or session storage of
tokens, identity or memory).

### 6.3 Sign-in flow

1. `GET /auth/web/start[?memory=<uuid>|?snapshot=<uuid>]`: as `BrowserSignIn.start` (server-held PKCE verifier,
   per-flow `__Host-ebwflow-<state>` binding cookie, 5 minutes, single use, 500 pending). Only one canonical record
   link is kept as a return target.
2. `GET /auth/web/callback?flow&code`: verify binding, consume flow, exchange code (new method
   `SupabaseAuth.exchange_session` returning access token, refresh token, lifetime), run `principal()` (the existing
   admission rule), insert the session, set the cookie, `303` to `<base>/records/memory/<id>`,
   `<base>/records/snapshot/<id>` or `<base>/`. `<base>` is `/new` or empty.
3. Failures: `303` to `<base>/sign-in?error=failed|not-eligible|unavailable`. No other redirect target is possible.
   Responses carry `Cache-Control: no-store`, `Referrer-Policy: no-referrer`. Codes and cookies are never logged.

### 6.4 Every cookie-authenticated request

1. Look up by hash (`app.web_session`). Absent or revoked → `401 UNAUTHENTICATED`, cookie cleared.
2. `now >= expires_at` → revoke `EXPIRED`; `now - last_seen_at >= 24h` → revoke `IDLE`; both `401`.
3. If the access token expires within 60 s, refresh it with **the one refresh procedure** below.
4. `principal(access)` live (E-03). `Unauthenticated`: run the refresh procedure once (unless step 3 just did), then
   ask again; still refused → revoke (`BANNED` when the account is banned, otherwise `REFUSED`). `NotEligible` →
   revoke `REFUSED`, `403 ACCOUNT_NOT_ELIGIBLE`. `AuthUnavailable` → `503 AUTH_UNAVAILABLE`, session untouched.
   Revocation is permanent.

   **Refresh procedure** (one process, so locking is in process): take a `threading.Lock` for this session id
   **before** borrowing any connection; re-read the row; if its access token differs from the one the caller held,
   or is no longer near expiry and was not just refused, use it and stop. Otherwise call
   `POST /auth/v1/token?grant_type=refresh_token` **outside any database transaction**, then store both new tokens in
   one short transaction (retry the write up to 3 times; if it still fails answer `503`; the next use may then be
   refused and the person signs in again). Refused → revoke `REFRESH_REFUSED`. `AuthUnavailable` → `503`, row
   untouched. No database transaction or row lock ever spans a network call. Eight parallel requests at expiry cause
   exactly one refresh.
5. Update `last_seen_at` if older than 60 s, **unless** the request carries `X-EBrain-Background: 1`.

Order of credentials: if an `Authorization` header is present the existing bearer path runs and the cookie is
ignored (CLI, MCP, Streamlit unchanged). Else the cookie. Else `401`.

### 6.5 CSRF and browser protections

For every cookie-authenticated method other than `GET` and `HEAD`, require all of: `Origin` equal to the configured
`app_url`; `Sec-Fetch-Site` absent or `same-origin`; `Content-Type: application/json` when there is a body;
`X-CSRF-Token` equal (constant time) to base64url(HMAC(csrf key, session id)). Otherwise `403 CSRF_REJECTED`.
Bearer requests need none. No CORS headers are added.

SPA responses carry: `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'
'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none';
frame-ancestors 'none'; form-action 'self'`, plus the existing security headers. React text nodes only:
`dangerouslySetInnerHTML`, `eval` and markdown rendering of stored text are forbidden (lint rule and test).

### 6.6 Sign-out

The two logout routes check **only** the cookie row and CSRF; they do not require the live `principal()` of §6.4, so
they work while the auth server is failing.

1. If the access token is near expiry, run the refresh procedure (ignore `AuthUnavailable` and continue).
2. Call `logout?scope=local` (Sign out) or `scope=global` (Sign out everywhere, E-05). New method
   `SupabaseAuth.logout(token, scope)` returns success only on a **2xx** (the existing `sign_out`, used by
   Streamlit, is unchanged).
3. Verify: ask the auth server about the old token; only a refusal gives `confirmed: true`.
4. Always revoke locally, whatever happened: this row (`SIGNED_OUT`), or every row of the user
   (`SIGNED_OUT_EVERYWHERE`); clear the cookie.

| Result | Message |
|---|---|
| Sign out, confirmed | "Signed out." |
| Sign out, not confirmed | "Signed out of this browser. The sign-out could not be confirmed with the sign-in service." |
| Everywhere, confirmed | "Signed out everywhere. Connected agents need `ebrain login` again." |
| Everywhere, not confirmed | "All browser sessions of this website are ended, but **connected agents may still be signed in**. Sign in and try again." |

The everywhere dialog says before confirming: "This signs out every browser **and every connected agent**."

## 7. API changes

All existing operations keep paths, schemas, codes and bearer behaviour. `ebrain/contracts/api.py` gains a second
security scheme (`webSession` cookie plus CSRF) on every private operation, and these operations;
`CONTRACT_VERSION` becomes `0.2.0`; regenerate the YAML.

| Operation | Auth | Response |
|---|---|---|
| `GET /api/v1/session` | cookie only | `SessionView {me: Me, csrf_token, expires_at, idle_expires_at}`; `401` none, `403` not eligible, `503` cannot be confirmed. Never compressed |
| `POST /api/v1/session/logout` | cookie + CSRF | `LogoutResult {confirmed: bool}` |
| `POST /api/v1/session/logout-all` | cookie + CSRF | `LogoutResult` |
| `GET /api/v1/overview` | cookie or bearer, notice required | `Overview {recent_memories: MemorySummary[≤5], recent_sessions: SessionSummary[≤5], conflicts: int, agents: AgentStatus[2], has_agent_data: bool, revision: int}`; one workspace load; same ordering and values as the three operations it replaces |
| `GET /api/v1/agents/status` | same | `AgentStatusList {items:[{agent_kind: CLAUDE_CODE\|CODEX, session_count, last_received_at\|null}], server_time}`; `last_received_at` = `max(evidence_item.observed_at)` (server-set) over non-forgotten evidence of non-forgotten sessions, grouped by the session's agent kind; `session_count` counts those sessions. One grouped SQL query, **no** workspace load. `submitted_at` must not be used: it is set only when a session is first created, and agents reuse session ids |
| `GET /api/v1/setup` | signed in | `SetupInfo {server, windows_command, unix_command, restore_windows_command, restore_unix_command` (with `{days}`)`, restore_periods:[7,14,30,50], restore_min:1, restore_max:3650, restore_prompt, demo_save_prompt, demo_ask_prompt, manage_commands:{windows[],unix[]}, disconnect_commands:{windows[],unix[]}, manual_install:{windows,unix}, package_path, package_file}` |

Error codes used by the web client (port of `client.classify`): `401` signed out; `403 ACCOUNT_NOT_ELIGIBLE`;
`403 CSRF_REJECTED` (refetch the session once, then show an error; never auto-repeat a write); problem `404` record
unavailable; bare `404`/`405`/`501` operation not offered; `409 NOTICE_ACKNOWLEDGMENT_REQUIRED`;
`409 REVISION_CONFLICT` stale preview; other `409`; `422`; `429`; `503`; other 5xx; network failure before sending
("nothing was sent"); no answer after sending a write ("it is **not known** whether the change was applied").

## 8. Performance (D-17, E-07, E-08)

**Honest limits:** Render free sleeps after 15 idle minutes. While it sleeps the browser shows its own blank wait;
the app cannot draw anything. Say so in README, onboarding, reviewer notes and on the sign-in page ("The first
visit after a quiet period can take up to a minute"). In the app, any request still running after 4 s shows "Still
working. The free server may be waking up." Never claim instant loading. No pings.

Changes: `psycopg_pool.ConnectionPool` (min 1, max `EBRAIN_DB_POOL_MAX`, check on checkout,
`prepare_threshold=None`; every setting stays transaction-local, and a test proves none survives into the next
checkout); the role check of `_SETUP` stays per transaction; `overview`; `agents/status`; gzip for static files and
for JSON except `/api/v1/session`; hashed assets `Cache-Control: public, max-age=31536000, immutable`,
`index.html` `no-store`, API `no-store`; routes lazy-loaded, the Mesh in its own chunk; independent queries in
parallel.

Client cache: `staleTime: 0`, `gcTime: 0`, refetch on window focus; reads retry once on network or `503`; writes
never retry. On sign-out, `401`, `403`, account change or a confirmed (or unknown) Forget: `queryClient.clear()`,
delete `window.__ebrainMeshMemory`, close open dialogs, and post to `BroadcastChannel("ebrain")` so other tabs do
the same.

Budgets. `scripts/perf_baseline.py` is written in **PR-01** and run on the unchanged request path (before PR-04):
disposable database, synthetic workspaces of 100 and 1,000 memories, stand-in auth with 60 ms added delay,
30 warm runs; `--browser` measures page timings with Python Playwright. Record the "before" in
`docs/frontend-migration/performance.md`. "Private requests" excludes the public `ready`; Home asks `ready` only
when workspace tools are opened.
Targets are targets, not measurements:

| ID | Budget |
|---|---|
| B1 | Home needs at most 2 private requests and 2 auth-server calls (today: 4 and 4) |
| B2 | 0 new database connections per warm private request |
| B3 | `overview` p95 at most 60 % of the summed p95 of the calls it replaces |
| B4 | Initial JavaScript at most 180 KB gzip without the Mesh chunk (trial shell: 109 KB) |
| B5 | Warm Home content visible within 1.0 s p75 locally, 1,000 memories (`perf_baseline.py --browser`) |
| B6 | Mesh median frame rate not more than 10 % below the Streamlit-hosted Mesh on the same computer, comparing `benchmark_mesh_component.py` with the new `benchmark_mesh_react.py` in one sitting; worst frames reported for both |
| B7 | Image boots and serves both sites at 512 MB / 0.1 CPU; idle memory recorded and below 400 MB |

A missed budget is reported with numbers; B1, B2 and B7 block release.

## 9. Design system (D-04, D-16)

Tokens in `src/styles/tokens.css`, selected by `prefers-color-scheme` (no in-app switch):

| Token | Light | Dark |
|---|---|---|
| background / surface | `#FFFFFF` / `#F7F7F7` | `#000000` / `#101010` |
| text / primary action | `#111111` / `#000000` | `#F5F5F5` / `#FFFFFF` |
| link and focus / border | `#2455D6` / `#E5E5E5` | `#8AB4FF` / `#292929` |
| code background / code text | `#F7F7F7` / `#404040` | `#151515` / `#D4D4D4` |
| ok / warn / error | `#166534` / `#92400E` / `#B91C1C` | `#86EFAC` / `#FCD34D` / `#FCA5A5` |

Radius 8 px; system font stacks only; no third-party request; icons from lucide, never as the only carrier of
meaning. Status is always glyph **and** word, using the exact labels of `ebrain/web/logic.py`
(`STATUS_LABELS`, `CONFIDENCE_LABELS`, `ACTION_LABELS`, `status_label` rules, only a fresh accepted record in
effect reads "current"). Times in IST as `fmt_time` does.

Primitives: Button (one primary per view), Card, PageHeader, StepCard, LockedCard, Tabs, Input, Textarea, Select,
Checkbox, RadioGroup, Dialog, AlertDialog, Badge/StatusBadge, Notice (info, warning, error, success, empty;
`aria-live`), CodeBlock with Copy, Skeleton, EmptyState, ErrorState with Retry, DisclosureSection.

States on every data view: **loading** skeleton (after 150 ms); **empty** with the next action; **error** with safe
text, reference code and request id, Retry for reads; **success**. A failed read is never shown as "empty".

Desktop only: designed for 1280–1920 px, usable from 1024 px. Below 1024 px show one notice: "E-BRAIN is designed
for desktop. Phones and tablets are not supported." Content is not blocked.

Accessibility: full keyboard use, visible focus, labelled controls, landmarks, headings in order, WCAG AA contrast
in both themes, `prefers-reduced-motion` honoured; axe-core reports no serious or critical violation on any route.

## 10. Routes, pages and parity

Shell (D-06): left navigation **Home · Mesh · Activity · Connect**; footer **Coming soon · Compatibility**; account
menu (GitHub login, "Check session again", Sign out, Sign out everywhere). Router basename comes from
`<meta name="ebrain-base">` written by `ebrain/spa.py`.

Gates, in order: session loading → **unconfirmed** → signed out → notice not acknowledged → app. At the gates no
other page or menu is reachable on any URL.

- **Unconfirmed** (`503`, network failure or an unexpected answer from `GET session`): "Your session could not be
  confirmed. Nothing is shown until it can be." with Retry. Nothing private is rendered or kept. It applies again
  if a later session check fails.
- `403` leads to the sign-in page with the not-eligible message.

**Fields and texts rule:** unless this table says otherwise, every page shows exactly the fields, labels, notices
and warnings of the named `ebrain/web/ui/*.py` module. In particular evidence cards (`common.evidence_card`) show
role, trust, independence, the echo marker, source label and kind, submitting agent, author, origin, observed
time, evidence ID, the quote and "Open source session"; version lists mark "latest recorded version" or
"earlier version"; submission results show every decision and every notice code.

| Route | Replaces | Content and behaviour | API | Specific states and tests |
|---|---|---|---|---|
| `/sign-in` | signed-out screen | Pilot notice text and dates; "Sign in with GitHub" (plain link to `/auth/web/start`, keeping a record link); cold-start and cookie sentences (E-13); error messages for the three codes; folded system status | `ready` | `?error=` shows fixed texts only; unconfigured shows warning; a record link survives sign-in |
| gate | `notice_page` | Server notice text and version, checkbox, "Acknowledge and continue" disabled until ticked | `notice`, `me/notice` | version change `409` reloads the notice |
| `/` setup mode (D-05) | Home | when `has_agent_data` is false: "Connect your agent" primary action, Knowledge Map panel, two locked cards, synthetic demo with consent checkbox | `overview`, `demo/load` | demo needs the tick; one POST; decisions listed |
| `/` dashboard | Home | Knowledge Map panel (decorative art, `aria-hidden`), locked cards, up to 5 memories ("Open record"), up to 5 sessions ("Open source"), conflict count with link, "View all" to History, folded workspace tools (demo, account and workspace IDs, readiness) | `overview`, `ready` | failed read never reads as empty; hostile text literal; no write on open |
| locked cards (D-03) | same | "Add Memory" and "Ask Memory", "Coming soon on the website", guidance naming `submit`, `ask`/`get_context`, `get_evidence`, copyable prompts exactly as `home.py` | none | no link to an add or ask page |
| `/connect` (D-07…D-10) | `agents.py` | see below | `setup`, `agents/status` | |
| `/activity/sessions` | Sources list | project filter, Refresh, one compact line per session, plural "evidence item(s)" | `sessions` | empty points to Connect |
| `/activity/sessions/:id` | session detail | metadata; "A stored session is evidence, not yet memory…"; evidence items with trust, injection flag, redaction count, full content; "Add a memory from a quote in this session"; Forget session and Forget evidence | `sessions/{id}`, forget | 404 reads "Unavailable" |
| `/activity/conflicts` | Conflicts | project filter; per conflict: kind glyph and word, subject, predicate, scope, sides side by side (stacked if more than two), evidence per side folded; **no way to pick a winner**; "Add evidence about this" prefills add | `conflicts` | |
| `/activity/history` | History | search words, project, status; "Valid at" and "Known at" date and IST time (time without date warns and is ignored); Reset; historical banner "read-only, not necessarily true now"; shown-clock line; recorded versions; open current record | `memories`, `memories/{id}` | no clock params after Reset; past never labelled current |
| `/records` | Evidence form | paste link or ID, kind choice for a bare ID; only the ID is taken, the pasted address is never opened | none | port of `parse_link`, `parse_uuid` |
| `/records/memory/:id` | Evidence (memory) | card (value, project, scope, layer, validity, explanation and reason code), memory ID, evidence cards with quote and "Open source session", relations, versions, Forget memory | `memories/{id}` | unknown, foreign, forgotten and malformed look identical |
| `/records/snapshot/:id` | Evidence (answer) | question, clocks, rule set, snapshot ID; Supporting, Opposing, Missing; `unavailable` notice without counts | `evidence/{id}` | |
| Forget (dialog on the three targets) | `forget.py` | preview first (sessions, evidence, memories, dependents, warnings); irreversible text and checkbox; confirm with `expected_revision`; receipt, "does not claim provider backups are erased"; stale → new preview; unknown outcome said plainly; then clear all caches | `forget/preview`, `forget/confirm` | exactly one confirm per preview |
| `/add` (no menu entry) | `add.py` | only from a conflict or a stored session (a direct visit without that context shows how to add through an agent); every field of `add.py` including advanced ones; up to 5 claims; Preview (`dry_run`), Save, New entry; same validation and idempotency key rules as `logic.build_submission`, `fingerprint`, `save_key` | `submissions` | unchanged draft cannot be saved twice; lost answer resends the same key |
| `/mesh` | `mesh_page.py` | §11 | `graph`, `ask`, `evidence`, `memories/{id}` | §11 |
| `/coming-soon` | Coming soon | text only from `coming-soon.json` (exported from `coming_soon.py`), corrected per E-12; no controls or dates | none | |
| `/compatibility` | new | matrix of §12 | none | equals `docs/compatibility.md` |
| `/?memory=` `/?snapshot=` | record links | redirect to the record route; signed out keeps the target through sign-in | | works under `/` and `/new` |
| `/ask` | hidden Ask page | **not built** (E-11); unknown routes show "Page not found" | | |

### Connect page (highest priority)

One page, four numbered step cards, texts as in `ebrain/web/ui/agents.py` unless stated:

1. **Choose your starting point:** "Start fresh from today" (default; nothing old is read or sent) or "Restore my
   previous knowledge" with period 7, 14 (default), 30, 50 days or Custom (1–3650). Explain: sessions are listed in
   the terminal, nothing is sent without typing **yes**, your agent reads them and uses your allowance (D-09).
2. **Run one command** (D-08): tabs "Windows" and "macOS or Linux" (preselect by user agent, never hide one), each
   with its compatibility badge from §12; normal PowerShell, not "as administrator"; the command from
   `setup` (restore variant with the chosen days); Copy button; link to read each script; folded "What the command
   does" and "Install by hand" (package download).
3. **Answer the installer:** notice `yes`; GitHub sign-in per agent; capture question: press **Enter** to keep it
   off; (restore) type `yes`, then the restore prompt with Copy; restart agents.
4. **Check that it works:** the two demo prompts; **live status** per agent:
   - Poll `agents/status` with `X-EBrain-Background: 1` every 5 s for 2 minutes, then every 15 s up to 10 minutes,
     only while the tab is visible; then stop and offer "Check again".
   - The first answer is the baseline. "Waiting for the first thing from Claude Code…" becomes "✓ Received just
     now" when `last_received_at` is later than the baseline. Older data reads "Received before: <time>".
   - Wording says **received**, never "connected" or "remembered"; keep "Connecting creates no memory".

Folded below: "When is something remembered?" with capture commands (D-10: off by default; the page never claims
capture is on or off, no switch), "What your agent can do" (six tools), "Disconnect", and "If your agent says the
stored session cannot be read" (logout and login commands).

## 11. Memory Mesh integration (D-15, E-09)

- `scene.js` is not modified. `mesh.js` changes only if a React-hosting defect requires it, and then both sites must
  pass the browser tests.
- Build: a small Vite plugin exposes `virtual:memory-mesh` = `scene.js` followed by `mesh.js` (as
  `component.component_js()` does) with types in `src/features/mesh/mesh.d.ts`.
- Host: `<div data-testid="ebrain-mesh-host">` with an open shadow root containing `mesh.css`, then
  `mesh-theme.css`, then the mount element. Call `memoryMesh({data, parentElement, setTriggerValue})` on mount and on
  every data change; call the returned cleanup on unmount (React strict mode must not create two scenes).
- `data`: `{graph: JSON string without generated_at, height, find: JSON string|null, detail: JSON string|null}`.
  Port from `component.py` and apply before sending: `view_model` (including `open_path` hardening and
  `open_path_rejected`), `find_view`, `detail_view`, `safe_open_path`, `offered_links`, and the height clamp
  360–1600 (default 640). Under `/new`, a modified click (new tab) on a record link still opens the root address,
  that is Streamlit, until cutover; say so in the PR.
- Test harness: a second Vite entry `harness.html`, built only for tests into `frontend/dist-test` and never copied
  into the image, with the controls of the Streamlit test script (`?v1`, `?hostile`, "Next data" steps).
- Events (`setTriggerValue(name, value)`): `find {question, project, scope}`; `open "<uuid>"`;
  `close "find"|"detail"`; `navigate "<path>"`. Validate shapes as `component.parse_event`; a link is followed only
  if `safe_open_path` and `in_app_query` (ported) accept it **and** it was offered in the current data; it routes
  inside the app.
- Orchestration (port of `mesh_page.py`): graph = `GET graph?grouping=source&include_evidence=true&limit=1000&pin=…`
  (opened memory first, then answers, at most 10). On `find`: new sequence, `POST ask`; no `snapshot_id` → "Search
  is unavailable. Try again."; remember only request, snapshot id, answer ids, context choices, unknown, revision;
  read the snapshot; graph revision changed → "Your memory changed since this search. Search again."; snapshot
  unavailable or 404 → "Part of what answered this is no longer available." On `open`: `GET memories/{id}`; 404 →
  "This record is not available." In a truncated graph, refetch with related memories pinned and use it only if the
  revision matches. Late replies for a replaced or closed search are ignored. Refresh refetches everything.
- `find`/`detail` objects: TypeScript port of `ebrain/web/mesh/panels.py`. `scripts/export_panel_fixtures.py` writes
  synthetic inputs and the Python outputs to `frontend/src/features/mesh/fixtures.json`; a Vitest test requires
  deep equality; CI fails if the fixtures are stale.
- Page around the canvas: synthetic and truncated notices, revision and time line, Refresh, "Open a record without
  the canvas" (keyboard path), empty state pointing to Connect, a clear message if WebGL or the component fails.
- Restyle (`mesh-theme.css`): panels, find box, controls, key, evidence view, typography. The 3D stage stays dark in
  both themes; controls outside it follow the theme. Class names, `data-*` attributes and panel wording stay.
- The 2D map button stays disabled "Coming Soon".

## 12. Platform compatibility (D-16)

`frontend/src/content/compatibility.json` is the single source; `scripts/export_compatibility.py [--check]` writes
`docs/compatibility.md`; README, onboarding, reviewer notes and known limitations link to it and repeat the short
form: "Tested on Windows desktop. macOS is offered but not verified end to end; expect possible issues. Linux
installation is only partly verified. Phones and tablets are not supported."

Statuses: **Verified** (run end to end; date, commit, by whom), **Partly verified**, **Offered, not verified**,
**Not supported**. Starting values for the new release; nothing about the new website is "Verified" before PR-18.

| Capability | Windows desktop | macOS | Linux | Phone/tablet |
|---|---|---|---|---|
| One-command install | Verified on the old release (4 Dec); repeat | Offered, not verified | Partly: container without Python, stand-in agent, up to the notice (4 Dec) | Not supported |
| Sign-in through the installer, end to end | Verified on the old release; repeat | Offered, not verified | Offered, not verified | Not supported |
| Claude Code save and recall | Verified, command line and editor read (old release) | Offered, not verified | Offered, not verified | Not supported |
| Codex save and recall | Verified, command line (old release) | Offered, not verified | Offered, not verified | Not supported |
| Automatic capture (Claude Code only) | Verified headless only | Offered, not verified | Offered, not verified | Not supported |
| Restore of earlier sessions | Verified (owner test, old release) | Offered, not verified | Offered, not verified | Not supported |
| New website: Chromium browsers | Not yet verified | Not verified | Not verified | Not supported |
| New website: Firefox, WebKit engine, Safari | Not yet verified | Not verified | Not verified | Not supported |

Playwright's WebKit passing is reported as "WebKit engine tested", never as "Safari tested".

## 13. Serving, build, CI, deployment

- `ebrain/spa.py`: serves `EBRAIN_UI_DIST`; assets under `/ui-assets/` (Vite `base` is `"/ui-assets/"` for `build` only, `"/"` for the dev server; the router basename is the meta value or empty); any other GET
  under the base returns `index.html` with the base meta tag; never shadows `/api`, `/auth`, `/ebrain-auth`,
  `/connect.*`, `/download`. Missing build → plain 503 "The new website is not available."
- `ebrain/server.py`: builds the app per `EBRAIN_UI` (§3). Access logging stays off.
- Dockerfile: stage `node:24.23.0-alpine` (`npm ci`, `npm run build`; copies `frontend/` and
  `ebrain/web/mesh/frontend/`), final stage copies `dist` to `/app/frontend-dist`. `.dockerignore` allow list gains
  `!frontend`, and excludes `frontend/node_modules`, `frontend/dist`.
- `frontend/src/lib/api/schema.d.ts` is generated by `npm run api` from `docs/contracts/openapi-mvp.yaml` and
  committed; `npm run api:check` fails if stale.
- CI adds job `frontend` (PostgreSQL service, Node 24, Python 3.12, Chromium via `playwright install --with-deps`):
  `npm ci`, `api:check`, `typecheck`, `lint`, `test`, `build`, fixture, coming-soon and compatibility `--check`,
  `pytest tests/ui` with `EBRAIN_REQUIRE_UI=1`. Without that variable `tests/ui` skip when there is no build (so the
  existing `checks` job stays green); with it, a missing build or browser **fails**, and the job fails on any skip.
  `image` job additionally checks `/new/` in the default mode, then boots a second container with
  `EBRAIN_UI=react` and checks `/`, `/api/health` and `/new/x`. Render still deploys only `main` after all checks.
- Scripts in `package.json`: `dev, build, typecheck, lint, test, api, api:check`.

Fresh setup (PowerShell; macOS/Linux use `. .venv/bin/activate`):

```powershell
py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps -e .
python -m playwright install chromium firefox webkit
docker run -d --name ebrain-test-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55471:5432 postgres:17-alpine
$env:EBRAIN_TEST_DB_URL = "postgresql://postgres@127.0.0.1:55471/postgres"
cd frontend; npm ci; npm run build; cd ..
pytest; ruff check ebrain scripts tests; ruff format --check ebrain scripts tests; mypy
python scripts/export_contract.py --check
# develop: terminal 1
python scripts/dev_server.py          # API on 127.0.0.1:8000, disposable database, stand-in sign-in at /dev/sign-in
# terminal 2
cd frontend; npm run dev              # 127.0.0.1:5173, proxies /api /auth /dev /download /connect.*
```

`scripts/dev_server.py` (also used by `tests/ui`) refuses any non-loopback bind and any database that is not local.
It runs with `EBRAIN_UI=react`, sets `app_url` to the Vite address so CSRF checks run for real, creates a disposable
database, and uses a stand-in auth object based on `tests/fake_auth.py` whose `authorize_url` points to its own
route `/dev/sign-in?redirect_to=…`; that route redirects to `redirect_to` with `&code=dev`, and the stand-in's
token exchange and refresh return `access_token`, `refresh_token` and `expires_in` (extend `fake_auth.py`,
including logout scopes). The route exists only in this script. Cookies: Chromium accepts `__Host-` Secure cookies
over `http://127.0.0.1`; check Firefox and WebKit in PR-04 (A-06) and, if one refuses, serve the tests over local
TLS. Never weaken the cookie.

## 14. Release, cutover, rollback

### Staging (owner task **S0**, right after PR-03; gate for PR-05)

**Protect the owner's real setup.** `ebrain connect` and the one-line installer replace the `ebrain` registration in
Claude Code and Codex, force-reinstall the client and can change the capture hook; `EBRAIN_CLI_HOME` alone does
**not** prevent that. So every staging step that installs or connects an agent is done in a **separate Windows user
account** created for it (or a virtual machine). Never run the installer, `connect` or `capture on` for staging in
the owner's everyday account. `docs/testing-manual.md` step 0 and the live URLs must not be used for staging; PR-18
writes `docs/staging-testing-manual.md` with staging addresses only.

The owner creates (manually, never automated): a second free Supabase project (A-01) and a second GitHub OAuth app,
configured as [deploy/README.md](../../deploy/README.md) describes, with redirect URLs
`http://127.0.0.1:10000/**` and `http://127.0.0.1:53682/callback`. Then a separate secrets folder, so nothing of
production is read or overwritten:

```powershell
$env:EBRAIN_SECRETS_DIR = "$env:USERPROFILE\.ebrain\staging"     # holds its own ebrain.env
```

`ebrain.env` there (no quotes, because Docker reads it too): `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`,
`DATABASE_URL` (staging session pooler, role `ebrain_app`, `sslmode=require`), `DATABASE_PASSWORD=` (empty at first),
`EBRAIN_FINGERPRINT_KEY` and `EBRAIN_SESSION_KEY` (new random values, 32+ characters), `EBRAIN_ENV=local`,
`APP_URL=http://127.0.0.1:10000`, `PORT=10000`, `EBRAIN_UI=react`.

```powershell
python scripts/hosted_setup.py          # writes hosted-setup.sql (0001 and the role password): paste once
python scripts/render_sql.py 0001:0003  # paste once; do NOT render base:0003 after the step above
docker build -t ebrain:staging .
docker run --rm -p 127.0.0.1:10000:10000 --env-file "$env:EBRAIN_SECRETS_DIR\ebrain.env" ebrain:staging
```

Staging runs with `EBRAIN_UI=react`, so record links of the form `/?memory=` are tested there. While S0 is pending
the agent continues with PR-02, PR-04 and the local parts of PR-06; **PR-05 is not complete until A-02 is verified on
staging**, and PR-06's pool is confirmed there (A-03).

### Production steps (each needs the owner's approval)

| # | Step | Check |
|---|---|---|
| P1 | Decide whether to deploy PR #24 on its own first. Otherwise the first deploy also puts PR #24's Streamlit changes live for the first time | recorded |
| P2 | Run `python scripts/render_sql.py 0002:0003`, paste the output once in the SQL editor | baseline reads `0003`; both triggers listed |
| P3 | Add `EBRAIN_SESSION_KEY` in Render (generated value). Leave `EBRAIN_UI` unset | |
| P4 | Merge PR-18 into `main` with a merge commit, without `[skip render]` | checks pass, deploy recorded |
| P5 | `python scripts/preflight.py --url …`; Streamlit works at `/`; React at `/new/` | |
| P6 | Owner acceptance on `/new` (§15.3). Item 14 (root record links) was verified on staging and is repeated at P7 | all others YES |
| P7 | Cutover: set `EBRAIN_UI=react` in Render | `/` shows React; record links work; `/new/x` redirects |
| P8 | Record deployed commit and GO/NO-GO in PROGRESS.md | |

**Cutover criteria (all):** parity matrix of §10 fully passed; budgets B1, B2, B7 met and others reported;
security tests of §15.2 pass; owner acceptance YES; no open release blocker; before 18 Dec 2026 or the owner
explicitly decides otherwise.

**Release blockers:** any cross-user access; a token readable by script or present in a log or response; CSRF check
bypass; a revoked, expired or banned session accepted; content visible after Forget; a write repeated
automatically; Streamlit broken; CLI or MCP behaviour changed; image failing the free-plan boot; a platform claimed
as tested that was not.

**Rollback:** after cutover: set `EBRAIN_UI=streamlit` (one redeploy). After a bad deploy: Render → Events → roll
back to the previous deploy (`2c6abae` before the first one), then revert the merge on `main` with `[skip render]`
considered deliberately. Database: `0003` is expand-only and older code runs with it; to remove the triggers run the
rollback SQL. Rehearse the switch and one rollback during P5–P7 and record the time taken.

**Streamlit removal** (not in these 18 PRs): only after cutover, a full week without a rollback or open parity
defect, all acceptance repeated, and the owner's approval; then remove `ebrain/web/ui`, `streamlit_app.py`,
`/ebrain-auth/*`, Streamlit from requirements, and move the Mesh sources into `frontend/`.

## 15. Verification

### 15.1 Layers

| Layer | Tool | Covers |
|---|---|---|
| Unit | pytest, Vitest | session logic with an injected clock, formatting, links, scope, submission building, panels fixtures, API error mapping |
| Integration | pytest + PostgreSQL 17 | migration, RLS, triggers, auth routes, new operations, pool |
| Browser | Python Playwright on the built app with real API and database (`tests/ui/`) | every route and state, both themes, 1024 and 1440 px, axe |
| Mesh | existing `tests/mesh` plus the same scenarios against the React host | levels, Focus, evidence view, find, Forget, hostile text |
| Performance | `perf_baseline.py`, `benchmark_mesh_component.py` | B1–B7 |
| Regression | the whole existing suite, `live_acceptance.py --local` | nothing old broke |

### 15.2 Security tests (all required)

Cookie flags; new cookie per sign-in; callback without binding, reused, expired or forged refused; return target
limited to record links; CSRF: missing, wrong, other session's token, wrong or missing `Origin` each refused, bearer
unaffected; 7-day and 24-hour expiry with injected clock; background poll does not extend idle time; 8 parallel
requests at expiry cause one refresh; refused refresh revokes; sign out and sign out everywhere; ban trigger and
deletion trigger (tests create a minimal `auth.users` before migrating); ban then unban with no request between
stays refused; user B cannot read or revoke A's session rows; lookup by hash exposes exactly one row; pool leaks no
setting between users; `web_session` tokens are ciphertext; no token, code or cookie in logs; hostile stored text
inert on every route; CSP present; after Forget no route or second tab shows the content; after sign-out the back
button shows nothing private.

### 15.3 Owner acceptance (staging in PR-18, repeated on `/new` at P6)

On staging, every step that touches an agent runs in the separate Windows account of §14.

1–8: the eight tests of [testing-manual.md](../testing-manual.md), adapted to the new pages. 9: reload and server
restart keep you signed in. 10: sign out everywhere also ends an agent. 11: live status turns to "Received" when an
agent saves. 12: both [demonstrations](../demo-guide.md), rehearsed with `--suffix`. 13: both themes. 14: record
link from an agent, signed out, returns to the record. 15: cross-agent: Claude Code saves, Codex recalls, Codex
changes, Claude Code recalls with evidence. Each is YES or NO with a note.

## 16. Implementation playbook: 18 pull requests

**Branches:** create `frontend/integration` from `main` and bring in `docs/frontend-migration/` (merge
`docs/frontend-migration-plan`). Each PR: branch `frontend/pr-NN-<slug>` → pull request **into
`frontend/integration`**, merge commit, after checks pass. Only PR-18 targets `main`. If `main` moves, merge it into
integration. The owner has approved this planning; pushing branches and opening these pull requests is part of
implementation, merging into `main` is not.

**Common definition of done (every PR):** listed tests added and passing; whole suite, ruff, format, mypy, contract
check and `frontend` job pass; Streamlit tests untouched in meaning; docs touched by the change updated; the PR
states what was not verified; `PROGRESS.md` table of §16 updated. **Common rollback:** revert the PR's merge commit
on `frontend/integration` (nothing is deployed before PR-18).

| PR | Decision | Title | Needs | Estimate (engineer-days) |
|---|---|---|---|---|
| 01 | D-01 | Foundation, switch and build | — | 1.5 |
| 02 | D-04 | Design system | 01 | 1 |
| 03 | D-12 | Session table and encryption | 01 | 0.75 |
| 04 | D-11 | Web sign-in, sessions, CSRF | 03 | 2 |
| 05 | D-13 | Ban and deletion revocation | 04, S0 | 0.5 |
| 06 | D-17 | Free-tier performance | 04 | 1.5 |
| 07 | D-06 | Shell, navigation, gates, record links | 02, 04 | 1 |
| 08 | D-02 | Activity and records parity | 07, 16 | 2 |
| 09 | D-05 | Home | 06, 07, 16 | 0.75 |
| 10 | D-03 | Locked cards and contextual add | 08, 09 | 1 |
| 11 | D-07 | Connect page and live status | 06, 07, 16 | 1 |
| 12 | D-08 | One-command installation step | 11 | 0.5 |
| 13 | D-09 | Restore selection | 12 | 0.25 |
| 14 | D-10 | Capture controls and privacy | 13 | 0.25 |
| 15 | D-15 | Mesh in React, restyled | 07, 16 | 2.5 |
| 16 | D-14 | Organization-ready seams | 07 | 0.25 |
| 17 | D-16 | Desktop and compatibility honesty | 08–15 | 1 |
| 18 | all | Owner's integrated test, fixes, release PR | 01–17 | 1.5 plus fixes |

Total about **19 engineer-days** (estimate, not measured). Sequential chain 01→03→04→06→09→10→18 and 04→07→08→10.
PR-16 is small and goes **right after 07**, before any page adds query keys. Parallel after 16: {08}, {09},
{11→14}, {15}; 02 and 03 in parallel after 01. Owner task S0 (§14) follows PR-03.
**Integration checkpoints:** C1 after 05 (sign-in complete, security tests); C2 after 10 (parity of data pages);
C3 after 15 (Mesh and performance); C4 after 17 (release candidate, full run). At each, run the whole verification
and report to the owner.

### PR-01 · Foundation, switch and build (D-01)
- **Objective:** React app builds and is served at `/new` beside Streamlit; switch exists; parity is trackable.
- **Files:** `frontend/**` (scaffold), `ebrain/spa.py`, `ebrain/server.py`, `ebrain/settings.py`, `Dockerfile`,
  `.dockerignore`, `.github/workflows/ci.yml`, `.env.example`, `.gitignore`, `scripts/dev_server.py`,
  `scripts/perf_baseline.py` (and the recorded baseline),
  `docs/frontend-migration/parity.md` (checklist generated from §10), `docs/development.md`.
- **Changes:** versions of §5; scripts; generated API types; placeholder page; §13 serving and CSP; both `EBRAIN_UI`
  modes; verify that `st.App` accepts the `/new` and `/ui-assets` routes.
- **Edge cases:** missing build; unknown `EBRAIN_UI` value (refuse to start); path traversal; query strings.
- **Tests:** `tests/test_spa.py` (both modes, no shadowing, headers, 503); a `tests/ui` smoke test.
- **Acceptance:** image serves `/` (Streamlit) and `/new/` (React) at 512 MB / 0.1 CPU; existing 580 tests pass.

### PR-02 · Design system (D-04)
- **Objective/files:** `src/styles/*`, `src/components/ui/*`, a development-only `/_kit` route (excluded from the
  production build).
- **Changes:** tokens and primitives of §9; status, confidence and time formatting ported to `src/lib/format.ts`.
- **Edge cases:** long unbroken values; empty strings; right-to-left characters; copy without clipboard permission.
- **Tests:** Vitest table copied from `tests/web/test_web_logic.py`; axe and screenshots of `/_kit` in both themes.
- **Acceptance:** no serious axe violation; no network request leaves the origin.

### PR-03 · Session table and encryption (D-12)
- **Files:** migration `0003`, `ebrain/db/sessions.py`, `ebrain/auth/web_session.py` (crypto part), `settings.py`,
  `scripts/render_sql.py` use documented in `deploy/README.md`, `deploy/web-session-rollback.sql`. PR-03 owns the
  **whole** of migration `0003`, triggers included; then ask the owner for S0.
- **Interfaces:** `create(principal, tokens) -> (cookie_value, row)`, `find(cookie_value)`, `touch`, `rotate`,
  `revoke(id, reason)`, `revoke_all(user_id, reason)`, `lock(id)`.
- **Edge cases:** wrong or rotated key (rows unreadable → revoked, never a crash); existing database at `0002`;
  readiness reporting baseline.
- **Tests:** `tests/test_database.py` additions (migration from `0002`, RLS, ciphertext), `tests/api/test_sessions_db.py`.
- **Acceptance:** old application tests pass against `0003`.
- **Rollback note:** expand only; never write a destructive downgrade.

### PR-04 · Web sign-in, sessions, CSRF (D-11)
- **Files:** `ebrain/auth/web_session.py`, `ebrain/auth/supabase.py` (`exchange_session`, `refresh`, `logout(scope)`),
  `ebrain/api/app.py` (principal order, three session operations, CSRF), `ebrain/api/errors.py`,
  `ebrain/contracts/api.py`, `views.py`, `server.py`, `tests/fake_auth.py` (refresh, scopes),
  `src/features/auth/*`, `src/lib/api/client.ts`.
- **Behaviour:** §6.2–6.6 and §7 exactly.
- **Edge cases:** §6.4; two tabs; sign-in while signed in (old row revoked); auth server down; missing key; clock skew
  of 60 s.
- **Tests:** `tests/api/test_web_session.py`, `tests/test_signin_web.py`; the cookie, callback, CSRF, expiry,
  refresh, sign-out, session-isolation, ciphertext and log items of §15.2; A-06. Triggers belong to PR-05, pool
  leakage to PR-06, hostile text and the back button to PR-07/08, Forget to PR-08.
- **Acceptance:** reload and process restart keep the session; bearer tests unchanged.

### PR-05 · Ban and deletion revocation (D-13)
- **Files:** trigger tests as in §6.1, revocation reasons in `web_session.py`, `docs/known-limitations.md` (F1: website fixed, command line not; F2 unchanged), `deploy/README.md`.
- **Tests:** ban, unban without a request, deletion, ban while a request is in flight; verify A-02 on staging.
- **Acceptance:** a session issued before a ban never works again on the website.

### PR-06 · Free-tier performance (D-17)
- **Files:** `ebrain/contracts/api.py` and `views.py` (`overview`, `agents/status`), `ebrain/db/pool.py`, `ebrain/db/access.py`,
  `ebrain/db/health.py`, `ebrain/api/app.py`, `service.py`/`present.py` (`overview`), `ebrain/db/store.py`
  (`agent_status`), `ebrain/spa.py` (cache and gzip), `requirements.txt` and locks, `src/lib/api/query.ts`,
  `src/components/SlowRequestNotice.tsx`.
- **Edge cases:** pool exhausted (`503`, never wait forever: timeout 5 s); database restart; stale pooled
  connection; notice not acknowledged.
- **Tests:** isolation across a reused connection; `overview` equals the three old calls on random synthetic data;
  `agents/status` ignores forgotten evidence, sessions and demo data, and moves on a **second submission to the same
  session**; no transaction spans a network call.
- **Acceptance:** B1, B2 met; B3 measured and reported.

### PR-07 · Shell, navigation, gates, record links (D-06)
- **Files:** `src/app/*`, `src/features/notice`, `coming-soon`, `records/redirect`,
  `scripts/export_coming_soon.py` (writes `src/content/coming-soon.json` from `coming_soon.py` with the E-12
  correction applied in `coming_soon.py` itself; `--check` in CI).
- **Behaviour:** §10 shell, gates, redirects, not-found, account menu, sign-out dialogs, cross-tab channel.
- **Tests:** gates on every URL; record link signed out → sign-in → record; menu has exactly four entries.
- **Acceptance:** keyboard-only navigation of the shell; Coming soon corrected (E-12).

### PR-08 · Activity and records parity (D-02)
- **Files:** `src/features/activity/*`, `records/*`, `src/components/ForgetDialog.tsx`, `src/lib/links.ts`.
- **Behaviour:** rows `/activity/*`, `/records*`, Forget of §10.
- **Edge cases:** every error code of §7; IST clocks; identical "Unavailable".
- **Tests:** port the behaviour of the matching tests in `tests/web/test_web_pages.py` into `tests/ui/`.
- **Acceptance:** every listed old test has a named new counterpart in `parity.md`.

### PR-09 · Home (D-05)
- **Files:** `src/features/home/*`.
- **Behaviour:** two modes of §10; demo loader; Knowledge Map art as inline React SVG.
- **Edge cases:** only demo or web sessions → setup mode; failed `overview` → error with Retry and a Connect link.
- **Tests:** both modes, five-row cap, no write on open, hostile text.
- **Acceptance:** B5 measured.

### PR-10 · Locked cards and contextual add (D-03)
- **Files:** `src/components/LockedCard.tsx`, `src/features/add/*`, `src/lib/submission.ts`, `src/lib/scope.ts`.
- **Behaviour:** §10 rows "locked cards" and `/add`; prefill is passed in router state, never in the URL.
- **Edge cases:** reload loses the draft (say so); quote not in source; unknown write outcome.
- **Tests:** fixtures shared with Python for `build_submission`, `parse_scope`, `parse_dependencies`, `save_key`.
- **Acceptance:** same payload bytes as Streamlit for the same input (excluding keys and ids).

### PR-11 · Connect page and live status (D-07)
- **Files:** `ebrain/setup_info.py` (constants moved from `ui/agents.py`, which imports them), `api` `setup`,
  `src/features/connect/*`.
- **Behaviour:** page frame, step cards, step 4 live status exactly as §10.
- **Edge cases:** hidden tab; clock differences (compare server times only); only one agent; status error shows
  "could not be checked".
- **Tests:** fake timers for the schedule; `setup` text equals the Streamlit page's commands.
- **Acceptance:** a synthetic submission flips the status within 6 s locally.

### PR-12 · One-command installation step (D-08)
- **Files:** `connect/steps/RunCommand.tsx`, `AnswerInstaller.tsx`.
- **Behaviour:** steps 2 and 3; compatibility badges; recovery section.
- **Tests:** commands name only this server; installer tests (`tests/web/test_installer.py`, `test_cli_package.py`)
  unchanged and passing; download saves identical bytes in a browser without ending the session.
- **Acceptance:** no change under `ebrain/cli/` or `ebrain/web/installer.py`.

### PR-13 · Restore selection (D-09)
- **Files:** `connect/steps/StartingPoint.tsx`.
- **Behaviour:** step 1; days validated 1–3650 integers; restore command and prompt only when restoring.
- **Tests:** all periods, invalid custom values, no `EBRAIN_HISTORY_DAYS` when starting fresh.

### PR-14 · Capture controls and privacy (D-10)
- **Files:** `connect/Remembering.tsx`, onboarding and testing manual wording.
- **Behaviour:** explanation, commands (`capture status|off|on`, `history approve --days 14`, `history status`).
- **Tests:** the page contains no switch and no claim of capture state.

### PR-15 · Mesh in React, restyled (D-15)
- **Files:** `frontend/vite.config.ts` plugin, `src/features/mesh/*`, `src/styles/mesh-theme.css`,
  `scripts/export_panel_fixtures.py`, `frontend/harness.html`, `tests/mesh/test_mesh_browser.py` (host selector
  becomes a parameter of the `Mesh` helper), `tests/ui/test_mesh_react.py`, `scripts/benchmark_mesh_react.py`.
- **Behaviour:** §11.
- **Edge cases:** strict-mode double mount; resize; route away and back keeps positions and camera; sign-out and
  Forget clear them; no WebGL; 1,000-record truncated view.
- **Tests:** every scenario of `test_mesh_browser.py` against the harness and of `test_mesh_ask_browser.py` against
  the real React app and API; `test_mesh_truth.py` checks the API only and runs unchanged.
- **Acceptance:** B6 measured and met; side-by-side screenshots for the owner; Streamlit mesh tests still pass.

### PR-16 · Organization-ready seams (D-14)
- **Files:** `src/lib/api/workspace.ts` (a `WorkspaceRef` type with the single value `personal`), query keys prefixed
  with it, `organization-model.md` cross-links.
- **Not allowed:** any organization table, endpoint, route, control or text in the UI.
- **Tests:** type and unit test that every private query key starts with the workspace.

### PR-17 · Desktop and compatibility honesty (D-16)
- **Files:** `compatibility.json`, `export_compatibility.py`, `/compatibility`, small-window notice, README,
  `docs/onboarding.md`, `reviewer-notes.md`, `known-limitations.md`, `docs/compatibility.md`, sign-in page text.
- **Tests:** run `tests/ui` in Chromium, Firefox, WebKit on the owner's computer (A-04); record exactly what passed;
  `--check` in CI.
- **Acceptance:** no unverified platform or browser is described as tested anywhere.

### PR-18 · Integrated test, fixes and release request (head `frontend/integration`, base `main`)
- **Steps:** full fresh-clone verification; build the image; refresh staging (§14); write
  `docs/staging-testing-manual.md`; give the owner the acceptance sheet §15.3; **owner tests all 17 together**; fix each reported defect on `frontend/integration` with a test;
  repeat affected checks; update README, PROGRESS, reviewer notes, known limitations, testing manual, demo guide;
  open the pull request into `main` with exact counts, unverified items, rollback and the steps P1–P8.
- **Acceptance:** owner YES on §15.3; no open release blocker; checks green.
- **Do not merge.** Merging and deploying follow §14 only with approval.
- **Rollback:** before merge, none needed; after, §14.

## 17. Release checklist carried over

| # | Action | Who | When |
|---|---|---|---|
| H1 | Repair Claude Code sign-in: in a normal PowerShell window `& "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe" -P -m ebrain.cli logout --agent claude-code`, then `… login --server https://ebrain-uplb.onrender.com --agent claude-code` (removes the old session locally; it is not ended at the sign-in service) | owner | before any agent test |
| H2 | Verify both agents with `whoami` and a read call | owner and agent | before PR-18 test |
| H3 | Confirm automatic capture OFF (`capture status`; no E-BRAIN hook in Claude Code settings) | agent, read only | PR-18 and after release |
| H4 | Rehearse both four-minute demonstrations | owner | PR-18, again after cutover |
| H5 | Verify live Home, Connect, Mesh, Evidence, History | owner | P6, P7 |
| H6 | Repeat the eight manual tests on the new site | owner | PR-18, P6 |
| H7 | Verify sign-in, isolation (two accounts), dependency locks, rollback | both | P5–P7 |
| H8 | Confirm the Supabase database password reset | owner | before P2 |
| H9 | Keep existing test data until the owner approves cleanup | all | always |
| H10 | Give the next engineer repository access (and hosting access only if needed) | owner | handover |
| H11 | Finalize README, PROGRESS, reviewer notes, known limitations | agent | PR-18 |
| H12 | Record deployed commit and final GO/NO-GO | agent | P8 |
| H13 | Pilot data deletion on 9 Jan 2027 remains a manual owner action | owner | 9 Jan |

## 18. Risks

| Risk | Effect | Response |
|---|---|---|
| 19 estimated days against a stop line 13 days away | parity not ready by 18 Dec | integration branch only; Streamlit stays; report at C1 and C2 |
| Trigger on `auth.users` not permitted (A-02) | unban fix incomplete | stop, tell the owner; request-time revocation alone does not meet D-13 |
| Pool or pooler mode problems (A-03) | errors under load | pool size configurable; B2 re-evaluated |
| Mesh behaves differently outside Streamlit | parity gap | one source file, same tests, screenshots |
| Second Supabase project unavailable (A-01) | no staging; D-13 cannot be verified before release | tell the owner and wait for a decision |
| No separate Windows account or VM for staging agents | staging would overwrite real connections | test website only on staging; agent tests wait for `/new` |

## 19. Fresh-agent startup prompt

```text
You are implementing the E-BRAIN frontend migration in this repository (Streamlit to React).
Read, in order: docs/frontend-migration/plan.md, docs/frontend-migration/decisions.md, PROGRESS.md,
docs/repository-structure.md, docs/development.md, docs/known-limitations.md. Do not read docs/archive/.
The plan is the specification; decisions.md says why. Follow plan §0 rules strictly.

Start: verify `main` is at or after 18053eb; create frontend/integration from main and merge
docs/frontend-migration-plan into it; confirm the baseline (plan §13 fresh setup: all existing tests pass);
then do PR-01, and continue through PR-17 in the dependency order of plan §16, one pull request per decision,
each into frontend/integration. Report at checkpoints C1–C4. Then prepare PR-18 and hand me the acceptance
sheet; I will test all 17 together and you fix what is broken in PR-18.

Never merge into main, deploy, change Render or Supabase, run SQL on hosted databases, call or ping the live
service, automate GitHub sign-in, or delete any data, without my explicit approval for that step. Budget is zero:
no paid service and no keep-alive. Report test counts exactly and never present old results as verification of
the new site. If by 18 Dec 2026 the cutover criteria cannot be met, say so and keep Streamlit.
Write to me in simple English.
```
