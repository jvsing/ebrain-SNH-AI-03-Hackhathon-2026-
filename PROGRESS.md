# E-BRAIN — progress and handoff

Checkpoint: **4 Dec 2026, 09:20 IST** (T2 done: full application deployed). Deadline: **5 Dec 2026, 08:00 IST** (fixed). Feature freeze 4 Dec 20:00. No deploys after 5 Dec 06:00.

## 1. Read this first (resume without wasting context)

Read: **this file**, `docs/scr/SCR-024-deadline-mvp.md` (scope), `deploy/README.md` (hosting).
Then only what the task needs, on `main`: `ebrain/contracts/api.py`, `ebrain/api/app.py`, `ebrain/server.py`, the files named in the task.
Do **not** reread the PRD, architecture, data model, audit or playbook unless a task needs one specific section.

## 2. Current state

- **Live:** https://ebrain-uplb.onrender.com runs `main` `f084bd0`, the whole application (S01–S06 and the T1 fixes). Deployed 4 Dec 09:19 IST. **Signed-in behaviour of the new code has not been verified on live.**
- PR #4 was split as the owner asked and merged as six parts (§9a).
- **S00 is CLOSED** (see §5). The synthetic-demo fallback D-66 is **not** triggered.
- Scope and decisions: SCR-024 (D-58…D-67). Approved since: a project is only a memory label; trust comes from the source type and a submitter may only lower it; no "pick winner" for conflicts; subagents were approved for the previous session.

## 3. Completion (estimate, weighted by planned effort, MUST SHIP only)

| Measure | % |
|---|---|
| Implemented | **86** |
| Verified locally (automated) | **81** |
| Deployed and verified on the live service | **7** |
| **Overall** (0.5 implemented + 0.2 local + 0.3 live) | **62** |

The weights and per-feature scores are judgement calls, not measurements, and **the percentages were not re-estimated after the deploy**. Stretch P1–P4 are not counted and not built.

| MUST SHIP feature | State | Still missing |
|---|---|---|
| GitHub sign-in, browser binding, live sessions, notice | Partly live | Notice acknowledgment deployed, not verified signed in; deleted-account and identity-rule checks on live |
| Private workspace, user isolation | Built, tested locally | Deployed; second-account test on live |
| Persistent memory and sessions | Deployed, tested locally | Live check |
| Conflicts; REPLACE, MODIFY, COEXIST, REJECT, CORROBORATE | Built, tested locally (E1–E3 fixtures) | Live check. E2-6 passes only via substitute paths (no retraction, FR-024 deferred) |
| Confidence, provenance, temporal history, self-healing | Deployed, tested locally | Live check |
| Ask Memory | Built, tested locally | Live check; `needs_context` scope choices do not work in the web |
| Evidence on Demand | Built, tested locally | Check on live that a signed-out record link returns after sign-in |
| Basic Forget | Built, tested locally | Live check; no successful-path API test for forgetting a single evidence item |
| CLI sign-in and stdio MCP bridge | Built, tested locally | Real sign-in; real tool calls; Codex never run; no GitHub Releases packaging |
| **Real Claude Code ↔ Codex continuity** | **Not started** | Needs both logins, round trips both ways with transcripts |
| Web pages and Coming Soon | Built, tested with fake/scripted API | Real browser run against the real API |
| 3D Memory Mesh | Built, checked in a local browser | Live check; slow without GPU; levels/Focus mode not built; licence limits in §8.3 |
| Synthetic demo dataset | Deployed, tested locally | Live check |
| Automated acceptance tests | 380 tests | Live acceptance run; `tests/local/e2e.py` not updated for the notice/API flow |
| Public HTTPS deployment | Full application deployed | Signed-in live checks; rollback rehearsal |
| Release run (S07), reviewer notes | Not started | — |

## 4. Slices

| Slice | State |
|---|---|
| C0 contract | Merged (PR #2) |
| S00 skeleton | Merged, deployed, **closed** |
| S01 identity lite, S02 engine, S03 API, S05 web, S06 Mesh, S04 CLI/MCP | Merged and deployed (PRs #6–#10, #4); signed-in live checks pending |
| S07 release | Not started |

## 5. Test results (actual)

**Live, run by the owner, 3–4 Dec:** A real GitHub sign-in, session recheck, sign-out **PASS**. B sign-in started in one browser and completed in another: "Sign-in failed" **PASS**. C ban ends the session, sign-in refused while banned, works after unban **PASS**.

**Live, automated, 3–4 Dec:** hosted preflight 10/10 (database baseline `0001`). Copied callback with a fake code (four variants) refused without consuming the flow; flow single use; expired after 5 minutes; forged `none`/HS256/ES256 tokens 401; protected cookie; security headers; no API schema exposed. All PASS.

**Live, automated, 4 Dec 09:19 IST on `f084bd0`:** hosted preflight 10/10, database baseline **`0002`**; health, readiness, notice and client configuration 200; nine private API operations 401 without a session; an unsigned (`none`) token 401; `/api/openapi.json` and `/api/docs` 404; security headers present. Signed-out record link in a headless browser: page renders, sign-in link carries the record, 0 console errors, 0 failed requests (sign-in not clicked).

**S00 gate** (public HTTPS URL, sign-in verified, D-66 decided): satisfied.

**Local:** PR #4 at `1facaf2` (4 Dec): **380 passed** with a disposable PostgreSQL 17 container; ruff, mypy, contract check pass; CI `checks`, `image` (boot at 512 MB / 0.1 CPU), `secrets`, GitGuardian pass. `main` `8fdae77`: CI pass. S00 container end to end (3 Dec): 17/17 against the real local auth server with a mock GitHub (S00 code only).

**Split stages (4 Dec):** `main` simulated after each merge, in order: ruff, format, mypy, contract check pass at all six; tests 147, 237, 286, 308, 362, 380 passed; final tree equals `task/s03-api`. GitHub checks on #6–#10 (`checks`, `image`, `secrets`, GitGuardian) pass.

**T1 changes** (tested locally and in CI only, not on live): a record link opened while signed out is returned to after sign-in (one known kind with a canonical ID only, kept server-side); `MemorySummary.in_effect` added, and such a record is no longer labelled "Accepted · current"; licence texts for all 34 listed packages copied after `sha512` verification (9.7 MB downloaded, nothing run).

**NOT verified:** on live — **anything that needs a signed-in session in the new code** (notice acknowledgment, memory features, demo, Forget, Mesh, record link returning after sign-in, use of `EBRAIN_FINGERPRINT_KEY`); deleted account refused; account without exactly one verified GitHub identity refused; whether a confirmation e-mail is sent with Email off; two-user isolation; CLI; Render cold-start time; performance and memory use; rollback rehearsal. Anywhere — a real Claude Code or Codex round trip.

## 6. Git

| Branch | Commit | Note |
|---|---|---|
| `main` | `f084bd0` | deployed branch |
| `task/t2-checkpoint` | this file | open PR, **not merged** |
| `task/s03-api` | `aafb59f`, pushed | merged (PR #4) |
| `split/1-engine` … `split/5-cli` | pushed | merged (PRs #6–#10) |
| `task/s04-cli`, `task/s02-engine`, `task/s05-web`, `task/s06-mesh`, `task/integration-1`, `task/c0-contract` | local only | all contained in `main` |
| `task/s00-integration`, `task/s00-local-secrets`, `task/s00-walking-skeleton`, `task/checkpoint-progress` | pushed | merged, or superseded (PR #1) |
| `docs/*` (8 branches) | local only | all contained in `main` |
| `spike/02-identity-authentication` | `a4c34a2`, local only | **never merge or push** (a pre-push hook refuses it) |

No worktrees besides the main checkout. PRs: #1 closed (superseded), #2–#10 merged. Merge with **merge commits** only (`.gitleaksignore` refers to commit IDs).

## 7. Deployment

- Render free web service (Docker, one process: web, sign-in, API). Deploys from `main` after the GitHub checks pass (observed: a deploy starts seconds after the last check). **`[skip render]` in the merge commit subject prevents the deploy** (observed 4 Dec: five merges, none deployed). Render records each deploy under GitHub deployments.
- Last deploy: `f084bd0`, success, 4 Dec 09:19 IST. Previous: `19707cc` (skeleton) is the rollback target (Render → Events → Rollback). Rollback not rehearsed.
- Supabase free project: only GitHub sign-in on; Confirm e-mail on; Site URL = the Render URL; redirects include `https://ebrain-uplb.onrender.com/**` and `http://127.0.0.1:53682/callback`.
- Database: baseline **`0002`** (owner ran `upgrade-0002.sql` and read the value back, 4 Dec).
- Render: `EBRAIN_FINGERPRINT_KEY` exists (owner confirmed, 4 Dec). Plan and auto-deploy setting not reported.
- Local secrets, outside the repo and OneDrive: `%USERPROFILE%\.ebrain\ebrain.env`; `upgrade-0002.sql` (already run). `spike-02.env` is obsolete.
- Scripts: `python scripts/preflight.py --url <url>`; `python scripts/render_sql.py 0001:0002`. Local venv `.venv` (Python 3.12).

## 8. Blockers and risks

1. The new code is live but unverified with a signed-in user; treat every memory feature as unproven on live until T3.
2. How the Render service was created (Blueprint or manual) and its plan setting are not reported.
3. Licence limits: the 34 bundled versions are resolved from registry metadata, not read from the minified build; build-tool helper code is not identified; the texts are in the repository and image but are not shown in the web or attached to the script sent to the browser.
4. Performance on 0.1 CPU is unmeasured: new database connection per request, whole workspace loaded, auth server asked on every call.
5. A page reload signs out (session held in memory).
6. Real agent round trips are the least proven part and are a headline requirement.
7. The Supabase `postgres` password sat in a OneDrive-synced file on 3 Dec; a reset is **not confirmed**.
8. The auth server accepts any loopback IP as a return address (apparently built in).
9. GitHub temporarily restricted sign-in after an automated browser was used. **Never drive GitHub sign-in with automation.**
10. Engine rules awaiting owner review: Accepted memories older than 180 days show as Needs review; two agreeing unverified sessions reach Medium/Accepted; agents must use the same project label or memories coexist; Forget removes whole evidence items. Review the notice text in `ebrain/api/notice.py`.
11. Agent usage limits were hit once on 3 Dec; use subagents sparingly.
12. Open proposals (not done): contract codes 413/`IDEMPOTENCY_KEY_REUSED`/`SUBMISSION_FORGOTTEN`; `AskRequest.scope`; engine `depends_on` on assertions; no rate limiting.

## 9. Remaining plan and estimate

| # | Task (in order) | Depends on | Agent | Owner |
|---|---|---|---|---|
| T1 | **Done 4 Dec:** licence texts; record link kept through sign-in; "Accepted · current" label corrected | — | — | — |
| T2 | **Done 4 Dec:** split into six PRs, merged, deployed once, preflight 10/10, baseline `0002` | — | — | — |
| **T3** | Live walkthrough: notice, demo, add, conflicts, ask, evidence, history, Forget, Mesh; fix | owner approval | 2–3 h | 40 min |
| T4 | CLI install and login; Claude Code → Codex and back; keep transcripts | T3, Codex installed | 1–2 h | 60 min |
| T5 | Two-account isolation; deleted-account and identity checks | T2 | 0.5 h | 30 min |
| T6 | Freeze, full live acceptance run, reviewer notes with limitations, final smoke | T3–T5 | 1.5 h | 30 min |

About **5–7 agent hours and 3 owner hours** remain (estimate). **Judgement: achievable, not guaranteed.** The risks are signed-in live behaviour and the real agent round trip. Suggested times on 4 Dec: T3 by 14:00, T4–T5 by 17:00, freeze 20:00, T6 by 23:30; 5 Dec smoke 05:00–07:30. Stretch P1 only if everything above is green before 17:00.

If something fails: cut stretch first; if the Mesh cannot ship, say so (never fake it); if the round trip fails, report it as not met.

## 9a. Split of PR #4 (done 4 Dec)

| Part | PR | Content | Merge commit on `main` |
|---|---|---|---|
| 1 | #6 | S02 memory engine | `7f33ae5` |
| 2 | #7 | S05 web pages, Coming Soon | `dd4b940` |
| 3 | #8 | S06 3D Mesh and integration fixes | `bc46114` |
| 4 | #9 | S01 data access and S03 API | `3cd3c6c` |
| 5 | #10 | S04 CLI and MCP bridge | `cdd3a73` |
| 6 | #4 | Pre-deploy fixes and checkpoints | `f084bd0` |

Parts 1–5 carried `[skip render]`. GitHub reported a false conflict on #4 (two merge bases); `main` was merged into its branch (`aafb59f`, no file changes) and its checks rerun. The final `main` tree equals that branch.

## 10. Exact next task

**T3. Do not start without the owner's approval.** Walk through the live application with the owner signing in by hand (never automate GitHub sign-in), record each result as passed, failed or not tried, and fix what fails.

## 11. Owner actions

1. Approve T3.
2. Decide whether to merge the `task/t2-checkpoint` PR (documentation only; merge with `[skip render]`).
3. Reset the Supabase database password if not already done (E-BRAIN does not use it).
4. Before T4: install Codex CLI. Before T5: have a second GitHub account.
