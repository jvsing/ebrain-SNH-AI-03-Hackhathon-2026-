# Website Frontend Renewal — detailed implementation plan

Status: **PLAN → IMPLEMENTATION** (4 Dec 2026, IST). Branch: `website-frontend-renewal` (renamed from
`homepage-renewal-itr-1`, carrying commit `97e524c`). Source design contract:
`c:\Users\jaiva\Downloads\EBRAIN_WEBSITE_DESIGN_SYSTEM.md`. Progress and final context are recorded separately in
`docs/website-frontend-renewal-progress.md`.

## 0. Non-negotiable boundary

**No backend change.** No edits to `ebrain/engine/`, `ebrain/db/`, migrations, auth, API contracts, CLI, or deployment.
No new service, no new runtime dependency, no third-party browser request. Every value shown (counts, statuses,
confidence, account IDs, evidence links) comes from the existing API through `ApiClient`. A UI change never writes
to memory or changes a route/permission. Text from a person, agent or server record reaches the page only through
`plain()` / `block()`; only package-authored strings reach markdown or `st.html`.

## 1. Framework audit (what Streamlit 1.68 allows)

| Design target | Streamlit capability | Decision |
|---|---|---|
| Exact color tokens, surfaces, borders, radii, fonts | `.streamlit/config.toml` tier-1 theming: `backgroundColor`, `secondaryBackgroundColor`, `textColor`, `primaryColor`, `linkColor`, `borderColor`, `baseRadius`, `buttonRadius`, semantic colors, `[theme.dark.*]` / `[theme.light.*]`, `showWidgetBorder`, `sidebar.backgroundColor` | **Implement** in config. All values are supported config keys, not CSS hacks. |
| Light / Dark / System toggle at runtime | No supported runtime theme API. Theme is resolved at process start from config. | **Defer**, document. Both themes are defined in config and can be selected by changing `base`; no in-app preference is faked. |
| Inter Variable font from a local/hosted file | `theme.font`, `theme.fontFaces` exist, but no font file is bundled and fetching one is a third-party request. | **Use system sans stack** (`font = "sans serif"`), document deviation. No web font request. |
| Lucide icons in navigation | `st.navigation` labels are plain strings; no custom icon slot. | **Defer icons**; keep text-only labels (already consistent and accessible). No emoji. |
| Inverse Knowledge Map panel with SVG artwork | `st.html()` is a first-class API; inline styles and inline SVG are authored strings; `unsafe_allow_javascript` is explicit for the Ctrl+K helper. | **Implement** with `st.html`. Panel never fetches a graph. |
| Ctrl+K / Cmd+K focus | `st.html(..., unsafe_allow_javascript=True)` with a small keydown listener that focuses the search input by its accessible label; `preventDefault` so Streamlit's own palette does not take it. | **Implement best-effort**; document that it relies on the input's accessible label and is not a backend feature. |
| Search submit on Enter | `st.form(enter_to_submit=True)` with a text input and a small submit action. | **Implement.** Hand-off sets `ask_question` and calls `ctx.go("ask")` — the existing Ask page does retrieval. |
| Grouped navigation sections | `st.navigation` accepts a mapping of section header → pages. | **Implement** 3 groups: Workspace, Investigation, System. Routes and titles unchanged. |
| Account menu at bottom with compact actions | `st.sidebar` block after navigation with a caption and two small buttons. `st.popover` exists but would hide buttons from existing tests. | **Implement compact visible block**; keep button labels so existing tests and flows keep working. |
| 240 px sidebar / 32 px gutters / responsive breakpoints / 1280 px max width | `st.set_page_config(layout=...)` is global and one-way; no supported per-page width, gutter, breakpoint or sidebar-width API. | **Defer**; document. Do not inject CSS against framework internals. |
| Full page-by-page redesign | Feasible within this iteration: Home (mandatory section) + shell + theme tokens + compact shared lists. | **Scope iteration 1** to Home and shell; document remaining pages as follow-up. |

## 2. Iteration 1 scope

1. `.streamlit/config.toml`: map the design tokens to supported Streamlit theme config for both bases.
2. `ebrain/web/ui/home.py`: rebuild around the **mandatory Section 8** composition in both modes.
3. `ebrain/web/ui/shell.py`: grouped navigation; same ten routes, same titles.
4. `ebrain/web/streamlit_app.py`: compact sidebar account block; keep the exact session actions.
5. `tests/web/test_web_pages.py` and `tests/web/test_web_signin.py`: update Home assertions, add checks for the
   mandatory copy, decorative-only SVG, search hand-off and navigation groups.
6. `docs/website-frontend-renewal-progress.md`: final progress, context, deviations and verification record.

## 3. Mandatory Home section (exact order and copy)

This replaces the earlier "first-run hero" ordering: the approved section is always first, in both modes.

```text
Home                                     ← H1, 32 px / 600
Your personal memory workspace.          ← subtitle, 15–16 px

┌──────────────────────────────────────────────────────────────┐
│ ⌕  Search or ask your memory...                      Ctrl K │  ← form, search input, subtle submit
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│ KNOWLEDGE MAP                            ●                   │
│ Explore your memory.                 ●   │   ●               │  ← inverse panel (black in light,
│ Discover connections and trace evidence.  ●───●               │    white in dark), decorative SVG
│ Open Memory Mesh →                     ● ╱   ●               │
└──────────────────────────────────────────────────────────────┘

Recent memories                                       View all →
Recent sessions                       Conflicts / Needs attention
```

- Exact strings: `Home`, `Your personal memory workspace.`, `Search or ask your memory...`, `Ctrl K`, `KNOWLEDGE MAP`,
  `Explore your memory.`, `Discover connections and trace evidence.`, `Open Memory Mesh →`.
- The search uses a Streamlit form with `enter_to_submit=True`. On submit: store the query in `ask_question` and
  `ctx.go("ask")`. No new endpoint, no fabricated results, no claim that a new search service exists.
- The panel is emitted with `st.html` using inline styles derived from `st.get_option("theme.base")`; it contains no
  user text, no link to a fetched graph, and an `aria-hidden="true"` monochrome SVG with a central node, seven outer
  nodes and thin edges. It never renders stored records.
- `Ctrl+K` / `Cmd+K` listener is injected once, focuses the input by `aria-label`, and is harmless if the selector
  changes.
- Below the panel: compact Recent memories (subject · predicate, status, confidence, inline value, one link per
  row), Recent sessions (title, source, project, date, one link), and Conflicts (actual count + review link only when
  non-zero). `View all →` uses the existing Ask page (search) or Sources page as the honest equivalent; it is not a
  new route.
- Synthetic demo loader, account IDs and detailed `/ready` status move below those sections into a collapsed
  "Workspace tools" expander. The demo still needs its consent checkbox and writes only through the existing
  `load_demo()` call.

## 4. Theme configuration mapping

Set `[theme] base = "dark"` (matches the supplied screenshot) with both palettes defined:

| Token | Light | Dark | Streamlit key |
|---|---|---|---|
| Canvas | `#FFFFFF` | `#000000` | `backgroundColor` |
| Sidebar / surface | `#F7F7F7` | `#101010` | `secondaryBackgroundColor`, `sidebar.backgroundColor` |
| Heading / body | `#111111` / `#404040` | `#F5F5F5` / `#D4D4D4` | `textColor` (single Streamlit text token) |
| Primary action | `#000000` | `#FFFFFF` | `primaryColor` |
| Link / focus | `#2455D6` | `#8AB4FF` | `linkColor` |
| Border | `#E5E5E5` | `#292929` | `borderColor` |
| Inverse emphasis | `#000000` | `#FFFFFF` | applied only in the Home panel via `st.html` |
| Radius | 8 px | 8 px | `baseRadius`, `buttonRadius` |

Semantic status colors are mapped to Streamlit's `greenColor`/`yellowColor`/`redColor`/`blueColor` families where they
exist; the app's own notice glyphs remain the primary signal (never color alone). Streamlit has no per-token control
for all 20+ design tokens; unmapped ones are documented, not faked with CSS.

## 5. Shared rules and safety

- All new package text lives in source files; no user/server data in `st.markdown` or `st.html`.
- Keep widget keys (`demo_agree`, `demo_load`) and button labels used by tests.
- Keep `load()` failure handling: a failed read is never shown as "no memories".
- Do not add caching; a cached read would show stale data after a write.
- Do not change `st.set_page_config` (global, affects the Mesh canvas).

## 6. Test plan

- Existing: `test_demo_data_is_loaded_only_after_agreeing`, `test_every_page_stays_honest_when_the_server_has_none_of_the_operations`,
  `test_a_failed_read_shows_a_safe_reason_and_retry`, `test_stored_text_is_never_interpreted_as_markup`, sign-in
  button tests — must remain green.
- New Home tests: exact copy of the mandatory section present; decorative SVG marked `aria-hidden` and contains no
  record data; search form hands off to Ask without a POST from Home; inverse panel colors follow `theme.base`;
  synthetic/account/status controls are collapsed; compact rows show no reason-code metadata; no write on open.
- Shell test: navigation still has exactly ten routes with the original titles, grouped in three sections.
- Full suite, ruff, format, mypy. Contract check is unchanged (no contract edits).

## 7. Definition of done for iteration 1

- [ ] Home shows the exact approved section first, in both empty and populated workspaces.
- [ ] Search submits via Enter/action into the existing Ask page, preserving the query.
- [ ] Inverse panel is pure black in light theme and pure white in dark theme; artwork is decorative and labelled.
- [ ] Ten navigation routes and all session actions work as before; navigation is grouped.
- [ ] No backend, contract, dependency or deployment change.
- [ ] Tests and static checks pass; deviations and unverified items are recorded in the progress file.
