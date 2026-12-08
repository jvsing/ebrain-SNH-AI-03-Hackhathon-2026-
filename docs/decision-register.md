# Decision register: Universal Connect and Import

Decisions for this feature, newest at the end. Earlier project decisions are in the [ADRs](adr/) and the
[archive](archive/).

| ID | Date | Decision | By |
|---|---|---|---|
| DR-1 | 6–7 Dec 2026 | Gemini is "Coming soon"; free-tier limits are explained; extraction only by the user's own agent (spec D1–D4) | Owner |
| DR-2 | 7 Dec 2026 | Sign-up stays open; GitHub import is public repositories only; build in three phases with the plan's cuts C1–C13 | Owner |
| DR-3 | 7 Dec 2026 | **No phase-wise deployment.** Phases 2 and 3 are built without intermediate approvals, merged to `develop` by pull request, then released once with one [manual](universal-connect-release-manual.md). Production, Render, hosted database and `main` stay untouched until final approval | Owner |
| DR-4 | 7 Dec 2026 | Reconnect after sleep or restart stays as it is (see below). **Accepted for the pilot**, subject to the hosted verification in the manual | Owner |
| DR-5 | 7 Dec 2026 | Real connector support is **unverified** until tested. Web tool cards show only for tools listed in `EBRAIN_VERIFIED_TOOLS`, so testing needs no code change or second release. "Other tool" is always offered and says it is unverified | Implementer, under DR-3 |
| DR-6 | 7 Dec 2026 | Preview and Save run the real engine over the same batches; Save is one transaction. Preview now simulates in memory instead of rolling back. This replaces the plan's batch-by-batch resume: a restart leaves nothing half saved | Implementer |
| DR-7 | 7 Dec 2026 | Expired staged text is purged for all accounts through a delete-only row policy (migration `0004`), triggered by health checks and import calls. No new database role or scheduler | Implementer |
| DR-8 | 7 Dec 2026 | "Concurrent imports" limits heavy requests running at the same moment in the one server process, not jobs waiting for an agent | Implementer |
| DR-10 | 7 Dec 2026 | **New limit, not in the spec or plan:** 200 claims per import, because the engine is too slow for more on the free server. Left-out parts are not marked imported. **Deferred** until Import is turned on | Owner |
| DR-9 | 7 Dec 2026 | The preview is a POST (it takes the unticked items). Item hashes are computed by the server, not the browser | Implementer |
| DR-11 | 7 Dec 2026 | **Release Phase 1 and 2 only.** Import stays in the code, off through `EBRAIN_IMPORT=off`; nothing is removed. This replaces the Import part of DR-3's single release | Owner |
| DR-12 | 7 Dec 2026 | **Verify in production, no separate test project** (not enough time). Remote MCP first admits only listed accounts (`EBRAIN_REMOTE_ALLOW`: user ids, or `*`; empty admits nobody), checked at consent, code exchange, refresh and every call. Ban and delete only on a dedicated test account. Replaces the separate-project check of DR-4. Accepted residue: while the list is in force, anyone can still register a client (rate limited) but gets no access | Owner; design by implementer |
| DR-13 | 8 Dec 2026 | **Security tests of DR-12 (ban, deletion, refresh, revocation, isolation) deferred.** They are **not passed**. Real connector testing goes ahead with the access list on the owner only; no unrestricted access until the tests pass | Owner |
| DR-14 | 8 Dec 2026 | The Connect page shows every tool as a card; an untested tool says so in its steps. Replaces the hiding of untested web tools in DR-5. Released straight through to `main` | Owner |

## DR-4: reconnecting after sleep or restart

**What happens.** A remote tool's tokens are bound to the website session that approved them, and every request
asks Supabase whether that session's account is still good. The session lives only in server memory. So a tool must
sign in and Allow again after: the free server sleeping (15 idle minutes) or restarting, a redeploy, website
sign-out, 24 hours without using the website, or 7 days after sign-in. **This makes remote connections tiresome for
daily use.** It is the main limitation of this release.

**Why it cannot be fixed without a trade-off.** Checking a ban needs a credential of that user, or a privileged key.

| Option | Effect | Security cost | State |
|---|---|---|---|
| Keep (current) | Reconnect often; the page says why and shows "Needs reconnect" | None | **Chosen** |
| Resume old tokens when the user signs in to the website again | Fewer consents, but a website visit is still needed after every sleep | A credential issued before a restart or a ban comes back to life | Rejected |
| Cache the last good account check | Survives sleep | A ban or deletion is not seen | Rejected |
| Store each user's Supabase refresh token, encrypted with a server key | Survives sleep and restarts; the live check stays | A new secret at rest. A leak of both database and server key would let someone act as the user at the sign-in provider | Possible, **needs the owner's yes** |
| Use Supabase's OAuth 2.1 server (beta) as the token issuer | Tools hold Supabase tokens; each request can be checked with the token itself; nothing new is stored | Depends on a beta feature; whether its tokens pass the current identity checks is **unverified**; auth rebuild | Recommended next investigation |

**Owner decision, 7 Dec 2026:** keep it for the pilot, if the hosted verification passes. The limitation is
listed in [known limitations](known-limitations.md) (U1).
