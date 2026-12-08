# E-BRAIN: progress and handoff

**8 Dec 2026: Phase 1 and 2 are live** (`main` `c444e41`, database `0004`; preflight, snapshot comparison and live
acceptance 84/84 passed). Remote MCP is on with the access list on the owner only; Import is off. **Security tests
are deferred by the owner and not passed** (DR-13). The Connect page was redesigned (DR-14). Next: real connector
tests with the [testing manual](docs/connector-testing-manual.md); none has passed yet.

**7 Dec 2026, later: release sequence revised, waiting for the owner's approval.** Testing moves to production
behind an account allowlist (DR-12). Added: `EBRAIN_REMOTE_ALLOW`, `scripts/release_db.py` (verified backup, then
migrations; rehearsed locally) and `scripts/remote_probe.py`. PR #40 is not merged; production is unchanged. The
test counts below were taken before these additions.

**7 Dec 2026, evening: ready for the Phase 1 and 2 release.** Owner decision: remote MCP and the Connect page go
live; Import stays off (DR-11). `main` (`52c1e03`, conflict screens, live) is merged into `develop` (PR #37), and
`develop` is promoted to `staging`. Local run on the merged code: 796 passed, 1 failed, 0 skipped (a Mesh 3D
browser test that times out intermittently on this laptop); local acceptance 100/100. Next: the owner follows the
[release manual](docs/universal-connect-release-manual.md). The hosted security test and real tool tests are still
to be done. Production is unchanged by this work.

**7 Dec 2026: Universal Connect and Import built, not released.** Remote MCP (PR #32), the Connect page (PR #34) and
import (PR #35) are merged into `develop` at `2a509fa`. Integrated run on it: CI green; local acceptance 100/100;
full suite 780 passed, 2 failed, 0 skipped, both passing on rerun (one local server timeout under load; one test
whose clock is fixed at load time and breaks when the suite runs longer than 5 minutes). `main`, Render and the hosted database (baseline `0002`) are
unchanged. Next: the owner follows the [release manual](docs/universal-connect-release-manual.md) in one session.
Open decision: [reconnecting after sleep](docs/decision-register.md#dr-4-reconnecting-after-sleep-or-restart). Real
tool connections and real export formats are unverified.

**6 Dec 2026, evening IST: repository standardization.** All 28 pull requests have standard titles, descriptions, labels, the owner as assignee and a retrospective review comment ([history](docs/development-history.md)). Permanent branches `develop`, `staging` and `main` hold the same finalized tree; new work enters `develop` ([CONTRIBUTING.md](CONTRIBUTING.md)). The README, architecture diagrams and PR standards checks were added. Production is unchanged: these merges carry `[skip render]`. Gates G5 to G8 are still open and need the owner's approval.

**6 Dec 2026, 11:07 IST · Before G4 deployment live.** Render deployed owner-approved `12b8c28` (PR #26). Streamlit serves `/` and React serves `/new/`. Production preflight and the affected public route, privacy, sign-in and media checks passed. The read-only comparison with G1 matched all workspace IDs before synthetic acceptance. [Render deployment](https://dashboard.render.com/web/srv-dc8pd1uk1f9s73eamv0g/deploys/dep-dcaf900jo6nc73b66ikg) · [Live React preview](https://ebrain-uplb.onrender.com/new/)

**G4 open.** The owner’s manual GitHub sign-in and affected signed-in walkthrough are pending. Complete the 84-check synthetic live run and repeat the G1 ID comparison afterward. G5–G8 retain their existing approval gates. G0–G3 are complete. The earlier 27/27 read-only and 17 owner-reported browser checks apply to `9cb09b6`. [Owner release manual](docs/frontend-migration/owner-release-manual.md#g4--verify-the-deploy-say-g4-approved) · [Release evidence](docs/frontend-migration/release-evidence.md)

**6 Dec 2026: G4 CLOSED.** Owner reported all 7 manual tests passed on the updated UI. With the owner's separate approval: `live_acceptance.py --agent claude-code` **84 passed, 0 failed** (its synthetic data forgotten; clean-up checks passed; log `%USERPROFILE%\.ebrain\g4-acceptance.log`); `workspace_snapshot.py --compare` **Identical by ID.** Next: G5 (needs "G5 approved").

**6 Dec 00:20 IST:** R1 to R5 are complete and verified locally and in GitHub on `600be53` (672 passed, 0 failed, 0 skipped; local acceptance 84/84; all checks green). R6 has not started: it needs the owner's approvals. Next step: the [owner manual](docs/frontend-migration/owner-release-manual.md), starting at G0. Deadline 6 Dec 06:00 IST: if the gates are not done safely by then, production stays as it is.

State on **5 Dec 2026 (IST)**. **Merged baseline: `main` `18053eb`** (PR #24, merge commit with `[skip render]`). The full log of the delivery is in
[docs/archive/progress-history.md](docs/archive/progress-history.md).

## 1. Read this first

1. This file, then [README.md](README.md) and [docs/repository-structure.md](docs/repository-structure.md).
2. [docs/known-limitations.md](docs/known-limitations.md) before promising anything.
3. Development is **closed** after this cycle. Nothing here is a plan to build more without the owner.

## 2. Where things are

| What | State |
|---|---|
| Live service | https://ebrain-uplb.onrender.com runs `main` **`2c6abae`** (PR #22), deployed 4 Dec. Database baseline `0002` |
| `main` | `18053eb` (PR #24: website, repository and documentation cycle). CI passed. **Not deployed** |
| Frontend migration (Streamlit to React) | [Draft PR #25](https://github.com/jvsing/ebrain/pull/25) on `frontend/react-release`. The owner approves each release gate. |
| `website-frontend-renewal` | Merged into `release/handoff`; no separate merge needed |
| Automatic session capture | **Off** on the owner's computer: Claude Code's settings hold no E-BRAIN hook (checked 5 Dec) |
| Owner's local Claude Code connection | **Broken on 5 Dec:** its stored session file is "Access is denied". Fix: [onboarding](docs/onboarding.md). Codex reads fine |

## 3. What PR #24 changed (merged, not yet live)

- Website: guided four-step **Agent setup**; **Add Memory** and **Ask Memory** locked on Home with agent prompts and
  hidden from the menu (add stays reachable from a conflict or a stored session); Home search box removed; grouped
  menu, compact lists, loading bar; light and dark follow the viewer.
- Fixed: Home panel invisible and without artwork; Mesh "synthetic" label unreadable on a light page.
- Repository: MCP server moved to `ebrain/mcp/`; every dependency locked with hashes (image and CI install from the
  lock); old prototype and stale local end-to-end script removed; history moved to `docs/archive/`.
- Documents: README, development, structure, API and MCP, architecture, [demo guide](docs/demo-guide.md).
- Engine, database, API contract, sign-in and migrations: **unchanged**.

## 4. Memory Mesh: checked against stored records

`tests/mesh/test_mesh_truth.py` (real API, disposable PostgreSQL, synthetic data): a newly accepted memory
appears; source and project clusters; a two-source memory is one node in Shared; replacement, contradiction and
dependency edges; old versions readable; node labels, status, confidence and evidence equal the records; cluster
totals add up; Ask answers are nodes of the graph; another account sees nothing; a forgotten memory leaves nodes,
edges and text on the next fetch. **No data defect found.** Levels, Focus, evidence view and Find are covered by the
browser tests; Find and the universe view were also looked at in screenshots.

## 5. Test results

### Owner-reported manual acceptance (before this cycle, on `2c6abae`)

The owner reports **all eight** tests of [docs/testing-manual.md](docs/testing-manual.md) passed: (1) sign-in and
Agent setup, (2) one agent saves, another retrieves, (3) website evidence and Mesh, (4) a changed decision,
(5) an empty project is explained, (6) automatic capture, (7) restoring an earlier session, (8) sign-out. These
were not rerun by the engineer, and **not** on the new website of this cycle.

### Final automated run (5 Dec)

From a **fresh clone** with a new virtual environment installed only from `requirements-dev.lock` (Windows 11,
Python 3.12.10, commit `1bf7a40`):

| Check | Result |
|---|---|
| Full suite with PostgreSQL 17 and real-browser tests | **580 passed, 0 failed, 0 skipped** |
| `tests/local/live_acceptance.py --local` | **84 passed, 0 failed** (disposable database, stand-in auth server) |
| ruff check, ruff format, mypy (88 files), API contract, `pip check` | pass |
| Server start without configuration; health, client package, connect script | pass |
| Clean install of the downloaded client: version, setup lines, capture off, MCP server lists its six tools | pass |
| Registration with the real `claude` program in throwaway settings | connected |
| Image from the clone at 512 MB / 0.1 CPU: health, web page, no out-of-memory | pass |
| gitleaks over the whole history (87 commits) | no leaks found |

After `1bf7a40` one caption on Agent setup and three documents changed (`1703c78`). Rerun on it: web, Mesh and
packaging tests **280 passed, 0 skipped**; ruff, format, mypy and contract pass.

### Production, read-only (5 Dec)

Health 200 (22.7 s, the free service was asleep); readiness ok; hosted preflight: all 11 checks pass (one
informational note); `/connect.ps1`, `/connect.sh` and the client package answer 200; the API schema answers 404;
a private operation without a session answers 401. No live run that writes data was made in this cycle.

### Not verified

The new website on the live service; a live agent running the demonstrations (their payloads are proven on the
engine only); macOS; interactive Claude Code and Codex panels for the demonstrations; non-Chromium browsers,
phones, screen readers; GitHub sign-in through the new build (never automated); rollback; startup time and server
memory on Render.

## 6. Release and rollback

- PR #24 is merged without a deploy. The next merge into `main` **without** `[skip render]` deploys it too.
- After deploy: `python scripts/preflight.py --url https://ebrain-uplb.onrender.com`; sign in and look at Home,
  Agent setup and Mesh.
- Rollback target: the **`2c6abae`** deploy (Render → Events → Rollback), then revert `18053eb` on `main`.
  Never rehearsed.
- The client package changes (the MCP server moved). Installed clients keep working against the server; to update
  one, reinstall it ([testing manual](docs/testing-manual.md) §0).

## 7. Risks the next engineer inherits

1. F1: unbanning restores earlier sessions. F2: deleting a sign-in account keeps its data.
2. Pilot data deletion on 9 Jan 2027, 08:00 IST, is manual.
3. The Supabase `postgres` password sat in a synchronized folder on 3 Dec; a reset is not confirmed.
4. A page reload signs out. One process; performance beyond demonstration size is unmeasured.
5. Never drive GitHub sign-in with automation.
6. Memory rules awaiting owner review: Accepted memories older than 180 days show as Needs review; two agreeing
   unverified sessions reach Medium; Forget removes whole evidence items and refuses the same text for good.

## 8. Owner's computer and accounts

- Client in `%LOCALAPPDATA%\ebrain-cli` (registered in Claude Code and Codex); an older second installation exists
  under `uv tool dir`. Sessions in `%USERPROFILE%\.ebrain\cli`; local secrets in `%USERPROFILE%\.ebrain`.
- Synthetic test data remains in the owner's workspace (for example `synthetic-capture-real`,
  `synthetic-save-real`, `onboarding-demo-shop`, `synthetic-restore-real`, `synthetic-blog-shop`, the demo
  dataset). **Nothing is forgotten without the owner's approval.**
- Hosting: [deploy/README.md](deploy/README.md). Handoff to another engineer needs repository access
  (`jvsing/ebrain`), and, only if they operate it, Render and Supabase access.

## 9. Frontend migration (planned 5 Dec 2026)

**Latest:** the owner narrowed the goal to a React release only. The [release checklist and revised six-step plan](docs/frontend-migration/release-checklist.md) are **approved with C1 to C5**. The coding agent starts from the [execution prompt](docs/frontend-migration/execution-prompt.md); where the notes below differ, that prompt wins.

- 17 owner decisions, 18 pull requests: one per decision into `frontend/integration`, then PR-18 where the owner
  tests everything together, defects are fixed, and the release into `main` is requested.
- Estimate about **19 engineer-days** (not measured). Stop line: if the cutover criteria are not met by
  **18 Dec 2026**, the live site stays on Streamlit (the pilot ends 26 Dec).
- Owner tasks inside the plan: staging after PR-03 (second free Supabase project, second GitHub OAuth app, a
  separate Windows account for agent tests); production steps P1 to P8, each needing approval.
- PR #24 has never been deployed. The first deploy also puts its website changes live unless it is deployed on its
  own first (plan P1).
- Independent review: 20 findings, all addressed, not re-reviewed.
- Carried-over actions are in plan section 17. The Claude Code sign-in repair is still open; automatic capture was
  checked off on 5 Dec; no test data was deleted.

