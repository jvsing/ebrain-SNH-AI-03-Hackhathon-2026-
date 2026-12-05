# Home renewal — iteration 1: onboarding-first home

Status: **PROPOSAL** (4 Dec 2026, IST). Branch: `homepage-renewal-itr-1`. No product code changed yet.
Scope: the signed-in **Home** page only. The navigation sidebar, Ask page and all other pages stay as they are in
this iteration. This document is the spec for review; where it differs from `docs/04-ux.md`, this iteration wins.

## 0. Hard rules (inherited from `docs/memory-mesh-v2.md` §0 and the web package rule)

1. Only Streamlit primitives already in use in this package: `title`, `caption`, `subheader`, `text_input`,
   `button`, `page_link`, `columns`, `container(border=True)`, `expander`, `checkbox`, `spinner`, `text`, `code`.
   No new runtime dependency, no custom CSS, no `unsafe_allow_html`, no third-party browser request.
2. Text written by a person, an agent or a server record reaches the page only through `plain()` (`st.text`) or
   `block()` (`st.code`). Only package-authored strings go to markdown/caption/labels.
3. No fabricated content: no demo nodes, fake counts, sample charts or invented examples pretending to be stored
   data. Every number comes from the API response actually received.
4. No changes to contracts, engine, auth, database, CLI or deployment. No new API endpoints.
5. No write on page open. The only write on Home remains the existing, consent-gated `load_demo()`.
6. Widget keys stay `home_`-prefixed so they cannot collide with other pages.

## 1. What is wrong today

From the shared screenshot and `ebrain/web/ui/home.py`:

| Problem | Evidence in the screenshot / code |
|---|---|
| Home duplicates the sidebar | Seven bare `st.page_link` rows repeat seven of the ten sidebar entries, with long descriptive labels and no grouping. The sidebar is already the navigation. |
| No orientation | The first screen says only "Home / Personal workspace · private to you". A newly onboarded user is not told what E-BRAIN does or what to do first. |
| Debug-level cards | `memory_card()` shows status, confidence, project label, scope, layer, valid range, explanation and reason code. Each card is roughly a third of a screen; five of them push everything else below two screens of scrolling. |
| The one action that makes the product real is buried | "Load demonstration data" is inside an expander at the very bottom, under "Recent memories", "Recent sessions" and "Conflicts". Reviewer notes make it step 1; a new user will not find it. |
| Empty workspace looks broken | A fresh account sees three consecutive "No memories / sessions / conflicts" notices and nothing to do. |
| No hierarchy or scanability | Everything is the same text weight in one narrow column; there is no primary action, no grouping, no visual rhythm. |
| Secondary material competes with primary | Account IDs and service status sit as expanders near the demo loader, but so does nothing that helps a new user start. |

Root cause: **Home was built as a site map plus a database dump, not as an onboarding surface.**

## 2. Goal and principles

**Goal:** a newly onboarded user sees one screen that answers three questions — *what is this, what do I do first,
what will I get* — and can reach the product's value in one click. A returning user sees a compact, honest snapshot
instead of a wall of engine metadata.

1. **Two modes, one page.** A workspace with no data gets a first-run screen; a workspace with data gets a
   dashboard. Same route, different layout.
2. **One primary action above the fold.** Everything else is secondary or collapsed.
3. **Progressive disclosure.** Level 1 = orientation and one action; Level 2 = compact snapshot; Level 3 = the
   existing dedicated pages. Home never re-implements detail views.
4. **No duplicated navigation.** The sidebar owns navigation; Home owns context and the next best action.
5. **Honest unknown states.** A failed read is never reported as "empty".
6. **Stable, reviewable implementation.** Small helpers, stable keys, no shared-state surprises.

## 3. Mode detection

One bounded read of each existing collection, reusing `load()` so failures keep their current "Not available yet",
reason and Retry behaviour:

```python
memories = load(lambda: ctx.api.memories(limit=100), "home_memories")
sessions = load(lambda: ctx.api.sessions(limit=100), "home_sessions")
conflicts = load(ctx.api.conflicts, "home_conflicts")

unknown = memories is None or sessions is None or conflicts is None
first_run = not unknown and not memories.items and not sessions.items
```

- `unknown` → show the first-run card **as well as** the failed-read notices. Never claim the workspace is empty.
  (This also keeps `test_demo_data_is_loaded_only_after_agreeing` valid: the test's unscripted reads are 404.)
- `first_run` → §3.1 layout. No "Recent ..." sections at all.
- otherwise → §3.2 layout.

Counting: `len(items)` when `len(items) < 100`; display `"100+"` when `len(items) == 100`. Never present the cap
as an exact total. If one read failed, that tile shows "unavailable" instead of a number.

## 3.1 First-run layout (new account or unconfirmed state)

```text
┌──────────────────────────────────────────────────────────┐
│ Home                                                     │  title
│ A private memory your coding agents share. Every fact    │  caption (package text)
│ keeps the evidence behind it.                            │
├──────────────────────────────────────────────────────────┤
│ START HERE                                               │  subheader
│ ┌──────────────────────────────────────────────────────┐ │
│ │ See it working with synthetic data                   │ │  bordered container: the hero
│ │ Invented, clearly labelled records are submitted     │ │  plain() text only
│ │ through the real pipeline into your own private      │ │
│ │ workspace. You can forget them later.                │ │
│ │ [x] I understand this data is synthetic              │ │  checkbox demo_agree
│ │ [ Load demonstration data ]                          │ │  button demo_load (disabled until checked)
│ └──────────────────────────────────────────────────────┘ │
│ ┌───────────────────────┬──────────────────────────────┐ │
│ │ Add your own memory   │ Connect your coding agent   │ │  st.columns(2), two secondary
│ │ A short form; you     │ One command for Claude Code │ │  bordered cards with page_link
│ │ write the claim.      │ or Codex.                    │ │
│ │ [ Add Memory → ]      │ [ Agent setup → ]            │ │
│ └───────────────────────┴──────────────────────────────┘ │
├──────────────────────────────────────────────────────────┤
│ HOW IT WORKS                                             │  subheader
│ 1. Submit a source      2. Ask in plain words   3. Connect│  st.columns(3), one line each
│ and its claims             and see the evidence     an agent│  (no fake screenshots or art)
├──────────────────────────────────────────────────────────┤
│ ▸ Account and service status                             │  the only expander on this screen
└──────────────────────────────────────────────────────────┘
```

Why this works for a new user: the page has exactly one big action, it is honest about synthetic data, the two
alternatives are visible without scrolling, and the 3-step strip explains the product in under ten seconds. There
are no empty-state notices and no verbose memory cards.

The demo action keeps its existing implementation (`_demo`): consent checkbox, spinner, one `load_demo()` call,
result in `st.session_state["demo_result"]`, `forget.PREVIEW` cleared, `st.rerun()`. After the rerun the workspace
has data and the page flips to §3.2 — the user sees the numbers and their newest record appear. That visible
transition is the "it worked" moment.

## 3.2 Working layout (workspace has data)

```text
┌──────────────────────────────────────────────────────────┐
│ Home                                                     │  title
│ Personal workspace · private to you                      │  caption
├──────────────────────────────────────────────────────────┤
│ [ Ask a question about your memory        ] [ Ask → ]    │  input + button; hands off to Ask page
├──────────────────────────────────────────────────────────┤
│ AT A GLANCE                                              │  subheader
│ ┌───────────┬───────────┬───────────┬──────────────────┐ │
│ │ Memories  │ Sources   │ Conflicts │ Memory Mesh      │ │  st.columns(4), bordered tiles
│ │ N         │ M sessions│ K listed  │ [ Open the 3D → ]│ │  real counts or "unavailable"
│ └───────────┴───────────┴───────────┴──────────────────┘ │
├──────────────────────────────────────────────────────────┤
│ CONTINUE                                                 │  subheader
│ ┌──────────────────────────────────────────────────────┐ │
│ │ Accepted · current · Confidence: Medium             │ │  one compact "latest memory" row
│ │ server · python version                             │ │  plain() subject · predicate
│ │ 3.12                                                │ │  block() value
│ │ [ Open record, evidence and history → ]             │ │  page_link to Evidence
│ └──────────────────────────────────────────────────────┘ │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ Latest session: deploy notes · Claude Code · 3 Dec  │ │  one compact row
│ │ [ Open source → ]                                   │ │  ctx.go("sources") as today
│ └──────────────────────────────────────────────────────┘ │
│ Conflicts or held claims listed: K [ Review conflicts →]│  one line, omitted when K == 0
├──────────────────────────────────────────────────────────┤
│ QUICK ACTIONS                                            │
│ [ Add Memory ] [ Memory Mesh ] [ Connect an agent ]     │  st.columns(3), page_link, short labels
├──────────────────────────────────────────────────────────┤
│ ▸ Synthetic demonstration data                           │  collapsed, for a second dataset
│ ▸ Account and service status                             │  collapsed; account IDs and /ready
└──────────────────────────────────────────────────────────┘
```

Detail is deliberately not repeated: one memory preview row instead of five full cards, one session row instead of
five, and a single line for conflicts. The full status/confidence/scope/layer/valid/why block remains where it
belongs — on the Evidence page, reached by one button.

**Ask launcher.** `st.text_input("Ask a question about your memory", key="home_ask")` plus
`st.button("Ask", key="home_ask_go")`. On click it writes `st.session_state["ask_question"]` and calls
`ctx.go("ask")`. The Ask page (`ask.py`) already reads `ask_question` and performs the retrieval; Home adds no
second call and no second answer renderer. This puts the core action on the first screen without duplicating logic.

**Creative touches, all low-risk:**

- The page changes shape when the workspace gets its first data — the demo click visibly turns a setup screen into
  a dashboard.
- The Ask launcher is a one-field hand-off, not a search box that silently does something different from Ask Memory.
- "At a glance" uses only real counts, with an explicit `100+` cap and `unavailable` on failure.
- The 3-step "How it works" strip gives orientation without a modal tour or fabricated visuals.
- Two expanders at the very bottom, not three competing sections in the middle.

## 4. Relocation map

| Today | Iteration 1 |
|---|---|
| Seven long page links at the top | Removed from Home; the sidebar is the navigation. Replaced by 3 contextual quick actions in working mode and 2 secondary cards in first-run mode. |
| "Recent memories" — 5 full `memory_card`s | One compact "Latest memory" row; full detail stays on Evidence. |
| "Recent sessions" — 5 bordered cards | One compact "Latest session" row; detail stays on Sources. |
| "Conflicts" section with heading and empty notice | One count line + "Review conflicts" link, hidden when there are none. |
| "Synthetic demonstration data" expander at the bottom | **First-run mode: the primary hero card above the fold.** Working mode: a collapsed expander at the bottom. |
| "Account" expander | Merged into "Account and service status" at the bottom. |
| "System status" expander | Merged into "Account and service status" at the bottom. |
| — | New: Ask launcher in working mode. |
| — | New: 3-step "How it works" strip in first-run mode. |

## 5. Implementation notes

- `ebrain/web/ui/home.py`: replace `render()` with a small dispatcher and private helpers — `_first_run`,
  `_dashboard`, `_hero_demo_card`, `_secondary_cards`, `_how_it_works`, `_ask_launcher`, `_glance`,
  `_latest_memory`, `_latest_session`, `_workspace_details`. Keep `system_status()` and the current `_demo()`
  behaviour intact; move its call site only. Use `logic.status_label` / `logic.CONFIDENCE_LABELS` for the preview
  chip so labels cannot drift from the rest of the app.
- `ebrain/web/ui/common.py`: one optional parameter on `header()` — `subtitle: str | None = None` — so Home can
  show the value line without introducing a second title style. Default output unchanged for all other pages.
- `ebrain/web/ui/ask.py`: **no change**. Home only pre-fills `ask_question` and navigates.
- `ebrain/web/ui/shell.py`: **no change** in iteration 1. The sidebar already has ten correct entries; the fix is
  to stop duplicating them on Home.
- Keep every current widget key (`demo_agree`, `demo_load`) so the existing test and any muscle memory survive.
  New keys: `home_ask`, `home_ask_go`.
- Do not add caching. A cached read would show stale data after submit/forget; today's one-read-per-rerun is
  deliberate.

## 6. Security and data integrity

- The hero text, step strip, tile labels and captions are package-authored. All values from records (subject,
  predicate, value, session title, project, agent kind, time) go through `plain()`/`block()`.
- No `st.markdown` with a response field; no HTML; no link URL built from record data.
- `load_demo()` stays consent-gated and is the only write. No new destructive action on Home.
- Counts are derived only from items actually returned; `100+` and `unavailable` are the honest fallbacks.

## 7. Tests

Existing tests that must stay green:

- `tests/web/test_web_pages.py::test_demo_data_is_loaded_only_after_agreeing` — unscripted reads mean unknown
  state, so the hero card is still shown; `demo_load` stays disabled until `demo_agree`.
- `test_every_page_stays_honest_when_the_server_has_none_of_the_operations` — Home still calls `load()` for the
  three collections, so "Not available yet" is still surfaced.
- `test_a_failed_read_shows_a_safe_reason_and_retry` style checks — unchanged `failure()` path.
- `test_stored_text_is_never_interpreted_as_markup` style checks — the new preview rows must keep hostile text
  literal.

New tests in `tests/web/test_web_pages.py` (AppTest, scripted `FakeApi`):

1. Empty workspace: hero card present, no "Recent memories"/"Recent sessions" text, no seven-link list.
2. Workspace with one memory and one session: latest-memory and latest-session rows present; the full reason-code
   metadata block is absent from Home; demo loader is collapsed.
3. Ask launcher: typing a question and pressing Ask puts it in `ask_question` and switches to the Ask page; no
   `POST /v1/ask` from Home itself.
4. Counts: 100 items → "100+"; a failed memories read → "unavailable" and a Retry button, without claiming empty.
5. Conflicts: zero → no conflict line; non-zero → count line and link.
6. No write on open: all Home requests are GET.
7. Hostile record text in the preview row appears literally and never as rich markup.

## 8. Acceptance / gate

- All web tests plus the full suite pass locally; ruff, format and mypy pass.
- Owner reviews two screenshots before implementation is called done: **first-run with an empty workspace** and
  **working with the synthetic dataset**. Gate: the owner can find and load the demo data without scrolling, and
  can start an Ask from Home without visiting another page first.
- Live verification is the owner's browser check after deploy. No claim of visual success before that.

## 9. Out of scope for iteration 1

- Global `layout="wide"` (would affect every page, including the Mesh canvas) — consider in iteration 2.
- Sidebar redesign, page renames, icons or a new theme — the sidebar is already adequate and was not the complaint.
- New API endpoints, counts in the contract, or a cached workspace summary.
- Moving Ask to inline rendering, automations, guided onboarding modals, or any fabricated sample visuals.
