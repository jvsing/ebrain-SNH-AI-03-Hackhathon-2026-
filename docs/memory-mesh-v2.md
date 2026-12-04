# Memory Mesh V2: execution specification

Status: **EXECUTION READY** (4 Dec 2026, IST). **Not started: it needs the owner's handoff approval.**
An independent cold-start review found 11 material gaps; all are fixed here. The layout hash and screen geometry were then re-checked by script; the fixes were not reviewed a second time.
This file is the source of truth for the build. Where it differs from the proposal or older documents, this file wins.

## 0. Read first

Read only: this file; `PROGRESS.md`; `docs/scr/SCR-025-memory-mesh-v2.md`; `deploy/README.md`; and the code files a task names.
Do not reread the PRD, architecture, audit or playbook. Do not repeat the research in the proposal.

**Hard rules**

1. Do not change `ebrain/engine/`, database migrations, sign-in, authorization, or the CLI's behaviour (the only allowed CLI edit is the instruction text of task T-11).
2. Do not add fields to any response the installed CLI parses (`ContextPack`, `AskResult`, `Snapshot`, `SubmissionResult`; their models forbid unknown fields). Graph models are not parsed by the CLI.
3. Never draw a node, line, cluster or count that stored records do not support. No decorative particles that look like records. Prototype data is synthetic and labelled.
4. User or agent text reaches the page only through `textContent` or canvas `fillText`. In the web pages, `st.markdown` receives only text written in the code (`ebrain/web/ui/common.py`).
5. No third-party request from the browser. No new runtime dependency. No paid service.
6. Never automate GitHub sign-in. Never print, commit or paste secrets. Never merge or push `spike/*`. Merge with merge commits only (`.gitleaksignore` refers to commit IDs).
7. Do not commit `20261204-0700-12.6988332.mp4` (the owner's reference video, repository root).
8. A test that was not run, or did not pass, is never reported as passed.
9. At most two subagents at once, only for the split in §8.

## 1. Product

**Problem.** The live 3D Mesh works but looks and moves like an admin graph: clusters overlap, positions are recomputed by a force simulation, there are no zoom levels or Focus mode, Find only filters visible labels, and speed falls with size.

**Vision.** A living digital memory universe that looks and moves like the reference video, and adds meaning: sources as spherical clusters around a Shared centre; zoom that reveals more information; Find that lights the real supporting records and answers from stored fields and quotes; Focus that quiets the rest.

**User flows**

1. Open Memory Mesh: the universe turns slowly; only source names show.
2. Point at a cluster: it lights, others dim. Click it: the camera flies in; its collections are named (L2).
3. Click a collection or keep zooming: individual memories and their verified relations appear (L3).
4. Click a memory: a panel opens. Click it again, press Enter, or press "Evidence view": the L4 lens shows evidence, sessions and history around it.
5. Type in Find: matches light at once. Press Enter: Ask Memory answers; supporting records light in the accent color; the panel gives a templated answer with quotes and evidence links.
6. Press Focus: everything unrelated fades. Exit: the earlier view returns.

**Scope**

| Group | Contents | Tasks |
|---|---|---|
| Prototype gate | Isolated visual prototype | T-01 |
| Stage 1 (essential) | Source and Shared clusters, new renderer, four levels (L4 from loaded data), Focus, find in view | T-02…T-06 |
| Stage 2 (essential) | Ask-powered Find, pinned results, L4 detail with quotes and history, stale-state handling | T-07…T-09 |
| Release | Acceptance run and reviewer notes | T-10 |
| Only if time remains | Agent instruction text; real memories; larger synthetic dataset | T-11…T-13 |
| Not in this delivery | Organizations, local-first storage, Obsidian, GitHub or Hermes ingestion, semantic search, AI-inferred relations, 2D map (stays Coming Soon), whole-frontend refactor, stretch P1–P4 | — |

**Rejected:** keeping 3d-force-graph (measured weak above about 1,000 nodes; fights semantic zoom); Three.js now (too much work for this deadline; it is the fallback if the prototype fails); one memory copied into each source cluster; grouping by AI or invented categories; blur in Focus.

## 2. Starting state (verify before work)

| Item | Value |
|---|---|
| Repository | `c:\Users\jaiva\OneDrive\Desktop\memorymesh`, GitHub `jvsing/ebrain` (private), `gh` CLI available |
| Branch and commit | `main` at `107d05e`; live application code `eafb7fe` |
| Uncommitted | This spec, the proposal, SCR-025, `docs/research/`, edits to `PROGRESS.md`, `docs/01-prd.md`, `docs/known-limitations.md`, `docs/memory-mesh-v2-real-memories.md` and `.json`; the untracked video |
| Live | https://ebrain-uplb.onrender.com (Render free; deploys `main` after GitHub checks pass; `[skip render]` in a merge subject prevents it) |
| Rollback target | the `eafb7fe` deploy |
| Python | `.venv` (3.12). Streamlit 1.68.0, FastAPI 0.165.0, Pydantic 2.14.4, Playwright 1.65.3. Node and Docker are installed |
| Tests before this work | 383 passed with a disposable PostgreSQL 17 |
| Database | Supabase, baseline `0002`. No migration in this work |

**Existing code you build on**

| File | Role today |
|---|---|
| `ebrain/contracts/graph.py` | `GraphPayload` (nodes, edges, clusters, revision, truncated, synthetic) with consistency validation |
| `ebrain/contracts/api.py` (line ~206) | `GET /graph` contract: `project`, `include_evidence`, `limit` 1–1000, default 400 |
| `ebrain/api/mesh.py`, `ebrain/api/app.py` (`get_graph`) | Builds the payload from the caller's records; clusters by project |
| `ebrain/api/present.py` (`Records`, `supports_now`) | Live records of one workspace; forgotten records never leave it |
| `ebrain/api/service.py` (`ask`, `snapshot`) | Keyword Ask; stores a snapshot whose items are ordered: each memory row, then its evidence rows; a snapshot reports `unavailable` when anything behind it is gone |
| `ebrain/web/client.py` | `ApiClient.graph/ask/evidence(snapshot_id)/memory(id)`; 20 s timeout |
| `ebrain/web/ui/mesh_page.py` | Mesh page (project box, evidence checkbox, record selectbox) |
| `ebrain/web/ui/ask.py`, `ebrain/web/logic.py` | Scope choices (`PROJECT_CHOICE`, `with_scope_entry`, `parse_scope`), `fmt_time`, `fmt_scope`, `status_label` |
| `ebrain/web/mesh/component.py` | Streamlit components v2 mount, `safe_open_path`, `in_app_query`; JavaScript is one concatenated inline module |
| `ebrain/web/mesh/frontend/mesh.js`, `mesh.css` | V1 component: inspector, find in view, cluster highlight, safe evidence link |
| `ebrain/web/mesh/vendor/` | 3d-force-graph 1.80.1 and licence notices (removed by T-03) |
| `tests/mesh/`, `tests/api/test_api_memory.py`, `tests/api/test_api_isolation_forget.py`, `tests/web/test_web_pages.py`, `tests/local/live_acceptance.py` | Tests that touch the Mesh |

## 3. Architecture

```text
 stored records of the caller (RLS)
   -> api/mesh.py  grouping=source: clusters, collections, nodes, verified edges      (server)
   -> web/ui/mesh_page.py  fetches per rerun; runs Ask / detail only on request      (Streamlit)
   -> web/mesh/component.py  validates; sends data; validates browser events         (Streamlit)
   -> frontend/scene.js  layout, camera, drawing, picking (no DOM except its canvas) (browser)
   -> frontend/mesh.js   controls, panels, Find, Focus, events                       (browser)
```

Camera movement, hover, zoom, level changes, Focus and find-in-view never reach the server. Only Find (Enter), selecting a memory (stage 2), closing those, Refresh and ordinary page reruns do.

### 3.1 Graph contract changes (`ebrain/contracts/graph.py`)

All new fields have defaults, so existing payloads stay valid.

| Model | Change |
|---|---|
| `ClusterBasis` | add `SOURCE`, `SHARED`, `COLLECTION` |
| `GraphCluster` | add `parent_id: str \| None = None`; `total: int \| None = None` (memories in this cluster including omitted ones); change `size` to `ge=0` |
| `GraphNode` | add `subject: str \| None = None`; `project: str \| None = None`; `sources: list[str] = []` (top-level cluster ids); `synthetic: bool = False` |
| `GraphPayload` | add `omitted_memories: int = 0` (`ge=0`) |
| validator | a `parent_id` must name a cluster that itself has no parent; every entry of `node.sources` must name a cluster without a parent; existing rules stay |

`GET /graph` (contract and `api/app.py`) gains:

- `grouping: Literal["project", "source"] = "project"`. `project` keeps today's behaviour exactly (existing tests pass unchanged).
- `pin: list[UUID] = Query(default=[], max_length=10)`: memories of the caller to include first. Unknown, foreign or forgotten ids are ignored silently.

Regenerate `docs/contracts/openapi-mvp.yaml` with `python scripts/export_contract.py`.

### 3.2 Source grouping rules (`api/mesh.py`)

Source key of a session:

| `session.agent_kind` | key | label | basis |
|---|---|---|---|
| `CLAUDE_CODE` | `source:claude-code` | Claude Code | SOURCE |
| `CODEX` | `source:codex` | Codex | SOURCE |
| `WEB`, `IMPORT` | `source:documents` | Documents & notes | SOURCE |
| `DEMO`, no `author_label` | `source:demo` | Demonstration (synthetic) | SOURCE |
| `DEMO` with `author_label` L | `source:demo:<slug(L)>` (lowercase, non-alphanumerics to `-`) | `L (synthetic)` | SOURCE |
| (several, see below) | `source:shared` | Shared | SHARED |
| (none) | `source:unclassified` | Unclassified | UNCLASSIFIED |

Cluster of a memory:

```text
supporting = records.supports_now(id) with role SUPPORTS
counted    = [s in supporting if not s.evidence.is_ebrain_echo] or supporting or records.supports_now(id)
keys       = {source key of s.session for s in counted}
real       = keys that do not start with "source:demo"
if real: keys = real          # demonstration data never makes a real memory Shared
node.sources = sorted(keys)
top = "source:unclassified" if not keys else the only key if len(keys)==1 else "source:shared"
```

Collections (children of a top cluster, basis `COLLECTION`):

- id `"<top>|project:<normalize.name(project)>"`, label = project label, for every top cluster except documents.
- for `source:documents`: id `"<top>|session:<session uuid>"`, label = session title, or `Note of <YYYY-MM-DD>` when there is none; for a memory use its earliest counted support (`evidence.observed_at`, then id).
- `node.cluster_id` is always a collection id (or `source:unclassified`).

Nodes and edges with `grouping=source`:

- Memory nodes: as today, plus `subject` = `claim.subject_label`, `project`, `sources`, `synthetic` (every counted support is `DEMO`).
- **No SUBJECT nodes and no ABOUT edges.**
- Evidence and session nodes (when `include_evidence`): cluster = collection under the key of their own session; `sources` = that key; same `SUPPORTED_BY`, `OPPOSED_BY`, `FROM_SESSION` edges as today.
- Relations: unchanged rules (both ends shown, not ended, backed by a stored assertion).
- Order: pinned memories first, then today's order. Add each memory **together with** its evidence and sessions; if they do not all fit, skip that memory, set `truncated`, and continue to the next. A pinned memory that cannot fit with evidence is added without it.
- `omitted_memories` = eligible memories not shown.
- Clusters: every top cluster named by a shown node's `cluster_id` or `sources`, and every collection used. `size` = shown nodes inside (a top cluster sums its collections; 0 is allowed). `total` = memories of the caller that belong there, shown or not.
- `synthetic` payload flag: unchanged rule.

Canonical memories: one node per `ClaimRecord`. Sources never duplicate it. A second contributing source moves it to Shared; Forget of that source moves it back. Different values, subjects, predicates, scopes or projects stay different memories (M1, M2 in `known-limitations.md`).

### 3.3 Relationship classes

| Class | Edge kinds | Meaning shown |
|---|---|---|
| Verified relation | SUPERSEDES, REFINES, CONTRADICTS, DEPENDS_ON | Stored, backed by an assertion |
| Provenance | SUPPORTED_BY, OPPOSED_BY, FROM_SESSION | Stored |
| Membership | cluster and collection (not edges; drawn as faint spokes) | Structure only |
| Aggregate | computed in the browser: for each pair of top clusters, relation edges crossing them, plus for (Shared, S) the Shared memories listing S | One line with a count; only when count > 0 |
| Inferred | none | Not drawn; `RELATED` is never created |

### 3.4 Component protocol (`web/mesh/component.py`)

```python
# stage 1: unchanged signature and return value (query dict of a followed evidence link, or None)
render_mesh(payload, *, height=640) -> dict[str, list[str]] | None

# stage 2 (T-07): two optional arguments, same return value
render_mesh(payload, *, height=640, find: dict | None = None, detail: dict | None = None)

@dataclass(frozen=True)
class MeshEvent:
    kind: Literal["find", "open", "close", "invalid"]
    value: object   # find: views.AskRequest; open: UUID; close: "find" | "detail"; invalid: "find" | "open"

take_event() -> MeshEvent | None   # exported by ebrain.web.mesh; pops st.session_state["mesh_event"]
```

- Browser data: `{"graph": <json string>, "height": int, "find": <json string or null>, "detail": <json string or null>}` (the last two from stage 2).
- Browser triggers: `navigate` (path string, as today), and in stage 2 `find` (`{"question", "project", "scope"}`), `open` (memory id string), `close` (`"find"` or `"detail"`).
- `navigate` keeps today's path: read from the mount result after fetching, accepted only if it equals a link offered now in the graph, the find data or the detail data (extend `in_app_query` to take these extra links), after `safe_open_path`. Existing tests of it keep passing.
- `find`, `open`, `close` use callbacks (`on_find_change`, `on_open_change`, `on_close_change`). A callback checks **shape only** and stores a `MeshEvent` in `st.session_state["mesh_event"]`; the page calls `take_event()` (looked up with `getattr`, since test stubs lack it) **before** fetching, so one rerun is enough. Shape checks: `find` has exactly the keys `question`, `project`, `scope` and passes `views.AskRequest.model_validate`; `open` is a canonical UUID string; `close` is one of the two words. A rejected `find` or `open` becomes `invalid`.
- Authorization of `open` is the API's: `ctx.api.memory(id)` under the caller's own database rules; unknown, foreign and forgotten ids give the same not-found. No earlier view is kept to check it.
- Test first that Streamlit 1.68 exposes the trigger value to the callback via `st.session_state[COMPONENT_NAME]`. If not, read it from the mount result, store the event and call `st.rerun()`.

### 3.5 State, caching and Forget

- The page fetches the graph on every run. **No server or session cache of memory content.**
- Session state keys: `mesh_find` = (AskRequest, snapshot_id, answer ids, needs_context, unknown, revision, seq); `mesh_open` = (memory UUID, seq); `mesh_seq` = counter; `mesh_event`. `reset_user_state` already clears them on sign-out. Never store quotes, labels or values there. The only exceptions are the user's own question and scope, and `needs_context` (project and scope names), all removed with the find.
- **Every** find or detail object sent to the browser, including message-only ones, carries a new `seq` from `mesh_seq` whenever an event produced it, so two identical failures still update the component and "Searching…" always ends. Find objects also carry `question`, `project` and `scope` of the request.
- Each run, in order: `take_event()`; a `close` removes that state; an `invalid` find sends `{"seq", "message": "That search could not be run."}`; a `find` calls `ctx.api.ask`; fetch the graph with `pin` = [open id] + answer ids, cut to 10; for a new find record `revision = graph.revision`; if a stored find's revision differs from the graph's, drop it and send the message "Your memory changed since this search. Search again."; otherwise fetch `ctx.api.evidence(snapshot_id)`; if it is not found or `unavailable`, drop the find with "Part of what answered this is no longer available."; if a memory is open, fetch `ctx.api.memory(id)`; if not found, drop it and send `detail = {"seq", "memory_id", "message": "This record is not available."}`, on which the browser closes that panel or lens.
- Signed-out outcomes go through the existing `common.failure` handling.
- Browser: the component **updates in place** when data changes (never destroy and recreate for new data). Records absent from the new graph lose their label, panel, highlight and focus membership **immediately**; their dot may fade for 300 ms with no data attached. A selection, lens or focus whose record is gone closes.
- The browser may remember across page switches, in a `window` variable, only: node id → last cluster id and world position, camera, selected memory id. Never text.
- A page that is already open shows what it loaded until it reruns (as today). Say so in the reviewer notes.

### 3.6 Errors and empty states

| Situation | Behaviour |
|---|---|
| Empty graph | Existing `EMPTY_TEXT`; page keeps its "Add Memory" link |
| Canvas 2D unavailable | "The Mesh view cannot start in this browser. No substitute picture is shown." Find in view, panel and record list still work |
| Invalid payload or drawing exception | Page shows "The Memory Mesh could not be drawn." Log the exception type only |
| Truncated | "Showing N of M memories" (M = N + omitted) and "+K more" on affected clusters from `total` |
| Synthetic | Existing banner when `synthetic`; demo clusters always carry "(synthetic)" |
| Ask fails or times out | `find = {"seq", "question", "project", "scope", "message": "Search is unavailable. Try again."}`; find in view keeps working |

## 4. Frontend specification

### 4.1 Layout of the page

The Mesh page only: call `st.set_page_config(layout="wide")` as the first statement of `mesh_page.render`. If the stage stays narrower than 900 px at a 1400 px viewport, add on this page only a `st.html` style that sets `.stMainBlockContainer{max-width:100%}`. Other pages must not change.

```text
 Memory Mesh                                  [synthetic banner when it applies]
 +--------------------------------------------------------------------------------+
 | [ Find in your memory ....................... ]   Universe > Codex > shop      |
 | E / BRAIN                                                     +-------------+  |
 | SPATIAL MEMORY SYSTEM            (canvas, full width)         | panel, only |  |
 |                                                               | when needed |  |
 | 214 records / 5 clusters · 100%        Drag to rotate · Scroll to zoom         |
 | [auto-rotate] [-] ====o===== [+] 100% [Reset] [Focus*]  Structured Map 2D: soon|
 +--------------------------------------------------------------------------------+
 Open a record without the canvas (expander: existing selectbox)      [Refresh]
```

- Stage height 640 px (the page passes it), width = container. Below 700 px width the panel covers the bottom half.
- Panel: 320 px, right overlay, only for a selection, cluster, find or lens; has a close button; scrolls inside itself; `aria-live="polite"`.
- `*` Focus appears only with a selected memory or find answers.
- "Structured Knowledge Map (2D) · Coming Soon" is a disabled control with a lock; it does nothing.
- Removed: project text box, evidence checkbox, cluster chip row, large legend. A small "Key" button toggles a legend overlay (status shapes, line styles).

### 4.2 `scene.js` (new file `ebrain/web/mesh/frontend/scene.js`)

Plain script, no `import`/`export`, defines `const EBrainScene = { create(canvas, options) }`. `component_js()` becomes `scene.js + "\n" + mesh.js`. The prototype uses the same `scene.js`.

Scene methods: `setGraph(view)`, `setHighlight(nodeIds, edgeIds, accent)`, `setFocus(nodeIds | null)`, `setLens(memoryNodeId | null)`, `flyTo(worldPoint, zoom)`, `zoomTo(z)`, `reset()`, `setAutoRotate(on)`, `resize(w, h)`, `worldPosition(id)`, `screenPosition(id)`, `alphaOf(id)`, `snapshot()` (returns `{yaw, pitch, zoom, target, level}`), `restore(state)`, `on(name, handler)` for `hover`, `click`, `background`, `level`, and `destroy()`.

**Deterministic layout (no physics).**

- `h(id, salt)` = `fmix32(fnv1a32(id + "#" + salt)) / 2^32`. Plain FNV-1a is **not** enough: salts then give nearly equal values and every cloud collapses into a thin spiral. `fmix32(x)`: `x ^= x>>>16; x = Math.imul(x, 0x85ebca6b); x ^= x>>>13; x = Math.imul(x, 0xc2b2ae35); x ^= x>>>16; return x>>>0`. FNV-1a must use `Math.imul(h, 0x01000193)>>>0`. Test: over 4,000 ids the correlation between the `u`, `t` and `r` values is below 0.05.
- `dir(id)`: `u = 2*h(id,"u")-1`, `t = 2π*h(id,"t")`, vector `(sqrt(1-u²)cos t, u, sqrt(1-u²) sin t)`.
- Layout key of a top cluster = its id without the `source:` prefix. Top clusters sit at radius 260 on these unit directions (normalize them): claude-code (-0.94, 0.20, 0.28); codex (0.94, 0.20, -0.28); documents (0.10, -0.93, 0.35); demo (-0.10, 0.93, -0.35); demo:claude-code (-0.45, -0.45, -0.77); demo:codex (0.45, -0.45, 0.77); demo:documents (-0.45, 0.50, 0.74); demo:team-notes (0.45, 0.50, -0.74); unclassified (0.55, 0.00, -0.83). `shared` is at the origin. Any other key (for example the clusters of a `project`-grouped payload): `dir(id)`.
- Collection (a cluster with `parent_id`) = parent hub + `dir(collectionId)` × (28 + 34·h(collectionId,"r")).
- Every other node = collection position + `dir(nodeId)` × (6 + 54·h(nodeId,"r")^1.6). A node placed directly in a top cluster uses the hub as that centre; a node with no cluster uses the origin. SUBJECT nodes (project grouping only) are drawn as dust.
- A position depends only on ids, so it survives reloads and new records.
- When a node's collection changes between two graphs, move it along a straight line over 900 ms (ease in-out); new nodes fade in over 400 ms.

**Camera.** State: yaw, pitch (clamped ±85°), target point, zoom `z` (0.8–8). Distance `D = 1600 / z`, focal length `f = 2.2 × stage height`, perspective scale `f / (D + depth)`; cull when `D + depth < 40`. Default yaw 0, pitch 0.25 rad, `z = 1`, target origin: the universe then spans about 0.9 of the stage height (VA-7).

- Drag rotates (0.006 rad/px) with inertia (velocity × 0.92 per 16 ms). Right-drag or Shift-drag pans. Wheel and pinch zoom: target zoom × `exp(-deltaY × 0.0015)`; actual zoom eases toward target with a 120 ms time constant.
- Zoom toward the pointer: pick the nearest hub (top cluster below `z` 1.8, else collection) within 0.15 H of the pointer; move the camera target toward it by `1 - z_old/z_new` when zooming in. When zooming out, move the target toward the origin by `1 - z_new/z_old`; at `z ≤ 1.2` it is the origin.
- Fly-to: 700 ms cubic ease in-out on target and zoom.
- Auto-rotate: 4°/s of yaw. Paused while a pointer is down, over a node, or while a selection, lens, find result or focus is active; resumes afterwards if the switch is on. Off at start when `prefers-reduced-motion`; then fly-to and tweens are instant.
- Draw on `requestAnimationFrame`; stop drawing when nothing moves and no animation runs.

**Drawing.** Canvas 2D, device pixel ratio capped at 2. Pre-render dot and glow sprites; draw lines in one path per style; order dots back to front in 16 depth buckets; depth alpha `clamp(1.15 - 0.35·(depth+360)/720, 0.55, 1.1)`. No per-frame gradient creation, no DOM work per frame.

**Colors.** Background `#07080b`. Idle hub `#5a5e66`; lit hub `#eff2f9`; idle dust `rgba(170,175,185,0.35)`; lit dust `rgba(200,205,215,0.9)`; lines `rgba(205,210,220,α)`; idle label `#8b9099`; lit label `#eef1f7`. **Accent `#7fd4ff`** only for Find results, selection and Focus. Hover lights in white. Status is never carried by color.

**Hover.** Pointing at a top hub (or any of its dots at L1) lights that cluster to full and dims others to 0.35, eased over 180 ms. The highlight stays after the pointer leaves, until another cluster is pointed at, or a background click or Reset. Picking: nearest projected node within max(8 px, its radius); hubs win ties.

### 4.3 Four levels

Level from zoom with hysteresis: L2 at `z ≥ 1.8` (back below 1.65); L3 at `z ≥ 3.2` (back below 2.95). L4 is only the lens. Fades use smoothstep: collection names over 1.5–2.0; aggregate lines fade out over 1.6–2.4; exact relations fade in over 2.8–3.4; memory names over 3.0–3.5. Zoom never moves a node.

| | L1 Universe | L2 Collections | L3 Knowledge | L4 Evidence lens |
|---|---|---|---|---|
| Nodes drawn | Hubs; every record as dust | Plus collection hubs | Memories by status shape; evidence and sessions faint | Chosen memory, centred; satellites |
| Size | Hub core 0.025–0.04 H, glow up to 0.18 H lit; dust 0.005–0.010 H with perspective | Collection core 0.6 of a hub, by record count (log) | Accepted 4.5 px, others 3.5 px, subject to perspective | Chosen 12 px |
| Lines | Aggregates (α 0.06–0.14, 1 px); spokes to collection hubs α 0.05 | Aggregates; spokes to up to 30 members per collection α 0.05 | SUPERSEDES solid arrow to the older; REFINES long dash arrow; CONTRADICTS short dash with "≠"; DEPENDS_ON dotted arrow | Labelled: supports, opposes, session, supersedes, refines, contradicts, depends on |
| Names | Cluster names; "N disputed" under a hub that has them; corner captions | Plus collection names | `subject · predicate: value` and status word, at most 40, nearest the centre first, no overlaps | All satellites |
| Hidden | Record text, evidence | Evidence, line types | Quotes | Everything unrelated at α 0.12 |
| Enter | Default; zoom out; path "Universe" | Click a top hub (fly to it, z 2.4), or zoom | Click a collection hub (fly, z 4.2), or zoom | Click the selected memory again, Enter, or "Evidence view" |
| Leave | — | Zoom out, path, Esc (one level up) | Same | Esc, Back or close: restores the camera saved on entry |
| Other clusters | Aggregates | Aggregates | Exact line to the real record, dimmed | Each satellite names its source cluster |
| Find | Matching dust accented; hubs show "N matches" | Matching collections accented | Matching memories and their lines accented | Matching evidence accented |
| Focus | Needs a selection or find | Same | Yes | Yes (stays in the lens) |

L4 satellites are drawn as a screen-space ring of radius 0.28 H around the chosen memory: earlier values left, later values right, evidence along the bottom arc, each evidence's session just outside it. Originals do not move. Clicking an earlier or later value opens its lens; clicking evidence shows its facts in the panel. Status shapes: Accepted filled; Disputed double ring; Needs review and Proposal dashed ring; Historical small dim ring; Rejected, Quarantined, Retracted faint hollow. The word is always shown with the shape.

Panel content in stage 1 (from the payload only): title, status, confidence, context, source cluster(s), project, relations, evidence and session rows, the safe in-session "Evidence" link, and V1's refusal text for unfollowable links. Port these from V1 `mesh.js`.

### 4.4 Find

**In view (stage 1).** On input: match all words against label, subject, project, status and kind words, and cluster names. Accent matches; list up to 8 under the box; picking one selects and flies to it. Stage 1: Enter picks the first.

**Ask (stage 2).** Placeholder "Find or ask your memory", `maxlength` 500. Enter sends `find`; the panel shows "Searching…" until find data with a new `seq` arrives. The server data:

```json
{"seq": 4, "question": "...", "project": null, "scope": {},
 "unknown": false, "needs_context": ["project:shop", "environment=production"],
 "answers": [{"memory_id": "...", "title": "app · database: PostgreSQL", "status": "ACCEPTED",
   "confidence": "MEDIUM", "stale": false, "context": "shop", "in_view": true, "open_path": "/?memory=...",
   "quotes": [{"excerpt": "...", "source_label": "...", "source": "Claude code", "observed_at": "...",
               "role": "SUPPORTS"}]}],
 "evidence_path": "/?snapshot=...", "message": null}
```

Built by pure functions in a new `ebrain/web/mesh/panels.py` from `AskResult` and the snapshot (evidence items follow their memory item; at most 3 quotes per answer, supporting first). The browser composes the answer only from these fields and the graph:

- Per answer: title; "Status · Confidence confidence" (and "Stale"); context; one line per verified relation in the graph: "Replaced:", "Replaced by:", "Refines:", "Refined by:", "Contradicts:", "Depends on:", "Needed by:" + other label and status; quotes as `"excerpt" — source_label · source · date`, opposing ones prefixed "Opposing:"; no quotes: "No quote is available."; "Evidence" link.
- No answers: "Nothing stored matched this question." Unknown with answers: "No accepted memory answers this. These related records are not current truth."
- Any disputed answer: "Sources disagree. E-BRAIN does not pick a winner."
- Needs context: "More context is needed:" and one button per choice; pressing sends a new `find` built from the current data's `question`, `project` and `scope`, with the choice applied: a `project:` choice replaces the project; a `key=value` choice replaces that scope key and keeps the others.
- Footer: "E-BRAIN shows stored records and quotes. It does not write explanations. Keyword search." plus "Open the stored snapshot".
- Lit: answer nodes, their verified-relation neighbours, those lines, and their evidence nodes. The camera flies to fit them. The highlight survives zoom and level changes until Find is closed.

Find never invents text, never shows a record outside the server data, and works with no AI agent.

**Detail (stage 2).** Selecting a memory (not only entering the lens) sends `open`; the stage 1 panel shows at once and is enriched when the detail with the matching id arrives; clearing the selection sends `close: "detail"`. `panels.py` turns `MemoryDetail` into: `seq`, `memory_id`, title, status, confidence, in effect, explanation, project, scope, valid range, versions (status, confidence, valid and known ranges, explanation), evidence (excerpt, source label and kind, agent, trust, date, role, independent, echo), relations (type, direction, id, label, status), open path. All dates formatted with `logic.fmt_time`. The panel and the lens use it when its id matches the selection.

### 4.5 Focus

Seeds: the selected memory, or all find answers. Members: seeds; memories one verified relation away; evidence and sessions of the seeds. "Widen" (only if time) adds one more relation step. At most 60 nodes, in that order; then "+N more". On entry save camera, selection and highlight; fit the members keeping yaw and pitch. Members keep full strength with accented lines; everything else α 0.08, unnamed and not pickable. Rotate, zoom, pan and selecting members keep working; selecting a member does not recompute the set. Exit (button, F, or Esc) restores the saved state. No blur.

### 4.6 Navigation and accessibility

Keys while the Mesh has focus: arrows rotate, `+`/`-` zoom, Enter opens the selected memory's lens, `F` toggles Focus, Esc closes lens, then focus, then find, then selection, then goes up a level. Keys must not reach Streamlit shortcuts (keep V1's `stopPropagation`). All controls are real buttons with labels. The record selectbox under the canvas stays as the non-canvas route.

## 5. Visual acceptance benchmark (reference video)

Reference: `20261204-0700-12.6988332.mp4` (570×476, 66 s). Measured 4 Dec: background `#07080b`; lit hub `#eff2f9`; auto-rotation slow (about 3–5°/s, estimated from hub movement); zoom slider 80–480%; the highlight switches within one frame and persists; zoom only enlarges (the video shows **no** semantic zoom, search, panel or Focus). The technology used is unknown.

H = stage height. All are required unless marked.

| ID | Criterion | How checked |
|---|---|---|
| VA-1 | Near-black `#07080b` stage; monochrome, no hue except the accent | screenshot, palette test |
| VA-2 | At least 8 clusters and 1,150–1,200 nodes in the prototype; clearly separate spherical clouds, denser toward the centre; at the default view no two hubs closer than 0.12 H on screen | screenshot, script |
| VA-3 | Bright hubs with a soft radial glow; unlit hubs visible but quiet | side-by-side |
| VA-4 | Fine dust points, not outlined balls; no outlines or labels on dust | side-by-side |
| VA-5 | Hairline connections, hub to hub, α at most 0.14; faint spokes; no arrows at L1 | side-by-side |
| VA-6 | At L1 only cluster names and the small corner captions | screenshot |
| VA-7 | At the default view, the larger side of the projected bounding box of all node centres is 0.85–0.95 H | script |
| VA-8 | Continuous 3D rotation at 4°/s (±0.5), no jumps | script samples `snapshot().yaw`; look at G0 |
| VA-9 | Drag follows the pointer; inertia stops within 1.2 s | script samples yaw after release; look at G0 |
| VA-10 | Eased zoom; fly-to 700 ms (±100); no snapping | script samples zoom; look at G0 |
| VA-11 | Hover lights a whole cluster and dims the rest over 180 ms (±60) (the video snaps; easing is intended) | script samples `alphaOf(id)`; look at G0 |
| VA-12 | Level changes cross-fade; nothing jumps | script: positions unchanged across levels; look at G0 |
| VA-13 | Same data gives identical positions after reload | automated |
| VA-14 | A memory moving into Shared glides there and ends exactly at its new position | script samples `worldPosition`; look at G0 |
| VA-15 | 1,168 nodes: median at least 55 fps and no frame over 50 ms during auto-rotation on the owner's laptop (headless Chromium, GPU flags `--use-gl=angle --use-angle=d3d11 --enable-gpu --ignore-gpu-blocklist`, `channel="chromium"`; print the renderer string). 5,000 nodes: median at least 30 fps | benchmark script |
| VA-16 | The owner, comparing both, accepts the look and movement | owner, gate G0 |

For comparison, V1 on that laptop: 60 / 45 / 8 fps at 100 / 1,000 / 5,000 nodes. Targets are not results until measured.

## 6. Tasks

Every task: run the checks of §7.1 for what it touched; commit on its branch; update `PROGRESS.md` at gates.

### T-00 Setup (10 min). Prerequisite: owner's handoff approval

Check §2 against the repository (stop only if `main` has moved with conflicting changes). Create `task/mesh-v2` from `main`. Commit the uncommitted documents (not the video) as `docs: Memory Mesh V2 specification and decisions`. Add `prototypes/mesh-v2/dist/` to `.gitignore`. Run §7.1 once to get the baseline.
**Done:** clean tree except the video; baseline test count recorded.

### T-01 Visual prototype (75 min). After T-00. Stream A

Files: new `ebrain/web/mesh/frontend/scene.js` (§4.2, §4.3 levels L1–L3, hover, fly, tween, auto-rotate); new `prototypes/mesh-v2/synthetic.js` (seeded generator of a `GraphPayload`-shaped view: Shared plus 7 clusters labelled "Claude Code · synthetic", "Codex · synthetic", "Documents · synthetic", "Sample 5…8 · synthetic", mapped to the keys claude-code, codex, documents, demo, demo:claude-code, demo:codex, demo:documents so they take distinct slots; 3–6 collections each; 1,168 nodes; about 60 relations; `?nodes=N` overrides the count); `prototypes/mesh-v2/bootstrap.js` (controls: auto-rotate, zoom slider, Reset, banner "SYNTHETIC PROTOTYPE DATA — NOT YOUR MEMORY", a button "Add a second source" that moves one memory into Shared); new `scripts/build_mesh_prototype.py` (writes one self-contained `prototypes/mesh-v2/dist/mesh-prototype.html`); new `scripts/record_mesh_prototype.py` (Playwright: records `dist/prototype.webm`, about 30 s: 6 s rotation, hover two clusters, drag, wheel into a cluster to L3, out, "Add a second source"; saves screenshots; prints fps for 100, 1,168 and 5,000 nodes). Optional: a side-by-side image of the video frame at 2.5 s and the prototype start (needs a Python with OpenCV; the system `python` has it).
Do not wire the prototype into the application.
**Tests:** `node --check` on `scene.js`, `synthetic.js` and `bootstrap.js`; the hash correlation test of §4.2; the record script reports no page errors and no network request, and measures VA-7 to VA-14 by sampling the scene (the look is the owner's judgement at G0).
**Done:** VA-1…VA-15 checked and reported with figures; HTML and recording ready.

### Gate G0: owner approves the prototype

Give the owner the two absolute file paths and four things to try. Wait.
- Approved: continue with T-03.
- Changes requested: **one** revision round of at most 45 min.
- Rejected again, or VA-15 cannot be met: do not integrate. Report why, recommend a Three.js drawing layer under the same layout and levels with an estimate, leave production unchanged, and go to T-10.
T-02 continues during the wait; nothing is merged to `main` before G0 passes.

### T-02 Source grouping and pins (50 min). After T-00. Stream B, parallel with T-01

Files: `ebrain/contracts/graph.py`, `ebrain/contracts/api.py`, `ebrain/api/app.py`, `ebrain/api/mesh.py` (keep `build` for `project`; add `build_sources`), `ebrain/web/client.py` (`graph(project=None, include_evidence=False, grouping="project", limit=None, pins=())`; send repeated `pin` parameters, so widen the params type), `docs/contracts/openapi-mvp.yaml` (regenerated), `tests/api/test_api_memory.py`, `tests/api/test_api_isolation_forget.py`, `tests/test_contract.py`, `tests/local/live_acceptance.py` (add the checks below to the "memory mesh data" section, calling `grouping=source`).
**Tests (synthetic):**

| ID | Input | Expected |
|---|---|---|
| S1 | Claude Code and Codex sessions state the same value, same project, subject, predicate | one memory node; cluster `source:shared\|project:…`; `sources` = both keys |
| S2 | Forget the Codex session of S1 | same node id, now under `source:claude-code`, one source |
| S3 | The second source is an echo | stays in the first source |
| S4 | A DEMO and a real session support one memory | placed by the real source only |
| S5 | WEB session with and without a title | `source:documents`, collection per session |
| S6 | Another user, also with `pin=<first user's memory>` | empty graph, 200, nothing disclosed |
| S7 | `pin` of a forgotten memory | absent, no error |
| S8 | `limit` too small, one old memory pinned | `truncated`, `omitted_memories` > 0, the pinned one shown, every shown edge valid, `total` correct |
| S9 | 11 pins | 422 |
| S10 | default `grouping` | existing tests pass unchanged |

**Done:** all pass; contract check passes.

### T-03 Integrate renderer and levels (60 min). After G0 and T-02

Files: `frontend/mesh.js` (rewrite as controls and panels over `EBrainScene`), `frontend/mesh.css`, `component.py` (`component_js` = scene + mesh; drop `VENDOR_JS`), delete `ebrain/web/mesh/vendor/`, `ui/mesh_page.py` (wide layout; `grouping="source"`, `include_evidence=True`, `limit=1000`; remove project box and checkbox; selectbox into an expander; Refresh below), `tests/mesh/*`, `tests/web/test_web_pages.py`.
Keep: mount name, `safe_open_path`, `in_app_query`, empty/synthetic/truncated texts, the in-session evidence link behaviour, update in place instead of destroy/recreate, `api.screenPosition(id)` on the host for tests; `root.dataset.state="ready"`, `dataset.level`, `dataset.selected`, `dataset.hover`, `dataset.focus`.
Test changes: delete the vendored-hash and licence-list tests with the folder; replace library-specific assertions in `test_own_script_has_no_html_sink` (keep the sink list, check both scripts); the palette test reads `scene.js`, `mesh.js` and the CSS, allows channel spread up to 16 plus exactly `#7fd4ff` / `127,212,255`, and requires more than 10 colour literals instead of 40; "loads nothing from elsewhere" covers `scene.js`. Mark the three V1 browser tests `skip("replaced in T-06")` and report them as skipped until then; T-06 replaces them.
**Done:** L1–L3 work on the sample payload and on a source-grouped payload.

### T-04 L4 lens and panel from loaded data (30 min). After T-03

§4.3 L4 and the stage 1 panel. **Done:** lens opens only by the listed actions, restores the camera on exit, safe evidence link works without reload.

### T-05 Focus and find in view (30 min). After T-04

§4.4 in view, §4.5. **Done:** exit restores camera, selection and highlight exactly.

### T-06 Stage 1 tests and measurements (40 min). After T-05

Browser tests (`tests/mesh/test_mesh_browser.py`; software rendering is fine; add a source-grouped sample `docs/contracts/examples/mesh-v2-graph.sample.json`, validated against the contract): canvas not blank; level changes with zoom and back, with hysteresis; positions identical after reload and after new data that adds a node; hover sets `dataset.hover`; a changed cluster tweens and ends at the new position; removed record loses selection and panel text at once; lens and focus enter and exit; find in view; hostile labels stay text; evidence link keeps the session twice; no page errors; no external request. Then `scripts/record_mesh_prototype.py` figures again and a benchmark of the **integrated** component at 100, 1,000 and 5,000 synthetic nodes (record all figures in `PROGRESS.md`).
**Done:** everything in §7.1 green.

### Gate G1: stage 1 release

Merge `main` into the branch; PR; all GitHub checks green; merge with a merge commit (no `[skip render]`). Then §7.3. Then the owner's check (§7.4). A failed blocker means rollback (§7.5).

### T-07 Find through Ask (60 min). Python may start earlier (Stream B, §8); browser part after G1

Branch `task/mesh-v2-find`, merged to `main` only after G1. Files: new `web/mesh/panels.py`, `web/mesh/__init__.py` (export `take_event`), `component.py` (§3.4), `ui/mesh_page.py` (§3.5), `frontend/mesh.js` (§4.4), tests in `tests/mesh/`, `tests/web/` (test stubs of `render_mesh` accept `**kwargs`).

| ID | Input | Expected |
|---|---|---|
| F1 | "Why did we switch from SQLite to PostgreSQL?" on a stored replacement | PostgreSQL answer, its quote, "Replaced: …SQLite (Historical)" |
| F2 | words matching nothing | "Nothing stored matched this question."; nothing lit |
| F3 | disputed pair | both lit; no winner |
| F4 | two projects with different values | context buttons; pressing one re-asks and settles |
| F5 | answer outside a truncated graph | pinned and shown |
| F6 | Forget something behind a stored find, then rerun | find dropped with a message; the forgotten quote and value appear nowhere in component data or session state |
| F7 | a new submission changes the revision | find dropped with the message |
| F8 | browser sends a 501-character question, a scope of 9 entries, a non-UUID id, a foreign path | nothing is asked or fetched for it; a bad find shows "That search could not be run." |
| F8b | `open` with another user's or a random UUID | API not-found; "This record is not available."; nothing disclosed |
| F8c | Ask fails twice with the same question | both replies carry different `seq`; "Searching…" ends both times |
| F8d | two context choices pressed in turn | both stay applied in the next request |
| F9 | quote containing `</script><img onerror=…>` | shown as text |
| F10 | Ask unavailable | message; page stays usable |

### T-08 L4 detail (35 min). After T-07

§4.4 detail. Tests: versions and quotes shown; a forgotten or foreign id closes the lens with no content; relation to an unshown memory pins it.

### T-09 Stage 2 release (40 min). After T-08

All §7.1; browser test of F1 and F6 through the mounted component; PR; merge; §7.3; owner check §7.4. **Gate G2.**

### T-10 Final acceptance and reviewer notes (90 min). After G2, or after the last successful gate

The **final smoke** (5 Dec 05:00–06:00) is §7.3 steps 1–2, `tests/local/live_signin_checks.py`, and the owner opening the Mesh once.

On the deployed version: §7.3 in full; `tests/local/live_signin_checks.py`; both agents `ask` once through the installed bridge; Claude Code → Codex round trip re-confirmed read-only (`ask`); Forget of the run's synthetic data confirmed absent from graph, Find and Mesh data; startup time after sleep if it occurs; Render memory figure if the owner reads it. Write `docs/reviewer-notes.md`: what to try, in order; live URL; limits (F1, F2, M1–M4, page reload signs out, CLI needs the repository, open pages update on rerun, keyword Find, what is Coming Soon, what was not verified). Update `PROGRESS.md`. Merge documents with `[skip render]`.

### T-11 Agent instruction text (optional, 20 min)

Evaluation: wording can reduce M1–M4 without touching the engine, at the cost of a few hundred characters of tool description; it cannot guarantee agent behaviour. In `ebrain/cli/bridge.py` `SUBMIT` rules add:

```text
- A more specific value of the same fact (for example PostgreSQL, later PostgreSQL 17): reuse the same project,
  subject, predicate and scope and set change_hint=REFINES. A different value that replaces it:
  change_hint=SUPERSEDES. Without a hint or a date, two different values are recorded as a dispute. Set a hint
  only when the source says there was a change.
- Anything you know only because E-BRAIN told you earlier is an echo, also when you word it yourself.
- depends_on: when the source says one fact relies on another, name that subject, predicate and scope. Never guess.
```

Own branch `task/mesh-v2-instructions`; PR; checks green; merge with `[skip render]` (the server does not use this text). Run CLI tests. Reinstall on the owner's computer: `& "$env:LOCALAPPDATA\ebrain-cli\Scripts\python.exe" -m pip install --no-deps --force-reinstall .` (confirm the path exists first; sign-ins live in `%USERPROFILE%\.ebrain\cli` and are not touched). The owner restarts the agents. Report the behaviour effect as **not verified** unless a real agent run shows it.

### T-12 Real project memories (optional, 20 min; owner approval of the list required)

Source: `docs/memory-mesh-v2-real-memories.md`. If the owner has not approved it, do nothing. If approved (all or listed rows): submit with the `ebrain` MCP `submit` tool exactly as that file's JSON companion says, `dry_run=true` first; stop if any decision differs from the file's expected one. Rows marked for Codex are submitted by Codex (`codex exec`, as in `docs/evidence/t4-agent-continuity.md`) from the same document text. Never add rows, never invent quotes.

### T-13 Larger synthetic dataset for reviewers (optional, 60 min)

New `ebrain/api/demo_universe.py`: a deterministic generator, dataset label `universe-1`, all sessions `agent_kind DEMO`, `author_label` one of `Claude Code`, `Codex`, `Documents`, `Team notes`, projects `demo-<area> (synthetic)` for four areas, every title and evidence starting `SYNTHETIC`; 150–200 **distinct** facts (no repeated record to add density) in at most 36 submissions, including at least 20 corroborations by a second simulated source (appear in Shared), 5 replacements, 3 refinements, 3 disputes, 3 quarantines, 5 declared dependencies. `POST /v1/demo/load?dataset=universe&batch=N` stores 6 submissions per call; `DemoLoadResult` gains `batches: int = 1`. Default `/demo/load` unchanged. Home page: a second button "Load the larger synthetic set", behind the existing agreement checkbox, looping over batches with a progress bar. Tests: counts, Shared present, `synthetic` true, reload stores nothing, forgotten stays forgotten, each batch under 5 s on the local database. Own branch `task/mesh-v2-data` from the latest released `main`; PR; merge (deploys) by 21:30; then §7.3 and the owner loads the set once and opens the Mesh. If not green by then, it is not merged.

## 7. Verification, deployment, rollback

### 7.1 Local checks (PowerShell, repository root)

```powershell
docker run -d --rm --name ebrain-test-db -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:55432:5432 postgres:17-alpine
$env:EBRAIN_TEST_DB_URL = "postgresql://postgres@127.0.0.1:55432/postgres"
.\.venv\Scripts\python.exe -m ruff check ebrain scripts tests
.\.venv\Scripts\python.exe -m ruff format --check ebrain scripts tests
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe scripts\export_contract.py --check
.\.venv\Scripts\python.exe -m pytest
docker stop ebrain-test-db
```

The browser tests skip where Chromium is missing (CI): they must be run locally and reported separately, with skip counts.

### 7.2 Branches and gates (all times IST, 4 Dec unless said)

Estimates from the start of T-00: stage 1 released after about 4 h 50 min; stage 2 about 75–95 min later with Stream B's Python ready. **Both stages need a start by about 15:15.**

| Gate | Latest | If missed |
|---|---|---|
| Start of build | 16:45 | Do not start; go to T-10 |
| G0 prototype shown | 18:15 (and about 90 min after the start) | Show what exists; the owner decides to continue or stop |
| G0 approved | 18:30 | Stop V2; production unchanged |
| Entry to stage 2 releases | G1 merged by 20:15 | Stage 2 is dropped |
| G1 stage 1 merged | 21:30 | Do not release V2; V1 stays live |
| G2 stage 2 merged | 21:30 | Stage 2 is dropped unless green and deployed by 22:00 |
| **Freeze** | 22:00 | Afterwards only fixes for release blockers |
| T-10 | after the last gate, until 00:30 | Report unrun checks as not run |
| Final smoke (T-10) | 5 Dec 05:00–06:00 | |
| **No deploys** | after 5 Dec 06:00 | |

Stage 2 means T-07, T-08 and T-09 together; if T-08 alone is not ready, release T-07 without it. Cut order when late: T-13, T-12, T-11, "Widen", T-08, stage 2. Never cut tests, safety rules or the release checks.

### 7.3 After every deploy

1. `gh api repos/jvsing/ebrain/deployments --jq '.[0] | {id,sha,created_at}'`, then `gh api repos/jvsing/ebrain/deployments/<id>/statuses --jq '.[0].state'` until `success` for the merge commit.
2. `.\.venv\Scripts\python.exe scripts\preflight.py --url https://ebrain-uplb.onrender.com` (all checks pass, baseline `0002`).
3. `.\.venv\Scripts\python.exe tests\local\live_acceptance.py --agent claude-code` (needs the existing CLI sign-in; synthetic data, which it forgets). If the sign-in has ended, ask the owner to run `ebrain login`.

### 7.4 Owner's browser check (10 minutes, only the owner can do it)

Sign in; open Memory Mesh. Expected: slow rotation and named source clusters; hovering lights one; clicking flies in; a memory opens a panel and the Evidence view; Focus dims the rest and exit restores; Evidence link opens the record without signing out. Stage 2: ask a question and see the records light and an answer with quotes. Sign out works.

### 7.5 Rollback

Release blockers: signed-in Mesh does not draw or the page errors; another user's or forgotten content visible anywhere; evidence link signs the user out; any previously verified function failing in the live run; sign-in broken.

1. Fastest: the owner uses Render → service → Events → the previous good deploy (`eafb7fe` before any V2 release) → Rollback.
2. **Always** also revert on `main`: `git revert -m 1 <merge commit>` on a branch, PR, merge; otherwise a later merge deploys the bad commit again. Releasing that work later requires reverting the revert.
3. The owner checks that auto-deploy is still on in Render (a rollback may switch it off; not verified).
4. Verify with the tests of the code now live, not of V2: `git worktree add ..\ebrain-rollback <live commit>`, then from that folder run §7.3 steps 2–3 with the main checkout's Python by absolute path (`c:\Users\jaiva\OneDrive\Desktop\memorymesh\.venv\Scripts\python.exe`). Remove the worktree afterwards.

No migration exists, so rollback is safe for stored data. It has never been rehearsed.

### 7.6 Authorizations given by the handoff approval

Creating branches, commits, pushes, pull requests and merge commits for these tasks; deploys through merges at G1 and G2; running the live checks, which write and then forget synthetic data in the owner's workspace; T-11's reinstall; T-10. **Not** included: saving real memories (T-12 needs its own approval), deleting accounts, changing Render or Supabase settings, SQL on the hosted database.

## 8. Parallel work

Stream A (main agent): T-01, T-03…T-06, browser parts of T-07 and T-08. Stream B (one subagent, own git worktree):

1. T-02 on branch `task/mesh-v2-server` from `task/mesh-v2`; merge it into `task/mesh-v2` before T-03.
2. While Stream A does G0 and T-03: **only** the new files `ebrain/web/mesh/panels.py` and `tests/mesh/test_mesh_panels.py`.
3. After T-03 is committed: branch `task/mesh-v2-find` from `task/mesh-v2`, then the Python of T-07 and T-08 (`component.py`, `__init__.py`, `mesh_page.py`, `tests/web/`, `tests/mesh/` Python tests). Stream A does not edit these Python files meanwhile. **Never merged into `task/mesh-v2`**, so stage 1 releases without it; after G1 merge `main` into it.
4. T-13 only if reached.

Stream B runs the checks from its worktree root with the main checkout's `.venv` Python by absolute path, and its own database: container `ebrain-test-db-b` on port 55433 (never stop the other stream's container).

## 9. Known limits to state, not to fix here

M1–M4 and keyword retrieval (`known-limitations.md`); F1, F2; privacy: the operator can read stored data, a cloud agent receives what it reads (research note §0); Find stores a question snapshot, as Ask does; at most 1,000 nodes (about 250–300 memories with evidence) per view; an open page shows loaded data until it reruns; a small workspace (about a dozen memories on 4 Dec) will look much sparser than the video, and that is not to be hidden with filler.

## 10. When to stop and ask the owner

Only for: gate G0; the browser checks (§7.4); approval of the real-memory list; an expired CLI or GitHub sign-in; a Render rollback; a security finding that would make a release unsafe; or a missed gate that §7.2 does not decide. Everything else is yours to decide within this file. Give the owner one manual step at a time, in simple English, with the expected result.

## 11. Startup (sending this is the handoff approval)

Open a **new** agent session in `c:\Users\jaiva\OneDrive\Desktop\memorymesh` (in a terminal: `cd c:\Users\jaiva\OneDrive\Desktop\memorymesh` then `claude`) and send:

```text
Execute docs/memory-mesh-v2.md. I approve the execution handoff, including the authorizations in its
section 7.6. Read its section 0 first; that file is the source of truth. Check the time against the gates
in section 7.2, then start at T-00. Stop at gate G0 and show me the visual prototype before integrating it.
Otherwise stop only for the cases in section 10.
```
