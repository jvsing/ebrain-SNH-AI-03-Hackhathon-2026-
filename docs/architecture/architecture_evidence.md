# E-BRAIN architecture slide — evidence and handoff notes

Supporting inventory for `ebrain_architecture.pptx` (one slide, HLD top 40% / LLD bottom 60%).
This file is **not** a presentation slide and does not change product code.

> **A dated snapshot.** Written on 5 Dec 2026 against `da00e9b`, before the repository was restructured. Line
> numbers and the page and tool counts are of that commit. Since then: Add Memory and Ask Memory are locked in the
> menu, the MCP server lives in `ebrain/mcp/`, it has six tools, and retrieval is keyword matching in the engine
> (not PostgreSQL full-text search). Where this file and `01`–`05` differ, the latter are corrected.

## 1. Inspection metadata and method

| Item | Value |
|---|---|
| Inspection date | 5 Dec 2026 |
| Repository | `ebrain` (this repository) |
| Branch / HEAD inspected | `website-frontend-renewal` / `da00e9b` (4 Dec, five web-design commits after the deploy) |
| Deployed build used as verification reference | `main` / `60918a4` (PR #20, deployed 4 Dec 18:06 IST, per `docs/archive/progress-history.md` §7 and §11) |
| Method | C4 Level 2 (HLD) + coordinated component-level groups (LLD); status classes and colour rules from the brief |
| Status colour rule | HLD: black = verified working, grey = other target scope, dashed = planned. LLD: yellow = verified working, white = other target scope, dashed = planned |
| What was actually run in this session | Local read-only repository audit; `python -m pytest tests/engine -q` (exit 0); one-slide PPTX generated and exported to PNG with PowerPoint for visual inspection. **No live calls, no new external integration checks, no production data touched.** |
| Source of "verified working" claims | Owner-run live and local checks recorded in `docs/archive/progress-history.md` §5, `docs/reviewer-notes.md` §"What was checked", `docs/evidence/t4-agent-continuity.md`, plus the local engine run above. These are repository evidence, not checks re-run in this session. |

## 2. Evidence inventory — HLD containers

| ID | Element | Status on slide | Evidence | Limitations / boundary |
|---|---|---|---|---|
| H1 | Developer / Reviewer | VERIFIED WORKING | GitHub sign-in, notice, browser-bound PKCE, live session recheck: `docs/archive/progress-history.md` §5 A/B/C and sign-in checks; `ebrain/auth/supabase.py:59-145`, `ebrain/auth/browser.py:71-157` | Flow expiry not re-run on the current build; reviewer e-mail confirmation not observed |
| H2 | Claude Code / Codex agents | VERIFIED WORKING | Real bidirectional continuity, headless CLI sessions: `docs/archive/progress-history.md` §5 T4; `docs/evidence/t4-agent-continuity.md`; `ebrain/mcp/server.py:133-204` | Interactive agent panels not tried; `ask` tool takes no scope |
| H3 | Claude Web / ChatGPT Web connectors | PLANNED (dashed) | `docs/archive/02-architecture.md:454`; `docs/archive/progress-history.md` §8 item 12; no connector adapter in `ebrain/**` | No implemented integration |
| H4 | Website (Streamlit, 10 pages, 3D Mesh) | VERIFIED WORKING | `ebrain/web/ui/shell.py:27-45` registers 10 pages; `docs/archive/progress-history.md` §5 T3 items 5–9 and Mesh V2 gates G1/G2; owner browser checks | Web-renewal branch commits (`97e524c`…`da00e9b`) are **not deployed**; signed-in stage-2 view not independently re-checked |
| H5 | CLI + stdio MCP bridge | VERIFIED WORKING | `ebrain/cli/main.py:16-37`, `ebrain/mcp/server.py:133-204`; T4 real install, logins and four tools; one-command connect PR #20 | First sign-in by a second person and macOS not verified; no GitHub Releases package (web-served wheel instead) |
| H6 | FastAPI backend (API + scoped access) | VERIFIED WORKING | `ebrain/api/app.py:96-270`, `ebrain/api/service.py:117-363`; `ebrain/db/access.py:65-150`; 84/84 live acceptance calls | No rate limiting; BYOK worker and remote MCP endpoint absent |
| H7 | Memory engine (rules, events, retrieval) | VERIFIED WORKING | `ebrain/engine/engine.py:16-46` and engine modules; 72-test engine suite passed locally this session; five resolution actions, dispute/quarantine, temporal history, self-healing in `docs/archive/progress-history.md` §5 T3 | Text-only value comparison, echo rule needs flag/40 chars, dependencies only when declared (`docs/known-limitations.md` M1–M4); replay harness is stretch work, not shipped |
| H8 | GitHub OAuth | VERIFIED WORKING | `ebrain/auth/supabase.py:24,74-99`; live sign-in A/B/C in `docs/archive/progress-history.md` §5 | Only GitHub provider is enabled |
| H9 | Supabase Auth + Postgres | VERIFIED WORKING | `ebrain/db/migrations/versions/0002_mvp_memory.py` (16 tables, RLS forced), `ebrain/db/access.py`; baseline `0002` read back on live | Free-plan backup retention and restore unverified |
| H10 | Render public HTTPS host | VERIFIED WORKING | `render.yaml`, `Dockerfile`, `docs/archive/progress-history.md` §7; public URL and preflight checks | Cold-start time and rollback rehearsal not verified |
| H11 | Google OAuth · BYOK LLM | PLANNED (dashed) | Google deferred in `docs/archive/scr/SCR-024-deadline-mvp.md:14`; BYOK in SCR-008; no adapters in code | Documented future scope only |
| H12 | E-BRAIN modular monolith boundary | Baseline (grey) | `docs/archive/02-architecture.md` §2; one ASGI process `ebrain/server.py:54-62` | Group boundary does not imply every child is verified; children carry their own status |

## 3. Evidence inventory — LLD component groups

| Group | Component (shown on slide) | Status | Evidence |
|---|---|---|---|
| Website | 10 pages · Home | VERIFIED | `ebrain/web/ui/shell.py:27-45`; `web/ui/home.py`; live walkthrough T3 |
| Website | Ask Memory + scope choice | VERIFIED | `ebrain/api/app.py` `ask`; B9 fix and six scope checks, `docs/archive/progress-history.md` §5 B9 |
| Website | Evidence view · record links | VERIFIED | `ebrain/api/service.py:250,285-306`; signed-out link + sign-in return verified in T3/T5 |
| Website | 3D Mesh: levels · Focus · Find | VERIFIED | `ebrain/web/ui/mesh_page.py`, `web/mesh/{component,panels}.py`; gates G0–G2 and owner browser checks; speed stutter accepted (V3) |
| Website | Coming soon · 2D map | PLANNED | `ebrain/web/ui/coming_soon.py:159-165`; text-only page is deliberately not an implementation |
| CLI + bridge | One-command install · wheel | VERIFIED | `ebrain/cli/connect.py`, `web/installer.py:95-117`, `web/cli_package.py`; PR #20 live checks |
| CLI + bridge | Device-code login | VERIFIED | `ebrain/cli/account.py`; T4 sign-ins confirmed with `whoami` |
| CLI + bridge | stdio MCP bridge | VERIFIED | `ebrain/mcp/server.py:133-204`, stdio only (`:204`) |
| CLI + bridge | 4 tools: get_context · ask · get_evidence · submit | VERIFIED | `ebrain/mcp/server.py:138,149,163,171`; T4 real save/recall round trips |
| CLI + bridge | Agent skills · instructions | VERIFIED | `ebrain/cli/instructions.py`; both agents registered and used in T4 |
| FastAPI backend | Routes · auth · service | VERIFIED | `ebrain/api/app.py:96-270`, `service.py:117-363`; 401/403 checks in T5 |
| FastAPI backend | Scoped data-access layer | VERIFIED | `ebrain/db/access.py:65-150`; 26/26 isolation checks in T5 B1 |
| FastAPI backend | Screen: injection · secret · quote | VERIFIED | `ebrain/engine/screening.py:75-99`, `engine/submit.py:475-489`; live screening checks in T3 |
| FastAPI backend | Evidence snapshots · pack | VERIFIED | `ebrain/api/service.py:198-209,285-306`, `db/store.py:389`; snapshot and context-pack checks in T3 |
| FastAPI backend | BYOK worker · remote MCP | PLANNED | SCR-008, SCR-024; no code in `ebrain/**`; bridge is stdio-only |
| Memory engine | submit() → ChangeSet (dry run) | VERIFIED | `ebrain/engine/engine.py:19-29`, `submit.py:467-612`; local engine suite passed |
| Memory engine | rules mvp-1 · trust · confidence | VERIFIED | `ebrain/engine/rules.py:12-106`; rule set stamped, replay-safe explanation sentences |
| Memory engine | intervals · valid / known clocks | VERIFIED | `ebrain/engine/intervals.py:1-48`; history at 1 Jun 2026 checked in T3 |
| Memory engine | events · derived projections | VERIFIED | `ebrain/engine/commit.py:195-323`, `db/store.py:240-284`; **no stored projection table** — projections are computed by `engine/query.py:27-118` |
| Memory engine | query · history · forget | VERIFIED | `engine/query.py`, `engine/forget.py:42-278`; Forget of evidence/session/memory and re-submission refusal in T3 |
| Stores / platform | Supabase Postgres + RLS + FTS · Auth · Render HTTPS · GitHub OAuth/CI | VERIFIED | `0002_mvp_memory.py` (RLS forced, `claim.search` tsvector + GIN `claim_search`), `db/access.py`, `render.yaml`, GitHub checks per `docs/archive/progress-history.md` |
| Future scope (named group) | Vault · pgvector · Google · BYOK/BYOI · LangGraph · remote MCP · web connectors · org grants · 2D map · rate limits · GitHub Releases · replay · retention | PLANNED | `docs/archive/02-architecture.md` §2/§4/§10, SCR-008/009/024, `coming_soon.py`; absent from code/dependencies or explicitly not built |

## 4. Verified relationships drawn on the slide

| Interaction | Evidence | Scope |
|---|---|---|
| Developer → Website (sign in / use) | Live sign-in and page walkthrough, `docs/archive/progress-history.md` §5 | Owner + designated second account |
| Agent ↔ CLI bridge (MCP tools) | T4 real `claude` and `codex` sessions, transcripts in `docs/evidence/` | Headless command-line sessions; four tools |
| Website → API (HTTPS session) | Web client `ebrain/web/client.py:99-236`; 84/84 live acceptance calls | Session-token requests |
| CLI → API (HTTPS scoped credential) | `ebrain/cli/remote.py`; T4/T5 bridge calls | Registered connections, revocation checked |
| API → Supabase (SQL, RLS context) | `db/access.py`, `db/store.py`; baseline `0002` and isolation checks | Restricted `ebrain_app` role, no RLS bypass |
| GitHub OAuth → API (verification) | `auth/supabase.py`, live sign-in checks | GitHub only |
| Planned connectors / BYOK / Google arrows | SCR-024 / SCR-008; no implementation | Dashed, not claimed working |

## 5. Discrepancies recorded rather than resolved silently

1. **Page count.** `docs/archive/02-architecture.md` describes 13 MVP 1 pages plus P09; `ebrain/web/ui/shell.py:27-45` registers **10** pages. The slide uses the implemented count (10).
2. **Orchestration.** The architecture names a LangGraph memory-intelligence engine; `requirements.txt` has no LangGraph and the implemented orchestrator is `ebrain/api/service.py` calling a pure `Engine` library. Slide shows the real design and lists LangGraph under planned scope.
3. **BYOK / embeddings / Vault / pgvector.** Architecture §4/§7 and SCR-008/009 describe them; no adapter, key store or vector column exists. FTS is implemented, semantic ranking is not. Slide keeps them dashed/planned.
4. **Replay.** The architecture describes event-log replay and a replay harness; `docs/known-limitations.md` and `docs/archive/progress-history.md` list the replay harness as stretch work not started. Slide shows events and derived projections as working, replay as planned.
5. **CLI packaging.** Architecture/PRD mention GitHub Releases; the shipped path is a web-served CLI-only wheel plus one-command scripts. Slide shows the shipped path and marks GitHub Releases planned.
6. **Branch state.** The inspected branch is five web-design commits ahead of the deployed build. Those commits carry `[skip render]`; the slide's verification metadata names both commits and does not attribute the new web design to the live checks.
7. **Agent panels.** T4 used headless command-line agents; the interactive panels were not tried. No slide claim depends on them.
8. **Owner examples.** Google sign-in is correctly baseline/planned (GitHub only is enabled). MCP connectivity and harness are shown as working only for the verified stdio bridge + four tools, not for remote MCP.

## 6. Grouping, omissions and blockers

- LLD is a **coordinated set of component-level groups**, not one canonical C4 Level 3 diagram; this is stated in the slide subtitle.
- Utility modules (`normalize.py`, `identity.py`, `exclusions.py`, `errors.py`, `ids.py`, `notice.py`, `demo.py`, `loading.py`) are intentionally aggregated into their owning component row rather than drawn individually. No DB column, class or function listing is included.
- The bottom "Future scope" box aggregates 13 planned capabilities into one named group to keep ≥9 pt text; each item is individually listed in §3 and §5 of this file.
- Not verified and therefore not highlighted: rollback rehearsal, cold-start timing, Mesh server memory, signed-in stage-2 web view by an independent reviewer, complete one-command sign-in by a second person, macOS, non-Chromium browsers, phones, screen readers, automated retention deletion, replay at cutoff.
- Known security/retention limitations F1/F2 (`docs/known-limitations.md`) and memory-rule limits M1–M4 and Mesh V1–V7 are outside the diagram's status colours; they are limitations of working components, not separate components.

## 7. Deliverables and checks

| File | Check |
|---|---|
| `docs/architecture/ebrain_architecture.pptx` | Exactly one slide; 16:9 (12192000 × 6858000 EMU); white y=0–3.0 in, black y=3.0–7.5 in; editable native shapes and connectors |
| `docs/architecture/ebrain_architecture_preview.png` | Exported from the PPTX via PowerPoint at 1920 × 1080 and visually inspected; no clipping or overlap found after correction |
| `docs/architecture/build_architecture_slide.py` | Reproducible generator; no product code modified |
| `docs/architecture/architecture_evidence.md` | This inventory |

Verification environment: repository audit on 5 Dec 2026; deployed reference `60918a4` (4 Dec, owner-run live checks); local engine suite re-run in this session; PNG rendered with PowerPoint COM. No external services were contacted and no credentials were used by this task.

## 8. Hackathon-review reconciliation (second revision)

The strict review asked for 15 changes. All were reconciled against the repository before being drawn; none changed product code.

| Review requirement | What changed on the slide / where it is documented | Repository basis |
|---|---|---|
| Correct C4 abstraction levels | Memory engine is an **in-process component inside the FastAPI container** on the HLD, never a container of its own | `ebrain/engine/engine.py:16-46`; no service boundary or separate deployment |
| Correct system/deployment boundaries | Render is a **deployment boundary** inside the E-BRAIN system; the CLI and agent harness sit on the user's machine | `render.yaml`, `Dockerfile`, `ebrain/server.py:54-62`; `docs/archive/02-architecture.md` trust boundaries |
| Separate authentication from storage | GitHub, Supabase Auth and Supabase Postgres are three distinct external systems with distinct arrows | `ebrain/auth/supabase.py`, `ebrain/db/access.py`, `0002_mvp_memory.py` |
| CLI bridge → FastAPI, not engine | The labelled scoped-credential arrow terminates at the FastAPI container | `ebrain/cli/remote.py`, `ebrain/api/app.py` |
| Unambiguous GitHub OAuth flow | GitHub → Supabase Auth (`OAuth PKCE`) → FastAPI (`JWT`); interfaces named in the legend | `ebrain/auth/browser.py:34-35,80-81`, `ebrain/auth/supabase.py` |
| Website as functional modules | Website box is "Ask · Evidence · Mesh" with 2D map planned separately | `ebrain/web/ui/shell.py:27-45`, `coming_soon.py:159-165` |
| Planned items connected to their owners | 2D map → Website; BYOK/Google → auth/execution; pgvector → data layer; replay harness → engine; web connectors → agent context; remote MCP → FastAPI | `docs/archive/02-architecture.md` §10, SCR-008/009/024 |
| Labelled relationships | Each HLD arrow carries an action/protocol in the legend or inline; LLD shows WRITE/READ/SECURITY rows | `architecture_evidence.md` §4 |
| Developer vs Reviewer | Two distinct role boxes with different stated access | `docs/archive/00-brief.md` §"Problem & persona"; `docs/archive/02-architecture.md` §1 |
| Memory engine as hero | Left half of the LLD: conventional-vs-E-BRAIN comparison, five operations, self-healing, proof trail, in-process path | `ebrain/engine/{rules,submit,intervals,commit,query,forget}.py` |
| Complete write/read flows | Two explicit rows in the LLD and full sequence diagrams in `04-runtime-sequences.md` | `ebrain/api/service.py:117-363`, `ebrain/engine/*` |
| Logical data model | Tenant → Evidence → Claim version → Decision history, with valid/known time and FTS/pgvector note | 16 physical tables in `0002_mvp_memory.py` |
| Temporal reasoning and provenance | Valid time vs known time called out; evidence excerpts, reason codes and event replay in the hero | `ebrain/engine/intervals.py`, `rules.py`, `forget.py` |
| Security and privacy layers | One security row: identity → credential → screening → tenant scope → RLS → consent/audit/Forget | T5 isolation checks, `docs/known-limitations.md` F1/F2 |
| Failure handling and recovery | Fail-safe footer: idempotency, atomic commits, no partial success, RLS denial, FTS fallback, replay reconciliation | `docs/archive/progress-history.md` §9 failure table, `ebrain/api/service.py` |
| Retrieval strategy / scale | FTS baseline, bounded context, 1K Mesh cap; pgvector and 1K/10K/100K benchmarks explicitly unmeasured | `0002_mvp_memory.py:127-128,250`, known-limitations V1/V2 |
| Technology justification | HLD subtitle gives one-line rationale per technology; full trade-off table in `01-master-architecture.md` | ADR-001/002/003/004, `docs/archive/02-architecture.md` §2/§7 |
| Measured results | Live 84/84, isolation 26/26, local 511, P95 0.28 s, cross-agent PASS — labelled as measured, not targets | `docs/archive/progress-history.md` §5/§11, `docs/evidence/t4-agent-continuity.md` |
| Verified vs planned | Unchanged status convention; planned items now dashed and co-located | Original inventory §2–§5 |
| Visual hierarchy | Engine ≈ half the LLD; page counts and install details reduced to interface lines; no shadows | Review requirement; slide geometry re-rendered and inspected |

### Owner-specific additions

- **BYOI over purchased inference:** the HLD states that the user's own coding agents maintain memory through a local MCP bridge and E-BRAIN buys no memory API key; BYOK remains planned. The LLD repeats "no inference purchased by E-BRAIN" in the engine's in-process path. Evidence: `ebrain/mcp/server.py:133-204`, `docs/evidence/t4-agent-continuity.md`, SCR-008.
- **"Harness" appears twice:** "Claude Code / Codex agent harness" (HLD actor) and "replay harness planned" (LLD proof row). Both are accurate: the agent harness was exercised headlessly in T4; the replay harness is explicitly stretch work in `docs/archive/progress-history.md` §10.

### Supporting documentation added

`01-master-architecture.md` (C4 decisions, stack trade-offs, BYOI statement), `02-memory-intelligence.md` (five operations, temporal reasoning, self-healing, provenance), `03-data-architecture.md` (logical model, clocks, FTS, Forget trade-off), `04-runtime-sequences.md` (write/read sequences, failure behaviour), `05-deployment-security.md` (deployment boundary, security layers, measured validation, planned-item owners). These are notes, not extra slides; the PPTX remains exactly one slide.

### Still unresolved after revision

Live checks were not re-run in this session; rollback, cold-start timing, Mesh server memory, second-person one-command sign-in, macOS/non-Chromium/mobile/screen readers, 1K/10K/100K retrieval benchmarks, monthly cost, retention deletion and the replay harness remain unverified or unbuilt. The slide reports 4 Dec results with the deployed commit and does not imply that the inspected `website-frontend-renewal` web commits were deployed.

## 9. Final review reconciliation (8.5 → 10 target)

| Remaining deduction | Change made | Repository basis / honesty note |
|---|---|---|
| Decision mechanism not shown (−0.35) | Hero LLD now shows **match → evaluate → decide → five outcomes → ChangeSet → atomic commit + dependent re-evaluation** with arrows. Matching uses aliases/scope/slot; evaluation uses trust, confidence and the two clocks; decision is versioned rules `mvp-1` | `ebrain/engine/submit.py:246-402`, `identity.py`, `normalize.py`, `rules.py:12-106`, `commit.py:195-323`; details in `02-memory-intelligence.md` |
| Reliability/scale underrepresented (−0.30) | Dedicated **RELIABILITY / SCALE** group: idempotency receipts, single-winner claim + ordered events, atomic commit, FTS+GIN + bounded context; explicitly states 1M unmeasured, multi-instance unsafe, rate limit planned | `ebrain/api/service.py:117-143`, `db/store.py:240-284`, `0002_mvp_memory.py:127-128,250`, `docs/archive/progress-history.md` §8 item 12 |
| Data architecture too linear (−0.25) | Replaced the linear chain with **hub-and-spoke entity relationships**: CLAIM at centre, WORKSPACE / EVIDENCE / CLAIM VERSION / SUPPORT·RELATION around it, plus ordered event, receipt and forget-exclusion notes | 16 tables in `0002_mvp_memory.py`; physical names listed in `03-data-architecture.md` |
| Visual hierarchy (−0.25) | Inherited theme shadows removed from every shape; yellow reserved for the engine core and measured results; explanatory text in white/light grey; measured results moved to a prominent line with a methodology line beneath; tiny-text instances reduced | Re-rendered at 1920×1080 and inspected after each correction |
| C4 abstraction/connectivity (−0.20) | Website and FastAPI are now at the **same container abstraction**; CLI + local MCP bridge is **inside the E-BRAIN system boundary** but inside a solid **user-device deployment boundary**; Render is a solid deployment boundary; deployment boundaries no longer use dashed (planned) styling; individual arrows carry `HTTPS session + notice`, `HTTPS read-only`, `stdio`, `HTTPS scoped credential`, `JSON API`, `OAuth PKCE` labels; JWT/SQL arrows are named by their destination boxes | `docs/archive/02-architecture.md` trust boundaries, `ebrain/server.py:54-62`, `ebrain/mcp/server.py`, `ebrain/auth/browser.py` |
| Benchmark methodology missing (−0.15) | Added a METHOD line on the slide and a full methodology table in `05-deployment-security.md`: synthetic demo workload, 148 requests in the T3 run, no LLM in the deterministic path, Render free 0.1 CPU + Supabase free, sequential (not concurrent) checks, concurrency and 100K+ unmeasured | `docs/archive/progress-history.md` §5 T3 and §11, `docs/reviewer-notes.md` |

The BYOI/no-purchased-key statement and both "harness" mentions remain on the slide. No features, technologies or product code were added in this iteration — only diagramming and documentation. Final slide checks: 1 slide, 16:9, exact 40:60 split, validation PASSED, PNG rendered and inspected, all five operations and both harness labels verified in the PPTX text.
