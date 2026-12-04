# Website Frontend Renewal — progress and context

State: **iterations 1 and 2 implemented on the branch, not merged, not deployed** (4 Dec 2026, IST).
Branch: **`website-frontend-renewal`** (renamed from `homepage-renewal-itr-1`; it contains the earlier Home
iteration commits and this one). Local preview: **http://127.0.0.1:8000** (loopback only).

## Context

- Design contract: `c:\Users\jaiva\Downloads\EBRAIN_WEBSITE_DESIGN_SYSTEM.md` (owner handoff, 4 Dec). Section 8 is
  mandatory: exact Home copy, an interactive search field and an inverse-color Knowledge Map panel.
- Detailed plan written **before** implementation: `docs/website-frontend-renewal-plan.md`.
- Earlier iteration spec: `docs/home-renewal-itr-1.md`. It is superseded where this design contract differs (the
  approved Section 8 now comes first in both modes; the "first-run hero" no longer leads the page).
- Project constraints: `PROGRESS.md` and `docs/memory-mesh-v2.md` §0. No backend, contract, auth, engine, CLI,
  dependency or deployment change. No third-party browser request. No fabricated data.

## What was implemented

| Area | File | Change |
|---|---|---|
| Theme tokens | `.streamlit/config.toml` | Pure black/white canvases, neutral surfaces, inverse emphasis, link/focus colors, status hues, 8 px radius and widget borders, for **both** `theme.dark.*` and `theme.light.*`. Only supported Streamlit config keys; no CSS against internals, no web font. |
| Mandatory Home section | `ebrain/web/ui/home.py` | Exact H1 `Home`, subtitle `Your personal memory workspace.`, full-width search form (`Search or ask your memory...`, `type="search"`, Enter to submit), `Ctrl K` hint, inverse Knowledge Map panel with decorative monochrome SVG (central node + 7 outer nodes, `aria-hidden="true"`), and the `Open Memory Mesh →` page link. |
| Search behavior | `ebrain/web/ui/home.py` | Submit stores `ask_question` and navigates to the existing Ask page. No new endpoint, no POST from Home, no fabricated results. `Ctrl/Cmd+K` focuses the field via a static best-effort script. |
| Home below the panel | `ebrain/web/ui/home.py` | Compact Recent memories (5 rows, inline value, one link), Recent sessions (5 concise rows), Conflicts (actual count + review link). Setup data, account IDs and `/ready` status moved into a collapsed `Workspace tools` expander. Existing `load()` failure states preserved. |
| Navigation | `ebrain/web/ui/shell.py` | Same ten routes and titles, grouped into **Workspace** (Home, Ask, Add, Sources), **Investigation** (Conflicts, History, Evidence, Mesh) and **System** (Agent setup, Coming soon). |
| Account controls | `ebrain/web/streamlit_app.py` | Rendered after navigation so they sit at the bottom of the sidebar, in a compact two-column row. Button labels and sign-out behavior untouched. |
| Tests | `tests/web/test_web_pages.py` | New checks for exact Home copy, panel inversion in both themes, decorative-only SVG, wired shortcut, search hand-off, five-row cap, grouped routes. Earlier Home tests updated to the new composition. |

## Backend integrity

No changes to `ebrain/engine/`, `ebrain/db/`, migrations, auth, API, contracts, CLI, settings, deployment or
requirements. No new API call from Home; the only write remains the existing consent-gated `load_demo()`. The
contract file was not touched, so no contract regeneration was needed. Every value shown comes from the existing API.
Stored text still reaches the page only through `plain()` / `block()`; only package text goes to markdown or
`st.html`.

## Verification (actual)

- `pytest`: **447 passed, 75 skipped** in 116 s. The 75 skips are the usual database-dependent tests (no
  disposable PostgreSQL 17 available here); they are **not** claimed as passed.
- `ruff check`, `ruff format --check`, `mypy`: all pass (81 source files type-checked).
- Web + sign-in suites specifically: all pass, including the notice flow, session check, sign-out, demo consent,
  failed-read honesty and hostile-text literal rendering.
- Local service: HTTP 200 at `http://127.0.0.1:8000`, started with the existing local env file. GitHub sign-in from
  port 8000 still needs the owner to add `http://127.0.0.1:8000/ebrain-auth/callback` to Supabase redirect URLs.
- **Not verified:** live/deployed behavior, a real browser visual check of both themes, and the 75 skipped DB tests.

## Deviations and limitations (documented, not silently faked)

1. **Theme preference toggle is not built.** Streamlit resolves theme at process start; there is no supported
   runtime theme API. Both palettes are defined in config — change `base` to `light` and restart. No in-app
   Light/Dark/System control is faked.
2. **No Inter Variable / Geist Mono font file.** No font is bundled and downloading one would be a third-party
   request. The system sans-serif stack is used via `theme.font`.
3. **No Lucide icons in navigation.** `st.navigation` titles are plain strings. Labels remain visible; no emoji or
   mixed icon family was introduced.
4. **CTA placement.** Streamlit cannot nest a `st.page_link` inside raw HTML. The inverse panel visual and the real
   keyboard-accessible `Open Memory Mesh →` link are adjacent rather than nested; a plain `<a>` was rejected because
   a full page load would end the in-memory session.
5. **Ctrl/Cmd+K is best-effort.** It focuses the field through its accessible label. If Streamlit changes that DOM
   attribute the shortcut stops working; the hint remains visible and the field remains usable by click/tab.
6. **"View all →"** on Recent memories points to the existing Ask Memory search interface; there is no all-memories
   route in this product. No new route was invented.
7. **Sidebar width, 32 px gutters, 1280 px max-width, breakpoints and per-page padding** are not implemented:
   `st.set_page_config(layout=...)` is global and affects the Mesh canvas. No framework-internal CSS was injected.
8. **Page-by-page restyle is not done.** Ask, Add, Sources, Conflicts, History, Evidence, Mesh, Agent setup and
   Coming soon keep their existing layouts. This iteration is Home + shell + theme tokens only.
9. **Light theme has not been visually checked** in a real browser. The inverse colors are verified by a pure
   function test and by config values, not by screenshot.
10. **No before/after screenshots** were captured; the owner's browser check after sign-in is the visual gate.

## Next steps when resumed

1. Owner adds the port-8000 redirect in Supabase if a local sign-in is wanted, then checks Home in a browser in both
   themes (config `base` change + restart for light).
2. Capture screenshots and decide on iteration 2: shared components across the remaining pages, or a supported
   theme-preference mechanism.
3. Only after the owner's approval: merge/deploy. `[skip render]` is on the implementation commit, so this branch
   never triggers a deploy by itself.

## Iteration 2 — remaining pages, 3D Mesh untouched

Owner instruction: proceed with the other pages but **do not touch the 3D Memory Mesh / Knowledge Map**, which was
built with difficulty. No file under `ebrain/web/mesh/`, no `ebrain/web/ui/mesh_page.py`, no graph contract or
Mesh API code was changed in this iteration or the previous one. The Home inverse Knowledge Map panel is unchanged.

| Page | Change (visual only) |
|---|---|
| Ask Memory | Page subtitle; optional narrowing (project, scope, clocks) folded into one disclosed group so the question and answer lead; primary Ask action. |
| Add Memory | Page subtitle; required fields marked with `*`; one primary Save action, secondary Preview, tertiary Reset. Form keys and validation logic untouched. |
| Sources and sessions | Page subtitle; compact one-line list rows with correct singular/plural evidence count; full metadata remains on the detail view. Filter and Refresh share one row. |
| Conflicts | Page subtitle; two sides shown side by side (stacked when more than two) for comparison; filter and Refresh share one row. Read-only behaviour unchanged. |
| History, Evidence, Agent setup, Coming soon | Page subtitles added through the shared `header()` helper; structure, controls and text retained. |

New tests: subtitles on nine pages; compact Sources rows with detail metadata preserved; disclosed but reachable Ask
narrowing; navigation groups. Full suite after iteration 2: **458 passed, 75 skipped** (the same database-dependent
skips, not claimed as passed). ruff, format and mypy still pass. No contract, engine, auth, DB, CLI, dependency,
deployment or Mesh file changed.

Still not done from the design contract: runtime theme preference, bundled fonts, navigation icons, sidebar width /
gutter / breakpoint geometry, per-page responsive checks, before/after screenshots, and browser verification of the
light theme. These remain documented limitations, not silent substitutions.
