# Memory Mesh V2: proposal for approval

4 Dec 2026, about 13:30 IST. Deadline 5 Dec 08:00 IST. **No product code has been changed.**
Status: **waiting for the owner's approval.**

## 0. Summary

- Your "one unified memory, sources keep their own provenance" model is **already true in the code**. The Mesh does not show it yet.
- Today's Mesh groups only by project label, has no zoom levels and no Focus mode, and slows to 8 frames per second at 5,000 nodes.
- **Recommended:** group by source with a **Shared** centre, replace the drawing layer with our own small **Canvas 2D** renderer, add four zoom levels, Ask-powered Find and Focus mode. No database migration, no engine change, no new service, no new cost.
- **It does not fully fit before the 20:00 freeze** (estimate: done 20:30–21:30). I recommend extending the freeze **for the Mesh only** to 22:00. See decision D1.
- **Your workspace is small** (4 accepted current memories and 3 disputed or review items, read today). No renderer makes that look like the reference video. See decision D3.

Decisions you need to make are in section 13.

## 1. Actual current state

Live: `main` code `eafb7fe`. Repository head `107d05e` (documentation only; the B9 checkpoint PR is merged, although PROGRESS.md still called it open).

| State | Items |
|---|---|
| **Done and verified on live** | GitHub sign-in, private workspace and isolation, persistent memory, all conflict actions, confidence, history, self-healing, Ask (keyword), Evidence, Forget, CLI and MCP bridge, Claude Code ↔ Codex both directions (headless), web pages, Coming Soon, 3D Mesh V1, demo data. 71/71 live checks (4 Dec) |
| **Not verified** | Rollback; startup after sleep; server memory use; 5-minute sign-in flow expiry on the current version; interactive Claude Code and Codex panels; an account with no GitHub identity |
| **Known defects and limits** | F1 unban restores old sessions; F2 deleting the account keeps its data (`docs/known-limitations.md`); page reload signs out; installing the CLI needs the private repository; database password reset not confirmed |
| **Pending** | T6: freeze, full acceptance run, reviewer notes, final smoke (about 1.5 agent hours, 0.5 owner hours) |
| **Mesh gaps against the original Page 09 spec** | Four levels, Focus mode, path/overview, aggregated lines, source or hierarchy grouping, Find with actions, history inside the Mesh |
| **Stretch (SCR-024)** | P1 automatic clusters, P2 chat import with preview, P3 session capture, P4 replay and device list: none built. P2 is partly possible through the Add Memory form |
| **Deferred** | Organizations, sharing, Google sign-in, BYOK, semantic search, 2D map, repository ingestion, Hermes |

The earlier "93–94%" measured the reduced MVP's functions. It did not measure how good the product feels.

## 2. How the unified memory actually works (implemented today)

```text
 Claude Code                      Codex                      Web form / demo
     | submit (MCP)                 | submit (MCP)                 |
     v                              v                              v
  local bridge ------------ HTTPS, signed-in user ------------> E-BRAIN API
                                                                   |
        screen: secrets, injection, forgotten content, exact quote |
        engine (fixed rules, no AI): identity -> slot -> action    |
                                                                   v
   Session -> Evidence (source text) -> Assertion (quote) -> Memory (one canonical value)
                                                              |  versions (history)
                                                              |  relations: SUPERSEDES, REFINES,
                                                              |  CONTRADICTS, DEPENDS_ON
                                                              v
                      Ask / get_context (both agents)      Memory Mesh
```

### Step by step, for your example

1. **Capture is not automatic.** The bridge reads no transcript. Something is saved only when the agent calls the `submit` tool, usually because you ask it to remember something.
2. **The agent does the extraction.** Claude sends the source text ("We are replacing SQLite with PostgreSQL.") and a structured claim: subject `app`, predicate `database`, value `PostgreSQL`, an **exact quote**, modality `DECISION`, and a hint `SUPERSEDES`. E-BRAIN runs no AI.
3. **Existing knowledge.** The agent should first call `get_context` to reuse project, subject and predicate names. The server matches on one "slot": project label + subject (with known aliases) + predicate + scope.
4. **The engine decides.** Possible actions: ACCEPT, REPLACE, MODIFY, COEXIST, CORROBORATE, REJECT, QUARANTINE, DISPUTE. A hint never forces a result.
5. **Memory changes.** Confidence is computed from independent sources and their trust. Old values become history (valid time and known time). Declared dependents are re-checked at once.
6. **Evidence stays attached.** Every memory links to the exact quotes, sources and sessions behind it.
7. **Codex reads and writes the same workspace** with `get_context`, `ask`, `get_evidence`, `submit`.
8. **The Mesh** reads the stored records. Today it does not show which agent contributed.

### What the real engine did with your example

Run today on the engine code with synthetic data in memory. Start: `database = SQLite` is stored; Claude then replaces it (**REPLACE**, `SUPERSEDES` line, PostgreSQL accepted, Medium).

| Then Codex says "We are using PostgreSQL 17." and submits… | Result |
|---|---|
| value `PostgreSQL` | **CORROBORATE**: one memory, two sources, confidence **High** |
| value `PostgreSQL 17` with hint `REFINES` | **MODIFY**: 17 is current, plain `PostgreSQL` becomes history |
| value `PostgreSQL 17`, **no hint** | **DISPUTE**: both values disputed |
| the same, but marked as the agent's own observation | **QUARANTINE**: PostgreSQL stays accepted |
| a new predicate `database version = 17` | **ACCEPT**: a second, separate memory |
| a different project label | **COEXIST**: two memories |
| text that came from E-BRAIN, marked as echo | no new support; confidence unchanged |
| (after the first row) you **Forget** Claude's replacing session | **SQLite returns, disputed against PostgreSQL**, because the reason for the replacement is gone |

Also: if Claude had sent the replacement **without** a hint or date, the result is **DISPUTE**, not REPLACE.

### Your assumption: one canonical memory, many sources

**Correct for identical statements.** One memory, several evidence links, no duplicate per agent. Limits you should know:

- E-BRAIN does **not understand meaning**. "PostgreSQL 17" and "PostgreSQL" are different values; different predicate or project names make separate memories.
- Echo protection depends on the agent marking echoes, or on copying 40+ characters exactly. An agent that rewords E-BRAIN's answer without marking it would raise confidence wrongly.
- Dependencies exist only when an agent declares them (`depends_on`), and the bridge's instructions do not currently ask for it.

**Proposed in V2:** nothing in this section changes. V2 only shows it.

## 3. Reference video and the current Mesh

### What the video shows (66 s, 570×476, one frame per second studied)

| Aspect | Observed |
|---|---|
| Content | A page titled "Living Memory Mesh / Interactive prototype", badge "3D simulation", footer "1,168 nodes / 8 clusters" |
| Clusters | Named by knowledge type (Engineering, Projects, Knowledge, Operations, People, Decisions, Sessions, Research Labs), not by source |
| Shape | One bright hub per cluster, a soft glow, roughly 100–180 small dots in a spherical cloud, denser near the hub; clusters well separated in 3D |
| Lines | Very thin, faint hub-to-hub lines; short faint spokes inside clusters; no arrows, no line labels |
| Style | Near-black background, grey dots, white highlighted hub; only hub names labelled; tiny corner captions |
| Highlight | Pointing at a hub brightens its whole cluster and dims the rest; it stays lit afterwards |
| Camera | Drag to rotate, auto-rotate switch, zoom slider (80–480%) with +/−, Reset; motion looks continuous |
| Zoom | **Only enlarges.** No new nodes, names or details appear, even at 480% |

**Not shown, so not claimed:** search, click-to-inspect, evidence, Focus mode, semantic zoom, and the technology used. A small ringed dot beside the lit hub has no visible purpose.

So the video sets the **look and feel**. Your four-level zoom, Find and Focus go beyond it.

### Current Mesh: what is wrong

| Problem | Evidence |
|---|---|
| Clusters overlap; no spatial identity | Rendered today with 100 synthetic nodes: eight dotted circles on top of each other |
| Heavy double outlines and many labels; collisions | Same render |
| Positions can move when data changes | A force simulation is recomputed (`mesh.js`) |
| Only project grouping; no agent or source view | `ebrain/api/mesh.py` |
| No levels, no Focus; Find only filters visible text | `mesh.js` |
| Feels like a dashboard: text box, checkbox, buttons, side box, chips, legend | `mesh_page.py`, `mesh.js` |
| Slows at scale | Table below |
| Web view stops at 400 nodes | API default; the page asks for no more |

**Measured today** on this laptop (AMD Radeon 840M integrated GPU, headless Chromium, synthetic graphs, auto-rotating):

| Nodes | Current Mesh | Bare Canvas 2D test loop |
|---|---|---|
| 100 | 60 fps, ready 2.2 s | 60 fps (0.7 ms script per frame) |
| 1,000 | 45 fps, ready 2.1 s | 60 fps (3.3 ms) |
| 5,000 | **8 fps**, stalls up to 0.58 s, ready 5.7 s | 53 fps (7.5 ms) |

The right column is a **ceiling test**, not a product: dots, some lines and hub glows only; no labels, picking or levels. The real V2 will be slower than that.

## 4. Rendering architecture

| | A. Keep 3d-force-graph, customize | B. Three.js custom WebGL | **C. Own Canvas 2D renderer with 3D projection (recommended)** |
|---|---|---|---|
| Reference look (dust, glow, thin lines) | Hard: built for node meshes and force layout; custom materials need a second copy of Three.js | Excellent | Very good; this style is dots, lines and glows |
| Stable clusters and semantic zoom | Work against the library | Full control | Full control |
| Speed | Measured above: weak beyond about 1,000 | Best, well beyond 10,000 (not measured here) | Measured ceiling: good to about 5,000 |
| Streamlit | Works today | Needs a bundling step for ES modules | Plain script in the existing component |
| Effort today (estimate) | 3–4 h | 6–8 h | 3–4 h |
| Dependencies and licences | 1.4 MB bundle with 34 packages; their texts are not shown in the web (open limit) | Three.js (MIT), vendored | **None**; that open licence limit disappears |
| WebGL needed | Yes | Yes | No |
| Weakness | Poor fit | Most work and risk on deadline day | CPU-bound; far beyond 5,000 nodes would need WebGL; simpler depth effects |

All options cost nothing to host: drawing happens in your browser.

**Recommendation: C.** It replaces only the drawing layer **inside the existing Mesh component**. Streamlit, the API, the graph contract style, the link-safety rules and the tests stay. If the product later needs tens of thousands of nodes, layout and levels can be reused under a WebGL drawing layer (B). `d3-force-3d` is a layout engine, not a renderer, and V2 needs no physics.

## 5. Clustering, canonical knowledge and relationships

### Clustering: source-based, with a Shared centre

No AI is needed. The server derives the cluster from stored metadata.

```text
                 (Claude Code)
                       \
   (Documents & notes)--( SHARED )--(Codex)
                       /
              (Demonstration · synthetic)

   One memory appears exactly once.
   Supported by one source  -> inside that source's cluster
   Supported by two or more -> in Shared, with lines to each source
```

| Cluster | Rule (stored data) |
|---|---|
| Claude Code | session submitted by `CLAUDE_CODE` |
| Codex | session submitted by `CODEX` |
| Documents & notes | session added on the web or imported |
| Demonstration (synthetic) | `DEMO` sessions, always labelled |
| Shared | memory with supporting evidence from two or more of the above (echoes do not count) |
| GitHub, Hermes | **not shown**: neither exists. Each needs its own source type (a contract and database change) and real ingestion first; its cluster then appears only when records exist. GitHub sign-in is not repository ingestion |

Your model, refined: it works, with one change. A memory cannot live inside "Claude Code" and "Codex" at once without being duplicated, so multi-source memories need their own place (decision D2). Sessions and evidence always stay with their source.

| Edge case | Behaviour |
|---|---|
| Same fact from Claude, Codex and a document | One memory in Shared, three evidence links |
| Document used in two projects | Two memories (project is part of identity); same copied text never counts twice for confidence |
| Pasted conversation that came from Claude | Documents & notes. The origin cannot be verified; an author label is shown as claimed |
| A file read and submitted by Claude Code | Claude Code (who submitted it), labelled "Document" |
| Two agents, one repository | The same project name appears as a collection in each cluster and in Shared |
| Agent disconnected | Its records stay. Only Forget removes them; an empty cluster disappears |
| Forget one of two sources | The memory moves back to the remaining source's cluster |
| Missing metadata | Source is mandatory; project defaults to `general` |
| Thousands of sessions | Grouped by project; shows "+N more" with true counts, never a silent cut |
| Several organization users (future) | Cluster stays the source; contributor becomes an attribute and a permission filter |

Knowledge-based or AI clustering (your original spec) is **not** proposed now: it needs inference we do not have and could invent groups.

### Relationships

| Class | Examples | Drawn as |
|---|---|---|
| Verified knowledge relation (engine, with a backing record) | SUPERSEDES, REFINES, CONTRADICTS, DEPENDS_ON | Clear lines with direction |
| Provenance | SUPPORTED_BY, OPPOSED_BY | Thin lines, visible near a selection |
| Structure | membership, subject, session | Faint spokes |
| Aggregate | "4 links" between two clusters | One line with a count, computed from the above |
| Inferred or semantic | "these look similar" | **Not drawn.** `RELATED` exists in the contract but nothing creates it |

**Using your connected agent for intelligence:** this already works for `depends_on` and change hints: the agent proposes, the engine validates, and weak sources cannot add premises to stronger knowledge. New agent-proposed semantic relations would need a contract and engine change: **deferred**. If an agent is unavailable, stored relations stay; nothing needs recomputing by AI. Manual web entry creates only what you type. A wrong relation is removed by new evidence or Forget. No paid API is used.

## 6. Four-level semantic zoom

| | L1 Universe | L2 Collections | L3 Knowledge | L4 Evidence |
|---|---|---|---|---|
| Purpose | Whole landscape | Inside one source | Individual knowledge | Why it is trusted |
| Nodes | Source and Shared hubs; every memory as unlabelled dust | Collection hubs (project; for documents, each document) | Memories, subjects | The chosen memory, its evidence and sessions, earlier and later values |
| Node size | By record count (log scale) | By record count | By status (accepted largest) | Chosen largest |
| Lines | One counted line per cluster pair | Counted lines between collections | Exact verified relations | Support, opposition, history |
| Labels | Cluster names and counts, dispute badge | Collection names | Subject and value, at most about 40 | Source, time, trust |
| Hidden | Memory text, evidence | Evidence, line types | Evidence quotes | Unrelated records |
| Enter | Default; zoom out; path root | Click a hub, or zoom toward it | Click a collection, or zoom further | **Select a memory only** |
| Leave | — | Zoom out, path, Esc | Same | Esc or Back restores the previous view |
| Other clusters | Counted lines | Counted lines | Line to the real record, dimmed | Source badges per evidence |
| Find results | Matching dust lit; hubs show "2 matches" | Matching collections lit | Matching memories and lines lit | Matching evidence marked |
| Focus | Off until something is selected | Same | Yes | Yes |

- **How levels change:** camera distance toward what you are looking at (with a small buffer so it does not flicker), or a click that flies there. L4 never opens from zoom alone.
- **L4 is both** a small graph around the memory **and** a side panel with value, status, confidence and its reason, context, history, exact quotes and a link to the Evidence page.
- **Positions never move.** Each position is computed from the record's identity, so zooming, filtering and new records keep your bearings. Levels cross-fade.
- A path line (`Universe › Codex › shop › database`) shows where you are.

## 7. Find and Focus

### Universal Find

1. **While typing:** instant matches in the loaded view. No server call.
2. **Enter:** the existing Ask Memory runs (authorized, keyword retrieval, with the existing scope choices). Returned memory IDs are lit in the accent color, with their direct verified lines and evidence.
3. **Side panel:** a short English answer **built from stored fields by a fixed template**, the exact stored quotes, and evidence links.

Example, "Why did we switch from SQLite to PostgreSQL?":

> **app · database: PostgreSQL** — Accepted, Medium confidence. Replaced: SQLite (historical).
> Stored quote: "We are replacing SQLite with PostgreSQL." — Claude Code, 10 Nov.
> E-BRAIN shows stored quotes; it does not write explanations.

If no source states a reason, E-BRAIN cannot give one. Tested today: that question finds PostgreSQL; "Why did we change our storage engine?" finds **nothing**, because there is no semantic search. No AI agent is needed. A connected agent can ask the same memory itself, but the website cannot call your agent.

| Case | Behaviour |
|---|---|
| No match | "Nothing stored matched." Nothing is lit |
| Conflict | All sides lit; no winner picked |
| History | Replaced values reached through their line and marked Historical; date queries stay on the Ask page |
| Ambiguous scope or project | The existing choices are offered |
| Many results | At most 10 answers (existing limit) |
| Result not in the loaded view | Listed in the panel, marked "not shown in this view" |
| Missing evidence | Said plainly |
| Forgotten or someone else's record | Never returned (existing server rules); results are cleared when the revision changes |

### Focus mode

One button, shown only with a selection or Find results. It keeps: the chosen memories, their direct verified relations, evidence, sessions and subject. "Widen" adds one more relation step. At most 60 nodes, then "+N more". Everything else drops to about 8% opacity with no labels. **No blur** (your original spec said "dim + blur"; opacity is cheaper and keeps text sharp). Positions, rotate, zoom and inspection keep working. Exit restores the previous view.

## 8. Visual direction

Near-black background; silver and grey nodes; soft hub glow; hairline connections; **one accent color (ice blue)** only for Find, selection and Focus; status still carried by text and shape, never color alone. The Mesh gets the full page width. Permanent controls: Find, path, auto-rotate, zoom −/+, reset, and the locked **Structured Knowledge Map (2D) · Coming Soon**. The project text box, evidence checkbox, chips list and large legend go away. Auto-rotate respects reduced-motion settings. The record list for keyboard users stays, collapsed.

The accent color changes SCR-024's "monochrome only" line; it will be recorded as a new owner decision.

## 9. Changes and reuse

| Layer | Change |
|---|---|
| Contract (`contracts/graph.py`) | Source and Shared cluster types; clusters can contain collections |
| Server (`api/mesh.py`) | Derive source clusters and collections |
| Web (`ui/mesh_page.py`, `web/mesh/component.py`) | Full width; load evidence up to 1,000 nodes; two new explicit browser requests: "find this question" and "open this memory" |
| Browser (`web/mesh/frontend/`) | New renderer, layout, levels, Focus, panels; vendored library removed once V2 passes |
| Database, engine, bridge, installed CLI, sign-in | **No change** |

**Reused:** `/v1/graph`, `/v1/ask`, `/v1/evidence/{id}`, `/v1/memories/{id}`; the Ask scope logic; safe-link and text-only rules; inspector and status wording; the browser test harness.

## 10. Performance and security

| Nodes | Target for V2 (to be measured, not yet true) |
|---|---|
| 100 and 1,000 | 60 fps rotating (not below 50); first picture under 2 s; selection under 100 ms |
| 5,000 (renderer headroom test only) | at least 30 fps |

- The server sends at most **1,000 nodes** (about 250–300 memories with evidence). Above that the Mesh says it is truncated. V2 does not raise this.
- Camera, hover, zoom and Focus never call the server. Only Find (Enter) and opening a memory do. Live API requests measured about 0.25 s median on 4 Dec; the full Find round trip in the page is not measured; target under 2 s.
- No new storage or cache of memory content. Each reload comes from the server, so Forget applies at the next load; the browser drops old results when the revision changes. As today, an already open page shows what it loaded until it refreshes.
- Authorization is unchanged: per-user database rules cover nodes, lines, counts, search and evidence. Browser requests are checked against the IDs the server offered. User text is only ever drawn as text.
- As today, each Find stores a question snapshot (with secrets filtered).
- Render Free and Supabase Free; no new recurring cost.

**Future organizations:** the payload is already built per caller. Later, workspace choice, contributor attributes and permission filters can be added without redesigning the layout or levels. Nothing organizational is built now.

## 11. Scope

| Group | Items |
|---|---|
| **Essential, stage 1** | Source and Shared clusters; new renderer and look; stable layout; four zoom levels (L4 as local graph plus panel from loaded data and existing evidence link); Focus; Find in view; safety tests; benchmark |
| **Essential, stage 2** | Find with Ask answer and quotes; L4 panel with exact quotes and history |
| **Achievable only if time remains** | "Widen" in Focus; date field in Find; zoom slider polish |
| **Recommended to defer past the deadline** | Stretch P1–P4; whole-frontend refactor; agent-proposed relations; semantic search; GitHub or Hermes ingestion |
| **Future architecture** | Organizations; local-first storage (section 14) |

Your order puts stretch features and a whole-frontend refactor before the final run. **I advise against both today:** a refactor touches every verified page and leaves no time to verify it again. Consequence: you would be submitting changes that were never checked on live.

## 12. Effort, deadline and risks

Estimates, with two coding agents working in parallel, assuming approval by 14:15. Each hour of later approval moves everything one hour. Uncertainty about ±30%.

| Step | Time |
|---|---|
| Detailed specification and independent cold-start check | 14:15–15:30 |
| Stage 1: build, test, deploy, your 10-minute look | 15:30–19:30 |
| Stage 2: build, test, deploy | 19:30–21:15 |
| T6 full acceptance run and reviewer notes | after stage 2, about 2 h |
| Final smoke; no deploys after 06:00 | 5 Dec 05:00–07:30 |

| Risk | Consequence and answer |
|---|---|
| Time overrun | Each stage ships alone. If stage 1 is not green by its gate, **the current Mesh stays live**; nothing half-built is deployed |
| New renderer has bugs the old library solved (picking, touch, resize) | Browser tests on real canvas; keep interactions small |
| Real speed below target with labels and levels | Cap labels, batch drawing; report the measured figure honestly |
| Little data makes it look empty | Decision D3 |
| Related facts shown as disputes when agents omit hints | Existing engine behaviour; Find shows both sides |
| Live check needs a signed-in browser | Only you can do it; GitHub sign-in is never automated |
| Rollback | Render rollback to `eafb7fe`; no migration. **Rollback has not been rehearsed** |

## 13. Decisions for you

### D1. Deadline

| Option | You get | Trade-off |
|---|---|---|
| **A. Extend the freeze for the Mesh only to 22:00 (recommended)** | Full essential V2 | Later night; less slack before the final smoke. If not green at 22:00, only what already passed stays |
| B. Keep 20:00 | Stage 1 likely if approved by 14:15, not certain; stage 2 probably missed: Find only filters the view, no answer panel | Safest schedule |
| C. No V2; only finish T6 | Zero new risk | The Mesh you dislike is what is reviewed |

### D2. Where a memory with several sources sits

| Option | Example: Claude and Codex both support "database: PostgreSQL" | Trade-off |
|---|---|---|
| **A. Shared centre (recommended)** | It sits in Shared with lines to both | Unified memory is visible; a memory moves when a second source arrives or is forgotten |
| B. Home of the first source | It stays in Claude Code with a line to Codex | Nothing moves; looks as if Claude "owns" the fact |
| C. All memories in one core; source clusters hold only sessions and evidence | It sits in the core with all others | Most purist; the source clusters hold no knowledge and the core gets crowded |

### D3. What fills the Mesh

| Option | Example | Trade-off |
|---|---|---|
| **A. Real knowledge saved by your agents (recommended)** | Claude Code (and Codex) save about 50–80 true facts and decisions from this project's documents; you approve the list first | Honest and richer; adds data to your real workspace; about 30–45 min. Reviewers do not see it: every account is private |
| B. Larger synthetic demo dataset | A new labelled set of a few hundred records that anyone can load | Reviewers see a full Mesh; all "Demonstration"; about 1 h, and it competes with stage 2 |
| C. Leave data as it is | About a dozen memories | No extra work; sparse |

Fabricated or unlabelled filler is not an option.

### D4. Renderer

| Option | Trade-off |
|---|---|
| **A. Own Canvas 2D renderer (recommended)** | Replaces the 3d-force-graph library inside the Mesh; section 4 |
| B. Three.js | Most headroom; likely misses even a 22:00 freeze |
| C. Keep 3d-force-graph | Least rewriting; weaker look, levels and speed |

### D5. Rest of your execution order

| Option | Trade-off |
|---|---|
| **A. Mesh V2, then T6; defer stretch and the frontend refactor (recommended)** | Submits a verified product |
| B. Add one small stretch item after stage 2 | Only if everything is green early |
| C. Keep your full order | High chance of an unverified release |

**To approve everything recommended, reply "approve A for all".** I will then write `docs/memory-mesh-v2.md` and have it validated independently before any build.

Routine choices I made and will keep unless you object: ice-blue accent; opacity instead of blur; 1,000-node cap; evidence checkbox and project text box removed from the Mesh page.

## 14. Privacy and local-first research (separate, research only)

Full note: [local-first-memory-architecture.md](research/local-first-memory-architecture.md). Done by an independent agent; I read its summary and comparison, not every source.

- Recommended for privacy-conscious individuals: the same engine with a **local SQLite store** and local web view; Obsidian only as a readable one-way copy. **Obsidian/Markdown alone is not enough** (no rules, weak Forget).
- Organizations: run the current server on their own infrastructure; explicit publication later.
- Hosted users: keep Supabase; add export and data deletion.
- Limits: a cloud AI agent still receives what it reads; the hosted Streamlit page passes content through our server.

Nothing from this is implemented or planned before the deadline.

## References

- [3d-force-graph](https://github.com/vasturiano/3d-force-graph), [large-graph example](https://vasturiano.github.io/3d-force-graph/example/large-graph/), [issue 668: very large graphs freeze on interaction](https://www.github.com/vasturiano/3d-force-graph/issues/668)
- [Three.js](https://threejs.org/)
- [Streamlit custom components v2: state and triggers](https://docs.streamlit.io/develop/concepts/custom-components/components-v2/state-and-triggers)
- Code: `ebrain/engine/`, `ebrain/api/mesh.py`, `ebrain/contracts/graph.py`, `ebrain/cli/bridge.py`, `ebrain/web/mesh/`
