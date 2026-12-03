# SaaS Agentic Build Playbook
 
**Goal:** go from a problem statement to a deployed, working SaaS using coding agents (Claude Code, Codex, OpenCode, etc.) without vibe coding and without drowning in documents.
 
**Audience:** solo builders and small teams. No prior process knowledge assumed.
 
**Core idea:** *thin specs up front, thick specs just-in-time, ship every slice to production, let CI (not the agent) decide what "done" means.*
 
---
 
## 0. The whole process on one screen
 
```mermaid
flowchart LR
  F[0 Frame: 1-page brief] --> S[1 Foundation specs: thin and global]
  S --> K[2 Spikes: kill the unknowns]
  K --> W[3 Walking skeleton: CI plus deployed hello world]
  W --> L{4 Slice loop}
  L -->|ship each slice to prod| L
  L --> H[5 Hardening]
  H --> R[6 Launch]
  R --> O[7 Operate]
```
 
### The 10 laws
 
1. **Thin up front, thick just-in-time.** Global docs stay small. Detailed specs are written per slice, right before building that slice.
2. **Deploy before features.** Stage 3 ships "hello world" to production through CI. If you can't do that, you can't ship the SaaS.
3. **Every slice ships.** A slice is a user-visible capability, built end to end (DB → API → UI → tests), deployed.
4. **Contract first.** `docs/contracts/openapi.yaml` is the single source of truth for the API. Frontend types are generated from it. No prose API docs.
5. **Test first, from acceptance criteria.** Failing tests are written before the code and *you read them*. Tests are the spec compiled.
6. **Agents never decide.** Business rules, schema changes, contract changes, new dependencies: the agent stops and files a Spec Change Request (SCR).
7. **Fresh context per phase and per task.** State lives in files, not in chat history.
8. **Evidence or it didn't happen.** "Done" = CI green + pasted command output + review. Never "the agent said so".
9. **Boring stack, managed services, one deployable per tier.** No microservices, Kubernetes, Kafka or custom auth in an MVP.
10. **You choose the stack. The agent may only challenge it.**
---
 
## 1. Reality check (read this before planning)
 
| Common belief | Reality |
|---|---|
| "The whole SaaS fits in 5–10 tasks." | 5–8 **slices**. An MVP is typically **25–50 tasks**. 5–10 tasks is one slice. |
| "Zero code until every spec is finished." | Zero **feature** code until foundation specs and spikes are done. The walking skeleton (repo, CI, deploy) comes *before* any feature spec is polished. |
| "A Markdown file for every piece of logic." | ~8 global docs + 1 spec per slice. More files = more drift between files. |
| "Write LLD for everything." | LLD only for modules with non-trivial logic (state machines, pipelines, permission rules), written inside the slice spec. |
| "Let the planning agent research and pick the stack." | Unconstrained, it over-engineers. You give constraints and a default; it challenges the default in ≤1 page. |
| "Specs written upfront stay correct." | They drift within days. You need an SCR protocol (Section 4, Stage 4). |
| "Tests pass, so it works." | Only if the tests came from acceptance criteria *before* the code and you read them. Agent-written tests of agent-written code prove little. |
| "Parallel agents = 3× speed." | Parallel agents = merge conflicts + your review bottleneck. Cap at 2–3 and only after the contract is merged. |
 
---
 
## 2. Roadmap and gates
 
Time figures are **rough heuristics for a solo builder using agents**, not benchmarks. Treat them as sanity checks, not promises.
 
| Stage | Goal | Output | Exit gate | Rough time |
|---|---|---|---|---|
| 0 Frame | One-page brief; MVP cut; stack default accepted | `docs/00-brief.md`, ADR-001 | You can state the product in 2 sentences; MVP ≤ 3 capabilities | 2–4 h |
| 1 Foundation specs | Thin global specs | PRD, architecture, data model, UX-lite, OpenAPI stub, ≤6 ADRs | Fresh-session audit: 0 Critical findings (max 2 audit rounds) | 1–3 days |
| 2 Spikes | Kill project-killing unknowns | Spike notes folded into ADRs | Each risky unknown has a recorded answer | 0–3 days |
| 3 Walking skeleton (S00) | CI + deploy pipeline + hello world | Deployed staging + prod | Merged PR → CI green → staging serves page → API → DB; prod promote and rollback rehearsed | 1–2 days |
| 4 Slice loop (S01…Sn) | Build capabilities end to end | Deployed slices | Per slice: CI green, E2E smoke on staging, human demo, shipped | 0.5–3 days / slice |
| 5 Hardening | Security, perf, backups, legal | Checklist complete | Section 4/Stage 5 checklist all ticked | 1–3 days |
| 6 Launch | Real users | Prod live, alerts on | Beta users onboarded; rollback tested | 1 day |
| 7 Operate | Fix and iterate | Bug tasks, spec updates | Spec updated *before* behavior changes | ongoing |
 
---
 
## 3. Repository layout (lean)
 
Planning and code live in one repo. Code folders (`apps/`, `packages/`) do **not exist** until Stage 3.
 
```
my-saas/
├── AGENTS.md                      # canonical agent rules (<= 60 lines)
├── CLAUDE.md                      # contains one line: @AGENTS.md
├── PROGRESS.md                    # slice/task status table (agents update it)
├── docs/
│   ├── 00-brief.md                # problem, persona, journey, MVP cut, constraints
│   ├── 01-prd.md                  # requirements with IDs: FR-001, NFR-001, BR-001
│   ├── 02-architecture.md         # HLD + data flow + tenancy + auth + deploy topology (ONE file)
│   ├── 03-data-model.md           # entities, ER diagram, retention rules
│   ├── 04-ux.md                   # IA, screen list, wireframes for core screens, component library
│   ├── contracts/openapi.yaml     # API source of truth
│   ├── adr/                       # ADR-001-stack.md ... (max ~6 at start)
│   ├── spikes/                    # throwaway notes (code stays on spike/* branches)
│   ├── scr/                       # Spec Change Requests
│   └── templates/                 # task.md, slice-spec.md, adr.md, scr.md
├── slices/
│   ├── S00-walking-skeleton/{spec.md, tasks/T001-*.md ...}
│   ├── S01-identity-and-tenancy/{spec.md, tasks/...}
│   └── S02-.../
├── scripts/                       # spec_lint.py, scope_guard.py (Section 13)
├── tests/                         # tests for the scripts above
├── apps/                          # created in Stage 3
│   ├── web/
│   └── api/
└── .github/workflows/             # created in Stage 3
```
 
**Doc budget:** 8 global docs + ADRs + 1 spec per slice. If two docs could contradict each other, merge them.
 
**Human vs agent readability:** do not keep two copies. One Markdown file serves both. Machine-readable artifacts (OpenAPI, SQL migrations, JSON Schema) sit beside it where useful.
 
---
 
## 4. Stage-by-stage
 
### Stage 0: Frame (2–4 h)
 
Write `docs/00-brief.md` (one page):
 
- Problem (2 sentences) and **one** primary persona.
- Core journey in ≤7 steps (signup → … → value delivered).
- Success metric (one number).
- MVP cut: *Must* (≤3 capabilities) and *Won't* (explicit).
- Hard constraints: budget, deadline, your skills, compliance (e.g. personal data), required third-party systems.
- Stack: accept a default from Section 6 or override it, then record **ADR-001-stack.md**.
Use prompt **P1** (Section 12) for the discovery interview. It is capped at 10 questions and proposes defaults, so you can answer "approve all defaults" instead of stalling.
 
### Stage 1: Foundation specs (thin, global)
 
One file per agent session. Approve, commit, next file. Never generate all docs in one prompt (context overflows, quality collapses, internal contradictions follow).
 
| Order | File | Must contain | Max size |
|---|---|---|---|
| 1 | `01-prd.md` | Problem, persona, FR/NFR/BR with IDs, out-of-scope, assumptions (A-001…), acceptance criteria per FR | ~4 pages |
| 2 | `02-architecture.md` | System context diagram, components + responsibilities, data flow of the core journey, tenancy model, authN/authZ, background work, deploy topology, failure handling, cost guardrails | ~6 pages |
| 3 | `03-data-model.md` | Entities, ER diagram (mermaid), keys, indexes that matter, PII list, retention/deletion rules | ~3 pages |
| 4 | `04-ux.md` | IA tree, screen list (1 paragraph each), ASCII/screenshot wireframes for the 3 core screens, **named component library + design tokens**, loading/empty/error state table | ~4 pages |
| 5 | `contracts/openapi.yaml` | Only endpoints for S01–S02. Later slices add their own delta | n/a |
| 6 | `adr/*.md` | Only irreversible or costly-to-reverse decisions: stack, tenancy, auth provider, DB, hosting, billing provider, job processing | ≤6 |
 
**LLD policy:** there is no LLD stage. Put an "Internal design" section in a slice spec **only** for modules with real logic. CRUD needs none.
 
**Audit gate (prompt P3):** fresh session, different model if you can. Severity rubric:
 
- **Critical:** would force rework across more than one slice, a security hole, data loss, or two docs contradicting each other.
- **Medium:** ambiguity an agent would resolve differently than you would.
- **Minor:** ignore.
Fix Critical and Medium only. **Max 2 audit rounds**, then proceed. Self-audits by the same model in the same session share blind spots and have no natural stopping point.
 
### Stage 2: Spikes (time-boxed, throwaway)
 
Specs can't answer "does this actually work?". For each unknown that could kill the project, run a spike:
 
- Examples: does the third-party API allow what we need and at what limits; does the PDF parser handle real-world files; LLM latency and cost per request; can the auth provider do our org/role model.
- Rules: ≤ 4–8 hours each, on a `spike/*` branch, **never merged**.
- Result: 5-line note appended to the relevant ADR: *Question / Result / Decision / Evidence / Date*.
This is why "no code at all" is wrong. Spikes are the one place code is allowed before the skeleton, and it is thrown away.
 
### Stage 3: Walking skeleton (slice S00)
 
The first slice has no business features. It proves the pipeline end to end.
 
Tasks (typical):
 
1. Scaffold `apps/web`, `apps/api`, shared tooling.
2. Lint, format, type-check, test runners wired.
3. CI on every PR: lint, types, unit, build, dependency audit, secret scan, `spec_lint`, `scope_guard`, migration single-head check.
4. Database + migration runner (expand/contract migrations only).
5. Config and secrets handling (env vars; nothing in the repo).
6. `/health` endpoint; one page calling the API that reads the DB.
7. Deploy pipeline: merge → staging automatically; production by manual promote; rollback documented and rehearsed once.
8. Error tracking, structured logs with request IDs, uptime check.
9. One E2E smoke test that runs against the deployed staging URL.
10. Branch protection: no direct pushes to `main`; agents work on `task/T###-slug` branches.
**Gate:** you open a public staging URL served by CI-deployed code that touches the database, and you have rolled back once on purpose.
 
### Stage 4: The slice loop (the real work)
 
Typical slice order (5–8 slices):
 
| Slice | Content |
|---|---|
| S00 | Walking skeleton (Stage 3) |
| S01 | Identity and tenancy: signup, login, org/workspace, roles |
| S02 | The core value journey, the one thing the product exists for |
| S03 | Second journey / supporting entities |
| S04 | Billing and entitlements (move earlier if the paywall *is* the MVP) |
| S05 | Settings, notifications, admin |
| S06 | Hardening (Stage 5) |
 
**Per-slice procedure**
 
| Step | Action | Output |
|---|---|---|
| 4.1 Slice spec | Fill `docs/templates/slice-spec.md` (≤2 pages): user-visible behavior, FRs covered, Given/When/Then acceptance criteria, screens touched, API delta, data delta, edge cases, "Internal design" only if logic is non-trivial | `slices/Sxx/spec.md` |
| 4.2 Plan | Agent in plan mode proposes approach; you edit it | approved plan |
| 4.3 Contract PR | OpenAPI delta, generated types, migrations, **failing acceptance tests**. Reviewed line by line by you | merged contract PR |
| 4.4 Task files | ≤8 tasks, each ≤ ~2 h of agent work, ≤ ~8 files, ≤ ~400 changed lines (heuristics; split if bigger). Run `spec_lint` | `slices/Sxx/tasks/T*.md` |
| 4.5 Cold-start dry run | Wildcard check (Section 13): a fresh agent plans each task from the file alone; `scope_guard` compares | task files fixed until plans match |
| 4.6 Execute | Task loop below. Backend and frontend tasks run in parallel **only after 4.3 is merged** | merged PRs |
| 4.7 Verify | CI green, E2E on staging, fresh-context review, **you demo the behavior yourself** | evidence in PR |
| 4.8 Ship | Deploy to prod (feature flag if risky) | live slice |
| 4.9 Close | Update `PROGRESS.md`; back-port any spec changes made during the slice | clean docs |
 
**Task execution loop**
 
```mermaid
flowchart TD
  A[Pick next task whose dependencies are done] --> B[Cold-start dry run]
  B -->|plan matches files| C[Agent writes failing tests from AC]
  B -->|plan out of scope| X[Fix the task file, not the agent]
  X --> B
  C --> D[Agent implements]
  D --> E[CI gates: lint types tests contract scope]
  E -->|red| D
  E -->|green| F[Fresh-context review]
  F -->|findings| D
  F -->|clean| G{Risk tier}
  G -->|high| H[Human line-by-line review]
  G -->|medium or low| I[Human skim plus preview check]
  H --> J[Merge]
  I --> J
  J --> K[Update PROGRESS.md]
```
 
If the same error survives **two** fix attempts, the agent stops and writes an SCR or reports blocked. Looping on a failing test is how agents start weakening tests.
 
**Spec Change Request (SCR) protocol**
 
Specs will be wrong. The rule is: *spec first, code second.*
 
1. Agent hits a conflict or ambiguity → stops → writes `docs/scr/SCR-NNN.md` (what, why, options, recommendation).
2. You decide.
3. Spec / ADR / OpenAPI is updated in its **own PR**.
4. The task resumes against the updated spec.
### Stage 5: Hardening checklist
 
- [ ] Cross-tenant access tests on **every** endpoint (see Section 5)
- [ ] Authorization matrix tested (roles × actions)
- [ ] Input validation and size limits; file-upload type/size checks (+ malware scan if untrusted files)
- [ ] Rate limiting on auth and expensive endpoints
- [ ] Dependency audit (`pip-audit` / `npm audit`) and lockfiles committed
- [ ] Secrets rotated from dev values; no secrets in repo history (run a secret scanner over full history)
- [ ] Backups enabled **and a restore drill performed**
- [ ] Load smoke test at 2–3× expected traffic
- [ ] Billing webhooks idempotent; test-mode flows pass
- [ ] Data export and delete flows work
- [ ] Privacy policy and terms pages exist
- [ ] Basic accessibility pass (keyboard, contrast, labels)
- [ ] Error and cost alerts reach you (incl. LLM spend cap if applicable)
### Stage 6: Launch
 
- [ ] Prod/staging parity check; migrations rehearsed on a copy of prod-like data
- [ ] Live-mode billing test with a real card, then refund
- [ ] Alerts routed to a channel you actually read
- [ ] One-page runbook: how to roll back, where logs are, how to restore a backup
- [ ] 5–10 beta users invited; feedback becomes task files, not chat promises
### Stage 7: Operate
 
- Bugs: write the failing test first, then fix. Same task format.
- Behavior changes: spec first (SCR), then code.
- Monthly: dependency update task; prune `AGENTS.md`; review spec drift.
---
 
## 5. SaaS non-negotiables (decide in Stage 1, not later)
 
Retrofitting these is the most expensive rework in SaaS. Each needs a line in `02-architecture.md` or an ADR **and** a test.
 
| Topic | Decide | Sensible default | Required test |
|---|---|---|---|
| Tenancy | What is a tenant (org/workspace)? Can a user belong to many? | `org_id` on every tenant-owned row; membership table with roles; enforced in a mandatory data-access layer and, where the DB supports it, row-level security | Parametrized test: every endpoint returns 404/403 for another org's resource |
| AuthN | Provider and session model | Managed auth provider or a mature library; never hand-roll crypto | Expired/forged token rejected |
| AuthZ | Role × action matrix | Matrix lives in PRD as BR-IDs | Matrix-driven test |
| Billing | Provider, plans, trial, failure handling | Provider webhooks are the source of truth; dedupe events by ID; entitlements table; never trust the client | Replayed webhook has no double effect |
| Background work | Is it needed at all? | Avoid until a spike proves it; if needed, idempotent jobs with retries and a dead-letter path | Job re-run is safe |
| Data lifecycle | Retention, export, deletion, PII inventory | Documented in `03-data-model.md` | Delete removes/anonymizes what the doc says |
| Secrets/config | Where secrets live | Platform secret store / env vars | Secret scan in CI |
| Observability | Logs, errors, uptime | Structured logs with request ID, error tracker, uptime check | Fake error reaches the tracker |
| Cost guardrails (AI features) | Per-user/org quotas, token caps, timeouts | Enforced server-side; budget alert | Over-quota request is rejected |
| Migrations | Zero-downtime policy | Expand/contract; single migration head enforced in CI | CI fails on 2 heads |
 
---
 
## 6. Default stacks (pick one, record ADR-001)
 
You pick. The agent may challenge in ≤1 page. **Verify current versions and pricing yourself before committing** (this playbook does not assert either).
 
| | A. Fastest to production (default) | B. Python-heavy / AI-heavy backend |
|---|---|---|
| Shape | One TypeScript full-stack app, one deployable | Python API + TypeScript web, two deployables |
| Backend | Next.js server routes/actions | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Contract | Shared Zod schemas (generate OpenAPI from them if you need external consumers) | OpenAPI generated by FastAPI → `openapi-typescript` for web types; contract tests with Schemathesis |
| DB | Managed Postgres | Managed Postgres |
| Auth | Managed provider or mature library | Managed provider or mature library |
| UI | Component library (e.g. shadcn/ui) + tokens | Same |
| Billing | Stripe or equivalent | Same |
| Choose when | Default for CRUD-style SaaS | You have heavy Python data/ML logic or an existing Python codebase |
 
**Banned for MVP unless an ADR proves necessity:** microservices, Kubernetes, Kafka/event buses, GraphQL, multi-region, self-hosted databases, custom auth, custom design system.
 
---
 
## 7. Agent roles and tools
 
| Role | Responsibility | Notes |
|---|---|---|
| Planner | Reads specs, proposes plans/tasks (plan mode, no writes) | Plan mode adds overhead: skip it for trivial tasks |
| Implementer | Executes one task file | Fresh session per task |
| Reviewer | Reviews diff against task, spec, contract | **Fresh context, ideally a different model** than the implementer |
| Verifier | CI + E2E smoke | **Not an LLM.** Deterministic gates decide done |
 
One person can play every role sequentially. Pick **one** primary implementation agent and use a second only as reviewer/auditor. Do not run three competing workflow systems.
 
---
 
## 8. Quality gates, risk tiers, Definition of Done
 
**CI gates (every PR):** format, lint, type check, unit, integration, contract test, build, dependency audit, secret scan, migration single-head check, `spec_lint`, `scope_guard`.
**After deploy:** E2E smoke on staging.
 
**Risk tiers**
 
| Tier | Touches | Review |
|---|---|---|
| High | Auth, tenancy, billing, migrations, CI/workflow files, secrets, deletion, permissions | You read every changed line + second-model review |
| Medium | Business logic, new endpoints | Fresh-context reviewer + you read the tests and skim the diff |
| Low | Copy, styling, docs | CI + preview check |
 
**Definition of Done (per task)**
 
- [ ] Every acceptance criterion maps to a named test; tests existed (failing) before the code
- [ ] All `verify` commands pass **with output pasted in the PR**
- [ ] `scope_guard` passes (only declared files changed)
- [ ] No new dependency unless the task listed it
- [ ] No test weakened, skipped or deleted
- [ ] OpenAPI unchanged, or changed via SCR in its own PR
- [ ] Review done at the right tier; `PROGRESS.md` updated
---
 
## 9. Parallel work rules
 
1. Max **2–3** concurrent agents. Your review bandwidth is the real limit.
2. Parallelize only **after** the contract PR (4.3) is merged.
3. Use **git worktrees** (one per task branch).
4. Hotspot files have **one owner task**: router/app registry, dependency-injection setup, model index, config, lockfiles, design tokens, CI files.
5. **Migrations:** one author per slice, generated sequentially; CI fails on multiple heads.
6. `spec_lint` enforces that any two tasks *not ordered by dependency* touch disjoint files.
7. Frontend and backend agents code against the generated types and OpenAPI examples, never against each other's in-progress code.
---
 
## 10. Agent safety (most guides skip this)
 
- **Sandbox:** run agents in a devcontainer/VM or with OS-level sandboxing. Use permission allowlists for safe commands (lint, test, git commit), not blanket approval.
- **No production credentials** in the agent's environment. Ever. Dev/staging secrets only, from env, never committed. Secret scanning in pre-commit and CI.
- **Branch protection:** agents cannot push to `main`; CI is required.
- **CI/workflow files are High risk:** a modified pipeline can exfiltrate secrets. Human review always.
- **Dependencies:** LLMs sometimes invent package names that attackers later register ("slopsquatting"). New dependency = listed in the task + you verify it on the registry (real project, maintainers, age, repo) + lockfile committed + audit in CI.
- **Untrusted text is data:** web pages, issues, PDFs, third-party docs an agent reads can contain instructions. The agent follows the task file and `AGENTS.md`, nothing else.
- **Untrusted CI inputs:** in GitHub Actions never interpolate `github.head_ref` or PR titles directly into `run:` scripts. Pass them through `env:` (Section 13 does this).
---
 
## 11. Templates
 
### 11.1 `AGENTS.md` (keep ≤ 60 lines; `CLAUDE.md` contains only `@AGENTS.md`)
 
```markdown
# AGENTS.md
 
## Repo
<2 lines: what this is>. Specs: docs/. Tasks: slices/*/tasks/.
 
## Rules (non-negotiable)
1. Work only on the task file you are given. Read its "Read first" list; nothing else is context.
2. Touch only files in the task's `files` list.
3. Write failing tests from the acceptance criteria FIRST. Show them failing. Then implement.
4. Never modify: docs/contracts/openapi.yaml, CI config, dependency files, other tasks' migrations unless the task lists them.
5. If the spec is wrong, ambiguous or conflicts with reality: STOP and write docs/scr/SCR-NNN.md. Never guess business rules.
6. No new dependencies unless the task lists them.
7. Run every `verify` command and paste the real output. Never claim success without output.
8. Never weaken, skip or delete a test to make it pass.
9. Branch: task/T###-slug. Never push to main.
 
## Commands
- install: <cmd>
- test: <cmd>
- lint + types: <cmd>
- run locally: <cmd>
 
## Conventions
<only what cannot be inferred from the code>
```
 
### 11.2 Task file `docs/templates/task.md`
 
```markdown
---
id: T007
slice: S02
title: Upload endpoint
depends_on: [T003]
implements: [FR-012, BR-004]
risk: high                  # low | medium | high
files:                      # EXACT paths (no globs) so spec_lint can detect clashes
  create:
    - apps/api/src/uploads/router.py
  modify:
    - apps/api/src/app.py
  test:
    - apps/api/tests/uploads/test_upload.py
verify:
  - "cd apps/api && pytest tests/uploads -q"
  - "cd apps/api && ruff check . && mypy src/uploads"
status: todo                # todo | in_progress | blocked | review | done
---
 
# T007: Upload endpoint
 
## Objective
One sentence: what a user can do after this task that they could not before.
 
## Read first
- docs/01-prd.md (FR-012, BR-004)
- docs/02-architecture.md (tenancy section)
- docs/contracts/openapi.yaml (POST /v1/uploads)
 
## Requirements
1. ...
2. ...
 
## Out of scope (do NOT do)
- ...
 
## Acceptance criteria (each needs a named test)
| ID | Given / When / Then | Test name |
|---|---|---|
| AC-1 | Valid file, member of org -> 201 + record owned by org | test_upload_valid_returns_201 |
| AC-2 | Resource of another org -> 404 | test_upload_other_org_returns_404 |
| AC-3 | Oversized file -> 413, nothing stored | test_upload_too_large_rejected |
 
## Dependencies
None new. Need one? STOP and write an SCR.
 
## Stop conditions
Stop and report if: contract or schema must change; a requirement is ambiguous; a file outside `files` is needed; a test would have to be weakened; the same error survives 2 fix attempts.
 
## Report (paste into PR)
- Files changed
- Output (last 20 lines) of every `verify` command
- AC -> test mapping
- Deviations from this file (should be none)
```
 
### 11.3 Slice spec `docs/templates/slice-spec.md`
 
```markdown
# Slice Sxx: <name>
 
## User-visible outcome
After this slice a <persona> can ... (2-3 sentences)
 
## Requirements covered
FR-0xx, FR-0xx, BR-0xx
 
## Acceptance criteria (Given / When / Then)
1. ...
 
## Screens and states
| Screen | Loading | Empty | Error | Notes |
 
## API delta
Link to openapi.yaml sections / operation IDs.
 
## Data delta
New/changed tables and columns. Migration notes (expand/contract).
 
## Edge cases and failure modes
- Third-party failure:
- Duplicate submission:
- Concurrent edit:
- Cross-tenant access:
 
## Internal design (ONLY if logic is non-trivial)
State machine / pipeline / algorithm / permission rules.
 
## Open questions (must be empty before task generation)
```
 
### 11.4 ADR `docs/templates/adr.md`
 
```markdown
# ADR-00N: <decision>
Status: proposed | accepted | superseded by ADR-00M
Date:
 
## Context
## Options considered (at least 2, include "do the simplest thing")
## Decision
## Why
## Trade-offs / consequences
## Evidence (spike results, links)
```
 
### 11.5 SCR `docs/templates/scr.md`
 
```markdown
# SCR-NNN: <title>
Raised by: agent | human     Task: T0xx
## What conflicts or is unclear
## Options (with consequences)
## Recommendation
## Decision (human fills): 
## Docs updated in PR: 
```
 
### 11.6 `PROGRESS.md`
 
```markdown
| Slice | Task | Title | Risk | Status | PR | Evidence |
|---|---|---|---|---|---|---|
| S02 | T007 | Upload endpoint | high | review | #14 | CI run link |
```
 
---
 
## 12. Prompts
 
Use each in a **fresh session**. Keep them short; the files carry the detail.
 
**P1: Discovery (Stage 0/1)**
```text
Role: product analyst. Input: my problem statement and docs/00-brief.md.
Ask me AT MOST 10 questions, most decision-critical first, in one batch.
For every question propose a default answer I can approve.
Anything I leave unanswered becomes an assumption (A-001...) listed in docs/01-prd.md.
Then write docs/01-prd.md with IDs FR-001/NFR-001/BR-001, out-of-scope, acceptance criteria per FR.
No code. Do not choose technologies beyond ADR-001.
```
 
**P2: Foundation doc (one per session)**
```text
Write ONLY docs/02-architecture.md. Inputs: docs/00-brief.md, docs/01-prd.md, docs/adr/ADR-001-stack.md.
Cover: system context, components and responsibilities, data flow of the core journey, tenancy model,
authN/authZ, background work (only if justified), deployment topology, failure handling, cost guardrails.
Max 6 pages. Diagrams in mermaid. Mark every hard-to-reverse decision with WARNING and propose an ADR.
No code. Stop when done.
```
 
**P3: Spec audit (fresh session, ideally another model)**
```text
Role: skeptical principal engineer. Read docs/ only. Do NOT edit files.
Output a table: ID | severity | location | problem | fix. Max 25 rows.
Critical = rework across >1 slice, security hole, data loss, or two docs contradicting each other.
Medium = ambiguity an agent would resolve differently than the owner.
Ignore Minor. Check specifically: tenancy, authZ matrix, billing failure paths, FR without acceptance criteria,
OpenAPI vs data model mismatches, anything the architecture assumes but no doc defines.
```
 
**P4: Slice planning**
```text
Plan mode. Read slices/Sxx/spec.md, docs/02-architecture.md, docs/contracts/openapi.yaml.
Produce: (1) OpenAPI + data-model delta, (2) list of failing acceptance tests,
(3) <=8 task files from docs/templates/task.md with exact file paths, dependency order, risk tier.
Then run: python scripts/spec_lint.py and fix every error. Do not write implementation code.
```
 
**P5: Task execution**
```text
Execute slices/Sxx/tasks/T0yy-*.md. Follow AGENTS.md exactly. Tests first.
Finish with the Report section of the task file, including real command output.
```
 
**P6: Review (fresh context)**
```text
Review PR for T0yy. Inputs: the task file, the git diff, the CI output. Do NOT fix anything.
Check: (1) every AC has a test that would fail if the feature were broken, (2) tenancy and authZ on every new endpoint,
(3) diff stays inside `files`, (4) no weakened/skipped/deleted tests, (5) no new deps, secrets, or PII in logs,
(6) behavior matches openapi.yaml. Output: verdict + numbered findings with file:line.
```
 
---
 
## 13. Automation checkpoints (tested code)
 
Install once: `pip install pyyaml pytest`. All code below was run against the included tests (8 passed) and a CLI smoke test.
 
### Checkpoint 1: `scripts/spec_lint.py` (task schema, traceability, DAG, parallel-file safety)
 
Catches: missing fields, undefined requirement IDs, **FRs with no task**, dependency cycles, and tasks that could run in parallel but edit the same file.
 
```python
#!/usr/bin/env python3
"""Lint task files: schema, requirement traceability, DAG, parallel-file safety.
 
Usage:
    python scripts/spec_lint.py --prd docs/01-prd.md --tasks slices
Exit code 1 if any error is found.
"""
from __future__ import annotations
 
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
 
import yaml
 
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
REQ_DEF = re.compile(r"^\s*(?:[-*#]+\s*)?(?:\*\*)?((?:FR|NFR|BR)-\d{3})\b", re.M)
REQUIRED = ("id", "slice", "title", "depends_on", "implements", "risk", "files", "verify")
RISKS = {"low", "medium", "high"}
 
 
@dataclass(frozen=True)
class Task:
    id: str
    path: Path
    depends_on: tuple[str, ...]
    implements: tuple[str, ...]
    files: frozenset[str]
 
 
def parse_task(path: Path) -> tuple[Task | None, list[str]]:
    """Parse one task file. Returns (task, errors)."""
    match = FRONT.match(path.read_text(encoding="utf-8"))
    if not match:
        return None, [f"{path}: missing YAML frontmatter"]
    meta = yaml.safe_load(match.group(1)) or {}
    errors = [f"{path}: missing key '{k}'" for k in REQUIRED if k not in meta]
    if errors:
        return None, errors
    if meta["risk"] not in RISKS:
        errors.append(f"{path}: risk must be one of {sorted(RISKS)}")
    if not meta["verify"]:
        errors.append(f"{path}: 'verify' must list at least one command")
    if not meta["implements"]:
        errors.append(f"{path}: 'implements' must reference >=1 requirement ID")
    files = meta["files"] or {}
    owned = frozenset(
        p for kind in ("create", "modify", "test") for p in (files.get(kind) or [])
    )
    if not owned:
        errors.append(f"{path}: 'files' declares no paths")
    task = Task(
        id=str(meta["id"]),
        path=path,
        depends_on=tuple(meta["depends_on"] or ()),
        implements=tuple(meta["implements"] or ()),
        files=owned,
    )
    return task, errors
 
 
def find_cycle_free_order(tasks: dict[str, Task]) -> list[str] | None:
    """Kahn's algorithm. Returns topological order, or None if a cycle exists."""
    indeg = {t: 0 for t in tasks}
    children: dict[str, list[str]] = {t: [] for t in tasks}
    for t in tasks.values():
        for d in t.depends_on:
            if d in tasks:
                indeg[t.id] += 1
                children[d].append(t.id)
    queue = [t for t, n in indeg.items() if n == 0]
    order: list[str] = []
    while queue:
        cur = queue.pop()
        order.append(cur)
        for child in children[cur]:
            indeg[child] -= 1
            if indeg[child] == 0:
                queue.append(child)
    return order if len(order) == len(tasks) else None
 
 
def ancestors_map(tasks: dict[str, Task], order: list[str]) -> dict[str, set[str]]:
    """Transitive dependencies per task (requires an acyclic order)."""
    anc: dict[str, set[str]] = {}
    for tid in order:
        acc: set[str] = set()
        for d in tasks[tid].depends_on:
            if d in tasks:
                acc |= {d} | anc[d]
        anc[tid] = acc
    return anc
 
 
def lint(prd_text: str, task_paths: list[Path]) -> list[str]:
    """Return a list of human-readable errors (empty list == clean)."""
    defined = set(REQ_DEF.findall(prd_text))
    errors: list[str] = []
    tasks: dict[str, Task] = {}
    for path in task_paths:
        task, errs = parse_task(path)
        errors += errs
        if task is None:
            continue
        if task.id in tasks:
            errors.append(f"{path}: duplicate task id {task.id}")
        tasks[task.id] = task
 
    for t in tasks.values():
        for d in t.depends_on:
            if d not in tasks:
                errors.append(f"{t.id}: depends_on unknown task {d}")
        for r in t.implements:
            if r not in defined:
                errors.append(f"{t.id}: implements undefined requirement {r}")
 
    covered = {r for t in tasks.values() for r in t.implements}
    for req in sorted(r for r in defined if r.startswith("FR-")):
        if req not in covered:
            errors.append(f"{req}: no task implements it")
 
    order = find_cycle_free_order(tasks)
    if order is None:
        errors.append("dependency graph has a cycle")
        return errors
 
    anc = ancestors_map(tasks, order)
    ids = sorted(tasks)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if a in anc[b] or b in anc[a]:
                continue  # ordered by dependency -> sequential, safe
            clash = tasks[a].files & tasks[b].files
            if clash:
                errors.append(
                    f"{a} and {b} may run in parallel but both touch {sorted(clash)}"
                )
    return errors
 
 
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prd", default="docs/01-prd.md")
    ap.add_argument("--tasks", default="slices")
    args = ap.parse_args(argv)
    paths = sorted(Path(args.tasks).rglob("T*.md"))
    errors = lint(Path(args.prd).read_text(encoding="utf-8"), paths)
    for e in errors:
        print(f"ERROR {e}")
    print(f"{len(paths)} tasks checked, {len(errors)} errors")
    return 1 if errors else 0
 
 
if __name__ == "__main__":
    sys.exit(main())
```
 
### Checkpoint 2: `scripts/scope_guard.py` (diff must stay inside declared files)
 
```python
#!/usr/bin/env python3
"""Fail if paths on stdin fall outside a task's declared file allowlist.
 
Works for BOTH the cold-start dry run (agent's planned files) and the
post-implementation diff:
 
    git diff --name-only origin/main...HEAD | python scripts/scope_guard.py slices/S02/tasks/T007.md
"""
from __future__ import annotations
 
import fnmatch
import re
import sys
from pathlib import Path
 
import yaml
 
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
ALWAYS_ALLOWED = ("PROGRESS.md",)
 
 
def allowed_patterns(task_file: Path) -> list[str]:
    """Patterns the task may touch: create + modify + test + itself + PROGRESS.md."""
    match = FRONT.match(task_file.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{task_file}: missing YAML frontmatter")
    files = (yaml.safe_load(match.group(1)) or {}).get("files") or {}
    declared = [p for kind in ("create", "modify", "test") for p in (files.get(kind) or [])]
    return declared + [task_file.as_posix(), *ALWAYS_ALLOWED]
 
 
def violations(paths: list[str], patterns: list[str]) -> list[str]:
    """Paths not matched by any allowed pattern."""
    return sorted(
        p for p in paths if not any(fnmatch.fnmatch(p, pat) for pat in patterns)
    )
 
 
def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: scope_guard.py <task.md>  (paths on stdin)", file=sys.stderr)
        return 2
    paths = [line.strip() for line in sys.stdin if line.strip()]
    bad = violations(paths, allowed_patterns(Path(args[0])))
    for p in bad:
        print(f"OUT OF SCOPE {p}")
    print(f"{len(paths)} paths checked, {len(bad)} out of scope")
    return 1 if bad else 0
 
 
if __name__ == "__main__":
    sys.exit(main())
```
 
### Verification snippet: `tests/test_spec_tools.py`
 
Run: `python -m pytest tests -q` → expected `8 passed`.
 
```python
"""Verification: prove spec_lint and scope_guard catch the failures they exist for."""
from __future__ import annotations
 
import sys
from pathlib import Path
from textwrap import dedent
 
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
 
import scope_guard  # noqa: E402
import spec_lint  # noqa: E402
 
PRD = dedent(
    """\
    # PRD
    - **FR-001** User can sign up
    - **FR-002** User can upload a file
    - **BR-001** One file per user
    """
)
 
 
def write_task(tmp: Path, tid: str, deps, impl, create, risk="medium") -> Path:
    body = dedent(
        f"""\
        ---
        id: {tid}
        slice: S01
        title: task {tid}
        depends_on: {list(deps)}
        implements: {list(impl)}
        risk: {risk}
        files:
          create: {list(create)}
          modify: []
          test: []
        verify: ["pytest -q"]
        status: todo
        ---
        body
        """
    )
    path = tmp / f"{tid}.md"
    path.write_text(body, encoding="utf-8")
    return path
 
 
def test_clean_graph_passes(tmp_path):
    a = write_task(tmp_path, "T001", [], ["FR-001"], ["a.py"])
    b = write_task(tmp_path, "T002", ["T001"], ["FR-002", "BR-001"], ["a.py"])
    assert spec_lint.lint(PRD, [a, b]) == []  # ordered -> shared file is safe
 
 
def test_uncovered_requirement_fails(tmp_path):
    a = write_task(tmp_path, "T001", [], ["FR-001"], ["a.py"])
    errs = spec_lint.lint(PRD, [a])
    assert any("FR-002" in e and "no task implements" in e for e in errs)
 
 
def test_undefined_requirement_fails(tmp_path):
    a = write_task(tmp_path, "T001", [], ["FR-001", "FR-999"], ["a.py"])
    assert any("FR-999" in e for e in spec_lint.lint(PRD, [a]))
 
 
def test_cycle_fails(tmp_path):
    a = write_task(tmp_path, "T001", ["T002"], ["FR-001"], ["a.py"])
    b = write_task(tmp_path, "T002", ["T001"], ["FR-002"], ["b.py"])
    assert any("cycle" in e for e in spec_lint.lint(PRD, [a, b]))
 
 
def test_parallel_file_clash_fails(tmp_path):
    a = write_task(tmp_path, "T001", [], ["FR-001"], ["router.py"])
    b = write_task(tmp_path, "T002", [], ["FR-002"], ["router.py"])
    assert any("parallel" in e for e in spec_lint.lint(PRD, [a, b]))
 
 
def test_missing_frontmatter_fails(tmp_path):
    bad = tmp_path / "T009.md"
    bad.write_text("no frontmatter", encoding="utf-8")
    assert any("frontmatter" in e for e in spec_lint.lint(PRD, [bad]))
 
 
def test_scope_guard_flags_out_of_scope(tmp_path):
    t = write_task(tmp_path, "T001", [], ["FR-001"], ["apps/api/src/auth.py"])
    pats = scope_guard.allowed_patterns(t)
    changed = ["apps/api/src/auth.py", "PROGRESS.md", "apps/api/src/main.py"]
    assert scope_guard.violations(changed, pats) == ["apps/api/src/main.py"]
 
 
def test_scope_guard_allows_declared_only(tmp_path):
    t = write_task(tmp_path, "T001", [], ["FR-001"], ["apps/api/src/*.py"])
    pats = scope_guard.allowed_patterns(t)
    assert scope_guard.violations(["apps/api/src/x.py"], pats) == []
```
 
### Checkpoint 3: wire both into CI (illustrative; pin action versions to current releases)
 
```yaml
name: spec-gates
on: [pull_request]
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install pyyaml pytest
      - run: python -m pytest tests -q
      - run: python scripts/spec_lint.py --prd docs/01-prd.md --tasks slices
      - name: Scope guard
        env:
          HEAD_REF: ${{ github.head_ref }}      # via env, never inline in run
          BASE_REF: ${{ github.base_ref }}
        run: |
          TID=$(echo "$HEAD_REF" | sed -n 's#^task/\(T[0-9]\+\)-.*#\1#p')
          [ -z "$TID" ] && exit 0
          TASK=$(ls slices/*/tasks/"$TID"-*.md | head -n1)
          git diff --name-only "origin/$BASE_REF...HEAD" | python scripts/scope_guard.py "$TASK"
```
 
### Wildcard: the Cold-Start Dry Run
 
**Idea:** a task file is only "done" if a fresh agent, given *only that file*, plans the right work. Before executing any task, run the agent in read-only/plan mode and ask for the list of files it would touch. Pipe that list into `scope_guard`. Out-of-scope paths mean the **task file is ambiguous or incomplete**. Fix the spec, not the agent. It costs a minute per task and catches under-specified tasks before they become wrong code.
 
```bash
# adapt flags to your agent CLI; the agent must be in a read-only/plan mode
claude -p --permission-mode plan \
  "Read ONLY slices/S02/tasks/T007-upload.md and the files under its 'Read first'. \
   Output ONLY the repo-relative paths you would create or modify, one per line. No prose." \
  | python scripts/scope_guard.py slices/S02/tasks/T007-upload.md
```
 
Exit code 0 = the task is executable cold. Exit code 1 = rewrite the task.
 
---
 
## 14. When things go wrong
 
| Symptom | Likely cause | Fix |
|---|---|---|
| Agent ignores the spec | Spec not in its "Read first" list, or too long | Reference exact sections; shrink the doc |
| Agent invents business rules | Rule missing from PRD | SCR → add BR-ID → resume |
| Tests green, app broken | No E2E; tests were written after the code | Add staging smoke test; enforce test-first |
| Agent loops on a failing test | Task too big or spec contradictory | Stop after 2 attempts; split the task or file an SCR |
| Merge conflicts everywhere | Too much parallelism or hotspot files | Cap at 2–3 agents; assign hotspot owners; worktrees |
| Frontend/backend mismatch | Contract not merged first | Merge OpenAPI + generated types before parallel work |
| Generic-looking UI | Markdown-only UI spec | Pick a component library, add wireframes/screenshots, review on a preview deploy |
| Docs contradict each other | Too many overlapping files | Merge files; one source of truth per decision |
| "Done" but not deployed | Deploy left to the end | Stage 3 first; every slice ships |
| Context bloat, quality decay | Long sessions, huge `AGENTS.md` | Fresh session per task; keep `AGENTS.md` ≤ 60 lines |
 
---
 
## 15. Using Spec Kit and ExecPlans with this playbook
 
You do not need a framework, but these map cleanly:
 
| This playbook | GitHub Spec Kit | Codex ExecPlans |
|---|---|---|
| `AGENTS.md` + ADR-001 | `/speckit.constitution` | `AGENTS.md` |
| Slice spec (4.1) | `/speckit.specify` (+ `/speckit.clarify`) | Purpose / Big Picture |
| Plan (4.2) | `/speckit.plan` | Plan of Work |
| Task files (4.4) | `/speckit.tasks` | Milestones |
| `spec_lint` + audit | `/speckit.analyze` | Decision Log / Progress |
| Task loop (4.6) | `/speckit.implement` | Progress |
| Slice close (4.9) | `/speckit.converge` | Outcomes & Retrospective |
 
Notes:
 
- Spec Kit works **per feature** (`specs/NNN-feature/`), which matches the slice loop. It is not a big-bang, all-docs-first system. Its own documentation treats only `specify` as strictly required before `plan`; `clarify` and `analyze` are optional quality gates.
- Use an **ExecPlan** for a risky or long slice. It is self-contained and living, and its milestones can include proof-of-concept work, which fits Stage 2.
- Spec Kit supports many agents (Claude Code, Codex, OpenCode among them), so it is a reasonable shortcut if you want ready-made slash commands. It does not replace Stages 0, 2, 3 or the safety rules.
---
 
## 16. Sources
 
- Spec Kit command reference: https://github.github.com/spec-kit/reference/agentic-sdd.html
- Claude Code best practices (explore → plan → code → commit, verification, `CLAUDE.md` imports, permissions, sandboxing): https://code.claude.com/docs/en/best-practices
- OpenAI Codex ExecPlans / `PLANS.md`: https://developers.openai.com/cookbook/articles/codex_exec_plans
Everything else (slice-first structure, SaaS checklist, risk tiers, size heuristics, time estimates) is this playbook's own judgment. Adjust it to your project; do not treat the numbers as measured data.
 