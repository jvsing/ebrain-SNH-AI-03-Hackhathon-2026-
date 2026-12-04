# Real project memories for the owner's approval (D-71)

Status: **not saved. Waiting for approval.** Prepared 4 Dec 2026.

41 facts about this project, each with an exact quote from a repository file. 14 of them (marked **C**) would also be saved by Codex from the same text, so they appear in the Shared centre.
Checked on the engine code in memory only: Claude Code rows all ACCEPT, Codex rows all CORROBORATE, no dispute.
A repeated copy of the same text is not independent support, so Codex does not raise confidence.

- Saved to your own workspace (hosted database), project label `ebrain`. Other accounts, including reviewers, do not see them.
- Source kind is Document, which the rules treat as authoritative.
- To remove them later, use Forget on the sessions titled below (their ids start `mesh-v2-real-`). Forgotten content cannot be saved again.
- Exact submissions: [memory-mesh-v2-real-memories.json](memory-mesh-v2-real-memories.json).

Reply **"approve memories"**, or list row numbers to drop.

## Deadline MVP decisions (`docs/scr/SCR-024-deadline-mvp.md`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 1 | sign-in · provider | GitHub only | GitHub-only sign-in for this delivery. | **C** |
| 2 | sign-in · admission rule | exactly one verified GitHub identity | An account is admitted only with exactly one verified GitHub identity |  |
| 3 | workspace · model | one private Personal workspace per user | One private Personal workspace per user. | **C** |
| 4 | extraction · performed by | the connected agent | Agent-driven extraction | **C** |
| 5 | inference · server side | none | No server-side or platform-funded inference, BYOK or background jobs. |  |
| 6 | CLI sign-in · method | own Supabase session through PKCE | The CLI authenticates with its own Supabase session through PKCE in the user's browser |  |
| 7 | agent integration · transport | local stdio MCP bridge | Agent integration is a local stdio MCP bridge for Claude Code and Codex. | **C** |
| 8 | remote MCP · status | deferred | Remote MCP and web connectors are deferred. |  |
| 9 | hosting · web and API | a single Render free service | Hosting is a single Render free service serving the Streamlit frontend and the API from one domain | **C** |
| 10 | hosting · database and auth | Supabase free | with Supabase free for database and auth. | **C** |
| 11 | SCR-023 triggers · status | not built for this delivery | The SCR-023 trigger design (D-57) is not built for this delivery |  |
| 12 | confidence High · rule | two or more independent roots including a trusted source | High = two or more independent roots including a trusted source | **C** |
| 13 | confidence Medium · rule | one trusted root, or two untrusted | Medium = one trusted root, or two untrusted |  |
| 14 | confidence Low · rule | one untrusted root | Low = one untrusted root |  |
| 15 | echo · effect on confidence | never adds | Echoes never add (BR-013). | **C** |

## Render blueprint (`render.yaml`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 16 | Render service · plan | free | plan: free |  |
| 17 | Render service · region | singapore | region: singapore |  |
| 18 | Render service · deployed branch | main | branch: main |  |
| 19 | Render service · health check path | /api/health | healthCheckPath: /api/health |  |
| 20 | Render service · auto deploy trigger | after GitHub checks pass | autoDeployTrigger: checksPass |  |

## Container definition (`Dockerfile`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 21 | container · base image | python:3.12-slim | FROM python:3.12-slim |  |
| 22 | container · processes | one process for web, sign-in and API | # One process serves web, sign-in routes and API (SCR-024 D-64). |  |
| 23 | container · access log | disabled | # --no-access-log: sign-in callback addresses carry one-time codes. |  |

## Deployment notes (`deploy/README.md`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 24 | free service · idle behaviour | sleeps after 15 idle minutes | The free service sleeps after 15 idle minutes | **C** |
| 25 | database migrations · policy | expand-only | Migrations are expand-only. |  |
| 26 | local secrets · location | outside the repository and OneDrive | Local secrets are kept outside the repository and outside OneDrive |  |
| 27 | rollback · method | Render rollback to an earlier deploy | Render → the service → Events → an earlier successful deploy → Rollback. |  |

## Pilot notice (`ebrain/api/notice.py`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 28 | pilot · end | 26 Dec 2026, 08:00 IST | This pilot ends 26 Dec 2026, 08:00 IST. | **C** |
| 29 | pilot data · deletion | 9 Jan 2027, 08:00 IST | Its data is deleted on 9 Jan 2027, 08:00 IST. | **C** |
| 30 | Forget · reversibility | cannot be undone | Forget cannot be undone. |  |

## Known limitations (`docs/known-limitations.md`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 31 | account unban · effect on old sessions | sessions issued before the ban work again | Unbanning an account restores its earlier sessions |  |
| 32 | account deletion · effect on E-BRAIN data | data stays stored | Deleting an account does not delete its E-BRAIN data |  |
| 33 | retrieval · method | keyword | Retrieval is by keyword: a question that shares no word with a memory finds nothing. | **C** |
| 34 | memory engine · value comparison | as text | The engine compares values as text. |  |

## Memory Mesh V2 decisions (`docs/scr/SCR-025-memory-mesh-v2.md`)

| # | Memory | Value | Exact quote | Codex |
|---|---|---|---|---|
| 35 | Mesh V2 · feature freeze | 4 Dec 22:00 IST | The feature freeze moves to 4 Dec 22:00 IST for Memory Mesh V2 only. |  |
| 36 | Mesh V2 · scope | source grouping, four semantic zoom levels, universal Find, Focus mode | source grouping, four semantic zoom levels, universal Find, Focus mode | **C** |
| 37 | Shared centre · meaning | several contributing sources in one authorized workspace | Shared means several contributing sources inside one authorized workspace, never access across users | **C** |
| 38 | Mesh renderer · choice | Canvas, subject to prototype approval | The Canvas renderer is provisionally approved. |  |
| 39 | local-first storage · status | future direction, not implemented | The local-first research is accepted as future direction |  |
| 40 | Forget protection in migration · loss | not accepted | Losing earlier Forget protection in a migration is not accepted |  |
| 41 | hosted export · priority | priority roadmap | Hosted export and account-level data deletion are priority roadmap items. |  |
