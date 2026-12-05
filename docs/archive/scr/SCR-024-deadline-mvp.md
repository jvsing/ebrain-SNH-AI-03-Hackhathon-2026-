# SCR-024: Deadline MVP for 5 Dec 2026, 08:00 IST
Raised by: agent, from the owner's deadline-first instruction     Task: delivery planning     Status: Owner approved D-58…D-67 on 3 Dec 2026
Date: 3 Dec 2026

## What conflicts or is unclear

About 36 hours remain and no application code exists. The approved foundation (54 FRs, release gates RG-1…RG-8, MVP 1 and MVP 2) cannot be built and verified before the deadline. The owner approved a reduced deadline MVP. **The foundation documents remain the full product vision and are not changed by this SCR**; their release gates are not claimed for this delivery.

## Decision (owner, 3 Dec 2026)

| ID | Decision |
|---|---|
| D-58 | Deadline MVP scope as listed below: the MUST SHIP list, including a minimal interactive 3D Memory Mesh; stretch order P1…P4; honest Coming Soon previews for deferred features. |
| D-59 | GitHub-only sign-in for this delivery. An account is admitted only with exactly one verified GitHub identity, subject to hosted security verification; otherwise it is denied (fail closed). Google sign-in is deferred. |
| D-60 | One private Personal workspace per user. No Organizations, roles, invitations, grants, sealing or sharing. |
| D-61 | Agent-driven extraction (the approved in-session path, D-17/BR-047); a structured web Add Memory form; synchronous processing. No server-side or platform-funded inference, BYOK or background jobs. |
| D-62 | The CLI authenticates with its own Supabase session through PKCE in the user's browser, one session per agent connection, replacing device-code authorization for this delivery. Every web and agent call is confirmed live with the auth server (D-54), so bans, deletions and sign-outs apply to agents without the SCR-023 triggers. |
| D-63 | Agent integration is a local stdio MCP bridge for Claude Code and Codex. Remote MCP and web connectors are deferred. |
| D-64 | Hosting is a single Render free service serving the Streamlit frontend and the API from one domain, with Supabase free for database and auth. |
| D-65 | A private GitHub repository is created and the pushes needed for deployment are authorized. |
| D-66 | Fallback if secure hosted sign-in cannot be verified: a synthetic-only public demo with isolated, disposable per-browser workspaces and no real data. |
| D-67 | The SCR-023 trigger design (D-57) is not built for this delivery, and its SQL files are not executed. |

These decisions do not by themselves resolve earlier security findings. Each security property needed by the deployed scope is verified before release (see Verification).

## Scope

Status is one of: **Implemented and verified**, **Implemented, not verified**, **Stretch, pending**, **Coming Soon**, **Deferred**. The column records the target; current implementation and verification status is in [PROGRESS.md](../../../PROGRESS.md).

**MUST SHIP** (target: Implemented and verified)

| Feature | Requirements served (in part) |
|---|---|
| GitHub sign-in, browser-bound PKCE, live sessions, retention notice | FR-001, FR-005, FR-050 (notice), NFR-005, D-53…D-55 |
| Private Personal workspace and user isolation | FR-002 (Personal), FR-033, NFR-001 |
| Persistent memory and sessions | FR-021, FR-026 |
| Conflict detection; REPLACE, MODIFY, COEXIST, REJECT, CORROBORATE | FR-025, BR-009…BR-016 |
| Confidence and provenance | FR-026, BR-013, BR-014 |
| Temporal history (Valid at, Known at) | FR-027, BR-032 |
| Self-healing dependents (synchronous) | FR-028, BR-017 |
| Ask Memory (keyword retrieval) | FR-031, FR-034 |
| Evidence on Demand | FR-032, BR-018, BR-043 (single user) |
| Basic Forget | FR-038 (Forget part), BR-020, BR-030 |
| CLI and stdio MCP bridge | FR-006 (amended by D-62), FR-011, FR-012 (context, evidence, submit) |
| Real Claude Code ↔ Codex continuity | FR-016, RG-4 |
| Essential web pages (Ask, Add Memory, Conflicts, History, Sources/Forget, Evidence, Agent setup) | FR-023 (structured), FR-035/039/040 (subset) |
| Interactive 3D Memory Mesh (minimal) | FR-041 subset, Page 09 visual direction |
| Synthetic demonstration dataset through the real pipeline | FR-051 (single-user adaptation) |
| Automated acceptance tests | engine fixtures from E1–E3, isolation and auth checks |
| Public HTTPS deployment | RG-1 (partial) |

**3D Mesh, minimal acceptance:** monochrome X-ray palette (black, charcoal, grey, silver); nodes and edges only from the signed-in user's stored memories and evidence-backed relations; rotate, zoom, pan; select and inspect a node with status and provenance; Evidence on Demand deep link; highlight related nodes; clusters only where stored data supports them. If any of these is not met it is reported as missed; no static or fabricated substitute.

**Confidence rules for this delivery** (fixtures remain regression policy, D-09): High = two or more independent roots including a trusted source; Medium = one trusted root, or two untrusted; Low = one untrusted root; Unknown = none. Echoes never add (BR-013).

**Stretch, in order** (target: Stretch, pending, until delivered)

| Priority | Feature | Constraint |
|---|---|---|
| P1 | Automatic knowledge organization into clusters, with Unclassified | Deterministic from stored subjects, entities and relations; no hard-coded categories; no invented groups (FR-029) |
| P2 | Chat-summary import with preview, edit and approval | Pasted summary is converted through the agent or the structured form; no claimed automatic extraction (FR-015 subset) |
| P3 | Automatic session capture | Explicit opt-in, scoped, secrets filtered, deduplicated, honest status (FR-049 subset) |
| P4 | Deterministic replay harness; per-device connection list; last-active time | FR-052, FR-010 |

**Coming Soon** (one reusable component; text only; no buttons, data, calls or dates). Each shows the feature name, status, what it will do, an example, what users can expect, and why it is not available. Covers: Organization workspaces; member roles and permissions; invitations; sealed-project recovery; Google sign-in; BYOK; background AI processing; repository attachment; advanced import and export; automatic sync; Claude Web; ChatGPT Web; organization knowledge sharing; Structured 2D Knowledge Map; semantic vector search; advanced backup and restore; and any stretch feature not completed. Grouped under one "Coming soon" navigation entry.

**Deferred** (no backend in this delivery): FR-002 Organization part, FR-003, FR-004, FR-007, FR-008, FR-009, FR-010 (beyond P4), FR-013, FR-014, FR-015 (beyond P2), FR-017…FR-020, FR-022 server extraction, FR-024 retraction, FR-029 (beyond P1), FR-030, FR-036 summaries, FR-037 full cards, FR-038 Share, FR-042…FR-048, FR-049 (beyond P3), FR-050 automated shutdown and export, FR-052 (beyond P4), FR-053, FR-054; BR-037…BR-041, BR-044 restore, BR-046 automation, BR-050…BR-052; NFR load target; SCR-023 D-55 recovery tooling and D-57 triggers.

## Release gates for this delivery

| Gate | This delivery |
|---|---|
| RG-1 CI deploy, rollback, INR 0 | Partial: deploy and INR 0; rollback rehearsal if time allows |
| RG-2 two users, isolation, revocation | Partial: two GitHub users, Personal workspaces only |
| RG-3 clean install, attach, import, re-sync | Partial: install and login only |
| RG-4 Claude Code ↔ Codex round trips | Targeted in full |
| RG-5 web connectors | Not targeted |
| RG-6 conflict demo | Partial: single-user demo dataset |
| RG-7 evidence view and denied forwarded link | Partial: MVP evidence page, not the full P09 Evidence View |
| RG-8 every gated FR and 15-user load | Not met |

## Verification required before release

- Hosted: GitHub sign-in; a copied callback establishes no session; signed-out, banned and deleted accounts refused on web and CLI; an account without exactly one verified GitHub identity denied; whether a confirmation e-mail is still sent with the Email provider off.
- A second GitHub account cannot read the first's data through web, API, CLI or Mesh.
- Forget blocks retrieval at once and purges; re-submission rejected.
- A Claude Code → Codex and a Codex → Claude Code round trip on the deployed service, transcripts kept.
- Engine fixtures for the selected E1–E3 cases.

Unverified items are reported as "Implemented, not verified", never as passed.

## Execution order (playbook stages adapted)

| Slice | Content | Depends on | Gate |
|---|---|---|---|
| S00 Walking skeleton | Repository, CI test run, single Render service, Supabase connection, hosted GitHub sign-in with browser binding and live sessions (SPIKE-2 hosted core, SPIKE-5 narrow) | Owner accounts | Public HTTPS URL; sign-in verified; fallback D-66 decided by 23:00 3 Dec |
| C0 Contract | MVP API contract and graph payload, schema subset of the data model | — | Reviewed before S03, S05, S06 start consuming it |
| S01 Identity lite | Notice acknowledgment, Personal workspace bootstrap, identity rule, per-user isolation with forced RLS | S00, C0 | Second account isolated |
| S02 Memory engine | Events, claims, five actions, confidence, provenance, bitemporal, self-healing, Forget rules; pure library with fixture tests | C0 (schema) | Fixtures pass |
| S03 API | Persistence, submit, Ask, Evidence, Forget, history, graph payload | S01, S02 | API acceptance tests |
| S04 CLI and bridge | CLI Supabase sign-in, stdio MCP tools, continuity | S03, SPIKE-1 narrow | Real round trips both ways |
| S05 Web | Essential pages and the Coming Soon component | C0; S03 for live data | Pages against the deployed API |
| S06 3D Mesh | Graph component on the payload contract | C0; S03 for live data | Mesh acceptance above |
| S07 Release | Demo dataset, full acceptance run on the deployed URL, reviewer notes | All MUST | Feature freeze 20:00 4 Dec; no deploys after 06:00 5 Dec |
| Stretch | P1…P4 in order | Green S07 run | Each only after MUST is green |

**Parallel streams, after C0:** (1) infrastructure and hosted auth, S00/S01; (2) engine, S02, which needs only the schema; (3) API and CLI, S03/S04; (4) web and Coming Soon, S05; (5) Mesh, S06. At most three coding agents at once, each in its own worktree with exclusive directories: `ebrain/engine/`, `ebrain/api/` with `ebrain/db/`, `ebrain/cli/`, `ebrain/web/` and `ebrain/web/mesh/`. Shared files (contract, schema, CI) change only through the integrating agent. Integration checkpoints: after C0, at 09:00 and 14:00 on 4 Dec, and at the feature freeze.

**Spikes:** SPIKE-2 hosted core and SPIKE-5 narrow are mandatory in S00; SPIKE-1 (stdio only) in S04; SPIKE-4 in S06; SPIKE-3 and SPIKE-6 deferred. Spike branches are never merged; reusable code is copied.

## Docs updated

This SCR; one status pointer and the D-58…D-67 rows in the PRD decision log. No other foundation document is changed.
