# Frontend migration: decision record

**Source of truth** for why the migration is shaped this way. Change a decision only with the owner, and record
the change here (add a dated line; do not rewrite history).

Labels: **OWNER** = approved by the owner. **ENG** = engineering recommendation adopted in the plan; the owner may
veto. **ASSUMPTION** = believed true, must be verified at the named task. **OPEN** = not decided.

All owner decisions: **5 Dec 2026**, status **Approved**. The owner answered 17 questions with "all recommended
options", changing 14, 15, 16 and 17 as shown.

## Part 1: product decisions (OWNER)

Each entry: question; options; selected; why; rejected and why; trade-offs; implications; deferred. "PR" is the
pull request of [plan.md](plan.md) that delivers it.

### D-01 · When should this ship? → A (PR-01)
- **Options:** A build now, switch only after verified parity, with a stop line of 18 Dec; B release after the
  pilot with no date; C extend the pilot.
- **Why:** the pilot ends 26 Dec 2026 08:00 IST; a stop line protects reviewers from a half-finished site.
- **Rejected:** B leaves reviewers on the old site with no goal. C needs a new retention notice that every user must
  accept again.
- **Trade-off:** if parity is not proven by 18 Dec, the work waits on the integration branch and Streamlit stays.
- **Implications:** both websites live in one service; a switch (`EBRAIN_UI`) chooses which owns `/`.
- **Deferred:** pilot extension.

### D-02 · Parity or improvements? → A (PR-08, and every page PR)
- **Options:** A parity plus persistent sign-in and speed; B A plus small improvements; C redesign the product.
- **Why:** extra features are the usual reason migrations do not finish.
- **Rejected:** B and C widen scope and testing.
- **Trade-off:** known awkwardness is carried over unless a decision below changes it.
- **Implications:** the parity matrix in the plan is the definition of "done".
- **Deferred:** cross-page search and other new features.

### D-03 · Unlock Add and Ask Memory? → A (PR-10)
- **Options:** A keep both locked with prompts; B unlock after parity as its own release; C unlock now.
- **Why:** the lock was approved for the pilot; unlocking later is cheap because the APIs exist.
- **Rejected:** C mixes a product change into a migration. B is the suggested follow-up, not part of this work.
- **Implications:** Home shows two locked cards; the add form exists only as a contextual page (from a conflict or
  a stored session). The API and MCP tools stay unchanged.
- **Deferred:** an Ask page in React; website unlock.

### D-04 · Visual direction? → A (PR-02)
- **Options:** A monochrome following the system theme; B dark only; C a new direction.
- **Why:** it is the approved look and respects the viewer's setting.
- **Rejected:** B ignores light-mode users; C needs a design reference and approval cycle.
- **Trade-off:** two themes must be tested.
- **Implications:** design tokens taken from `.streamlit/config.toml`; no web fonts or third-party requests.

### D-05 · What is Home for? → A (PR-09)
- **Options:** A setup first until an agent has saved something, then a dashboard; B always a dashboard; C the Mesh.
- **Why:** a new user sees what to do, not empty lists.
- **Rejected:** B is confusing when empty; C is slow to understand and heavy to load first.
- **Implications:** "an agent has saved something" means a stored session from Claude Code or Codex exists. Demo and
  web submissions do not count.

### D-06 · Menu structure? → A (PR-07)
- **Options:** A Home, Mesh, Activity, Connect; B keep today's eight entries; C Mesh-centred.
- **Why:** fewer choices; related pages sit together.
- **Rejected:** B stays cluttered; C changes how every task is done.
- **Implications:** Activity holds Sources, Conflicts and History. Evidence opens from records and links. Coming soon
  and Compatibility are in the footer.

### D-07 · Agent setup flow? → A (PR-11)
- **Options:** A one page, four steps, live "waiting for your first memory"; B wizard; C today's layout.
- **Why:** highest-priority page; live proof removes doubt.
- **Rejected:** B hides the overview; C gives no confirmation.
- **Trade-off:** polling while the page is visible, which also keeps the server awake while a person is on it.
- **Implications:** a cheap status endpoint; wording must say "received" unless a memory was accepted.

### D-08 · Terminal or terminal-free? → A (PR-12)
- **Options:** A keep the one pasted command; B build terminal-free now; C desktop installer.
- **Why:** it works and was tested on Windows; the alternatives need new servers, sign-in review or code signing.
- **Rejected:** B and C are separate products at this size.
- **Implications:** installer and CLI behaviour do not change.
- **Deferred:** remote MCP for terminal-free setup; desktop installer.

### D-09 · Restoring old sessions? → A (PR-13)
- **Options:** A choose the period on the web, approve in the terminal; B the CLI reports progress to the server;
  C upload files in the browser.
- **Why:** nothing leaves the computer without a typed approval; no new API or client release.
- **Rejected:** B needs new API and client; C is a new privacy risk.
- **Trade-off:** the website cannot show "12 of 30 parts"; it shows what has arrived.
- **Deferred:** progress reporting.

### D-10 · Automatic capture controls? → A (PR-14)
- **Options:** A explain and give copyable commands, off by default; B a synced web switch; C offer it in the setup
  command.
- **Why:** the website cannot see the computer; a switch could claim "off" while capture runs.
- **Rejected:** B needs new API, database and client; C changes the CLI.
- **Implications:** the page never states that capture is on or off.

### D-11 · How long stay signed in? → A (PR-04)
- **Options:** A 7 days, ending after 24 hours without use, plus "Sign out everywhere"; B 30/7 days; C until the
  browser closes.
- **Why:** balances convenience and shared-computer risk.
- **Rejected:** B is long for stored sign-in tokens; C keeps today's annoyance.
- **Implications:** server-side sessions; see E-02 to E-05.

### D-12 · May the database change? → A (PR-03)
- **Options:** A a sessions table, owner runs one SQL script; B encrypted cookie only; C memory only.
- **Why:** sessions must survive restarts and be revocable.
- **Rejected:** B cannot be revoked reliably; C signs people out after every sleep.
- **Trade-off:** a manual SQL step on the hosted database before the first deploy that needs it.

### D-13 · Fix the account gaps? → A (PR-05)
- **Options:** A fix revival after unban for website sessions; B also add account and data deletion; C neither.
- **Why:** A is contained; deletion is irreversible and needs its own release.
- **Implications:** banned or deleted accounts lose their website sessions permanently.
- **Known limitation kept:** command-line sessions issued before a ban still work after an unban; deleting a sign-in
  account keeps its data until the pilot deletion.
- **Deferred:** "Delete my account and data".

### D-14 · Future organizations? → **C** (owner changed the recommendation) (PR-16)
- **Options:** A personal only, don't block organizations; B disabled switcher; C design the model now.
- **Why (owner):** wants the architecture designed now.
- **Rejected:** A leaves the model undesigned; B shows a control that does nothing.
- **Implications:** [organization-model.md](organization-model.md) is written; the migration only adds code seams.
  **No organization feature, table, API or screen is built.**

### D-15 · Memory Mesh changes? → **B** (owner changed) (PR-15)
- **Options:** A keep everything, replace the connection; B restyle the panels, leave the 3D view; C redesign.
- **Why (owner):** panels must match the new design system.
- **Rejected:** A leaves a visual mismatch; C risks the approved experience.
- **Trade-off:** restyling can break browser tests and performance, so both are gates.
- **Implications:** `scene.js` is not changed. Renderer, animation, zoom levels and graph behaviour stay. The 2D
  map stays locked.

### D-16 · Devices and browsers? → **C: desktop only** (owner changed) (PR-17)
- **Options:** A all pages usable on phones; B full touch Mesh; C desktop only.
- **Why (owner):** focus; and extensive honesty about what was really tested.
- **Rejected:** A and B add design and test effort.
- **Implications:** minimum supported width 1024 px; below it a plain notice, not a broken promise. A compatibility
  matrix separates tested from untested. Browser support is claimed only where tested.
- **Deferred:** phones and tablets.

### D-17 · Hosting, speed and release path? → **A: entirely free** (owner changed) (PR-06)
- **Options:** A ₹0, accept the wake-up delay, build at `/new` beside Streamlit then switch; B paid instance;
  C free static site proxying the API.
- **Why (owner):** budget is ₹0.
- **Rejected:** B costs money. C adds a second service and unconfirmed cookie behaviour.
- **Owner constraints:** Render and Supabase free tiers; no paid service or mandatory paid key; no platform-funded
  inference; **no keep-alive requests**; the cold start is stated honestly; never promise instant loading while the
  server sleeps.
- **Trade-off:** the first visit after idle shows the browser's own blank wait (about 23 s measured on 5 Dec); the
  application cannot draw anything before the server answers.

## Part 2: engineering recommendations (ENG)

| ID | Recommendation | Reason | Rejected |
|---|---|---|---|
| E-01 | React 19, TypeScript 5.9, Vite 8, Tailwind 4, shadcn-style components on Radix, React Router 8, TanStack Query 5, openapi-typescript and openapi-fetch | Versions installed, type-checked and built together on 5 Dec | Next.js (second server); TypeScript 6/7 (`openapi-typescript` needs 5.x) |
| E-02 | The FastAPI service holds the session; the browser holds only an opaque `__Host-` HttpOnly cookie | No token reachable by script | Tokens in browser storage |
| E-03 | Keep the live check with the auth server on **every** request; do not cache identity | Existing rule D-54; a ban or sign-out must bite at once | Short identity cache |
| E-04 | Supabase tokens stored encrypted (AES-256-GCM, key `EBRAIN_SESSION_KEY`) | A database read alone gives no usable token | Plain storage |
| E-05 | "Sign out everywhere" ends **all** sign-ins of the account, browsers and connected agents (Supabase global sign-out), behind a confirmation saying so | "Everywhere" should not leave an agent signed in | Browsers only |
| E-06 | Unban fix uses a database trigger on `auth.users` plus revocation when a refusal is observed | The check on request alone misses a ban and unban with no request between | Request check only |
| E-07 | Connection pool, one `overview` call for Home, a light agent-status query; the engine and its loading of the workspace stay unchanged | Largest gain with least risk | Rewriting persistence |
| E-08 | Private data is never cached after a view closes (`gcTime: 0`), never persisted, cleared on sign-out, refusal and Forget, across tabs | No stale private content | Long-lived cache |
| E-09 | The Mesh JavaScript stays in `ebrain/web/mesh/frontend/` and is compiled into the React build from the same files | One renderer for both sites | Copying it |
| E-10 | Browser tests stay in Python Playwright; unit tests in Vitest | One browser toolchain | Second runner |
| E-11 | The Ask page is not rebuilt | Locked and unreachable today (D-03) | Hidden unused page |
| E-12 | The Coming soon list is corrected: automatic capture exists for Claude Code and must not be listed as unbuilt | Today's text is out of date | Copying it |
| E-13 | The privacy notice version is unchanged; the sign-in page states that a sign-in cookie lasts up to 7 days and the server keeps encrypted tokens | A new notice version forces every user and agent to accept again | New notice version |
| E-14 | A staging copy for owner testing uses a second free Supabase project and runs on the owner's computer | ₹0, no production data | Testing against production data |
| E-16 | Staging agent tests run in a separate Windows user account or a virtual machine | Installing or connecting an agent replaces the real registration | Only changing `EBRAIN_CLI_HOME` |
| E-17 | Refresh is serialised by an in-process lock; no database transaction spans a network call | One process; avoids exhausting a small pool | `select … for update` held across the call |
| E-15 | Seventeen decision PRs merge into `frontend/integration`; the eighteenth brings it to `main` | Nothing deploys while building; the owner tests the whole | Seventeen merges into `main` |

## Part 3: assumptions to verify (ASSUMPTION)

| ID | Assumption | Verify in |
|---|---|---|
| A-01 | The Supabase free plan allows a second active project for staging | PR-18 preparation |
| A-02 | The SQL editor role may create a trigger on `auth.users` and update `ebrain.web_session` from it | PR-05 on staging |
| A-03 | The database address is Supabase's **session** pooler and tolerates a pool of 5 | PR-06 on staging |
| A-04 | Playwright's Firefox and WebKit run the Mesh on the owner's computer | PR-17 |
| A-05 | Supabase returns a refresh token from the PKCE exchange (the command-line tool already requires one, `cli/remote.py`) and rotates it | PR-04 locally, confirmed on staging |
| A-06 | Firefox and WebKit accept `__Host-` Secure cookies over local http | PR-04; otherwise local TLS for tests |

## Part 4: open items (OPEN)

No product question blocks implementation. The owner still decides, at release time: running the SQL on the hosted
database, setting `EBRAIN_SESSION_KEY`, each deploy, the switch to the new site, and any cleanup of test data.

## Part 5: record of changes

| Date | Change |
|---|---|
| 5 Dec 2026 | Owner answered the 17 questions; documents written |
| 5 Dec 2026 | One independent review without project history: 20 findings, all addressed in plan.md. Added E-16, E-17, A-06; staging moved to owner task S0 after PR-03; PR-16 moved before the page PRs. Not re-reviewed |
| 5 Dec 2026 | The session-table and trigger SQL of plan.md section 6.1 ran as specified on a disposable PostgreSQL 17; A-02 on hosted Supabase stays open |
| 5 Dec 2026, evening | **OWNER approved C1 to C5** of release-checklist.md: sessions in server memory with no database change (replaces D-12 and the storage part of D-11; D-13 postponed); staging is local plus `/new` on production (replaces E-14); Mesh restyle postponed (D-15); performance project postponed (D-17 work); organizations suspended (D-14, PR-16). One pull request, six stages. Deadline: morning of 6 Dec. Execution brief: execution-prompt.md |

## Part 6: Before G4 UX refinement (6 Dec 2026)

Owner-approved brief: [before_g4/owner-brief.md](before_g4/owner-brief.md). Plan: [before_g4/plan.md](before_g4/plan.md).
BG4-01 to BG4-05 are owner decisions (brief and the 6 Dec approvals); the rest are engineering recommendations awaiting owner veto.

| ID | Label | Decision | Why / alternative |
|---|---|---|---|
| BG4-01 | OWNER | G4 closure and its pending synthetic write test are **paused** until the UX PR is implemented, approved, deployed in a new owner-approved window and the affected checks re-run. Earlier G4 evidence (27/27 read-only, 17 owner-reported browser checks) is kept as evidence for the old UI at `9cb09b6` only | Old results cannot prove the new UI |
| BG4-02 | OWNER (approved 6 Dec) | Light is the default theme for everyone; the old OS-dark switch is removed. Dark mode stays only as an opt-in Account toggle (`localStorage["ebrain-theme"]`) | The owner's "black workspace" was OS dark mode; following the OS would keep it. Alternative: drop dark mode |
| BG4-03 | OWNER (approved 6 Dec) | Keep the headline "Your knowledge. Across every agent."; the sub-line explicitly names Claude Code and Codex as the currently supported integrations; GitHub stays the only method | "Every agent" is broader than the two supported ones |
| BG4-04 | OWNER (approved 6 Dec) | Sign-in video **Option A**: a silent, optimized, same-origin video of at most 3 MB, bundled through Vite; committing the optimized file is approved, **committing the original 11.9 MB file is not**. Prepared 6 Dec: 2.28 MB, 40 s, no audio, plus a 56 KB poster, stored in `before_g4/assets/`. If compression is unavailable, ship the fallback panel. No CSP change (Option B rejected) | Same-origin works with the existing CSP; large binaries stay out of git |
| BG4-05 | OWNER | Only the React sign-in changes. Streamlit's sign-in is separate code and stays as the fallback; `SignIn.tsx` serves `/new/` and the future React root | Smallest safe change |
| BG4-06 | ENG | The pre-sign-in notice also shows "This build offers no export." (verbatim from the authoritative notice). The notice text and version `mvp-1-2026-12-03` are unchanged | A new version would force everyone to re-acknowledge |
| BG4-07 | ENG | Engine actions (REPLACE, MODIFY, …) are explained only where the API returns them (submission preview, receipt, demo load). Stored records and versions show status + backend `explanation` + reason code, never an inferred action. Labels live in `decision-labels.json`, guarded by a pytest against `ResolutionAction`, `ClaimStatus`, `RelationType`. Limitation: the action of a past submission is not stored; no backend change in this PR | Avoid fabricating outcomes; UX-only scope |
| BG4-08 | ENG | "Why" text is always the backend `explanation` verbatim; the "what happens next" sentences are product rules to be verified against `tests/engine/` before use | No invented reasoning |
| BG4-09 | OWNER (approved 6 Dec) | Logo: a transparent PNG derived from the supplied 458×204 reference, not redrawn or upscaled; shell sidebar keeps its monochrome text brand. Owner may later supply an SVG | No vector source exists |

### Record of changes (Part 6)

| Date | Change |
|---|---|
| 6 Dec 2026 | Owner approved video Option A, PNG logo, light default with dark toggle, original headline with named integrations (BG4-02 to BG4-04, BG4-09). Plan updated, nothing implemented |
| 6 Dec 2026 | Planning only: before_g4/plan.md written; G4 paused (BG4-01). Nothing implemented, merged or deployed. Video format and content not inspected (no media tool) |
| 6 Dec 2026 | BG4-02 through BG4-09 implemented in PR #26. The approved Option A media files were copied unchanged and the notice gate uses the workspace theme. BG4-01 remains in force pending owner review, a new approved deployment window and G4 re-checks. |
