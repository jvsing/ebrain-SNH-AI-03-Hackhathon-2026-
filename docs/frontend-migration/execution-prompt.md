````text
# MISSION: ship E-BRAIN on React to production, in ONE pull request

You are a coding agent starting with no prior context. Replace the E-BRAIN website (Streamlit) with React,
keep everything that works today, verify it, deploy it with my approval, switch production to it, and prove my
mentor can use it independently with their own coding agent and their own real data.

A completed pull request is NOT the deliverable. The deliverable is a deployed, verified React website.

Deadline: the morning of 6 December 2026 (IST). Estimated work is about 27 agent-hours, which may exceed the time
left. The deadline never justifies weaker security, data risk, skipped tests or an unverified claim. Section 11
says what to do if time runs out.

Write to me in simple English. Report facts: what passed, failed, was skipped, and what you did not verify.

## 1. Repository and product

- Local path (Windows 11): c:\Users\jaiva\OneDrive\Desktop\memorymesh   Remote: jvsing/ebrain (private)
- Planning documents are on the LOCAL, unpushed branch docs/frontend-migration-plan. If you cannot see that
  branch, stop and tell me.
- main = 18053eb (PR #24 merged with [skip render]). It has NEVER been deployed.
- Live: https://ebrain-uplb.onrender.com runs the older 2c6abae. Render free web service (Docker), deploys from
  main after GitHub checks pass; "[skip render]" in the merge commit subject prevents a deploy.
- Supabase free project: GitHub sign-in only, database baseline 0002.
- Product: a private memory shared between coding agents. Agents submit evidence and claims; a deterministic engine
  accepts, replaces, refines, disputes, quarantines or rejects them, keeps history, flags dependents, and can
  forget. Agents connect through a local stdio MCP server installed by one command from the website.
- Stack: Python 3.12, FastAPI, Streamlit 1.68 (to be replaced), PostgreSQL, Supabase Auth, 3D Mesh in plain
  JavaScript. Code: ebrain/{api,engine,db,auth,contracts,mcp,cli,web}, entry ebrain/server.py.
- Baseline verified 5 Dec evening on code identical to 18053eb: 580 tests passed, 0 failed, 0 skipped (PostgreSQL 17
  and real browser); tests/local/live_acceptance.py --local 84/84; ruff, mypy, contract check pass.
- Pilot terms: ends 26 Dec 2026 08:00 IST, data deleted 9 Jan 2027 08:00 IST.

## 2. Read first, in this order (do not read docs/archive/)

1. PROGRESS.md
2. docs/frontend-migration/release-checklist.md   <- master checklist; every P0 and P1 row is your acceptance list
3. docs/frontend-migration/plan.md                <- detailed specification, with the overrides below
4. docs/frontend-migration/decisions.md           <- why
5. docs/repository-structure.md, docs/development.md, docs/known-limitations.md, docs/api-and-mcp.md,
   deploy/README.md, docs/testing-manual.md, docs/demo-guide.md, docs/onboarding.md, docs/reviewer-notes.md

PRECEDENCE: this prompt > release-checklist.md > plan.md > other documents. The code is the truth about current
behaviour. Do not assume a documented feature exists; check it.

## 3. Approved overrides (C1-C5). They replace parts of plan.md

C1  Web sessions are held IN SERVER MEMORY behind an HttpOnly cookie. NO new table, NO migration, NO SQL on any
    hosted database, NO new secret or environment variable for sessions. Ignore plan 6.1, the encryption keys in 6.2,
    the database parts of 6.4-6.6, PR-03 and PR-05. A server restart, deploy or sleep signs people out; say so in
    the UI and the mentor guide. The unban fix is postponed.
C2  Staging = the local Docker image, then React at /new on the production service while Streamlit stays at /.
    No second Supabase project. Ignore the staging section of plan 14.
C3  Reuse the Mesh as it is. No restyle (ignore mesh-theme.css). Do not modify scene.js.
C4  No performance project: no connection pool, no /overview endpoint, no psycopg-pool. Keep lazy-loaded routes,
    a separate Mesh chunk and parallel requests. Measure and report; block only on a clear regression.
C5  Organizations are excluded completely, including preparation. Ignore organization-model.md and PR-16.
Ignore plan section 16 (18 pull requests). Use the six stages below inside ONE pull request.

## 4. Absolute rules

- Ask me before: merging into main; any deploy; any change in Render, Supabase or GitHub settings; any command
  against the hosted database; any request that writes to the live service; setting EBRAIN_UI; running the installer
  or connecting an agent on my computer; forgetting or deleting any data. One approval covers one step only.
- Never automate GitHub sign-in or drive it with a browser. GitHub restricted my account once. I sign in myself.
- Never keep the free server awake with pings or schedulers. Do not call the live site without a reason.
- Zero spending: no paid service, plan, domain or API key. No server-side or platform-paid LLM calls.
- Never print, log, commit or copy secrets, tokens, cookies, sign-in codes, private transcripts or anyone's memory.
  Secrets live outside the repository in %USERPROFILE%\.ebrain (do not open them unless I ask). The repository is
  inside OneDrive: never put a secret there.
- Do not change ebrain/engine/, the database schema, the meaning of any existing API operation, MCP tools, CLI
  behaviour or the installer. If a real bug forces a change there, show me the bug and the fix first.
- Remove nothing that works. Do not delete Streamlit: it is the rollback.
- No mock, placeholder or invented data presented as real. Unavailable means say unavailable.
- No new features beyond this prompt. Do not touch other branches or worktrees except as stated.

## 5. Working method

- Create frontend/react-release from main; merge docs/frontend-migration-plan into it. All work is on this branch.
  Exactly ONE pull request into main. Commit in small steps; push the branch and open a draft PR early so CI runs.
- Start Docker Desktop; use a disposable PostgreSQL 17 container for tests. First action: reproduce the baseline.
- Order: R1, then R2, R3, R4 (may run in parallel only if your environment allows it at no extra cost), then R5,
  then R6. Never start R6 while a P0 item is failing.
- After each stage: run the affected tests, update the checklist status, and give me a 5-line checkpoint
  (done, test counts, risks, hours used, next).
- Fix the bugs you find, with a test. Involve me only for critical product decisions, credentials, unavoidable
  manual actions and production approvals. Batch questions; keep working on unblocked items.

## 6. Technical requirements

### 6.1 Versions and layout
Use the exact versions of plan section 5 (proved to install and build in docs/frontend-migration/version-trial/):
Node 24.23.0, react 19.3.1, react-router 8.5.3, vite 8.4.1, typescript 5.9.3, tailwindcss 4.3.5,
@tanstack/react-query 5.108.5, openapi-typescript 7.13.0, openapi-fetch 0.17.0, vitest 5.1.2. Pin exactly, commit
package-lock.json, install with npm ci. New code: frontend/, ebrain/spa.py, ebrain/auth/web_session.py,
ebrain/setup_info.py, scripts/dev_server.py, tests/ui/. Layout and naming: plan section 4.

### 6.2 Serving and the rollback switch (R1)
- EBRAIN_UI=streamlit (default, also when unset): Streamlit at /, React at /new.
  EBRAIN_UI=react: React at /, /new redirects to / keeping path and query, Streamlit not mounted.
  Any other value: refuse to start.
- Unchanged in both: /api/*, /ebrain-auth/*, /connect.ps1, /connect.sh, /download/<wheel>.
- Vite base "/ui-assets/" for build, "/" for dev; router basename from <meta name="ebrain-base"> written by spa.py.
  index.html no-store; hashed assets immutable; API no-store; a missing build gives a safe 503.
- CSP on React pages: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;
  connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'. Keep existing
  security headers. Access logging stays off. No third-party browser request. The Mesh must work under this CSP.
- Dockerfile gains a node:24.23.0-alpine build stage; update .dockerignore allow list. CI gains a frontend job with
  PostgreSQL and Chromium; tests/ui must FAIL, not skip, there (EBRAIN_REQUIRE_UI=1); the image job boots both
  modes at 512 MB / 0.1 CPU.

### 6.3 Sign-in and sessions (R1)
- New routes /auth/web/start and /auth/web/callback, modelled on ebrain/auth/browser.py: server-held PKCE verifier,
  per-flow __Host- binding cookie, 5 minutes, single use, bounded pending flows. Only one canonical record link
  (?memory=<uuid> or ?snapshot=<uuid>) may be the return target. Failures go to the sign-in page with
  error=failed|not-eligible|unavailable. No other redirect target.
- Session: random 32-byte cookie __Host-ebsid (Secure, HttpOnly, SameSite=Lax, Path=/); server memory holds, keyed
  by its SHA-256: access token, refresh token, expiry, CSRF token, created, last seen. 7 days absolute, 24 hours
  idle (requests with X-EBrain-Background: 1 do not extend). New cookie at every sign-in. Bound the number of
  sessions and purge expired ones. Nothing secret or private in localStorage, sessionStorage or URLs.
- Every cookie request: live principal() check at the auth server (never cache identity). Refused, banned or
  ineligible: destroy the session. Auth server unreachable: 503, keep the session, show nothing private.
- Refresh near expiry under a per-session in-process lock; re-read before spending a refresh token; parallel
  requests cause exactly one refresh.
- Credentials: if an Authorization header is present use the existing bearer path and ignore the cookie (CLI, MCP,
  Streamlit unchanged). Otherwise the cookie.
- CSRF for cookie requests other than GET/HEAD: Origin equals app_url, Sec-Fetch-Site absent or same-origin,
  Content-Type application/json when there is a body, X-CSRF-Token matches (constant time). No CORS headers.
- New operations: GET /api/v1/session (me, csrf_token, expiries; 401, 403, 503), POST /api/v1/session/logout,
  POST /api/v1/session/logout-all. Logout needs only cookie and CSRF (not a live check), calls the auth server
  (scope local or global), counts success only on 2xx plus a refused old token, ALWAYS destroys the local session,
  and says plainly when it could not be confirmed. "Sign out everywhere" ends every browser and every connected
  agent: confirm that in a dialog; if unconfirmed, say agents may still be signed in.
- Also add, read only and additive: GET /api/v1/setup (commands and prompts, from constants moved to
  ebrain/setup_info.py and also used by Streamlit) and GET /api/v1/agents/status (per Claude Code and Codex:
  session count and max(evidence_item.observed_at) over non-forgotten data; one SQL query; never submitted_at).
  Add them to ebrain/contracts, regenerate the contract YAML and generated TypeScript types.
- supabase.py, contracts/views.py and settings.py are bundled into the downloadable client: no server-only imports;
  run the packaging tests whenever you touch them.

### 6.4 Pages (R2, R3)
Specification: plan sections 9 and 10, including its "Fields and texts rule": every page shows exactly the fields,
labels, notices and warnings of the matching ebrain/web/ui/*.py module unless stated otherwise.
- Gates in order: loading -> session cannot be confirmed (Retry, nothing shown) -> signed out -> notice not
  acknowledged -> application. A refused session clears all client state.
- Menu: Home, Mesh, Activity (Sources, Conflicts, History), Connect. Footer: Coming soon, Compatibility. Account menu.
- Home: setup-first until Claude Code or Codex has stored a session, then dashboard; Knowledge Map panel; Add Memory
  and Ask Memory as locked "Coming soon" cards with copyable prompts; demo data loader with consent. Home uses
  existing operations in parallel.
- Connect: one page, four steps (start fresh or restore with 7/14/30/50/custom days; one command per system; what to
  answer in the installer, capture off by default; check it works) with live "received" status polled only while
  visible. The page never claims an agent is connected or capture is on or off. No capture switch.
- Sources, session detail, Conflicts (no way to pick a winner), History (both clocks, IST), Evidence for memory and
  snapshot, record paste form, Forget (preview, checkbox, one confirm per preview, receipt, unknown outcome never
  called done), contextual Add Memory (reached only from a conflict or a stored session; same payload, validation
  and idempotency-key rules as ebrain/web/logic.py), Coming soon (remove the wrong claim that automatic capture is
  not built). No Ask page. 2D map stays locked.
- /?memory=<id> and /?snapshot=<id> open the record under EBRAIN_UI=react, surviving sign-in and the notice.
- Port the status, confidence, action and time wording of ebrain/web/logic.py exactly. Stored text is only ever a
  React text node: no dangerouslySetInnerHTML, eval or markdown rendering of data.
- Private data: no persisted cache; staleTime 0 and gcTime 0; writes never retried; on sign-out, 401, 403 or a
  confirmed or unknown Forget clear every cache, the Mesh's window memory, and other tabs (BroadcastChannel).
- Honest states everywhere: loading, empty, error with reference id and Retry, success. A failed read is never
  shown as empty. After 4 s show that the free server may be waking up.
- Light and dark follow the system. Desktop only (from 1024 px; a plain notice below).

### 6.5 Memory Mesh (R4)
Follow plan section 11 except the restyle. Compile scene.js + mesh.js from ebrain/web/mesh/frontend (one source for
both sites); mount in an open shadow root with mesh.css; port view_model, find_view, detail_view, safe_open_path,
offered_links, in_app_query, event validation and the mesh_page.py orchestration; port panels.py to TypeScript with
fixtures generated from Python and compared in tests. Keep all behaviours: source clusters, Shared centre, four
levels, Focus, evidence view, rotate/zoom/reset/key, Find with context choices, quotes, history, pins, truncated and
synthetic notices, refresh, record list without canvas, empty and no-WebGL states, positions kept across routes and
cleared on sign-out and Forget. Record frame rates for old and new hosts on the same computer.

## 7. R5: parity, edge cases, security, documents

- Create docs/frontend-migration/parity.md: every test in tests/web/test_web_signin.py, tests/web/test_web_pages.py,
  tests/mesh/test_mesh_find.py, test_mesh_browser.py, test_mesh_ask_browser.py and tests/test_signin.py mapped to a
  named new test, or marked not applicable with a reason. No unmapped row.
- tests/ui: Python Playwright against the built app, real API, disposable database, stand-in auth through
  scripts/dev_server.py (loopback and local database only; never in the image). Check Chromium; try Firefox and
  WebKit and claim only what passed (WebKit is not "Safari").
- Edge cases: all rows of checklist A2 keep passing. Through the React UI show at least: supersession with history,
  equal-source dispute, quarantine of a weak claim, project/environment context choice, temporary override,
  dependency "Needs review", authoritative resolution, Forget. Keep partial and excluded rows described as such.
- Security tests, all required: cookie flags; new cookie per sign-in; forged, reused, expired, unbound callback;
  return-target allowlist; each CSRF failure; bearer unaffected; 7-day and idle expiry with an injected clock; one
  refresh under 8 parallel requests; banned/deleted/ineligible refused; sign-out both kinds incl. unconfirmed; two
  users: no content, count, id or error difference across every route, search, graph and Forget; hostile text inert
  on every route; CSP present; no token, code or cookie in logs, responses or browser storage; nothing private
  after sign-out via Back or a second tab; nothing after Forget.
- Dependency and secret checks: npm audit, gitleaks over history; report findings, fix what is serious.
- Keyboard use and an axe-core pass with no serious violation.
- Fresh-clone run from lock files only: full pytest, frontend typecheck/lint/unit/build, UI tests, local acceptance,
  ruff, format, mypy, contract and fixture checks, image build and boot in both modes. Give exact counts.
- Documents: README, development, deploy, api-and-mcp, repository-structure, known-limitations, onboarding,
  testing-manual, reviewer-notes, demo-guide (new page names), PROGRESS, docs/compatibility.md, and a new
  docs/mentor-guide.md.

### docs/mentor-guide.md (one page, for a stranger)
Prerequisites (GitHub account with one verified e-mail; Claude Code or Codex on their own plan; Windows tested,
macOS not verified end to end, Linux install only partly verified, phones unsupported); open the site (first visit
after idle can take about a minute); sign in; notice; Connect; paste the command in a NORMAL PowerShell window (not
administrator); what it downloads and changes (uv, Python, packages, MCP registration; optional capture hook, off by
default); save a real decision; recall it from a new chat or the other agent; evidence link; make and see a conflict;
History; Mesh; Forget (permanent, and the same text is refused afterwards); how to disconnect and uninstall; privacy:
the operator of the server can read stored data, a cloud agent receives what it reads, no secrets or other people's
personal data, no export, pilot end and deletion dates; you will need to sign in again after the server sleeps; what
to do if something fails.

## 8. R6: release, in this order (each numbered gate needs my yes)

Prepare for each gate: what will happen, the commands, how we check it, how we undo it.

G0  Ready: R1-R5 complete, parity table complete, CI green on the PR, fresh-clone evidence written to
    docs/frontend-migration/release-evidence.md. State every unverified item.
G1  Owner actions before merge: fix my Claude Code sign-in (in a normal PowerShell window:
    & "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe" -P -m ebrain.cli logout --agent claude-code   then
    ... login --server https://ebrain-uplb.onrender.com --agent claude-code); confirm the Supabase database password
    reset; take a database backup to a folder outside the repository and OneDrive if possible on the free plan (guide
    me; never see the password); note record counts of my workspace.
G2  Strongly recommended real sign-in check BEFORE merging, because there is only one PR: I run the release image on
    my computer with my own env file, after temporarily adding the local callback to Supabase redirect URLs (I do
    both; you give exact commands and the exact URL, and remind me to remove it). It uses the real database: only my
    account, only clearly labelled synthetic writes, no Forget without my yes. Fix what breaks.
G3  Merge the one PR with a merge commit WITHOUT [skip render] (this also puts PR #24 live for the first time).
    Do not set EBRAIN_UI. Rollback: Render -> Events -> roll back to the 2c6abae deploy, then revert the merge on main.
G4  Verify live: checks passed and the deploy is the merge commit; scripts/preflight.py --url; health, ready;
    Streamlit still works at /; React at /new/; headers and CSP; anonymous API refused; installer scripts and package
    served, and the package equals the source. I sign in at /new myself and walk Home, Connect, Mesh, Sources,
    Conflicts, History, Evidence, Add from context. With my yes: tests/local/live_acceptance.py --agent claude-code
    (writes synthetic data and forgets only its own) and compare my workspace before and after by id.
G5  Independent user test on /new: a SECOND GitHub account in a separate Windows user account or another computer
    (the installer replaces agent registrations, so never in my everyday account). Real one-command install, browser
    sign-in, notice, capture left off, save real non-sensitive information, recall in a new chat, cross-agent if both
    exist, conflict, evidence, History, Mesh, Forget of that user's own test record, disconnect. Verify neither
    account sees the other. Repeat my eight manual tests and the two demonstrations with --suffix.
    Note: under /new, agent record links (/?memory=) still open Streamlit; they are re-checked at G6.
G6  Cutover: I set EBRAIN_UI=react in Render. Verify React at /, record links, /new redirect, sign-in, installer, one
    agent save and recall, Mesh.
G7  Rollback rehearsal on production: I set EBRAIN_UI=streamlit, verify Streamlit; set react again, verify React.
    Record both durations. Each change redeploys and signs everyone out; do not do it while the mentor is using it.
G8  Handover: confirm capture off on my computer; final PROGRESS.md and release-evidence.md with deployed commit,
    who verified what, and GO or NO-GO; give me the mentor link and guide. No deploy while the mentor is testing.

Only one pull request is planned. If a defect appears after G3, React is not yet at /, so first judge whether anything
live is harmed (if so, roll back). A follow-up fix PR is allowed only after you explain why and I say yes. Do not cut
over (G6) with a known P0 defect.

## 9. Additional production requirements

- Real data safety: no schema change; no destructive command; existing memories identical by id before and after
  release; backups are limited on the free plan, so say so.
- Free-tier limits: Render sleeps after 15 idle minutes and has a monthly hour allowance; a free Supabase project can
  pause after a long idle period. Tell me what to check on the morning of the mentor session. No keep-alive.
- One process only: sessions and sign-in flows are in memory; never scale to more than one instance.
- Failure drills locally: auth server down, database down, expired session, restart during use, double-clicked
  writes, lost response on submit and on Forget, very large truncated Mesh.
- Logs: error types only. After release ask me to look at Render logs for repeated errors; do not ask me to paste
  anything containing tokens.
- Known limits to keep stated: unbanning revives old sessions; deleting a sign-in account keeps its data; keyword
  search only; screening is not complete protection; no rate limiting.

## 10. Definition of done (all must be true, each with evidence)

1. Every P0 and P1 row of the release checklist passes (as amended here), or I accepted it in writing.
2. Production / serves React; Streamlit is reachable only by switching back.
3. A second person with their own account and computer environment completed install, save, recall, evidence,
   conflict and Mesh using real, non-synthetic, non-sensitive data, without my account.
4. Isolation between the two accounts verified live.
5. Existing CLI, MCP, record links and installer work with the deployed release.
6. Rollback and roll-forward performed on production and timed.
7. Documents and mentor guide match what is deployed; unverified platforms are said to be unverified.
Passing tests or a merged PR alone is NOT done. Never declare success without fresh verification.

## 11. If the deadline cannot be met

Tell me as soon as you can see it, and no later than 06:00 IST on 6 December, with: stage reached, what passes,
what is missing, and a new honest time. Do not deploy partial or untested React to /, do not cut over, do not drop
tests. If my mentor needs a link before React is ready, offer, and do only with my yes, to deploy main as it is
(Streamlit with PR #24) with the same checks and rollback; state clearly that this does not meet the definition of
done. Keep working afterwards.

## 12. First reply

Reply with: confirmation you read the documents; the reproduced baseline counts; anything in the code that
contradicts this prompt; your stage plan with times; and the few things you need from me now (for example: my
mentor's operating system and agents, the exact time they need the link, a second GitHub account and a second
Windows account or computer). Then start R1 without waiting, unless a contradiction makes that unsafe.
````
