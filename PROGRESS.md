# E-BRAIN — progress and handoff

Checkpoint: **4 Dec 2026, 08:25 IST** (T2: split PRs open, not merged). Deadline: **5 Dec 2026, 08:00 IST** (fixed). Feature freeze 4 Dec 20:00. No deploys after 5 Dec 06:00.

## 1. Read this first (resume without wasting context)

Read: **this file**, `docs/scr/SCR-024-deadline-mvp.md` (scope), `deploy/README.md` (hosting).
Then only what the task needs, on `task/s03-api`: `ebrain/contracts/api.py`, `ebrain/api/app.py`, `ebrain/server.py`, the files named in the task.
Do **not** reread the PRD, architecture, data model, audit or playbook unless a task needs one specific section.

## 2. Current state

- **Live:** https://ebrain-uplb.onrender.com runs `main` (walking skeleton only: GitHub sign-in, session check, sign-out, status). No memory features are deployed.
- **Built, not deployed:** the whole application (S01–S06) plus the T1 fixes, split into six open PRs (§9a). Application code at `1facaf2`.
- **Owner decision, 4 Dec:** do not merge PR #4 as one big merge; split it into several PRs with several commits and merge those (§9a).
- **S00 is CLOSED** (see §5). The synthetic-demo fallback D-66 is **not** triggered.
- Scope and decisions: SCR-024 (D-58…D-67). Approved since: a project is only a memory label; trust comes from the source type and a submitter may only lower it; no "pick winner" for conflicts; subagents were approved for the previous session.

## 3. Completion (estimate, weighted by planned effort, MUST SHIP only)

| Measure | % |
|---|---|
| Implemented | **86** |
| Verified locally (automated) | **81** |
| Deployed and verified on the live service | **7** |
| **Overall** (0.5 implemented + 0.2 local + 0.3 live) | **62** |

The weights and per-feature scores are judgement calls, not measurements. Stretch P1–P4 are not counted and not built.

| MUST SHIP feature | State | Still missing |
|---|---|---|
| GitHub sign-in, browser binding, live sessions, notice | Partly live | Notice acknowledgment not deployed; deleted-account and identity-rule checks on live |
| Private workspace, user isolation | Built, tested locally | Deploy; second-account test on live |
| Persistent memory and sessions | Built, tested locally | Deploy |
| Conflicts; REPLACE, MODIFY, COEXIST, REJECT, CORROBORATE | Built, tested locally (E1–E3 fixtures) | Deploy. E2-6 passes only via substitute paths (no retraction, FR-024 deferred) |
| Confidence, provenance, temporal history, self-healing | Built, tested locally | Deploy |
| Ask Memory | Built, tested locally | Deploy; `needs_context` scope choices do not work in the web |
| Evidence on Demand | Built, tested locally | Deploy; check on live that a signed-out record link returns after sign-in |
| Basic Forget | Built, tested locally | Deploy; no successful-path API test for forgetting a single evidence item |
| CLI sign-in and stdio MCP bridge | Built, tested locally | Real sign-in; real tool calls; Codex never run; no GitHub Releases packaging |
| **Real Claude Code ↔ Codex continuity** | **Not started** | Needs deploy, both logins, round trips both ways with transcripts |
| Web pages and Coming Soon | Built, tested with fake/scripted API | Real browser run against the real API |
| 3D Memory Mesh | Built, checked in a local browser | Live check; slow without GPU; levels/Focus mode not built; licence limits in §8.3 |
| Synthetic demo dataset | Built, tested locally | Deploy |
| Automated acceptance tests | 380 tests | Live acceptance run; `tests/local/e2e.py` not updated for the notice/API flow |
| Public HTTPS deployment | Skeleton only | Deploy PR #4 |
| Release run (S07), reviewer notes | Not started | — |

## 4. Slices

| Slice | State |
|---|---|
| C0 contract | Merged (PR #2) |
| S00 skeleton | Merged, deployed, **closed** |
| S01 identity lite, S02 engine, S03 API, S05 web, S06 Mesh, S04 CLI/MCP | Built and locally verified, in PR #4 |
| S07 release | Not started |

## 5. Test results (actual)

**Live, run by the owner, 3–4 Dec:** A real GitHub sign-in, session recheck, sign-out **PASS**. B sign-in started in one browser and completed in another: "Sign-in failed" **PASS**. C ban ends the session, sign-in refused while banned, works after unban **PASS**.

**Live, automated, 3–4 Dec:** hosted preflight 10/10 (database baseline `0001`). Copied callback with a fake code (four variants) refused without consuming the flow; flow single use; expired after 5 minutes; forged `none`/HS256/ES256 tokens 401; protected cookie; security headers; no API schema exposed. All PASS.

**S00 gate** (public HTTPS URL, sign-in verified, D-66 decided): satisfied.

**Local:** PR #4 at `1facaf2` (4 Dec): **380 passed** with a disposable PostgreSQL 17 container; ruff, mypy, contract check pass; CI `checks`, `image` (boot at 512 MB / 0.1 CPU), `secrets`, GitGuardian pass. `main` `8fdae77`: CI pass. S00 container end to end (3 Dec): 17/17 against the real local auth server with a mock GitHub (S00 code only).

**Split stages (4 Dec):** `main` simulated after each merge, in order: ruff, format, mypy, contract check pass at all six; tests 147, 237, 286, 308, 362, 380 passed; final tree equals `task/s03-api`. GitHub checks on #6–#10 (`checks`, `image`, `secrets`, GitGuardian) pass.

**T1 changes** (tested locally and in CI only, not on live): a record link opened while signed out is returned to after sign-in (one known kind with a canonical ID only, kept server-side); `MemorySummary.in_effect` added, and such a record is no longer labelled "Accepted · current"; licence texts for all 34 listed packages copied after `sha512` verification (9.7 MB downloaded, nothing run).

**NOT verified:** on live — deleted account refused; account without exactly one verified GitHub identity refused; whether a confirmation e-mail is sent with Email off; two-user isolation; anything in PR #4; CLI; Render cold-start time; performance; rollback rehearsal. Anywhere — a real Claude Code or Codex round trip.

## 6. Git

| Branch | Commit | Note |
|---|---|---|
| `main` | `8fdae77` + the PR adding this file | deployed branch |
| `task/s03-api` | `1facaf2` + checkpoints | PR #4 (draft), part 6. Work here |
| `split/1-engine` … `split/5-cli` | `f62e527`, `488881b`, `b580935`, `733add2`, `a5a7663`, pushed | PRs #6–#10, parts 1–5 |
| `task/s04-cli` | `a5a7663` | same application code |
| `task/s02-engine`, `task/s05-web`, `task/s06-mesh`, `task/integration-1`, `task/c0-contract` | local only | all contained in PR #4 / `main` |
| `task/s00-integration`, `task/s00-local-secrets`, `task/s00-walking-skeleton` | pushed | merged, or superseded (PR #1) |
| `task/checkpoint-progress` | `5c5a944`, pushed | merged (PR #5) |
| `docs/*` (8 branches) | local only | all contained in `main` |
| `spike/02-identity-authentication` | `a4c34a2`, local only | **never merge or push** (a pre-push hook refuses it) |

No worktrees besides the main checkout. PRs: #1 closed (superseded), #2, #3 and #5 merged, #4 draft, #6–#10 open. Merge with **merge commits** only (`.gitleaksignore` refers to commit IDs).

## 7. Deployment

- Render free web service (Docker, one process: web, sign-in, API). Deploys from `main`.
- Supabase free project: only GitHub sign-in on; Confirm e-mail on; Site URL = the Render URL; redirects include `https://ebrain-uplb.onrender.com/**` and `http://127.0.0.1:53682/callback`.
- Database: baseline **`0002`** (owner ran `upgrade-0002.sql` and read the value back, 4 Dec).
- Render: `EBRAIN_FINGERPRINT_KEY` exists (owner confirmed, 4 Dec). Plan and auto-deploy setting not reported.
- Local secrets, outside the repo and OneDrive: `%USERPROFILE%\.ebrain\ebrain.env`; `upgrade-0002.sql` (matches PR #4; contains no password). `spike-02.env` is obsolete.
- Scripts: `python scripts/preflight.py --url <url>`; `python scripts/render_sql.py 0001:0002`. Local venv `.venv` (Python 3.12).

## 8. Blockers and risks

1. Both merge prerequisites are confirmed (database `0002`, `EBRAIN_FINGERPRINT_KEY`). **Merging still waits for the owner's go-ahead**, because it deploys.
2. How the Render service was created (Blueprint or manual) is unknown, so the generated key and "deploy after CI passes" are unconfirmed.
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
| **T2** | Deploy: ~~SQL, Render key, split into PRs~~ done; merge in order, verify live (`baseline 0002`) | owner go-ahead | 0.5 h | 1 min |
| T3 | Live walkthrough: notice, demo, add, conflicts, ask, evidence, history, Forget, Mesh; fix | T2 | 2–3 h | 40 min |
| T4 | CLI install and login; Claude Code → Codex and back; keep transcripts | T2, Codex installed | 1–2 h | 60 min |
| T5 | Two-account isolation; deleted-account and identity checks | T2 | 0.5 h | 30 min |
| T6 | Freeze, full live acceptance run, reviewer notes with limitations, final smoke | T3–T5 | 1.5 h | 30 min |

Total about **8–10 agent hours and 3 owner hours**, in about 31 hours of calendar time. **Judgement: achievable, not guaranteed.** The risks are live behaviour of PR #4 and the real agent round trip. Suggested times on 4 Dec: T1 09:00–11:00, T2 by 12:00, T3 by 14:00, T4–T5 by 17:00, freeze 20:00, T6 by 23:30; 5 Dec smoke 05:00–07:30. Stretch P1 only if everything above is green before 17:00.

If something fails: cut stretch first; if the Mesh cannot ship, say so (never fake it); if the round trip fails, report it as not met.

## 9a. Split of PR #4 (approved by the owner 4 Dec; PRs open, **none merged**)

Existing commits are reused, no history rewrite.

| Part | PR | Content | Head | Base now |
|---|---|---|---|---|
| 1 | #6 | S02 memory engine | `f62e527` | `main` |
| 2 | #7 | S05 web pages, Coming Soon | `488881b` | `split/1-engine` |
| 3 | #8 | S06 3D Mesh and integration fixes | `b580935` | `split/2-web` |
| 4 | #9 | S01 data access and S03 API | `733add2` | `split/3-mesh` |
| 5 | #10 | S04 CLI and MCP bridge | `a5a7663` | `split/4-api` |
| 6 | #4 | Pre-deploy fixes and checkpoints | `task/s03-api` | `main` (draft) |

**How to merge:** merge #6 with a merge commit; then for #7, #8, #9, #10 in turn, change the base to `main` and merge with a merge commit; then mark #4 ready and merge it. Do not squash, rebase, or merge a part into another `split/` branch. Render deploys `main` after CI passes, so the live site may briefly run an incomplete app (and the Mesh without licence texts until part 6): merge back to back and verify only after part 6.

## 10. Exact next task

**T2.** On the owner's go-ahead, merge as in §9a, wait for `main` CI and the Render deploy, then run `python scripts/preflight.py --url https://ebrain-uplb.onrender.com` (expect baseline `0002`).

## 11. Owner actions

1. Give the go-ahead to merge (T2).
2. Render → service → Settings: confirm plan Free and note the auto-deploy setting.
3. Reset the Supabase database password if not already done (E-BRAIN does not use it).
4. Before T4: install Codex CLI. Before T5: have a second GitHub account.
