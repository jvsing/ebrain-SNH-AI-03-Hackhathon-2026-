# React release: master checklist and revised plan

Prepared **5 Dec 2026, 20:40 IST**. Planning only. **Status: approved by the owner on 5 Dec, including C1 to C5.** Once approved,
this replaces the 18-PR playbook in [plan.md](plan.md) section 16; the rest of that plan (authentication rules,
page specifications, Mesh specification) stays valid except where section C says otherwise.

## How to read

| Status | Meaning |
|---|---|
| **V** | Implemented, and verified **today** by automated tests on this code (local, disposable database, stand-in sign-in) |
| **L** | Also seen on the live service on an earlier date; not re-verified today |
| **U** | Implemented but not verified in the way that matters (no real service, device or person) |
| **M** | Works in Streamlit; must be rebuilt in React |
| **B** | Broken or partial |
| **X** | Future work, excluded from this release |

Priority: **P0** blocks release; **P1** required before the mentor; **P2** may follow.
Effort: **agent-hours, estimates only.** "0" means regression testing only, counted in section A9.
Code under test: `ebrain/`, `tests/`, `Dockerfile` and locks are identical to `main` `18053eb`.

**Fresh verification today** (5 Dec, evening): full suite with PostgreSQL 17 and real-browser tests **580 passed, 0 failed, 0 skipped**; `live_acceptance.py --local` **84 passed, 0 failed**; ruff check, mypy (88 files) and the API contract check pass. This verifies the code on this computer only, not the live service.

The live service runs the **older** `2c6abae`. Nothing in PR #24 has ever run live.

## React execution checkpoints

| Stage | Evidence | Still open |
|---|---|---|
| Baseline, 5 Dec | 580 pytest passed with PostgreSQL 17 and Chromium, zero failed or skipped. Local API acceptance 84/84. Ruff, format, mypy and contract passed. | Production was not contacted. |
| R1, 5 Dec | R01 and B02 verified locally. S01–S04 verified with stand-in auth. Cookie tests cover binding, return targets, expiry, refresh, CSRF and logout. Chromium verified notice and reload. The image booted in both modes at 512 MB and 0.1 CPU. | R02–R04 need the full route parity pass, S01 and S04 need real provider verification, and the PR's frontend CI is pending. |
| R2, 5 Dec | R05–R07, R15–R16 implemented. Five Chromium tests, four Vitest tests and 14 affected Streamlit tests passed locally. R1 frontend, image and secrets jobs passed. The full suite now collects 618 tests locally after correcting the duplicate test module name that failed R1 CI. | R14 will be exercised with actual records in R3. Full accessibility, performance and platform checks are pending. |
| R3, 5 Dec | R08–R14 implemented. Ten Chromium tests and ten Vitest tests passed locally, including Python form fixtures, IST history, a lost save followed by a same-key retry, and cross-tab clearing after an uncertain Forget. All R2 draft PR checks passed. | Full isolation and hostile text coverage, all legacy parity rows and live release checks are pending. |
| R4, 5 Dec | G01–G03 implemented using the existing scripts and CSS. Ten shared renderer scenarios, four real-API Mesh browser tests and twelve Vitest tests passed. Both hosts measured 59.9 median FPS at 100 and 1,000 synthetic nodes in the same Chromium session. All R3 draft PR checks passed. | G04 is included in R5 regression verification. The production Mesh and additional browser engines are pending. |
| R5, 6 Dec | Complete locally and in GitHub on `600be53`: 672 passed, 0 failed, 0 skipped; local acceptance 84/84; five GitHub checks pass. Parity map, security, accessibility, Firefox and WebKit runs, documents, mentor guide and owner manual. | Everything that needs the real services or a person: R6, gates G1 to G8 in the [owner manual](owner-release-manual.md). |

---

# A. Master checklist

## A1. Memory engine (must remain unaffected; no engine changes allowed)

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| E01 Submission: sessions, evidence, claims, exact-quote check, limits (20 evidence, 50 claims, 20,000 characters) | V, L | regression | P0 | 0 | engine and API tests pass; a wrong quote rejects only that claim |
| E02 Decisions: Accept, Replace, Modify, Coexist, Corroborate, Reject, Quarantine, Dispute | V, L (Modify and Reject: L on 3-4 Dec) | regression | P0 | 0 | each action produced by a test |
| E03 Statuses: Accepted, Proposal, Rejected, Quarantined, Disputed, Needs review, Historical, Retracted | V | regression | P0 | 0 | every status has words in the new UI |
| E04 Trust by source type; a submitter may only lower it; confidence High/Medium/Low/Unknown | V | regression | P0 | 0 | tests `declared_trust_may_only_lower`, two unverified never beat trusted |
| E05 Modality and polarity: plan, proposal, rejected option, hedged, negation | V | regression | P0 | 0 | ideas are never facts or conflicts |
| E06 Time: valid-at and known-at, out-of-order history, effective-date revision, correction, rollback episodes, temporary override, not-yet-in-effect | V, L | regression | P0 | 0 | E1-1 to E1-4, E3-4 tests pass |
| E07 Dependencies declared by agents; Needs review cascade; reconfirmation; cycles end | V, L | regression | P0 | 0 | E1-7 tests pass |
| E08 Ambiguity: missing context or same name in two teams is held until supplied | V | regression | P0 | 0 | E3-7 tests pass |
| E09 Independence: echo marker, verbatim copies, one session one root | V | regression | P0 | 0 | E2-4 tests pass |
| E10 Screening: secrets redacted or refused, prompt-injection blocked | V, L | regression | P0 | 0 | screening tests pass; patterns only, not complete protection |
| E11 Idempotency, dry run, concurrent writes under a workspace lock, deterministic replay of same inputs | V | regression | P0 | 0 | identical resubmission stored once |
| E12 Staleness: Accepted older than 180 days shows Needs review | V | regression | P1 | 0 | E2-5 test |
| E13 Forget: preview, confirm with revision, purge, refuse resubmission, dependents re-evaluated | V, L | regression | P0 | 0 | forget tests pass; content gone from every read |
| E14 Keyword retrieval with context choices (project, scope), evidence snapshots with supporting, opposing, missing | V, L | regression | P0 | 0 | "needs context" answered per choice |

## A2. Documented edge cases

| Case | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| E1-1 supersession; E1-2 out-of-order history; E1-3 retroactive date; E1-4 rollback | V | regression; show one in the UI walkthrough | P0 | 0 | named engine tests pass |
| E1-5 partial migration | B (partial): facts coexist per worker; no "migrating" parent summary | none; keep documented | P2 | 0 | scopes answer separately |
| E1-6 paraphrase and corroboration | V; aliases only when declared; confidence is a word, not 0.97 | none | P0 | 0 | one memory, two sources |
| E1-7 transitive cascade | V for declared dependencies only | none | P0 | 0 | three levels flagged |
| E2-1 weak vs official; E2-2 weak first; E2-3 equal dispute; E2-4 echo chain | V, L (E2-1, E2-3) | regression | P0 | 0 | named tests pass |
| E2-5 stale evidence | V as a 180-day flag; no half-life | none | P1 | 0 | flag at query time, nothing written |
| E2-6 retraction restores surviving support | B (partial): works through a trusted correction or Forget; no retraction operation | none; keep documented | P1 | 0 | both runs tested through those paths |
| E2-7 prompt injection | V, pattern based | regression | P0 | 0 | blocked, never accepted |
| E3-1 project preferences; E3-2 refinement; E3-3 employer change; E3-4 override; E3-7 ambiguity | V | regression | P0 | 0 | named tests pass |
| E3-5 negation vs forget | V | regression | P0 | 0 | both runs |
| E3-6 privacy across surfaces | B (partial): two-user personal isolation only; roles, restricted audiences do not exist | isolation tests on every React path | P0 | in A5 | no foreign content, counts or errors |
| Final Boss (five actors, organization, restricted memory) | X as written; parts covered above | none | P2 | 0 | not claimed |
| W-1 self-healing after retraction | B (partial): via correction | none | P2 | 0 | not claimed beyond E2-6 |
| W-2 what-if trust | X | none | | | not offered |
| W-3 surgical forget | V | regression | P0 | 0 | as E13; backups not covered |
| Replay of events as a tool | X | none | | | not offered |

## A3. HTTP API, installer, MCP, command line (must remain unaffected)

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| B01 19 operations of the contract; bearer sign-in; problem responses; body limits | V, L | no behaviour change; add only session operations | P0 | 0 | contract tests; existing schemas byte-compatible |
| B02 Security headers, no API schema exposed, no access log, sign-in codes never logged | V, L | keep; add CSP on React pages | P0 | 0.5 | header tests |
| B03 `/connect.ps1`, `/connect.sh`, `/download/<wheel>` | V, L | keep at same addresses | P0 | 0 | installer and package tests; scripts name only this service |
| B04 Database: 16 tables, forced row security, restricted role, baseline 0002 | V, L | **no schema change** (see C) | P0 | 0 | database tests |
| B05 CLI: connect, login, logout, whoami, setup, mcp | V; L for login and whoami | regression | P0 | 0 | CLI tests; real run in A8 |
| B06 MCP tools get_context, ask, get_evidence, submit, restore_history, save_history | V; L for the first four | regression | P0 | 0 | MCP tests list six; real agents in A8 |
| B07 Session capture (Claude Code only, opt-in, off) | V with synthetic files; L headless once | regression; real check | P1 | in A8 | off by default; capture stored as evidence only |
| B08 History restore (Claude Code and Codex files, typed approval) | V synthetic; U on the mentor's machine type | regression; real check | P1 | in A8 | nothing sent without "yes" |
| B09 Credential storage (Windows encryption, refresh once, safe folders) | V | regression | P0 | 0 | session tests |
| B10 Synthetic demo dataset | V, L | regression | P1 | 0 | loads once; labelled |

## A4. Website: everything that must exist in React

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| R01 App foundation, served by the same service, rollback switch, Docker, CI | M (nothing exists) | build | P0 | 2 | image serves React; Streamlit mountable by switch |
| R02 Sign-in screen: notice text, GitHub button, three error messages, system status, record link kept | V (Streamlit), L; M | build | P0 | 0.5 | all outcomes of `test_signin.py` reproduced |
| R03 Notice acknowledgment gate | V, L; M | build | P0 | 0.5 | nothing private before acknowledgment |
| R04 "Session cannot be confirmed" gate; refused session clears everything; check again; sign out | V, L; M | build | P0 | 0.5 | matches the 15 sign-in page tests |
| R05 Shell: Home, Mesh, Activity, Connect; footer; account menu; light and dark; loading, empty, error states | V (old menu); M | build | P0 | 1.5 | keyboard usable; failed read never shown as empty |
| R06 Home: Knowledge Map panel, locked Add and Ask cards with prompts, recent memories and sessions, conflict count, workspace tools, demo loader | V; M (PR #24 version U live) | build | P0 | 1 | no write on open; demo needs consent |
| R07 Connect: start fresh or restore with periods, one command per system, download, installer answers, capture commands, check prompts, "what E-BRAIN has received", folded help, disconnect | V; M | build | P0 | 1.5 | commands identical to today's; claims only what arrived |
| R08 Sources list and session detail, with trust, injection flag, redaction count | V, L; M | build | P0 | 0.75 | every field of `sources.py` |
| R09 Conflicts: both sides, evidence, no winner button, "Add evidence about this" | V, L; M | build | P0 | 0.5 | no pick-winner control |
| R10 History: search, project, status, both clocks (IST), reset, versions | V, L; M | build | P0 | 0.75 | past never labelled current |
| R11 Evidence: paste link or ID, memory record, answer snapshot, relations, versions, identical "Unavailable" | V, L; M | build | P0 | 1 | foreign, unknown, forgotten look the same |
| R12 Forget dialog on session, evidence, memory | V, L; M | build | P0 | 0.75 | one confirm per preview; unknown outcome never called done |
| R13 Contextual Add Memory form (all fields, preview, save once, receipt) | V, L; M | build | P0 | 1.25 | same payload as today; resend reuses key |
| R14 Record links `/?memory=` and `/?snapshot=`, through sign-in and notice | V, L; M | build | P0 | 0.5 | agent links open the record after sign-in |
| R15 Coming soon page | V; B (lists automatic capture as unbuilt) | port and correct | P2 | 0.25 | no controls; accurate |
| R16 Plain compatibility statement (Windows tested; macOS unverified; Linux partial; no phones) | M (new text, required honesty) | write | P1 | 0.25 | nothing untested called tested |
| R17 Ask Memory page | exists hidden; locked | **not rebuilt** | | 0 | Home explains asking through an agent |
| R18 Stored text always inert; same-origin links only | V; M | enforce and test | P0 | 0.5 | hostile-text tests on every React page |

## A5. Authentication, authorization, isolation

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| S01 GitHub sign-in with PKCE bound to the browser; one verified GitHub identity only | V, L | reuse for React | P0 | in S02 | existing auth tests |
| S02 React session: HttpOnly cookie, server-held tokens, CSRF, refresh | M (Streamlit holds the token in memory) | build, **in memory** (see C1) | P0 | 2.5 | reload keeps sign-in; no token reachable by script; CSRF tests |
| S03 Live check on every request; ban, deletion, ineligible refused | V, L | keep for the cookie path | P0 | in S02 | refused session ends and clears |
| S04 Sign out; unconfirmed sign-out said plainly | V, L | port | P0 | 0.25 | old session refused (401) |
| S05 User isolation on every read, search, graph, forget | V, L (two accounts, 4 Dec) | re-test through React; re-run two accounts live | P0 | 0.75 | user B sees nothing of A |
| S06 Database row security | V, L | none | P0 | 0 | database tests |
| S07 Unban revives old sessions; deleting an account keeps data | B (known, documented) | none in this release | P2 | 0 | stated in known limitations |
| S08 Rate limiting | X (none) | none | P2 | 0 | stated |

## A6. Memory Mesh

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| G01 3D renderer, source clusters, Shared centre, four levels, Focus, evidence view, auto-rotate, zoom, reset, key, status shapes | V (browser tests), L (4 Dec) | reuse unchanged in a React wrapper | P0 | 1.5 | the 11 browser scenarios pass on React |
| G02 Find with context choices, answers, quotes, snapshot link, history, Forget clearing | V, L | move the page logic to React | P0 | 1.5 | the 21 find behaviours reproduced; real-API browser tests pass |
| G03 Synthetic and truncated notices, revision line, refresh, record list without canvas, empty state | V; M | build | P1 | 0.5 | same wording |
| G04 Truth against stored records | V | keep | P0 | 0 | `test_mesh_truth.py` |
| G05 2D Knowledge Map | X, locked | none | | | stays disabled |
| G06 Panel restyle | M in the old plan | **postpone** (see C) | P2 | 0 | |

## A7. Merged but never deployed (PR #24)

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| D01 Guided Agent Setup, locked cards, grouped menu, loading bar, theme fixes | V, U live | becomes the specification React copies; optional early deploy | P1 | 0.25 | owner live look if deployed |
| D02 MCP server moved to `ebrain/mcp/`; new client package | V, U live; installed clients keep working | verify live install and update | P0 | in A8 | fresh install from live lists six tools |
| D03 Hashed dependency locks; image from lock | V (local image), U on Render | first deploy proves it | P0 | in A9 | Render build succeeds |
| D04 Demonstrations A and B | V engine; U with live agents | rehearse | P1 | owner 0.5 | all YES |

## A8. Real-world use: agents, installation, mentor

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| M01 Owner's Claude Code connection | **B**: session file "Access is denied" | owner: logout and login in a normal window | P0 | owner 0.1 | `whoami` and one tool call work |
| M02 One-command install **and browser sign-in by a second person** | **U: never done end to end** | rehearse with a second GitHub account in a separate Windows account, on the release build | P0 | owner 0.75 | new account saves and recalls without the owner's files |
| M03 Claude Code ↔ Codex continuity | L (4 Dec), U on this build | re-run both directions | P0 | 0.5 + owner 0.25 | value, history and evidence cross agents |
| M04 Interactive editor panels | U partly | owner uses them in rehearsal | P1 | in M02 | works or documented |
| M05 Mentor on macOS or Linux | **U** (macOS never; Linux only up to the notice) | ask the mentor's system; if not Windows, test or warn | P0 | unknown | stated honestly before they start |
| M06 Mentor has Claude Code or Codex with their own plan, a GitHub account with a verified e-mail | U | ask | P0 | | no cost to this project |
| M07 Capture and restore on a real machine | U for the VS Code panel and Codex hook | check capture status and one restore | P1 | owner 0.25 | off by default; restore only on "yes" |
| M08 Cold start about a minute; pilot ends 26 Dec, data deleted 9 Jan | measured about 23 s | tell the mentor | P1 | 0 | in mentor note |
| M09 Mentor guide (one page: sign in, connect, save, recall, conflict, evidence, Mesh) | B (reviewer notes describe the old pages) | write | P1 | 0.75 | a stranger can follow it |

## A9. Testing, release, rollback

| Task | Current status | Required work | Priority | Effort | Acceptance criteria |
|---|---|---|---|---|---|
| T01 Existing suite, local acceptance, lint, types, contract | V today | keep green | P0 | 0.5 | no failure, skips explained |
| T02 React unit and browser tests on the built app with real API and database | M | build; every Streamlit page and sign-in test gets a named counterpart | P0 | 3 | counterpart table complete; zero skips |
| T03 Security tests: cookie, CSRF, hostile text, isolation, Forget, no token in logs | M | build | P0 | 1 | all pass |
| T04 Clean-clone run, image at 512 MB / 0.1 CPU, secret scan | V today's code except clean clone (last 5 Dec afternoon) | repeat on release candidate | P0 | 0.75 | all pass |
| T05 Staging | none exists | local image with stand-in sign-in, then React at `/new` on production beside Streamlit (see C2) | P0 | 0.25 + owner 0.5 | real sign-in works at `/new` |
| T06 Production deploy | needs approval | merge, preflight, verify | P0 | 0.5 | health, ready, sign-in, headers |
| T07 Cutover and rollback rehearsal | **never rehearsed** | switch to React, switch back, switch forward; time it | P0 | 0.25 + owner 0.25 | both directions work |
| T08 Live acceptance with synthetic data (`live_acceptance.py`) | L 84/84 on `2c6abae` | re-run after deploy, with approval | P0 | 0.25 | 84 of 84 |
| T09 Evidence file of the release (counts, commit, screenshots, who checked what) | M | write | P1 | 0.5 | nothing claimed without proof |
| T10 README, PROGRESS, known limitations, rollback notes | partly | update | P1 | 0.5 | match the release |
| T11 Supabase database password reset | U (not confirmed) | owner confirms | P1 | owner | recorded |

## A10. Excluded from this release (X)

Organizations (design kept, not touched) and code preparation for them; persistent sign-in across server restarts
and the sessions table; the unban fix; account deletion; unlocking Add and Ask; Ask page; Mesh restyle; 2D map;
performance project (pooling, new overview calls) unless a measured regression appears; phones and tablets;
terminal-free setup; web capture switch; Codex capture; vector search; remote and web-assistant connectors; Google
sign-in; background AI; repository import; export; rate limiting.

---

# B. The 18 PRs against the narrower goal

| Old PR | Verdict | New home |
|---|---|---|
| 01 Foundation | Keep, simplified | **R1** |
| 02 Design system | Simplify to what pages need | R2 |
| 03 Sessions table | **Postpone** | — |
| 04 Sign-in and sessions | Keep, in memory | **R1** |
| 05 Unban fix | **Postpone** | — |
| 06 Performance | **Postpone**; keep parallel requests and lazy loading | R2 |
| 07 Shell and navigation | Combine | R2 |
| 08 Activity and records | Combine | **R3** |
| 09 Home | Combine | R2 |
| 10 Locked cards, add form | Combine | R2 (cards), R3 (form) |
| 11–14 Connect, install, restore, capture | Combine into one page | R2 |
| 15 Mesh | Keep; **drop the restyle** | **R4** |
| 16 Organization seams | **Remove** | — |
| 17 Compatibility | Shrink to honest text | R5 |
| 18 Integrated test and release | Keep | **R5, R6** |

## Revised plan: six steps

| Step | Content | Depends on | Agent-hours (estimate) |
|---|---|---|---|
| **R1** | Foundation, serving, switch, Docker, CI; cookie sign-in, CSRF, gates | — | 5.5 |
| **R2** | Shell, Home, Connect, Coming soon, record links | R1 | 4.5 |
| **R3** | Sources, Conflicts, History, Evidence, Forget, Add | R1 | 5 |
| **R4** | Mesh in React | R1 | 3.5 |
| **R5** | Parity and security tests, clean-clone and image run, docs, mentor guide | R2–R4 | 5.5 |
| **R6** | Release: deploy `/new`, owner and second-person checks, fixes, cutover, rollback rehearsal | R5, approval | 3 + fixes; owner 2–2.5 |
| | **Total** | | **about 27 agent-hours plus fixes; owner about 3 hours** |

R2, R3 and R4 can run in parallel after R1 if separate agent sessions are available at no extra cost. Parallel
agents shorten the clock, not the total, and add merge work.

## Can it be done by tomorrow morning?

About 12 hours remain until 09:00 IST on 6 December. **A complete, verified React release by then is not
realistic.** These figures are estimates; no React page has been built yet to calibrate them.

| By | One agent | Three parallel agents after R1 |
|---|---|---|
| 6 Dec 09:00 | R1, R2 and part of R3, locally | R1–R4 largely built, locally; **not** verified or deployed |
| 6 Dec evening | R3, R4 | R5 done; `/new` deployable with approval |
| 7 Dec | R5, R6: realistic mentor release | R6: cutover and mentor, possibly late 6 Dec |

**Recommended target: mentor-ready on 7 December**, with cutover only after every P0 passes. If the mentor must
have a link tomorrow morning, the only safe option is deploying PR #24 (Streamlit) as a stopgap. That does **not**
meet your definition of done and should be said so.

## Blockers

| # | Blocker | Needs |
|---|---|---|
| 1 | Approval of this checklist and of the changes in C | owner |
| 2 | Each production deploy, and the switch to React | owner approval |
| 3 | Real GitHub sign-in can only be checked by a person (never automated) | owner |
| 4 | Second-person onboarding has never been done | second GitHub account and a separate Windows account or computer |
| 5 | Claude Code sign-in broken | owner |
| 6 | Mentor's operating system and agent unknown | owner asks |
| 7 | Agent usage limits may stop long runs (seen on 3 Dec) | checkpoints after every step |

---

# C. Changes to earlier approved decisions (need your yes)

| # | Proposal | Replaces | What you give up | Why |
|---|---|---|---|---|
| C1 | Keep web sessions in server memory behind an HttpOnly cookie (7 days, 24 hours idle). **No new database table, no SQL on production** | D-11 partly, D-12, D-13 | You sign in again after the server restarts or sleeps (it sleeps after 15 idle minutes, so this will be common). The unban fix waits | Removes about 5 hours, a production database change and the staging project; still better than today, where a reload signs you out |
| C2 | Staging = local image, then React at `/new` on the production service while Streamlit stays at `/` | E-14 | Real sign-in is first tested on the production service | Zero cost, no second Supabase project or OAuth app |
| C3 | Reuse the Mesh as it is; restyle later | D-15 (restyle) | Mesh panels look slightly different from the new pages | Protects the approved visuals; saves time |
| C4 | Postpone the performance work | D-17 work items | Pages are no faster on the server side | Not needed for parity; hosting stays free either way |
| C5 | Suspend organizations entirely, including code preparation | D-14 | Nothing now | Your instruction |

**If you want C1 refused** (stay signed in across sleep): add about 4–5 agent-hours, one SQL run on production by
you, and test it at `/new`. Realistic release then moves toward 7 December evening.

**Definition-of-done note.** "Create an account" means signing in with GitHub for the first time; there is no other
registration. "Rollback verified" means the switch back to Streamlit and forward again, performed once on
production. Streamlit stays in the image only as that fallback.
