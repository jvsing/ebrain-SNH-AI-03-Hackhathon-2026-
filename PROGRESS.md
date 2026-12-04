# E-BRAIN — progress and handoff

Checkpoint: **4 Dec 2026, 12:20 IST** (B9 fixed, deployed and checked on live). Deadline: **5 Dec 2026, 08:00 IST** (fixed). Feature freeze 4 Dec 20:00. No deploys after 5 Dec 06:00.

## 1. Read this first (resume without wasting context)

Read: **this file**, `docs/scr/SCR-024-deadline-mvp.md` (scope), `deploy/README.md` (hosting).
Then only what the task needs, on `main`: `ebrain/contracts/api.py`, `ebrain/api/app.py`, `ebrain/server.py`, the files named in the task.
Do **not** reread the PRD, architecture, data model, audit or playbook unless a task needs one specific section.

## 2. Current state

- **Live:** https://ebrain-uplb.onrender.com runs `main` `eafb7fe` (S01–S06, the T1 fixes and the B9 fix), deployed 4 Dec 12:09 IST. T3, T4, T5 and B9 checks on live (§5). Known limitations: `docs/known-limitations.md`.
- PR #4 was split as the owner asked and merged as six parts (§9a).
- **S00 is CLOSED** (see §5). The synthetic-demo fallback D-66 is **not** triggered.
- Scope and decisions: SCR-024 (D-58…D-67). Approved since: a project is only a memory label; trust comes from the source type and a submitter may only lower it; no "pick winner" for conflicts; subagents were approved for the previous session.

## 3. Completion (estimate, MUST SHIP only)

| Measure | % |
|---|---|
| Implemented | **95** |
| Verified locally (automated) | **92** |
| Verified on the live service | **95** |
| **Overall** (0.5 implemented + 0.2 local + 0.3 live) | **94** |

The weights and scores below are **judgement calls, not measurements**, written down since the T3 checkpoint (same weights: T3 84 / 82 / 71 / 79; T4 94 / 91 / 87 / 91; T5 94 / 91 / 93 / 93). Earlier figures (86 / 81 / 7 / 62, weights not recorded) are not strictly comparable. Stretch P1–P4 are not counted and not built.

| MUST SHIP feature | Weight | Impl. | Local | Live | Still missing |
|---|---|---|---|---|---|
| GitHub sign-in, browser binding, live sessions, notice | 8 | 100 | 95 | 95 | Flow expiry not rerun on the current version |
| Private workspace, user isolation | 6 | 100 | 100 | 100 | — |
| Persistent memory and sessions | 6 | 100 | 100 | 100 | — |
| Conflicts; REPLACE, MODIFY, COEXIST, REJECT, CORROBORATE | 9 | 100 | 100 | 100 | E2-6 passes only via substitute paths (FR-024 deferred) |
| Confidence, provenance, temporal history, self-healing | 9 | 100 | 100 | 100 | — |
| Ask Memory | 5 | 100 | 100 | 100 | The agents' `ask` tool takes no scope |
| Evidence on Demand | 5 | 100 | 95 | 100 | — |
| Basic Forget | 6 | 100 | 100 | 100 | — |
| CLI sign-in and stdio MCP bridge | 10 | 85 | 85 | 95 | Codex interactive panel not tried; no GitHub Releases packaging |
| **Real Claude Code ↔ Codex continuity** | 10 | 100 | 90 | 100 | Done in both directions with headless command-line sessions |
| Web pages and Coming Soon | 7 | 100 | 95 | 100 | — |
| 3D Memory Mesh | 8 | 95 | 85 | 95 | Speed not measured; levels/Focus mode not built; licence limits in §8.3 |
| Synthetic demo dataset | 2 | 100 | 100 | 100 | — |
| Automated acceptance tests | 3 | 90 | 90 | 85 | Final full run (T6); `tests/local/e2e.py` not updated for the notice/API flow |
| Public HTTPS deployment | 3 | 100 | 100 | 80 | Rollback rehearsal; cold-start time |
| Release run (S07), reviewer notes | 3 | 0 | 0 | 0 | T6 |

## 4. Slices

| Slice | State |
|---|---|
| C0 contract | Merged (PR #2) |
| S00 skeleton | Merged, deployed, **closed** |
| S01 identity lite, S02 engine, S03 API, S05 web, S06 Mesh, S04 CLI/MCP | Merged, deployed, walked through on live (T3); real agent round trips done (T4) |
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

**T4 real agents, 4 Dec 10:47–11:07 IST, deployed `f084bd0`, invented data in project `synthetic-t4-655152`.** Transcripts: `docs/evidence/t4-agent-continuity.md` (raw files in `%USERPROFILE%\.ebrain\transcripts`).

| Check | Evidence | Result |
|---|---|---|
| Clean install by the documented steps into a new virtual environment; `setup` prints both agents' lines | automated | PASS (needs a copy of the repository) |
| Bridge registered in Claude Code (user scope) and Codex (`config.toml`) | automated | PASS |
| Separate CLI sign-ins for `claude-code` and `codex` in the owner's browser | owner, confirmed by `whoami` | PASS |
| 1 Claude Code saves two decisions (`get_context`, `submit` → ACCEPT, ACCEPT) | automated | PASS |
| 2 **Claude Code → Codex:** a fresh Codex session recalls both, with status, confidence and evidence links | automated | PASS |
| 3 Codex saves a change and a new fact, reusing the names (REPLACE `SUPERSEDES_EARLIER`, ACCEPT) | automated | PASS |
| 4 **Codex → Claude Code:** a fresh Claude Code session returns the new value, the old one as HISTORICAL, the new fact and Codex's quotes (`ask`, `get_evidence`) | automated | PASS (its first past-time query used the UTC instead of the IST boundary; it re-asked correctly) |
| Server shows one Claude Code and one Codex session; no tool errors | automated | PASS |
| Agent's evidence link opened signed out, sign-in returns to it; both sessions listed in the web | owner | PASS |

Claude Code 2.1.332 ran with built-in tools off and only the four E-BRAIN tools allowed; Codex CLI 0.173.0-alpha.4.1 (bundled with the editor extension) ran `exec` in a read-only sandbox. The interactive chat panels were not tried.

**T5 accounts, 4 Dec 11:18–11:50 IST, deployed `f084bd0`.** A = the owner's account; B = a designated second GitHub account, since deleted. Script: `tests/local/live_isolation.py` (B's session was kept in a separate folder; A's agent connections were never touched).

| Check | Evidence | Result |
|---|---|---|
| B1 isolation, API and agent bridge: B sees nothing of A (lists, search, clocks, project labels, conflicts, context, graph); 9 memory, 8 session and 1 snapshot IDs of A answer 404; B cannot forget A's memory, session or evidence; B's claim on A's subject is new knowledge; A is refused B's record | automated | **26/26 PASS** |
| B1 isolation, web: A's forwarded evidence link shows Unavailable; Home and Mesh show only B's data | owner | PASS |
| B4 GitHub e-mail unverified (test account's identity row changed by SQL): API 403 `ACCOUNT_NOT_ELIGIBLE`, bridge refused, web refused | automated + owner | PASS **on the second attempt**. First attempt: B was still allowed; the identity read verified again, after a new sign-in 1 minute before the check. A sign-in rewriting the value is the likely cause, not proven |
| B4 two identities (synthetic second row, removed afterwards): API 403, bridge refused | automated | PASS (web not checked for this half) |
| B4 restored account works again | automated | PASS |
| B3 banned: API 401, bridge refused, auth server `user_banned`; web session ended and sign-in refused | automated + owner | PASS |
| Unban: sign-in works again; **the session issued before the ban works again** | automated + owner | Observed (finding F1) |
| B2 deleted: API 401, bridge refused, auth server `user_not_found`, old refresh token refused; web session ended | automated + owner | PASS |
| A afterwards: both agent connections signed in and registered; workspace identical to the baseline (sessions, memories, graph, revision) | automated | PASS |

First sign-in attempt for B was cancelled because the owner could not paste the one-time address; the retry copies it with a read-back check.

**B9 fix, 4 Dec 11:59–12:16 IST.** Cause: the web put a scope choice such as `environment=production` into the project label, and the Ask request had no scope. Fix: `AskRequest.scope`; a scope box; each choice fills the field it belongs to. PR #15, merge `eafb7fe`.

| Check | Evidence | Result |
|---|---|---|
| Regression suite with PostgreSQL 17, ruff, mypy, contract check; GitHub checks on the PR and on `main` | automated | PASS (**383 tests**) |
| Deploy of `eafb7fe`; hosted preflight, baseline `0002` | automated | PASS |
| `live_acceptance.py` on live, including 6 scope-choice checks | automated | **71/71 PASS** (median 0.25 s, max 0.72 s) |
| `live_signin_checks.py` | automated | 12/12 PASS |
| Installed (older) agent bridge, `claude-code` and `codex`, still answers `ask` | automated | PASS |
| Web: scope choice and project choice on synthetic records | owner | PASS (reply was "don", read as "done") |
| Owner's sessions, memories and graph identical before and after; synthetic records forgotten; both agent connections signed in | automated | PASS (the knowledge revision advanced from the test writes and Forgets) |

**Owner-observed, 4 Dec:** neither GitHub account received a confirmation e-mail from Supabase.

**S00 gate** (public HTTPS URL, sign-in verified, D-66 decided): satisfied.

**Local:** PR #4 at `1facaf2` (4 Dec): **380 passed** with a disposable PostgreSQL 17 container; ruff, mypy, contract check pass; CI `checks`, `image` (boot at 512 MB / 0.1 CPU), `secrets`, GitGuardian pass. `main` `8fdae77`: CI pass. S00 container end to end (3 Dec): 17/17 against the real local auth server with a mock GitHub (S00 code only).

**Split stages (4 Dec):** `main` simulated after each merge, in order: ruff, format, mypy, contract check pass at all six; tests 147, 237, 286, 308, 362, 380 passed; final tree equals `task/s03-api`. GitHub checks on #6–#10 (`checks`, `image`, `secrets`, GitGuardian) pass.

**T1 changes** (tested locally and in CI only, not on live): a record link opened while signed out is returned to after sign-in (one known kind with a canonical ID only, kept server-side); `MemorySummary.in_effect` added, and such a record is no longer labelled "Accepted · current"; licence texts for all 34 listed packages copied after `sha512` verification (9.7 MB downloaded, nothing run).

**NOT verified:** on live — a flow expiring after 5 minutes on the current version; an account with no GitHub identity at all, or a new sign-in by an ineligible account (a sign-in refreshes the values from GitHub); Render cold-start time; Mesh speed and server memory use; rollback rehearsal. A real agent session being refused after its sign-out (the bridge was shown refusing banned and deleted accounts). The interactive Claude Code and Codex panels.

## 6. Git

| Branch | Commit | Note |
|---|---|---|
| `main` | `eafb7fe` | deployed branch |
| `task/t2-checkpoint` | pushed | merged (PR #11) |
| `task/t3-walkthrough` | pushed | merged (PR #12) |
| `task/t4-continuity` | pushed | merged (PR #13) |
| `task/t5-isolation` | pushed | merged (PR #14) |
| `task/b9-ask-scope` | pushed | merged (PR #15) |
| `task/b9-checkpoint` | this file and `docs/known-limitations.md` | open PR, **not merged** |
| `task/s03-api` | `aafb59f`, pushed | merged (PR #4) |
| `split/1-engine` … `split/5-cli` | pushed | merged (PRs #6–#10) |
| `task/s04-cli`, `task/s02-engine`, `task/s05-web`, `task/s06-mesh`, `task/integration-1`, `task/c0-contract` | local only | all contained in `main` |
| `task/s00-integration`, `task/s00-local-secrets`, `task/s00-walking-skeleton`, `task/checkpoint-progress` | pushed | merged, or superseded (PR #1) |
| `docs/*` (8 branches) | local only | all contained in `main` |
| `spike/02-identity-authentication` | `a4c34a2`, local only | **never merge or push** (a pre-push hook refuses it) |

No worktrees besides the main checkout. PRs: #1 closed (superseded), #2–#15 merged, the B9 checkpoint PR open. Merge with **merge commits** only (`.gitleaksignore` refers to commit IDs).

## 7. Deployment

- Render free web service (Docker, one process: web, sign-in, API). Deploys from `main` after the GitHub checks pass (observed: a deploy starts seconds after the last check). **`[skip render]` in the merge commit subject prevents the deploy** (observed 4 Dec: five merges, none deployed). Render records each deploy under GitHub deployments.
- Last deploy: `eafb7fe`, success, 4 Dec 12:09 IST. Previous: `f084bd0` is the rollback target (Render → Events → Rollback). Rollback not rehearsed.
- Supabase free project: only GitHub sign-in on; Confirm e-mail on; Site URL = the Render URL; redirects include `https://ebrain-uplb.onrender.com/**` and `http://127.0.0.1:53682/callback`.
- Database: baseline **`0002`** (owner ran `upgrade-0002.sql` and read the value back, 4 Dec).
- Render: `EBRAIN_FINGERPRINT_KEY` exists (owner confirmed, 4 Dec). Plan and auto-deploy setting not reported.
- Local secrets, outside the repo and OneDrive: `%USERPROFILE%\.ebrain\ebrain.env`; `upgrade-0002.sql` (already run). `spike-02.env` is obsolete.
- Live checks: `python tests/local/live_acceptance.py --agent claude-code` (needs `ebrain login`; add `--sign-out` to end it); `python tests/local/live_signin_checks.py`.
- **On the owner's computer:** CLI installed in `%LOCALAPPDATA%\ebrain-cli`; both connections **signed in** (sessions encrypted in `%USERPROFILE%\.ebrain\cli`); `ebrain` registered in Claude Code and Codex (backup `%USERPROFILE%\.codex\config.toml.bak-before-ebrain`). Remove with `claude mcp remove --scope user ebrain`, `codex mcp remove ebrain`, `ebrain logout --agent <name>`.
- Scripts: `python scripts/preflight.py --url <url>`; `python scripts/render_sql.py 0001:0002`. Local venv `.venv` (Python 3.12).

## 8. Blockers and risks

1. **Known security and retention limitations (T5), with mitigations, in `docs/known-limitations.md`:** F1 unbanning restores sessions issued before the ban; F2 deleting a sign-in account does not delete its E-BRAIN data.
2. How the Render service was created (Blueprint or manual) and its plan setting are not reported.
3. Licence limits: the 34 bundled versions are resolved from registry metadata, not read from the minified build; build-tool helper code is not identified; the texts are in the repository and image but are not shown in the web or attached to the script sent to the browser.
4. Performance on 0.1 CPU is unmeasured: new database connection per request, whole workspace loaded, auth server asked on every call.
5. A page reload signs out (session held in memory).
6. Installing the CLI needs a copy of the repository, which is private: another person cannot follow the Agent setup page without access. **Owner wants this solved on 4 Dec: see "OPEN" in §10a.**
7. The Supabase `postgres` password sat in a OneDrive-synced file on 3 Dec; a reset is **not confirmed**.
8. The auth server accepts any loopback IP as a return address (apparently built in).
9. GitHub temporarily restricted sign-in after an automated browser was used. **Never drive GitHub sign-in with automation.**
10. Engine rules awaiting owner review: Accepted memories older than 180 days show as Needs review; two agreeing unverified sessions reach Medium/Accepted; agents must use the same project label or memories coexist; Forget removes whole evidence items. Review the notice text in `ebrain/api/notice.py`.
11. Agent usage limits were hit once on 3 Dec; use subagents sparingly.
12. Open proposals (not done): contract codes 413/`IDEMPOTENCY_KEY_REUSED`/`SUBMISSION_FORGOTTEN`; engine `depends_on` on assertions; a `scope` argument on the agents' `ask` tool; no rate limiting.

## 8a. Test-later backlog (noted by the owner, 4 Dec)

Each is to be tested later, and stays reported as not verified until a result is recorded here.

| # | Area | Item | Planned in |
|---|---|---|---|
| B1 | Accounts | Isolation between two accounts | **Done 4 Dec (T5): pass** |
| B2 | Accounts | A deleted account is refused | **Done 4 Dec (T5): pass** |
| B3 | Accounts | A banned account is refused on the current version | **Done 4 Dec (T5): pass**; see F1 |
| B4 | Accounts | An account without exactly one verified GitHub identity is refused | **Done 4 Dec (T5): pass** for unverified e-mail and two identities |
| B5 | Agents | An agent calls an E-BRAIN tool; Codex is run | **Done 4 Dec (T4)** |
| B6 | Operations | Rollback | T6 |
| B7 | Operations | Startup time after the free service sleeps | T6 |
| B8 | Operations | 3D Mesh speed and server memory use | T6 |
| B9 | Known gap | Ask Memory: the scope choices offered when a question needs more context did not work in the web | **Fixed and verified on live 4 Dec** |

## 9. Remaining plan and estimate

| # | Task (in order) | Depends on | Agent | Owner |
|---|---|---|---|---|
| T1 | **Done 4 Dec:** licence texts; record link kept through sign-in; "Accepted · current" label corrected | — | — | — |
| T2 | **Done 4 Dec:** split into six PRs, merged, deployed once, preflight 10/10, baseline `0002` | — | — | — |
| T3 | **Done 4 Dec:** live walkthrough, no failure found | — | — | — |
| T4 | **Done 4 Dec:** CLI install and logins; Claude Code → Codex and back; transcripts kept | — | — | — |
| T5 | **Done 4 Dec:** isolation, identity rule, ban, deletion | — | — | — |
| T6 | Freeze, full live acceptance run, reviewer notes with limitations, final smoke | T3–T5 | 1.5 h | 30 min |
| B9 | **Done 4 Dec:** Ask scope selection fixed, deployed, verified | — | — | — |

About **1.5 agent hours and 0.5 owner hours** remain (estimate): T6. **Judgement: achievable.** Suggested: freeze 20:00, T6 by 23:30; 5 Dec smoke 05:00–07:30.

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

**Memory Mesh V2, in progress** (latest checkpoints at the end of §10a): release stage 2 (T-09, gate G2), then solve the reviewer agent setup item (§10a "OPEN"), then T-10. Follow `docs/memory-mesh-v2.md`; its T-10 replaces T6 below, and its gates replace the 20:00 freeze for the Mesh (D-68: 22:00).

Earlier plan, kept for reference: **T6. Do not start without the owner's approval.** Freeze; full live acceptance run on the deployed version; rollback rehearsal, startup time after sleep, Mesh speed and server memory (B6–B8); reviewer notes including `docs/known-limitations.md`; final smoke on 5 Dec 05:00–07:30.

## 10a. Memory Mesh V2 planning (4 Dec, about 13:30 IST)

- The owner asked for Mesh V2 before T6. **Proposal written, waiting for approval:** `docs/memory-mesh-v2-proposal.md` (decisions D1–D5 in its §13). No product code changed. Not committed.
- Privacy and local-first research (research only): `docs/research/local-first-memory-architecture.md`. Not committed.
- Measured on the owner's laptop (integrated GPU, headless, synthetic): current Mesh 60 / 45 / 8 fps at 100 / 1,000 / 5,000 nodes.
- The B9 checkpoint PR (#16) is merged (`107d05e`); the entries above that call it open are out of date.
- The untracked reference video in the repository root must not be committed.

### Checkpoint 4 Dec, 14:15 IST: specification ready

- The owner approved the proposal with changes: D-68…D-74 in `docs/scr/SCR-025-memory-mesh-v2.md`. **Mesh-only freeze: 22:00.** Release deadline and 06:00 deploy cutoff unchanged.
- `docs/memory-mesh-v2.md` is **EXECUTION READY**: one independent cold-start review, 11 findings, all fixed; the layout hash and screen geometry re-checked by script; no second review. **No product code changed; nothing committed or deployed.** Live is still `eafb7fe`.
- Order: visual prototype (owner gate G0) → source clusters and four levels, Focus (G1) → Ask-powered Find and evidence detail (G2) → acceptance and reviewer notes. Both stages need a start by about 15:15; no build start after 16:45.
- Real project memories prepared, **not saved**: `docs/memory-mesh-v2-real-memories.md` (41 rows, 14 also via Codex; checked on the engine in memory only).
- Memory limits M1–M4 recorded in `docs/known-limitations.md`; privacy decisions in the research note §0.
- Uncommitted documents are committed by the build's first task. The reference video stays uncommitted.

### Build 4 Dec: gate G0 reached at 15:10 IST, waiting for the owner

The owner approved the execution handoff (with section 7.6). Branch `task/mesh-v2`, local only, nothing pushed or deployed; live is still `eafb7fe`.

| Task | State |
|---|---|
| T-00 setup | Done. Baseline: **383 passed**, 0 skipped; ruff, format, mypy, contract check pass |
| T-01 visual prototype | Built (`21c826d`). Waiting for G0 |
| T-02 source grouping and pins | Done by Stream B (`387d9a9`), merged into `task/mesh-v2` (`78b1b8f`). On the merge: **400 passed**, 0 skipped; all static checks pass. `live_acceptance.py --local` 84/84 (Stream B's report). Not run on live |
| T-07 start (`panels.py`) | `01b417a` on `task/mesh-v2-panels` (11 tests, full suite not rerun there). Not merged |

Prototype files (git-ignored): `prototypes/mesh-v2/dist/mesh-prototype.html`, `prototype.webm`, `side-by-side.png`, `figures.json`. Rebuild with `scripts/build_mesh_prototype.py`, then `scripts/record_mesh_prototype.py`.

Measured on the owner's laptop (AMD Radeon 840M, headless Chromium, synthetic data), four full runs on the final renderer:

| Criterion | Result |
|---|---|
| VA-1…VA-9, VA-11…VA-14, hash correlation | Passed in all four runs (VA-3…VA-6 judged by screenshot) |
| VA-10 fly-to | **Passed 2 of 4.** Failures: 877 ms with a 38.5 % zoom step; a 20.9 % step (688 ms). Both from a dropped frame |
| VA-15 speed | Median 59.9 fps at 1,168 nodes in all runs, 59.2–59.9 at 5,000. **"No frame over 50 ms" passed 2 of 4** (17, 33 ms; failed 67, 280 ms). Not counted as passed |
| VA-16 | Owner |

Cause of the long frames: a browser trace puts them in the graphics process, in Windows frame presentation (`DXGISwapChainImageBacking::Present`), with no long JavaScript task. A plain control canvas showed none in 5 runs. Removing page features, a processor-drawn canvas and display scaling gave no consistent cure. **Not isolated.**

Differences from the specification, to be confirmed at G0: cluster radii (collections 18–44, records 5–85 instead of 28–62 and 6–60) so that a cluster reads as one sphere; faint source-to-record spokes in the universe view (only real members).

### Build 4 Dec: G0 approved; stage 1 built (about 15:50 IST)

- **G0: approved by the owner**, who accepted the occasional stutter for this release and the two differences above.
- T-03…T-06 done: renderer integrated (vendored 3d-force-graph removed, with its licence files: §8 item 3 no longer applies), four levels, evidence view, Focus, find in view, source-grouped sample `docs/contracts/examples/mesh-v2-graph.sample.json`, 11 real-browser tests (software rendering; they skip in CI).
- Found by the browser tests and fixed before release: F did nothing after clicking a button; hidden find results kept a removed record's label; Esc cleared leftover search text before the selection; a restored camera reported the old level for one frame.
- Changed after screenshots: the view centres in the space beside the panel; the stage never exceeds the window height; forced names no longer overlap.
- Measured, synthetic data, owner's laptop, headless Chromium with the GPU:

| What | 100 | 1,000–1,168 | 5,000 |
|---|---|---|---|
| Mounted component (`scripts/benchmark_mesh_component.py`), last run: median fps / worst frame | 59.9 / 30 ms | 59.9 / 19 ms | 30.0 / 67 ms (3 over 50 ms) |
| Mounted component, run before | 59.9 / 18 ms | 59.9 / 19 ms | 59.9 / 34 ms |
| Prototype page, last run | 59.9 / 20 ms | 59.9 / **100 ms** | 30.1 / 50 ms |

  VA-1…VA-14 passed on the final renderer's prototype run. **VA-15 "no frame over 50 ms" is not met consistently** (owner accepted). 5,000 records is beyond what a real view can hold (1,000).

### Checkpoint 4 Dec, 16:05 IST: stage 1 released (gate G1)

- **PR #17 merged** (`af1ff55`), deployed to Render 15:59 IST. Before the merge: local **407 passed**, 0 skipped (PostgreSQL 17, browser tests included), static checks, GitHub `checks`, `image`, `secrets`, GitGuardian pass.
- **Live, after deploy:** hosted preflight pass (baseline `0002`); `live_acceptance.py --agent claude-code` **84/84** (median 0.26 s, max 1.03 s). The owner's workspace was identical before and after by id (8 sessions, 9 memories, 33 graph nodes, 39 edges); only the revision moved, 100 → 155.
- Rollback target for this release: the `eafb7fe` deploy, then revert `af1ff55` on `main` (§7.5 of the spec). Not rehearsed.
- **Owner browser check of stage 1: PASS** (owner, 4 Dec about 16:30 IST), who then asked to start stage 2.
- Stage 2 (T-07, T-08) built on `task/mesh-v2-find`: server side by Stream B (469 passed, 3 skipped on its branch), browser side after it. 13 mesh browser tests pass, 2 of them through the real API (search, quotes, history, context choice, Forget, hostile quote, answer link). Not merged.

- **Owner request, 4 Dec about 16:15:** say plainly that the Mesh search is keyword search for showing records, not reasoning, and send reasoning questions to a coding agent. Added to stage 2: a two-line notice under the search box and a longer footer under every answer (replaces the footer wording of spec §4.4).

- **Stage 2 checks before release (`8d014ed`):** full suite with PostgreSQL 17, browser tests included: **482 passed**, 0 skipped; static checks pass. An earlier full run of `c7a6609` had **1 failure** (481 passed): a `tests/cli` bridge test, local database connection timeout, in a run that took 642 s against 387–433 s; the CLI tests alone and the later full run passed. Cause not established beyond the timeout.

### Checkpoint 4 Dec, 16:40 IST: stage 2 released (gate G2)

- **PR #18 merged** (`c832eba`), deployed 16:38 IST. GitHub `checks`, `image`, `secrets`, GitGuardian pass.
- **Live, after deploy:** hosted preflight pass (baseline `0002`); `live_acceptance.py` **84/84** (median 0.28 s, max 0.88 s); `live_signin_checks.py` 0 failed; workspace identical by id before and after (8 sessions, 9 memories, 33 graph nodes, 39 edges; revision 155 → 210). Two Ask questions on the demonstration data answered as expected (Server A python version → 3.12 Accepted, 3.9 Quarantined; payments queue region → both Disputed, unknown).
- Rollback target: the `af1ff55` deploy, then revert `c832eba` on `main`. Not rehearsed.
- **Owner browser check of stage 2: PASS** (owner, 4 Dec about 16:50 IST: the features work as expected).
- Not verified: the signed-in web view of stage 2 on live (only the owner can); rollback; startup time after sleep; server memory; real behaviour of agents with the new notice.

Option (e) for the item below, found 4 Dec: a download button on the signed-in Agent setup page for a package holding only the command-line tool (`ebrain/__init__.py`, `ebrain/cli`, `ebrain/auth`, `ebrain/settings.py`, `ebrain/contracts`; no engine, API server, database or web code). Recommended. Sign-ups are open, so anyone with a GitHub account could obtain that client code. **The owner approved it on 4 Dec about 16:50 ("implement it and ship it in one PR").** This is not Mesh work: the 20:00 feature freeze applies, not D-68's 22:00.

**Built, being released:** `ebrain/web/cli_package.py` assembles a 33 KB wheel of 20 listed source files in memory; the signed-in Agent setup page offers it and gives install commands for it. Checked locally: a test holds the list to exactly what the tool imports and refuses server code; the download saves the same bytes in a real browser without reloading; a **clean install** into a new virtual environment (libraries from the package index) runs `--version`, `setup`, `whoami` (not signed in, separate data folder) and starts the MCP bridge with its four tools; no API, database, engine or web module is present. Not verified: sign-in from an installation made this way, macOS or Linux, and use by a second person. Streamlit serves the file from an unlisted media address that does not itself ask for a sign-in.

### Checkpoint 4 Dec, 17:15 IST: download released; final acceptance (T-10)

- **PR #19 merged** (`ec39b3c`), deployed 17:11 IST. Before: local **490 passed**, 0 skipped on `01d20cc` (an earlier run had one browser test fail on a timing race in the test; fixed, three repeat runs passed); GitHub checks pass.
- Live after deploy: preflight pass; `live_acceptance.py` **84/84** (median 0.34 s, 95th 0.85 s, max 1.65 s); `live_signin_checks.py` 0 failed; workspace identical by id.
- **Real agents, read-only, on the T4 synthetic records:** this Claude Code session (editor panel, installed bridge) read the fact Codex had saved (`on call rotation: nightjar`, Accepted); a new `codex exec` session (read-only sandbox) read the fact Claude Code had saved (`deployment strategy: blue-green`, Accepted). **Pass.**
- Data of the live runs: absent from graph, Ask, memories and sessions after their Forget.
- Reviewer notes: `docs/reviewer-notes.md`.
- Rollback target for this release: the `c832eba` deploy, then revert `ec39b3c` on `main`. Not rehearsed.
- Open: the owner downloads the package from the live Agent setup page (pending); final smoke 5 Dec 05:00–06:00; startup time after sleep (to be read at the smoke if it occurs); Render memory figure (not read). **No deploys after 5 Dec 06:00.**
- Optional tasks T-11 (agent instruction text), T-12 (real memories: needs the owner's separate approval) and T-13 (larger synthetic set): not started.

### Checkpoint 4 Dec, 18:00 IST: one-command connect (SCR-026), owner approved the plan about 17:42

- Owner: onboarding must be frictionless; the Agent setup page drove users away. Approved: one pasted command, a minimal page, two public addresses plus the package without sign-in, third-party downloads at install, **feature freeze for this item 21:00** (deploy cutoff 06:00 and deadline unchanged).
- Built on `task/one-command-connect`: `ebrain connect` (`ebrain/cli/connect.py`), public `/connect.ps1`, `/connect.sh`, `/download/<wheel>` (`ebrain/web/installer.py`), new Agent setup page.
- Checked before release: command line, web and server tests 182 passed; real `claude` and `codex` register, replace and list in throwaway settings (real settings unchanged); the real script on a Linux container **without Python** (17 s) and on Windows **without Python or uv** in a throwaway user folder (60 s, user PATH unchanged), both with a stand-in agent, up to the sign-in request against a static test server.
- Not verified: the browser sign-in after a one-command install; macOS; a second person.

### Checkpoint 4 Dec, 18:10 IST: one-command connect released

- **PR #20 merged** (`60918a4`), deployed 18:06 IST. Before: local **511 passed**, 0 skipped on `d6adb66` (one earlier full run had 1 failure, a test timing race, fixed). GitHub: first `checks` run on `d6adb66` had 5 sign-in tests find the fixed port 53682 already taken on the runner (they run before any new test; port lies in Linux's ephemeral range; cause not established); the rerun passed.
- Live: preflight pass; `live_acceptance.py` 84/84; sign-in checks 0 failed; workspace identical by id; the three public addresses answer, scripts name only this service, the live package equals the source.
- **Live command on a Linux machine without Python** (stand-in agent): 13 s to the pilot notice; unanswered, nothing stored and no agent changed.
- Rollback target: the `ec39b3c` deploy, then revert `60918a4` on `main`.
- **Pending: the owner's test of the full flow on Windows with browser sign-in** (until 21:00; roll back if it fails and cannot be fixed). This supersedes the "owner downloads the package" step and the open item below.

### Checkpoint 4 Dec, 22:45 IST: capture, restore and honest first use built (SCR-027)

- **Owner's one-command test: passed** (install, GitHub sign-in, registration for both agents). Retrieval for project `ebrain` returned nothing.
- **Cause:** all four sign-ins (usual and test) reach one account and workspace; it held memories only under `synthetic-t4-655152` and `demo-payments (synthetic)`. Nothing was ever submitted for `ebrain`. Not a retrieval defect.
- **Agent setup restored** (about 22:15) to `%LOCALAPPDATA%\ebrain-cli` for both agents, no `EBRAIN_CLI_HOME`; `whoami` confirms both usual sign-ins. The temporary sign-ins in `%USERPROFILE%\.ebrain	ry` were ended after testing.
- Built on `task/capture-safety` from `60918a4`: agent instructions with T-11, empty-project hint, opt-in session-end capture (Claude Code), approved restore of earlier sessions, new Agent setup page, OrchidDB demonstration, `docs/onboarding.md`, `docs/scr/SCR-027-capture-and-restore.md`, limits R1–R10. No engine, database or API change.
- **Real agents with a scratch install and per-run settings (live service, synthetic data):** A chat without saving, then end: 2 evidence items, no memory. B explicit save: accepted memories, no second copy. C Codex saved a PostgreSQL 17 decision; a fresh Claude Code retrieved it with reason and evidence link. D preview, typed yes, restore: first run Claude declined to call `save_history` (wording fixed); afterwards completed, and one accepted memory on the same record the capture had made (a doubled record found and fixed). E start fresh: an earlier session reported as ended sent nothing.
- **Not verified:** Codex capture (a test that skipped Codex's hook trust was refused by the permission check; Codex capture is therefore not offered); session end from the VS Code panel; the final OrchidDB prompts with real agents; the new page on the live service; macOS.
- **Synthetic test data left in the owner's workspace** (not forgotten, because Forget permanently blocks distinctive phrases such as "PostgreSQL 17"): projects `synthetic-capture-real`, `synthetic-save-real`, `onboarding-demo-shop`, `synthetic-restore-real`, `synthetic-blog-shop`. The owner decides.
- **Release needs the owner's approval** (the 21:00 freeze has passed; no deploys after 5 Dec 06:00). Rollback target: the `60918a4` deploy, then revert the merge. After release, to update the owner's client: `& "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe" -m pip install --no-deps --force-reinstall .`

### Checkpoint 4 Dec, 23:25 IST: SCR-027 released and checked on live

- Owner: "SHIP IT", release of PR #21 as an exception to the freeze; capture stays off by default; no Forget of existing test data without approval.
- **PR #21 merged** (`a1e3eb5`); the `main` run **failed** (81 tests and the image boot: every API request 500), so nothing was deployed. Cause: `opentelemetry-api` 1.46.0, unpinned dependency of fastapi and mcp, appeared after the PR run (1.45.3). **PR #22** pins 1.45.3 (checks green, image boots), merged `2c6abae`, deployed 23:16 IST. Other transitive dependencies remain unpinned: the same can happen again.
- Live: preflight pass; `live_acceptance.py` **84/84** (median 0.29 s, 95th 0.67 s, max 0.94 s); sign-in checks 0 failed; workspace identical by id before and after (16 sessions, 14 memories, 25 graph nodes, 21 edges).
- Live package: same 30 files and contents as the source (bytes differ only by the build system's ZIP header). Fresh install of it: tools listed, `get_context`, `ask`, `get_evidence` and a dry-run `submit` passed; capture off. The client also works with `opentelemetry-api` 1.46.0.
- Live one-liner on Linux without Python, with the restore choice: reached the notice; unanswered, nothing stored.
- Client update rehearsed on a copy of the owner's install. **The owner's client is not updated yet.** Manual: `docs/testing-manual.md`.
- Not verified: the signed-in Agent setup page on live (owner, manual test 1); items listed in the 22:45 checkpoint.
- Rollback target: the `60918a4` deploy; then revert `2c6abae` and `a1e3eb5` on `main`, keeping the pin. Not rehearsed.
- Remaining: owner's tests; final smoke 5 Dec 05:00–06:00; **no deploys after 06:00**. Test data in the owner's workspace is kept until the owner decides.

### Solved by PR #19 and #20: reviewers could not set up a coding agent

The new Mesh notice sends reasoning questions to "your coding agent", but installing the E-BRAIN CLI needs a copy of the **private** repository (§8 item 6). A reviewer without access reads the notice and cannot act on it. Options to decide with the owner (none tried; each publishes code or changes access, so it needs the owner's choice): (a) add reviewers as repository collaborators; (b) publish a CLI-only package as a public download (needs packaging that leaves out server code, and a check that nothing secret is in it); (c) a small public repository holding only the CLI; (d) make this repository public (needs a history review first). **To do after the stage 2 release; if not solved, the reviewer notes must say it plainly.**

## 11. Owner actions

1. Approve the execution handoff: send the startup prompt in `docs/memory-mesh-v2.md` §11 to a new agent session.
2. Gate G0: approve or reject the visual prototype.
3. Optional: approve the real-memory list.
4. Browser check after each release (10 minutes).
3. Reset the Supabase database password if not already done (E-BRAIN does not use it).
