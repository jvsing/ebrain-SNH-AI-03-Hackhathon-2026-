# E-BRAIN — progress and handoff

Checkpoint: **4 Dec 2026, 10:45 IST** (T3 done: live walkthrough). Deadline: **5 Dec 2026, 08:00 IST** (fixed). Feature freeze 4 Dec 20:00. No deploys after 5 Dec 06:00.

## 1. Read this first (resume without wasting context)

Read: **this file**, `docs/scr/SCR-024-deadline-mvp.md` (scope), `deploy/README.md` (hosting).
Then only what the task needs, on `main`: `ebrain/contracts/api.py`, `ebrain/api/app.py`, `ebrain/server.py`, the files named in the task.
Do **not** reread the PRD, architecture, data model, audit or playbook unless a task needs one specific section.

## 2. Current state

- **Live:** https://ebrain-uplb.onrender.com runs `main`'s application code as deployed at `f084bd0` (S01–S06 and the T1 fixes), 4 Dec 09:19 IST. Later `main` commits are documentation only. **T3 walkthrough on live: no failure found** (§5).
- PR #4 was split as the owner asked and merged as six parts (§9a).
- **S00 is CLOSED** (see §5). The synthetic-demo fallback D-66 is **not** triggered.
- Scope and decisions: SCR-024 (D-58…D-67). Approved since: a project is only a memory label; trust comes from the source type and a submitter may only lower it; no "pick winner" for conflicts; subagents were approved for the previous session.

## 3. Completion (estimate, MUST SHIP only)

| Measure | % |
|---|---|
| Implemented | **84** |
| Verified locally (automated) | **82** |
| Verified on the live service | **71** |
| **Overall** (0.5 implemented + 0.2 local + 0.3 live) | **79** |

The weights and scores below are **judgement calls, not measurements**. They are written down for the first time here, so the earlier figures (86 / 81 / 7 / 62, weights not recorded) are not strictly comparable. Stretch P1–P4 are not counted and not built.

| MUST SHIP feature | Weight | Impl. | Local | Live | Still missing |
|---|---|---|---|---|---|
| GitHub sign-in, browser binding, live sessions, notice | 8 | 100 | 95 | 80 | On the new code: banned and deleted account refused; identity rule |
| Private workspace, user isolation | 6 | 100 | 100 | 40 | **Second GitHub account** (T5) |
| Persistent memory and sessions | 6 | 100 | 100 | 100 | — |
| Conflicts; REPLACE, MODIFY, COEXIST, REJECT, CORROBORATE | 9 | 100 | 100 | 100 | E2-6 passes only via substitute paths (FR-024 deferred) |
| Confidence, provenance, temporal history, self-healing | 9 | 100 | 100 | 100 | — |
| Ask Memory | 5 | 85 | 85 | 85 | `needs_context` scope choices do not work in the web |
| Evidence on Demand | 5 | 100 | 95 | 85 | Link forwarded to another account refused (T5) |
| Basic Forget | 6 | 100 | 100 | 100 | — |
| CLI sign-in and stdio MCP bridge | 10 | 85 | 85 | 30 | Live: login, whoami, logout only. **No MCP tool call**; Codex never run; no GitHub Releases packaging |
| **Real Claude Code ↔ Codex continuity** | 10 | 0 | 0 | 0 | **Not started** (T4) |
| Web pages and Coming Soon | 7 | 95 | 90 | 95 | `needs_context` as above |
| 3D Memory Mesh | 8 | 95 | 85 | 90 | Another user's data absent (T5); speed not measured; levels/Focus mode not built; licence limits in §8.3 |
| Synthetic demo dataset | 2 | 100 | 100 | 100 | — |
| Automated acceptance tests | 3 | 90 | 90 | 70 | Final full run (T6); `tests/local/e2e.py` not updated for the notice/API flow |
| Public HTTPS deployment | 3 | 100 | 100 | 80 | Rollback rehearsal; cold-start time |
| Release run (S07), reviewer notes | 3 | 0 | 0 | 0 | T6 |

## 4. Slices

| Slice | State |
|---|---|
| C0 contract | Merged (PR #2) |
| S00 skeleton | Merged, deployed, **closed** |
| S01 identity lite, S02 engine, S03 API, S05 web, S06 Mesh, S04 CLI/MCP | Merged, deployed, walked through on live (T3); CLI tool calls and continuity pending |
| S07 release | Not started |

## 5. Test results (actual)

**Live, run by the owner, 3–4 Dec:** A real GitHub sign-in, session recheck, sign-out **PASS**. B sign-in started in one browser and completed in another: "Sign-in failed" **PASS**. C ban ends the session, sign-in refused while banned, works after unban **PASS**.

**Live, automated, 3–4 Dec:** hosted preflight 10/10 (database baseline `0001`). Copied callback with a fake code (four variants) refused without consuming the flow; flow single use; expired after 5 minutes; forged `none`/HS256/ES256 tokens 401; protected cookie; security headers; no API schema exposed. All PASS.

**Live, automated, 4 Dec 09:19 IST on `f084bd0`:** hosted preflight 10/10, database baseline **`0002`**; health, readiness, notice and client configuration 200; nine private API operations 401 without a session; an unsigned (`none`) token 401; `/api/openapi.json` and `/api/docs` 404; security headers present. Signed-out record link in a headless browser: page renders, sign-in link carries the record, 0 console errors, 0 failed requests (sign-in not clicked).

**T3 live walkthrough, 4 Dec 09:45–10:40 IST, deployed `f084bd0`, synthetic data only:**

| Check | Evidence | Result |
|---|---|---|
| `tests/local/live_acceptance.py`: access, preview, persistence, idempotency, five actions, dispute, quarantine, confidence, echo, history (valid/known), self-healing, not-in-effect, Ask, evidence snapshot, context pack, graph data, secret and injection screening, excerpt and field validation, Forget (evidence, session, memory) with re-submission refused | automated | **65/65 PASS** (median 0.20 s, 95th 0.32 s, max 1.14 s, 148 requests) |
| `tests/local/live_signin_checks.py`: copied, forged and reused callbacks, with and without a record link | automated | **12/12 PASS** |
| CLI sign-out: old token refused, tool reports signed out | automated | **3/3 PASS** |
| Hosted preflight, baseline `0002` | automated | PASS |
| 1 web sign-in and notice acknowledgment | owner | PASS |
| 2 CLI sign-in (`claude-code`) in the owner's browser | owner, confirmed by `whoami` | PASS |
| 3 load demo data from the web | owner, confirmed on server | PASS |
| 4 add memory by web form; dispute resolved by new evidence | owner, confirmed on server | PASS |
| 5 Ask and evidence page | owner | PASS |
| 6 Conflicts (no pick-winner) and History at 1 Jun 2026 | owner | PASS |
| 7 Forget the web-added session; dispute returns | owner, confirmed on server | PASS |
| 8 3D Mesh: monochrome, synthetic label, rotate/zoom/pan, highlight, status/confidence/provenance, cluster, evidence link keeps session | owner | PASS |
| 9 Coming Soon and Agent setup | owner | PASS |
| 10 sign-out (old session 401), signed-out record link, sign-in returns to the record | owner | PASS |

The synthetic automated-run data was forgotten. The **demo dataset (6 sessions) stays in the owner's workspace**.

**S00 gate** (public HTTPS URL, sign-in verified, D-66 decided): satisfied.

**Local:** PR #4 at `1facaf2` (4 Dec): **380 passed** with a disposable PostgreSQL 17 container; ruff, mypy, contract check pass; CI `checks`, `image` (boot at 512 MB / 0.1 CPU), `secrets`, GitGuardian pass. `main` `8fdae77`: CI pass. S00 container end to end (3 Dec): 17/17 against the real local auth server with a mock GitHub (S00 code only).

**Split stages (4 Dec):** `main` simulated after each merge, in order: ruff, format, mypy, contract check pass at all six; tests 147, 237, 286, 308, 362, 380 passed; final tree equals `task/s03-api`. GitHub checks on #6–#10 (`checks`, `image`, `secrets`, GitGuardian) pass.

**T1 changes** (tested locally and in CI only, not on live): a record link opened while signed out is returned to after sign-in (one known kind with a canonical ID only, kept server-side); `MemorySummary.in_effect` added, and such a record is no longer labelled "Accepted · current"; licence texts for all 34 listed packages copied after `sha512` verification (9.7 MB downloaded, nothing run).

**NOT verified:** on live — second-account isolation; banned account on the new code (verified 3–4 Dec on the skeleton only); deleted account; account without exactly one verified GitHub identity; whether a confirmation e-mail is sent with Email off; any MCP tool call; a flow expiring after 5 minutes on the new code; Render cold-start time; Mesh speed and server memory use; rollback rehearsal. Anywhere — a real Claude Code or Codex round trip.

## 6. Git

| Branch | Commit | Note |
|---|---|---|
| `main` | `2ff70e6` | deployed branch; last deploy `f084bd0` |
| `task/t2-checkpoint` | pushed | merged (PR #11) |
| `task/t3-walkthrough` | this file and the two live check scripts | open PR, **not merged** |
| `task/s03-api` | `aafb59f`, pushed | merged (PR #4) |
| `split/1-engine` … `split/5-cli` | pushed | merged (PRs #6–#10) |
| `task/s04-cli`, `task/s02-engine`, `task/s05-web`, `task/s06-mesh`, `task/integration-1`, `task/c0-contract` | local only | all contained in `main` |
| `task/s00-integration`, `task/s00-local-secrets`, `task/s00-walking-skeleton`, `task/checkpoint-progress` | pushed | merged, or superseded (PR #1) |
| `docs/*` (8 branches) | local only | all contained in `main` |
| `spike/02-identity-authentication` | `a4c34a2`, local only | **never merge or push** (a pre-push hook refuses it) |

No worktrees besides the main checkout. PRs: #1 closed (superseded), #2–#11 merged, the T3 PR open. Merge with **merge commits** only (`.gitleaksignore` refers to commit IDs).

## 7. Deployment

- Render free web service (Docker, one process: web, sign-in, API). Deploys from `main` after the GitHub checks pass (observed: a deploy starts seconds after the last check). **`[skip render]` in the merge commit subject prevents the deploy** (observed 4 Dec: five merges, none deployed). Render records each deploy under GitHub deployments.
- Last deploy: `f084bd0`, success, 4 Dec 09:19 IST. Previous: `19707cc` (skeleton) is the rollback target (Render → Events → Rollback). Rollback not rehearsed.
- Supabase free project: only GitHub sign-in on; Confirm e-mail on; Site URL = the Render URL; redirects include `https://ebrain-uplb.onrender.com/**` and `http://127.0.0.1:53682/callback`.
- Database: baseline **`0002`** (owner ran `upgrade-0002.sql` and read the value back, 4 Dec).
- Render: `EBRAIN_FINGERPRINT_KEY` exists (owner confirmed, 4 Dec). Plan and auto-deploy setting not reported.
- Local secrets, outside the repo and OneDrive: `%USERPROFILE%\.ebrain\ebrain.env`; `upgrade-0002.sql` (already run). `spike-02.env` is obsolete.
- Live checks: `python tests/local/live_acceptance.py --agent claude-code` (needs `ebrain login`; add `--sign-out` to end it); `python tests/local/live_signin_checks.py`. The CLI is signed out now.
- Scripts: `python scripts/preflight.py --url <url>`; `python scripts/render_sql.py 0001:0002`. Local venv `.venv` (Python 3.12).

## 8. Blockers and risks

1. Continuity (a headline requirement) and two-account isolation are still unproven on live.
2. How the Render service was created (Blueprint or manual) and its plan setting are not reported.
3. Licence limits: the 34 bundled versions are resolved from registry metadata, not read from the minified build; build-tool helper code is not identified; the texts are in the repository and image but are not shown in the web or attached to the script sent to the browser.
4. Performance on 0.1 CPU is unmeasured: new database connection per request, whole workspace loaded, auth server asked on every call.
5. A page reload signs out (session held in memory).
6. Real agent round trips are the least proven part and are a headline requirement. The Agent setup page asks for a copy of the repository, which is private.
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
| T3 | **Done 4 Dec:** live walkthrough, no failure found | — | — | — |
| **T4** | CLI install and login; Claude Code → Codex and back; keep transcripts | owner approval, Codex installed | 1–2 h | 60 min |
| T5 | Two-account isolation; deleted-account and identity checks | T2 | 0.5 h | 30 min |
| T6 | Freeze, full live acceptance run, reviewer notes with limitations, final smoke | T3–T5 | 1.5 h | 30 min |

About **3–4 agent hours and 2 owner hours** remain (estimate). **Judgement: achievable, not guaranteed.** The main risk is the real agent round trip. Suggested times on 4 Dec: T4–T5 by 17:00, freeze 20:00, T6 by 23:30; 5 Dec smoke 05:00–07:30. There is time ahead of this plan; stretch P1 only if T4 and T5 are green and the owner approves.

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

**T4. Do not start without the owner's approval.** Install check and `ebrain login` for `claude-code` and `codex` (the owner signs in by hand), register the MCP bridge in both agents, run a Claude Code → Codex and a Codex → Claude Code round trip on the deployed service with synthetic data under one project label, and keep transcripts. A round trip that cannot be completed is reported as not met.

## 11. Owner actions

1. Approve T4, and merge of the T3 PR (documentation and test scripts; merge with `[skip render]`).
2. Before T4: install Codex CLI and be able to sign in to it.
3. Before T5: have a second GitHub account.
4. Reset the Supabase database password if not already done (E-BRAIN does not use it).
5. For T5: check whether a confirmation e-mail from Supabase arrived when signing in.
