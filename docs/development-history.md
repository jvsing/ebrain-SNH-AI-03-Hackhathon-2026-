# Development history

The MVP 1 development of E-BRAIN in the order it reached the repository, from 3 Dec to 6 Dec 2026. The order is the
order of merging (a closed pull request is placed at the time it was closed). The pull request numbers, commits and
timestamps are unchanged. Only titles, descriptions, labels and assignees were standardized on 6 Dec 2026, and every
pull request carries a comment that says what the retrospective review covered. The original titles and descriptions
are kept in each pull request's collapsed "Original description" section and in
[archive/pr-original-metadata.json](archive/pr-original-metadata.json).

All of these belong to **MVP 1**. How to name new work: [CONTRIBUTING.md](../CONTRIBUTING.md).

## Sequence

| Sequence | PR | Development milestone | Purpose | Status |
|---|---|---|---|---|
| 1 | [#1](https://github.com/jvsing/ebrain/pull/1) | Project foundation | First attempt at the walking skeleton; closed and replaced by #2 after a CI password finding. | Closed, superseded by #2, 2026-12-03 |
| 2 | [#2](https://github.com/jvsing/ebrain/pull/2) | Project foundation | One service, GitHub sign-in, API contract, database baseline, CI and deployment configuration. | Merged, 2026-12-03 |
| 3 | [#3](https://github.com/jvsing/ebrain/pull/3) | Project foundation | Keep local secrets out of synchronized folders and the repository. | Merged, 2026-12-03 |
| 4 | [#5](https://github.com/jvsing/ebrain/pull/5) | Project foundation | Add the progress and handoff file. | Merged, 2026-12-03 |
| 5 | [#6](https://github.com/jvsing/ebrain/pull/6) | Core memory engine | Deterministic rule-based engine that decides what becomes a memory. | Merged, 2026-12-04 |
| 6 | [#7](https://github.com/jvsing/ebrain/pull/7) | User interface | Essential website pages and the Coming Soon component. | Merged, 2026-12-04 |
| 7 | [#8](https://github.com/jvsing/ebrain/pull/8) | Memory visualization | Interactive 3D graph of stored memories. | Merged, 2026-12-04 |
| 8 | [#9](https://github.com/jvsing/ebrain/pull/9) | Data access and APIs | Scoped data access and the memory, retrieval, evidence and Forget API. | Merged, 2026-12-04 |
| 9 | [#10](https://github.com/jvsing/ebrain/pull/10) | Agent integrations | Command-line sign-in and local MCP bridge for Claude Code and Codex. | Merged, 2026-12-04 |
| 10 | [#4](https://github.com/jvsing/ebrain/pull/4) | Deployment | Pre-deploy fixes; completes the split application and the first full deployment. | Merged, 2026-12-04 |
| 11 | [#11](https://github.com/jvsing/ebrain/pull/11) | Deployment | Record the first full deployment and its hosted preflight. | Merged, 2026-12-04 |
| 12 | [#12](https://github.com/jvsing/ebrain/pull/12) | Testing and validation | Live acceptance and sign-in check scripts, with walkthrough results. | Merged, 2026-12-04 |
| 13 | [#13](https://github.com/jvsing/ebrain/pull/13) | Testing and validation | Transcripts of real Claude Code and Codex continuity round trips. | Merged, 2026-12-04 |
| 14 | [#14](https://github.com/jvsing/ebrain/pull/14) | Security and isolation | Live tenant-isolation and account-state checks. | Merged, 2026-12-04 |
| 15 | [#15](https://github.com/jvsing/ebrain/pull/15) | Quality fix | Make the Ask Memory scope choices work. | Merged, 2026-12-04 |
| 16 | [#16](https://github.com/jvsing/ebrain/pull/16) | Security and isolation | Document known security and retention limitations. | Merged, 2026-12-04 |
| 17 | [#17](https://github.com/jvsing/ebrain/pull/17) | Memory visualization | Own renderer with source clusters, semantic levels, evidence view and Focus. | Merged, 2026-12-04 |
| 18 | [#18](https://github.com/jvsing/ebrain/pull/18) | Memory visualization | Mesh search through Ask and per-record quotes and history. | Merged, 2026-12-04 |
| 19 | [#19](https://github.com/jvsing/ebrain/pull/19) | Agent integrations | Download the command-line client from the Agent setup page. | Merged, 2026-12-04 |
| 20 | [#20](https://github.com/jvsing/ebrain/pull/20) | Agent integrations | One command connects Claude Code and Codex. | Merged, 2026-12-04 |
| 21 | [#21](https://github.com/jvsing/ebrain/pull/21) | Agent integrations | Honest first use, opt-in session capture and approved restore. | Merged, 2026-12-04 |
| 22 | [#22](https://github.com/jvsing/ebrain/pull/22) | Release hardening | Pin a dependency whose new release broke every API request. | Merged, 2026-12-04 |
| 23 | [#23](https://github.com/jvsing/ebrain/pull/23) | Release hardening | Release record and the owner's testing manual. | Merged, 2026-12-04 |
| 24 | [#24](https://github.com/jvsing/ebrain/pull/24) | Repository standardization and handoff | Locked dependencies, tidy structure, guided Agent setup, handoff documents. | Merged, 2026-12-05 |
| 25 | [#25](https://github.com/jvsing/ebrain/pull/25) | Frontend migration to React | React application with a Streamlit rollback switch. | Merged, 2026-12-05 |
| 26 | [#26](https://github.com/jvsing/ebrain/pull/26) | Frontend migration to React | Split sign-in, light theme and plain-language conflict views. | Merged, 2026-12-06 |
| 27 | [#27](https://github.com/jvsing/ebrain/pull/27) | Frontend migration to React | Sign-in balance, official logo, theme controls, Home graph. | Merged, 2026-12-06 |
| 28 | [#28](https://github.com/jvsing/ebrain/pull/28) | Frontend migration to React | Full-width sign-in hero and cleaned video. | Merged, 2026-12-06 |

Merged pull requests: 27. Closed without merging: 1 (#1).

The six pieces #4 and #6 to #10 are one application that was split into parts so that each could be checked on its own;
they were merged in order and deployed together once #4 completed the set.

## Milestones in plain words

1. **Project foundation (#1, #2, #3, #5):** a deployable service with GitHub sign-in, a contract and a database baseline.
2. **Core memory engine (#6):** the rules that decide what becomes a memory.
3. **User interface, visualization, data access and agent integration (#7 to #10):** the website, the Memory Mesh, the API and the command-line bridge.
4. **Deployment, testing and security (#4, #11 to #16):** the first deployment, live checks, real agent round trips, tenant isolation and the recorded limits.
5. **Memory Mesh V2 and agent onboarding (#17 to #21):** a rebuilt Mesh, one-command connection and opt-in session capture.
6. **Release hardening and handoff (#22 to #24):** a dependency pin, release records, locked dependencies and a tidy repository.
7. **Frontend migration (#25 to #28):** the React interface with a Streamlit rollback switch, and the sign-in and theme refinements.

## Original and current titles

| PR | Original title | Current title |
|---|---|---|
| [#1](https://github.com/jvsing/ebrain/pull/1) | S00 walking skeleton + C0 contract (integration checkpoint) | feat(platform): [MVP 1] Add walking skeleton and API contract (superseded by #2) |
| [#2](https://github.com/jvsing/ebrain/pull/2) | S00 walking skeleton + C0 contract (integration checkpoint) | feat(platform): [MVP 1] Add walking skeleton, GitHub sign-in and API contract |
| [#3](https://github.com/jvsing/ebrain/pull/3) | fix(s00): keep local secrets outside OneDrive and the repository | security(secrets): [MVP 1] Keep local secrets outside synchronized folders and the repository |
| [#4](https://github.com/jvsing/ebrain/pull/4) | 6/6: pre-deploy fixes and progress notes (merge after parts 1-5) | fix(web): [MVP 1] Apply pre-deploy fixes for sign-in return links, memory status and licence texts |
| [#5](https://github.com/jvsing/ebrain/pull/5) | docs: progress checkpoint and handoff | docs(handoff): [MVP 1] Add the progress record and handoff file |
| [#6](https://github.com/jvsing/ebrain/pull/6) | 1/6: S02 deterministic memory engine | feat(memory): [MVP 1] Implement deterministic memory engine |
| [#7](https://github.com/jvsing/ebrain/pull/7) | 2/6: S05 web pages and Coming Soon | feat(web): [MVP 1] Add essential web pages and Coming Soon component |
| [#8](https://github.com/jvsing/ebrain/pull/8) | 3/6: S06 3D Memory Mesh and integration fixes | feat(visualization): [MVP 1] Introduce interactive 3D Memory Mesh |
| [#9](https://github.com/jvsing/ebrain/pull/9) | 4/6: S01 data access and S03 API | feat(api): [MVP 1] Add scoped data access and the memory, retrieval, evidence and Forget API |
| [#10](https://github.com/jvsing/ebrain/pull/10) | 5/6: S04 command-line sign-in and MCP bridge | feat(integration): [MVP 1] Add CLI authentication and MCP bridge |
| [#11](https://github.com/jvsing/ebrain/pull/11) | docs: T2 checkpoint, full application deployed | docs(deployment): [MVP 1] Record the first full deployment and hosted preflight |
| [#12](https://github.com/jvsing/ebrain/pull/12) | docs+test: T3 live walkthrough results and live check scripts | test(deployment): [MVP 1] Add live acceptance and sign-in check scripts with walkthrough results |
| [#13](https://github.com/jvsing/ebrain/pull/13) | docs: T4 real agent continuity, transcripts and progress | docs(integration): [MVP 1] Record real Claude Code and Codex continuity transcripts |
| [#14](https://github.com/jvsing/ebrain/pull/14) | docs+test: T5 account isolation and security results | test(security): [MVP 1] Validate tenant isolation and account-state handling |
| [#15](https://github.com/jvsing/ebrain/pull/15) | fix(ask): make the Ask Memory scope choices work (B9) | fix(memory): [MVP 1] Resolve Ask Memory scope selection |
| [#16](https://github.com/jvsing/ebrain/pull/16) | docs: B9 checkpoint and known security and retention limitations | docs(security): [MVP 1] Document known security and retention limitations |
| [#17](https://github.com/jvsing/ebrain/pull/17) | Memory Mesh V2, stage 1: source clusters, semantic levels, evidence view and Focus | feat(visualization): [MVP 1] Rebuild Memory Mesh with source clusters, semantic levels and evidence view |
| [#18](https://github.com/jvsing/ebrain/pull/18) | Memory Mesh V2, stage 2: Find through Ask and record history | feat(visualization): [MVP 1] Add Memory Mesh Find through Ask and record history |
| [#19](https://github.com/jvsing/ebrain/pull/19) | Download the command-line tool from the Agent setup page | feat(integration): [MVP 1] Offer the command-line client as a download from Agent setup |
| [#20](https://github.com/jvsing/ebrain/pull/20) | Connect a coding agent with one command; minimal Agent setup page | feat(integration): [MVP 1] Add one-command agent connection and a minimal Agent setup page |
| [#21](https://github.com/jvsing/ebrain/pull/21) | Honest first use, opt-in session capture and approved restore of earlier sessions | feat(integration): [MVP 1] Add opt-in session capture, honest first use and approved session restore |
| [#22](https://github.com/jvsing/ebrain/pull/22) | Pin opentelemetry-api 1.45.3 (release blocker) | build(dependencies): [MVP 1] Pin opentelemetry-api 1.45.3 to unblock the release |
| [#23](https://github.com/jvsing/ebrain/pull/23) | docs: SCR-027 release record and testing manual | docs(release): [MVP 1] Add the capture release record and the owner testing manual |
| [#24](https://github.com/jvsing/ebrain/pull/24) | Final refinement, repository standardization and release audit | refactor(repository): [MVP 1] Standardize repository structure, lock dependencies and refine the website |
| [#25](https://github.com/jvsing/ebrain/pull/25) | Migrate E-BRAIN to React with a Streamlit rollback switch | feat(frontend): [MVP 1] Migrate the web application to React with a Streamlit rollback switch |
| [#26](https://github.com/jvsing/ebrain/pull/26) | Before G4: sign-in, light theme and plain-language conflicts | feat(frontend): [MVP 1] Add split sign-in, light theme and plain-language conflict views |
| [#27](https://github.com/jvsing/ebrain/pull/27) | Refine E-BRAIN sign-in and workspace UI | feat(frontend): [MVP 1] Refine sign-in balance, logo, theme controls and Home graph |
| [#28](https://github.com/jvsing/ebrain/pull/28) | Sign-in hero layout and clean video | feat(frontend): [MVP 1] Add full-width sign-in hero and clean sign-in video |
