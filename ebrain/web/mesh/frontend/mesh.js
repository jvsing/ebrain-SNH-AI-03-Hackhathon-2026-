// E-BRAIN Memory Mesh V2: controls, panels, Find, Focus and events over EBrainScene (scene.js, same module).
// Rules: show only records the server sent: the graph, the answer of a search and the opened record. User text
// reaches the page only through textContent or canvas fillText, never as HTML. The server is asked only for a
// search (Enter), the selected memory, closing those, and by following an evidence link.

const KIND_TEXT = { SUBJECT: "Subject", MEMORY: "Memory", EVIDENCE: "Evidence", SESSION: "Session" };
const STATUS_TEXT = {
  ACCEPTED: "Accepted", PROPOSAL: "Proposal", DISPUTED: "Disputed", NEEDS_REVIEW: "Needs review",
  HISTORICAL: "Historical", REJECTED: "Rejected", QUARANTINED: "Quarantined", RETRACTED: "Retracted",
};
const CONFIDENCE_TEXT = { HIGH: "High", MEDIUM: "Medium", LOW: "Low", UNKNOWN: "Unknown" };
// How a stored relation reads from its source, and from its target.
const RELATION_TEXT = {
  SUPERSEDES: ["Replaced", "Replaced by"],
  REFINES: ["Refines", "Refined by"],
  CONTRADICTS: ["Contradicts", "Contradicts"],
  DEPENDS_ON: ["Depends on", "Needed by"],
  RELATED: ["Related to", "Related to"],
};
const RELATION_KINDS = new Set(Object.keys(RELATION_TEXT));
const FOCUS_LIMIT = 60;
const LIST_LIMIT = 50;
const PANEL_INSET = 336;
const NARROW = 700;
const REPLY_WAIT = 4000; // a trigger that changes nothing gets no new data
const SEARCH_WAIT = 60000;
const NO_MATCH_TEXT = "Nothing stored matched this question.";
const UNKNOWN_TEXT = "No accepted memory answers this. These related records are not current truth.";
const DISPUTED_TEXT = "Sources disagree. E-BRAIN does not pick a winner.";
// The search is said plainly to be what it is (owner, 4 Dec).
const SEARCH_HINT = ["Keyword search: it finds and shows your records. It does not reason.",
  "For questions that need reasoning, ask your coding agent."];
const FOOTER_TEXT = "This is keyword search, to find and show your stored records and quotes on the map. "
  + "It does not reason or write explanations. For a question that needs reasoning, ask your coding agent "
  + "(Claude Code or Codex) connected to E-BRAIN: see Agent setup.";
const SEARCH_FAILED_TEXT = "Search is unavailable. Try again.";
const MEMORY_KEY = "__ebrainMeshMemory"; // kept across page switches: ids, positions and camera, never text
const UNAVAILABLE_TEXT = "The Mesh view cannot start in this browser. No substitute picture is shown. "
  + "Find and the record list still work.";
const BROKEN_TEXT = "The Memory Mesh could not be drawn.";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function button(className, text, onClick) {
  const node = el("button", className, text);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

const clip = (text, max) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);
const plural = (count, one, many) => `${count} ${count === 1 ? one : many}`;
const titleOf = (node) => (node.kind === "MEMORY" && node.subject ? `${node.subject} · ${node.label}` : node.label);

function statusLine(node) {
  const text = node.kind === "MEMORY" ? STATUS_TEXT[node.status] ?? "Status unknown" : KIND_TEXT[node.kind];
  return node.stale ? `${text} · Stale` : text;
}

function safeOpenPath(path) {
  if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//")) return null;
  if (/[\\\u0000- \u007f]/.test(path)) return null;
  try {
    if (new URL(path, window.location.href).origin !== window.location.origin) return null;
  } catch {
    return null;
  }
  return path;
}

// Only a root-page query link can be handed to the host page, which follows it inside the running session.
function followableInSession(path) {
  const url = new URL(path, window.location.href);
  if (url.pathname !== "/" || !url.search || url.hash) return false;
  return ![...url.searchParams.keys()].some((key) => ["embed", "embed_options"].includes(key.toLowerCase()));
}

function buildModel(graph) {
  const nodes = new Map(graph.nodes.map((node) => [node.id, node]));
  const clusters = new Map(graph.clusters.map((cluster) => [cluster.id, cluster]));
  const incident = new Map(graph.nodes.map((node) => [node.id, []]));
  graph.edges.forEach((edge) => {
    incident.get(edge.source).push(edge);
    if (edge.target !== edge.source) incident.get(edge.target).push(edge);
  });
  const topOf = (cluster) => (cluster?.parent_id ? clusters.get(cluster.parent_id) : cluster);
  const words = new Map(graph.nodes.map((node) => {
    const own = clusters.get(node.cluster_id);
    const text = [node.label, node.subject, node.project, node.detail, KIND_TEXT[node.kind], statusLine(node),
      node.confidence ? `${CONFIDENCE_TEXT[node.confidence]} confidence` : "", own?.label, topOf(own)?.label,
      ...(node.sources ?? []).map((id) => clusters.get(id)?.label)];
    return [node.id, text.filter(Boolean).join(" ").toLowerCase()];
  }));
  return { graph, nodes, clusters, incident, words, topOf };
}

function createMesh(host, data) {
  const kept = window[MEMORY_KEY] ?? null;
  const api = { text: null, generation: 0, navigate: () => {}, send: null };
  let model = null;
  let scene = null;
  let observer = null;
  // The stage never exceeds the window, so that it and its controls can be seen together.
  const fitted = (wanted) => Math.min(wanted, Math.max(460, window.innerHeight - 110));
  let height = fitted(data.height);
  let selected = null; // {type: "node" | "cluster", id}
  let lens = null; // {id, camera}
  let focus = null; // {members, extra, camera, selected}
  let finding = []; // ids matched by the find box
  let ask = null; // the server's find data: an answer or a message
  let searching = null; // {after, request} while a search has no reply
  let dismissed = false; // the user closed the search: replies are ignored until the next one
  let lastSeq = 0;
  let record = null; // the server's detail data of one memory
  let shownFind = null;
  let shownRecord = null;
  const outbox = { find: null, closeFind: false, open: null, busy: false, timer: 0, searchTimer: 0 };

  // ---------------------------------------------------------------- page parts
  const root = el("div", "mesh");
  root.dataset.state = "starting";
  root.tabIndex = -1;
  const banner = el("div", "banner", "SYNTHETIC DEMONSTRATION DATA");
  const truncated = el("div", "notice");
  const stage = el("div", "stage");
  const canvas = el("canvas", "scene");
  canvas.tabIndex = 0;
  canvas.setAttribute("aria-label", "Memory Mesh: drag to rotate, scroll to zoom, arrow keys also rotate");
  const unavailable = el("p", "unavailable");
  unavailable.hidden = true;

  const findBox = el("div", "find");
  const findInput = el("input", "find-input");
  findInput.type = "search";
  findInput.maxLength = 500;
  findInput.placeholder = "Find or ask your memory";
  findInput.setAttribute("aria-label", "Find or ask your memory");
  findInput.autocomplete = "off";
  const findResults = el("div", "find-results");
  findResults.hidden = true;
  const findHint = el("div", "find-hint");
  SEARCH_HINT.forEach((line) => findHint.appendChild(el("div", null, line)));
  findBox.append(findInput, findHint, findResults);
  const path = el("nav", "path-line");
  path.setAttribute("aria-label", "Where you are");
  const panel = el("aside", "panel");
  panel.setAttribute("aria-live", "polite");
  panel.hidden = true;
  const key = legend();
  stage.append(canvas, unavailable, findBox, path, panel, key);

  const controls = el("div", "controls");
  const rotateButton = button("control rotate", "", () => setRotate(!scene?.autoRotateOn()));
  const zoomOut = button("control zoom-out", "−", () => zoomBy(1 / 1.25));
  zoomOut.setAttribute("aria-label", "Zoom out");
  const slider = el("input", "zoom-slider");
  slider.type = "range";
  slider.min = "0";
  slider.max = "1000";
  slider.setAttribute("aria-label", "Zoom");
  const zoomIn = button("control zoom-in", "+", () => zoomBy(1.25));
  zoomIn.setAttribute("aria-label", "Zoom in");
  const percent = el("span", "percent");
  const resetButton = button("control reset", "Reset", () => reset());
  const focusButton = button("control focus", "Focus", () => toggleFocus());
  focusButton.hidden = true;
  const keyButton = button("control key-toggle", "Key", () => {
    key.hidden = !key.hidden;
    keyButton.setAttribute("aria-pressed", String(!key.hidden));
  });
  keyButton.setAttribute("aria-pressed", "false");
  const later = button("control coming-soon", "🔒 Structured Knowledge Map (2D) · Coming Soon", () => {});
  later.disabled = true;
  controls.append(rotateButton, zoomOut, slider, zoomIn, percent, resetButton, focusButton, keyButton, later);
  root.append(banner, truncated, stage, controls);
  host.appendChild(root);

  function legend() {
    const box = el("div", "legend");
    box.hidden = true;
    const item = (swatch, text) => {
      const row = el("div", "legend-item");
      row.append(el("span", `swatch ${swatch}`), el("span", null, text));
      box.appendChild(row);
    };
    box.appendChild(el("div", "legend-title", "Status, by shape"));
    item("status-accepted", "Accepted: filled");
    item("status-disputed", "Disputed: double ring");
    item("status-review", "Needs review or proposal: dashed ring");
    item("status-historical", "Historical: small dim ring");
    item("status-rejected", "Rejected, quarantined or retracted: faint ring");
    box.appendChild(el("div", "legend-title", "Stored relations"));
    item("line-solid", "Solid arrow: replaced the older value");
    item("line-long", "Long dashes: refines");
    item("line-short", "Short dashes with ≠: contradicts");
    item("line-dotted", "Dotted arrow: depends on");
    box.appendChild(el("div", "legend-title", "Other lines"));
    item("line-faint", "Faint lines: belonging, or a count of links between sources");
    return box;
  }

  // ---------------------------------------------------------------- state
  const exists = (selection) => selection
    && (selection.type === "node" ? model.nodes.has(selection.id) : model.clusters.has(selection.id));

  function paint() {
    if (!scene) return;
    const answered = lit();
    if (lens) {
      scene.setHighlight(answered.nodes, [], true); // matching records stay accented in the evidence view
    } else if (finding.length) {
      scene.setHighlight(finding, [], true, { counts: true });
    } else if (answered.nodes.length && !focus) {
      const chosen = selected?.type === "node" ? [selected.id] : [];
      scene.setHighlight([...answered.nodes, ...chosen], answered.edges, true, { counts: true });
    } else if (selected?.type === "node" && !focus) {
      scene.setHighlight([selected.id], model.incident.get(selected.id).map((e) => e.id), true);
    } else {
      scene.setHighlight([], [], false);
    }
  }

  function mark() {
    root.dataset.selected = selected?.id ?? "";
    root.dataset.focus = focus ? "on" : "";
    root.dataset.lens = lens?.id ?? "";
    const memory = selected?.type === "node" && model.nodes.get(selected.id)?.kind === "MEMORY";
    focusButton.hidden = !focus && !memory && !answerIds().length;
    focusButton.textContent = focus ? "Exit focus" : "Focus";
    focusButton.setAttribute("aria-pressed", String(Boolean(focus)));
    root.dataset.search = searching ? "searching" : ask ? "answered" : "";
  }

  function select(selection) {
    selected = exists(selection) ? selection : null;
    if (!selected && !ask && !searching) scene?.setInset(0);
    paint();
    mark();
    renderPanel();
    queueMicrotask(flush); // after every change of this action: one trigger, for its outcome
  }

  function goTo(id, minimum = 4.2) {
    const place = scene?.worldPosition(id);
    if (place) scene.flyTo(place, Math.max(minimum, scene.zoomTargetValue()), inset());
  }

  function enter(clusterId) {
    const cluster = model.clusters.get(clusterId);
    if (!cluster) return;
    if (!focus) select({ type: "cluster", id: clusterId });
    scene?.flyTo(scene.worldPosition(clusterId), cluster.parent_id ? 4.2 : 2.4, focus ? undefined : inset());
  }

  // Follows a record from a list: in the evidence view a memory opens its own view, another record its facts.
  function open(id) {
    if (lens && model.nodes.get(id)?.kind === "MEMORY") {
      openLens(id);
      return;
    }
    select({ type: "node", id });
    if (!lens) goTo(id);
  }

  const inset = () => (stage.clientWidth >= NARROW ? PANEL_INSET : 0);

  function openLens(id) {
    if (model.nodes.get(id)?.kind !== "MEMORY" || !scene) return;
    lens = { id, camera: lens?.camera ?? scene.snapshot() };
    finding = [];
    closeResults();
    select({ type: "node", id });
    scene.setLens(id, { inset: inset() });
    scene.flyTo(scene.worldPosition(id), Math.max(3.4, lens.camera.zoom), inset());
    path.hidden = true;
  }

  function closeLens() {
    if (!lens) return;
    const { id, camera } = lens;
    lens = null;
    scene?.setLens(null);
    scene?.restore(camera, true);
    path.hidden = false;
    select({ type: "node", id });
  }

  // ---------------------------------------------------------------- focus
  function focusSeeds() {
    if (selected?.type === "node" && model.nodes.get(selected.id)?.kind === "MEMORY") return [selected.id];
    return answerIds();
  }

  // The seeds, the memories one stored relation away, and the seeds' evidence and sessions. Nothing else.
  function focusMembers(seeds) {
    const members = new Set(seeds);
    const related = [];
    const evidence = [];
    const sessions = [];
    seeds.forEach((seed) => model.incident.get(seed).forEach((edge) => {
      if (RELATION_KINDS.has(edge.kind)) related.push(edge.source === seed ? edge.target : edge.source);
      else if (edge.source === seed && (edge.kind === "SUPPORTED_BY" || edge.kind === "OPPOSED_BY")) {
        evidence.push(edge.target);
        model.incident.get(edge.target).filter((e) => e.kind === "FROM_SESSION" && e.source === edge.target)
          .forEach((e) => sessions.push(e.target));
      }
    }));
    [...related, ...evidence, ...sessions].forEach((id) => members.add(id));
    const all = [...members];
    return { members: all.slice(0, FOCUS_LIMIT), extra: Math.max(0, all.length - FOCUS_LIMIT) };
  }

  function toggleFocus() {
    if (focus) {
      exitFocus();
      return;
    }
    const seeds = focusSeeds();
    if (!seeds.length || !scene) return;
    const found = focusMembers(seeds);
    focus = { seeds, ...found, camera: lens ? null : scene.snapshot(), selected };
    scene.setHighlight([], [], false);
    scene.setFocus(found.members);
    if (!lens) scene.fit(found.members, inset());
    mark();
    renderPanel();
  }

  function exitFocus() {
    if (!focus) return;
    const saved = focus;
    focus = null;
    scene?.setFocus(null);
    if (saved.camera && !lens) scene?.restore(saved.camera, true);
    select(saved.selected);
  }

  // ---------------------------------------------------------------- panel
  function field(list, name, value) {
    list.append(el("dt", null, name), el("dd", `value-${name.toLowerCase().replace(/\s+/g, "-")}`, value));
  }

  function section(title, className) {
    const box = el("section", className);
    box.appendChild(el("h4", null, title));
    panel.appendChild(box);
    return box;
  }

  function row(prefix, id) {
    const node = model.nodes.get(id);
    return button("row", `${prefix}: ${titleOf(node)} (${statusLine(node)})`, () => open(id));
  }

  function sourcesOf(node) {
    const own = model.topOf(model.clusters.get(node.cluster_id));
    const named = (node.sources ?? []).map((id) => model.clusters.get(id)?.label).filter(Boolean);
    if (own?.basis === "SHARED") return `${own.label} (${named.join(", ")})`;
    return named.join(", ") || own?.label || "Not in a cluster";
  }

  function evidenceLink(node) {
    const box = section("Evidence on demand", "evidence-demand");
    const target = safeOpenPath(node.open_path);
    if (!target) {
      box.appendChild(el("p", "muted", node.open_path_rejected || node.open_path
        ? "The stored link was rejected: only links within this site are opened."
        : "No evidence link is stored for this record."));
      return;
    }
    linkTo(box, target, "Evidence", "evidence-link");
    box.appendChild(el("div", "link-path", target));
  }

  // A link within this site, followed inside the running session.
  function linkTo(box, path, text, className) {
    const target = safeOpenPath(path);
    if (!target) return;
    const link = el("a", className, text);
    link.setAttribute("href", target);
    link.target = "_self";
    const refusal = el("p", "muted link-refusal",
      "Not opened: loading this link here would sign you out. Use the Evidence page instead.");
    refusal.hidden = true;
    // A plain click never loads a new document: that would end the session. Modified clicks open elsewhere.
    link.addEventListener("click", (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      event.stopPropagation();
      if (followableInSession(target)) api.navigate(target);
      else refusal.hidden = false;
    });
    box.append(link, refusal);
  }

  function renderMemory(node) {
    panel.append(el("div", "eyebrow", "Memory"), el("h3", "title", titleOf(node)));
    const list = el("dl", "fields");
    field(list, "Status", statusLine(node));
    field(list, "Confidence", CONFIDENCE_TEXT[node.confidence ?? "UNKNOWN"]);
    if (node.detail) field(list, "Context", node.detail);
    field(list, "Source", sourcesOf(node));
    if (node.project) field(list, "Project", node.project);
    const stored = record?.memory_id === node.memory_id ? record : null;
    if (stored) {
      field(list, "In effect", stored.in_effect ? "Yes" : "No");
      field(list, "Scope", stored.scope);
      field(list, "Valid", stored.valid);
    }
    panel.appendChild(list);
    if (stored?.explanation) panel.appendChild(el("p", "explanation", stored.explanation));
    if (!lens) panel.appendChild(button("control lens-open", "Evidence view", () => openLens(node.id)));

    const edges = model.incident.get(node.id);
    const relations = section("Relations", "relations");
    if (stored) {
      stored.relations.forEach((item) => {
        const name = RELATION_TEXT[item.type]?.[item.direction === "OUT" ? 0 : 1] ?? "Related to";
        const id = `memory:${item.memory_id}`;
        const text = `${name}: ${item.label} (${STATUS_TEXT[item.status] ?? item.status})`;
        relations.appendChild(model.nodes.has(id) ? button("row", text, () => open(id)) : el("p", null, text));
      });
    } else {
      edges.filter((e) => RELATION_KINDS.has(e.kind)).forEach((edge) => {
        const outgoing = edge.source === node.id;
        relations.appendChild(row(RELATION_TEXT[edge.kind][outgoing ? 0 : 1], outgoing ? edge.target : edge.source));
      });
    }
    if (relations.childElementCount === 1) relations.appendChild(el("p", "muted", "No stored relation in this view."));
    if (stored) renderStored(stored);

    const from = section("Evidence and sessions", "provenance");
    const sessions = new Map();
    edges.filter((e) => e.source === node.id && (e.kind === "SUPPORTED_BY" || e.kind === "OPPOSED_BY"))
      .forEach((edge) => {
        from.appendChild(row(edge.kind === "SUPPORTED_BY" ? "Supporting evidence" : "Opposing evidence", edge.target));
        model.incident.get(edge.target).filter((e) => e.kind === "FROM_SESSION")
          .forEach((e) => sessions.set(e.target, true));
      });
    sessions.forEach((_, id) => from.appendChild(row("Session", id)));
    if (from.childElementCount === 1) from.appendChild(el("p", "muted", "No evidence is shown for this record here."));
    evidenceLink(node);
  }

  // Quotes and history of the opened memory, as the server stored them.
  function renderStored(stored) {
    const quotes = section("Quotes", "quotes");
    stored.evidence.forEach((item) => {
      const box = el("div", "quote");
      const about = [item.role === "OPPOSES" ? "Opposing" : "Supporting", item.source_label, item.source_kind,
        item.agent, item.trust, item.observed_at, item.independent ? null : "not independent",
        item.echo ? "echo of E-BRAIN" : null];
      box.append(el("blockquote", null, item.excerpt), el("div", "muted", about.filter(Boolean).join(" · ")));
      quotes.appendChild(box);
    });
    if (!stored.evidence.length) quotes.appendChild(el("p", "muted", "No quote is available."));
    const history = section("History", "history");
    stored.versions.forEach((version) => {
      const box = el("div", "version");
      box.append(el("div", null, `${STATUS_TEXT[version.status] ?? version.status} · `
        + `${CONFIDENCE_TEXT[version.confidence] ?? version.confidence} confidence`),
      el("div", "muted", `Valid ${version.valid}`), el("div", "muted", `Known ${version.known}`));
      if (version.explanation) box.appendChild(el("div", "muted", version.explanation));
      history.appendChild(box);
    });
  }

  function renderOther(node) {
    panel.append(el("div", "eyebrow", KIND_TEXT[node.kind]), el("h3", "title", node.label));
    const list = el("dl", "fields");
    if (node.detail) field(list, "Kind of source", node.detail.replace(/_/g, " ").toLowerCase());
    field(list, "Source", sourcesOf(node));
    panel.appendChild(list);
    const links = section("Linked records", "linked");
    model.incident.get(node.id).forEach((edge) => {
      const outgoing = edge.source === node.id;
      const other = outgoing ? edge.target : edge.source;
      let name = "Linked";
      if (edge.kind === "FROM_SESSION") name = outgoing ? "Session" : "Evidence from this session";
      else if (edge.kind === "SUPPORTED_BY") name = "Supports";
      else if (edge.kind === "OPPOSED_BY") name = "Opposes";
      links.appendChild(row(name, other));
    });
    if (node.kind === "EVIDENCE") evidenceLink(node);
  }

  function renderCluster(cluster) {
    const kinds = { SOURCE: "Source cluster", SHARED: "Shared by several sources", COLLECTION: "Collection",
      PROJECT: "Project cluster", UNCLASSIFIED: "Unclassified" };
    panel.append(el("div", "eyebrow", kinds[cluster.basis] ?? "Cluster"), el("h3", "title", cluster.label));
    const inside = model.graph.nodes.filter((n) => {
      const own = model.clusters.get(n.cluster_id);
      return own && (own.id === cluster.id || own.parent_id === cluster.id);
    });
    const memories = inside.filter((n) => n.kind === "MEMORY");
    const list = el("dl", "fields");
    field(list, "Memories shown", String(memories.length));
    if (cluster.total !== null && cluster.total !== undefined && cluster.total > memories.length) {
      field(list, "Not shown", `+${cluster.total - memories.length} more`);
    }
    const disputed = memories.filter((n) => n.status === "DISPUTED").length;
    if (disputed) field(list, "Disputed", String(disputed));
    panel.appendChild(list);
    const parts = [...model.clusters.values()].filter((c) => c.parent_id === cluster.id);
    if (parts.length) {
      const box = section("Collections", "collections");
      parts.forEach((part) => box.appendChild(button("row collection", part.label, () => enter(part.id))));
    }
    const box = section("Memories", "members");
    memories.slice(0, LIST_LIMIT).forEach((n) => box.appendChild(row("Memory", n.id)));
    if (memories.length > LIST_LIMIT) {
      box.appendChild(el("p", "muted", `${memories.length - LIST_LIMIT} more: use Find.`));
    }
    if (!memories.length) box.appendChild(el("p", "muted", "No memory of this cluster is shown here."));
  }

  function renderPanel() {
    // A button that disappears with the old panel must not take the keyboard focus with it.
    const held = panel.contains(panel.getRootNode().activeElement);
    if (held) canvas.focus({ preventScroll: true });
    panel.replaceChildren();
    panel.scrollTop = 0;
    panel.hidden = !selected && !ask && !searching;
    root.classList.toggle("has-panel", !panel.hidden);
    if (panel.hidden) return;
    const close = button("control panel-close", "×", () => back());
    close.setAttribute("aria-label", lens ? "Close the evidence view" : "Close panel");
    panel.appendChild(close);
    if (!selected) {
      renderAnswer();
      return;
    }
    if (lens) panel.appendChild(button("control lens-back", "← Back", () => closeLens()));
    else if (ask || searching) panel.appendChild(button("control to-results", "← Search results", () => select(null)));
    if (focus?.extra) panel.appendChild(el("p", "muted", `Focus shows 60 records, +${focus.extra} more.`));
    if (selected.type === "cluster") renderCluster(model.clusters.get(selected.id));
    else {
      const node = model.nodes.get(selected.id);
      if (node.kind === "MEMORY") renderMemory(node);
      else renderOther(node);
    }
  }

  function back() {
    if (lens) closeLens();
    else if (focus) exitFocus();
    else if (selected) select(null);
    else closeSearch();
  }

  // ---------------------------------------------------------------- Memory search
  const answerIds = () => (ask?.answers ?? []).map((a) => `memory:${a.memory_id}`).filter((id) => model.nodes.has(id));

  // What a search lights: its answers, the memories one stored relation away, and the answers' evidence.
  function lit() {
    const nodes = new Set(answerIds());
    const lines = [];
    answerIds().forEach((id) => model.incident.get(id).forEach((edge) => {
      const proof = edge.source === id && (edge.kind === "SUPPORTED_BY" || edge.kind === "OPPOSED_BY");
      if (!proof && !RELATION_KINDS.has(edge.kind)) return;
      lines.push(edge.id);
      nodes.add(edge.source);
      nodes.add(edge.target);
    }));
    return { nodes: [...nodes], edges: lines };
  }

  function renderAnswer() {
    const asked = searching?.request ?? ask;
    panel.append(el("div", "eyebrow", "Memory search"), el("h3", "title", asked.question ?? "Search"));
    if (searching) {
      panel.appendChild(el("p", "searching", "Searching…"));
      return;
    }
    if (ask.message) {
      panel.appendChild(el("p", "search-message", ask.message));
      return;
    }
    if (!ask.answers.length) panel.appendChild(el("p", "search-message", NO_MATCH_TEXT));
    else if (ask.unknown) panel.appendChild(el("p", "search-message", UNKNOWN_TEXT));
    if (ask.answers.some((a) => a.status === "DISPUTED")) panel.appendChild(el("p", "search-message", DISPUTED_TEXT));
    ask.answers.forEach((answer) => panel.appendChild(renderOne(answer)));
    if (ask.needs_context.length) {
      const box = section("More context is needed:", "needs-context");
      ask.needs_context.forEach((choice) => box.appendChild(button("row choice", choice, () => narrow(choice))));
    }
    panel.appendChild(el("p", "muted footer", FOOTER_TEXT));
    linkTo(panel, ask.evidence_path, "Open the stored snapshot", "snapshot-link");
  }

  function renderOne(answer) {
    const box = el("article", "answer");
    const id = `memory:${answer.memory_id}`;
    box.appendChild(model.nodes.has(id) ? button("row answer-title", answer.title, () => open(id))
      : el("div", "answer-title", answer.title));
    box.appendChild(el("div", "answer-status", `${STATUS_TEXT[answer.status] ?? answer.status} · `
      + `${CONFIDENCE_TEXT[answer.confidence] ?? answer.confidence} confidence${answer.stale ? " · Stale" : ""}`));
    box.appendChild(el("div", "muted", answer.context));
    (model.incident.get(id) ?? []).filter((e) => RELATION_KINDS.has(e.kind)).forEach((edge) => {
      const outgoing = edge.source === id;
      const other = model.nodes.get(outgoing ? edge.target : edge.source);
      box.appendChild(el("div", "answer-relation",
        `${RELATION_TEXT[edge.kind][outgoing ? 0 : 1]}: ${titleOf(other)} (${statusLine(other)})`));
    });
    answer.quotes.forEach((quote) => {
      const lead = quote.role === "OPPOSES" ? "Opposing: " : "";
      box.appendChild(el("blockquote", null,
        `${lead}"${quote.excerpt}" — ${quote.source_label} · ${quote.source} · ${quote.observed_at}`));
    });
    if (!answer.quotes.length) box.appendChild(el("div", "muted", "No quote is available."));
    if (!answer.in_view) box.appendChild(el("div", "muted", "Not shown on the map."));
    linkTo(box, answer.open_path, "Evidence", "answer-link");
    return box;
  }

  function search(request) {
    if (lens) closeLens();
    if (focus) exitFocus();
    closeResults();
    finding = [];
    ask = null;
    dismissed = false;
    searching = { after: lastSeq, request };
    outbox.find = request;
    outbox.closeFind = false;
    clearTimeout(outbox.searchTimer);
    outbox.searchTimer = setTimeout(() => {
      if (!searching) return;
      ask = { ...searching.request, message: SEARCH_FAILED_TEXT };
      searching = null;
      select(selected);
    }, SEARCH_WAIT);
    select(null);
  }

  // A context choice asks again with that project, or with that scope entry added.
  function narrow(choice) {
    const request = { question: ask.question, project: ask.project ?? null, scope: { ...(ask.scope ?? {}) } };
    if (choice.startsWith("project:")) request.project = choice.slice(8);
    else {
      const at = choice.indexOf("=");
      if (at < 1) return;
      request.scope[choice.slice(0, at)] = choice.slice(at + 1);
    }
    search(request);
  }

  function closeSearch() {
    ask = null;
    searching = null;
    dismissed = true;
    outbox.find = null;
    outbox.closeFind = true;
    clearTimeout(outbox.searchTimer);
    if (focus) exitFocus();
    clearFind();
    select(selected);
  }

  function receiveFind(text) {
    shownFind = text;
    if (text === null) {
      // The server holds no search. A message stays until it is closed; an answer goes at once.
      if (!searching && ask && !ask.message) {
        ask = null;
        select(selected);
      }
      return;
    }
    const found = JSON.parse(text);
    if (dismissed || (searching && found.seq <= searching.after)) return;
    const fresh = Boolean(searching) || ask?.seq !== found.seq;
    lastSeq = Math.max(lastSeq, found.seq);
    const asked = searching?.request;
    searching = null;
    clearTimeout(outbox.searchTimer);
    ask = { question: asked?.question, ...found };
    if (!fresh) {
      select(selected);
      return;
    }
    if (lens) closeLens();
    if (focus) exitFocus();
    closeResults();
    finding = [];
    if (ask.question) findInput.value = ask.question;
    select(null);
    const answered = lit();
    if (answered.nodes.length) scene?.fit(answered.nodes, inset());
  }

  // ---------------------------------------------------------------- the opened record
  function wanted() {
    const id = lens ? lens.id : selected?.type === "node" ? selected.id : null;
    const node = id ? model.nodes.get(id) : null;
    return node?.kind === "MEMORY" ? node.memory_id : null;
  }

  function receiveRecord(text) {
    shownRecord = text;
    const next = text === null ? null : JSON.parse(text);
    if (next?.message) {
      // Not available: the panel or evidence view of that record closes with no content.
      record = null;
      if (outbox.open === next.memory_id) outbox.open = null;
      if (wanted() === next.memory_id) {
        if (lens) closeLens();
        select(null);
      }
      return;
    }
    record = next;
    notes();
    if (selected) renderPanel();
  }

  // Quotes beside the evidence in the evidence view.
  function notes() {
    const quotes = (record?.evidence ?? []).map((item) => [`evidence:${item.evidence_id}`, item.excerpt]);
    scene?.setNotes(Object.fromEntries(quotes));
  }

  // One trigger at a time: Streamlit lets a newer one replace one that is still waiting.
  function flush() {
    if (!api.send || outbox.busy) return;
    if (outbox.closeFind) {
      outbox.closeFind = false;
      send("close", "find");
    } else if (outbox.find) {
      const request = outbox.find;
      outbox.find = null;
      send("find", request);
    } else if (!searching && wanted() !== outbox.open) {
      outbox.open = wanted();
      if (outbox.open) send("open", outbox.open);
      else send("close", "detail");
    }
  }

  function send(name, value) {
    outbox.busy = true;
    outbox.timer = setTimeout(replied, REPLY_WAIT);
    api.send(name, value);
  }

  function replied() {
    clearTimeout(outbox.timer);
    outbox.busy = false;
    queueMicrotask(flush);
  }

  // ---------------------------------------------------------------- find in view
  function matches() {
    const wanted = findInput.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!wanted.length) return null;
    const rank = { MEMORY: 0, SUBJECT: 1, EVIDENCE: 2, SESSION: 3 };
    return model.graph.nodes.filter((n) => wanted.every((w) => model.words.get(n.id).includes(w)))
      .sort((a, b) => rank[a.kind] - rank[b.kind]).map((n) => n.id);
  }

  // A closed result list is emptied: it must not keep a label of a record that may be gone later.
  function closeResults() {
    findResults.replaceChildren();
    findResults.hidden = true;
  }

  function pick(id) {
    closeResults();
    finding = [];
    if (lens) closeLens();
    if (focus) exitFocus();
    open(id);
  }

  function renderFind() {
    const found = matches();
    finding = found ?? [];
    findResults.replaceChildren();
    findResults.hidden = found === null;
    paint();
    if (found === null) return;
    if (!found.length) {
      findResults.appendChild(el("p", "muted", "No match in this view. Try a label, a status or a source."));
      return;
    }
    found.slice(0, 8).forEach((id) => {
      const node = model.nodes.get(id);
      findResults.appendChild(button("row result", `${titleOf(node)} (${KIND_TEXT[node.kind]}, ${statusLine(node)})`,
        () => pick(id)));
    });
    if (found.length > 8) findResults.appendChild(el("p", "muted", `${found.length - 8} more: type more to narrow.`));
  }

  function clearFind() {
    findInput.value = "";
    closeResults();
    finding = [];
    paint();
  }

  findInput.addEventListener("input", () => {
    if (lens) closeLens();
    if (focus) exitFocus();
    renderFind();
  });

  // ---------------------------------------------------------------- camera controls
  const toZoom = (position) => 0.8 * 10 ** (position / 1000);
  const toPosition = (zoom) => Math.round(1000 * Math.log10(zoom / 0.8));

  function zoomBy(factor) {
    scene?.zoomTo(scene.zoomTargetValue() * factor);
  }

  function setRotate(on) {
    scene?.setAutoRotate(on);
    const actual = scene?.autoRotateOn() ?? false;
    rotateButton.textContent = `Auto-rotate: ${actual ? "ON" : "OFF"}`;
    rotateButton.setAttribute("aria-pressed", String(actual));
    root.dataset.autorotate = String(actual);
  }

  function reset() {
    lens = null;
    focus = null;
    scene?.setLens(null);
    scene?.setFocus(null);
    path.hidden = false;
    if (ask || searching) closeSearch();
    clearFind();
    select(null);
    scene?.reset();
  }

  function upOneLevel() {
    if (!scene) return;
    const here = scene.where();
    if (here.level === 3 && here.top) scene.flyTo(scene.worldPosition(here.top), 2.4);
    else if (here.level > 1) scene.flyTo([0, 0, 0], 1);
  }

  function escape() {
    if (!key.hidden) keyButton.click();
    else if (lens) closeLens();
    else if (focus) exitFocus();
    else if (finding.length || !findResults.hidden) clearFind();
    else if (ask || searching) closeSearch();
    else if (selected) {
      clearFind();
      select(null);
    }
    else upOneLevel();
  }

  function onKey(event) {
    const typing = event.target === findInput;
    if (event.key === "Escape") {
      event.preventDefault();
      escape();
      return;
    }
    if (typing) {
      const question = findInput.value.trim();
      if (event.key === "Enter" && question) search({ question, project: null, scope: {} });
      return;
    }
    const control = event.target.tagName === "BUTTON" || event.target.tagName === "A";
    if ((control && (event.key === "Enter" || event.key === " ")) || event.target === slider) return;
    const state = scene?.snapshot();
    if (!state) return;
    if (event.key === "ArrowLeft") scene.restore({ yaw: state.yaw + 0.08 });
    else if (event.key === "ArrowRight") scene.restore({ yaw: state.yaw - 0.08 });
    else if (event.key === "ArrowUp") scene.restore({ pitch: Math.min(1.48, state.pitch + 0.08) });
    else if (event.key === "ArrowDown") scene.restore({ pitch: Math.max(-1.48, state.pitch - 0.08) });
    else if (event.key === "+" || event.key === "=") zoomBy(1.25);
    else if (event.key === "-") zoomBy(1 / 1.25);
    else if (event.key === "Enter" && selected?.type === "node" && !lens) openLens(selected.id);
    else if (event.key === "f" || event.key === "F") toggleFocus();
    else return;
    event.preventDefault();
  }

  // Keys used here must not reach Streamlit's page-wide shortcuts.
  ["keydown", "keyup", "keypress"].forEach((type) => root.addEventListener(type, (event) => {
    event.stopPropagation();
    if (type === "keydown") onKey(event);
  }));
  slider.addEventListener("input", () => scene?.zoomTo(toZoom(Number(slider.value))));

  // The path and zoom read the camera; the page is written only when something changed.
  let watching = 0;
  let shownZoom = "";
  let shownPath = null;
  function watch() {
    watching = requestAnimationFrame(watch);
    if (!scene) return;
    const state = scene.snapshot();
    const zoom = `${Math.round(state.zoom * 100)}%`;
    if (zoom !== shownZoom) {
      shownZoom = zoom;
      percent.textContent = zoom;
      slider.value = String(toPosition(state.zoom));
    }
    if (root.dataset.level !== String(state.level)) root.dataset.level = String(state.level);
    const here = scene.where();
    const keyed = `${here.top}|${here.collection}`;
    if (keyed === shownPath) return;
    shownPath = keyed;
    path.replaceChildren(button("crumb", "Universe", () => scene.flyTo([0, 0, 0], 1)));
    [here.top, here.collection].filter(Boolean).forEach((id) => {
      const cluster = model.clusters.get(id);
      if (!cluster) return;
      path.append(el("span", "crumb-mark", "›"), button("crumb", clip(cluster.label, 28), () => enter(id)));
    });
  }

  // ---------------------------------------------------------------- scene events
  function clicked(hit) {
    if (lens) {
      if (hit.kind === "MEMORY" && hit.id !== lens.id) openLens(hit.id);
      else select({ type: "node", id: hit.id });
      return;
    }
    if (finding.length) clearFind();
    if (hit.type === "cluster") enter(hit.id);
    else if (selected?.id === hit.id && hit.kind === "MEMORY") openLens(hit.id);
    else if (focus || hit.level === 3) select({ type: "node", id: hit.id });
    else if (hit.level === 2) enter(hit.clusterId);
    else if (hit.topId) enter(hit.topId);
    else select({ type: "node", id: hit.id });
  }

  function fail(text) {
    root.dataset.state = text === BROKEN_TEXT ? "broken" : "no-canvas";
    unavailable.textContent = text;
    unavailable.hidden = false;
    canvas.hidden = true;
    [rotateButton, zoomIn, zoomOut, slider].forEach((control) => { control.disabled = true; });
  }

  function startScene() {
    try {
      scene = EBrainScene.create(canvas, { width: Math.max(320, stage.clientWidth || 640), height,
        previous: kept?.positions ?? null, captionTop: 100 });
      scene.on("click", clicked);
      scene.on("background", () => {
        closeResults();
        finding = [];
        if (!lens && !focus) select(null);
      });
      scene.on("hover", (hit) => { root.dataset.hover = hit?.id ?? ""; });
      scene.on("error", (error) => {
        console.error("Memory Mesh drawing failed:", error?.name ?? "Error"); // the type only: no memory content
        fail(BROKEN_TEXT);
        scene = null;
      });
    } catch (error) {
      const missing = error?.message === "canvas-2d-unavailable";
      console.error("Memory Mesh could not start:", error?.name ?? "Error");
      scene = null;
      fail(missing ? UNAVAILABLE_TEXT : BROKEN_TEXT);
    }
  }

  // ---------------------------------------------------------------- data
  // New data updates the picture in place. A record that is gone loses its label, panel and highlight at once.
  function update(next) {
    replied();
    height = fitted(next.height);
    stage.style.height = `${height}px`;
    if (next.graph !== api.text) {
      api.text = next.graph;
      const graph = JSON.parse(next.graph);
      model = buildModel(graph);
      banner.hidden = !graph.synthetic;
      truncated.hidden = !graph.truncated;
      const shown = graph.nodes.filter((n) => n.kind === "MEMORY").length;
      truncated.textContent = graph.omitted_memories
        ? `Showing ${shown} of ${plural(shown + graph.omitted_memories, "memory", "memories")}.`
        : "Truncated: not every stored record is shown in this view.";
      scene?.setGraph(graph);
      shownPath = null;
      if (lens && !model.nodes.has(lens.id)) closeLens();
      if (focus) {
        if (focus.seeds.every((id) => model.nodes.has(id))) {
          Object.assign(focus, focusMembers(focus.seeds));
          scene?.setFocus(focus.members);
        } else exitFocus();
      }
      if (findInput.value && !findResults.hidden) renderFind();
      else {
        closeResults();
        finding = finding.filter((id) => model.nodes.has(id));
      }
      select(selected);
    }
    if ((next.find ?? null) !== shownFind) receiveFind(next.find ?? null);
    if ((next.detail ?? null) !== shownRecord) receiveRecord(next.detail ?? null);
    scene?.resize(Math.max(320, stage.clientWidth || 640), height);
  }

  api.screenPosition = (id) => scene?.screenPosition(id) ?? null; // read by the browser tests
  api.worldPosition = (id) => scene?.worldPosition(id) ?? null;
  api.alphaOf = (id) => scene?.alphaOf(id) ?? null;
  api.snapshot = () => scene?.snapshot() ?? null;
  api.update = update;
  api.wake = () => flush();
  api.destroy = () => {
    clearTimeout(outbox.timer);
    clearTimeout(outbox.searchTimer);
    api.send = null;
    cancelAnimationFrame(watching);
    observer?.disconnect();
    if (scene) {
      window[MEMORY_KEY] = {
        positions: scene.positions(),
        camera: (lens?.camera ?? scene.snapshot()),
        selected: selected?.type === "node" ? selected.id : null,
        autoRotate: scene.autoRotateOn(),
      };
      scene.destroy();
      scene = null;
    }
    root.remove();
  };

  stage.style.height = `${height}px`;
  startScene();
  // After a return to the page the session may still hold a search and an opened record.
  if (data.detail) outbox.open = JSON.parse(data.detail).memory_id;
  update(data);
  setRotate(kept?.autoRotate ?? scene?.autoRotateOn() ?? false);
  if (kept?.camera) scene?.restore(kept.camera);
  if (kept?.selected && model.nodes.has(kept.selected)) select({ type: "node", id: kept.selected });
  else mark();
  observer = new ResizeObserver(() => {
    root.classList.toggle("narrow", stage.clientWidth < NARROW);
    scene?.resize(Math.max(320, stage.clientWidth), height);
    if (lens) scene?.setLens(lens.id, { inset: inset() });
  });
  observer.observe(stage);
  watch();
  if (scene) root.dataset.state = "ready";
  return api;
}

export default function memoryMesh({ data, parentElement, setTriggerValue }) {
  let mesh = parentElement.__ebrainMesh;
  try {
    if (!mesh) {
      mesh = createMesh(parentElement, data);
      parentElement.__ebrainMesh = mesh;
    } else {
      mesh.update(data);
    }
  } catch (error) {
    console.error("Memory Mesh could not be shown:", error?.name ?? "Error");
    parentElement.replaceChildren(el("p", "unavailable", BROKEN_TEXT));
    delete parentElement.__ebrainMesh;
    return undefined;
  }
  mesh.navigate = (path) => setTriggerValue("navigate", path);
  mesh.send = (name, value) => setTriggerValue(name, value);
  queueMicrotask(mesh.wake);
  const generation = ++mesh.generation;
  // Streamlit calls this on unmount; a newer call for the same element keeps the scene alive.
  return () => {
    if (parentElement.__ebrainMesh === mesh && mesh.generation === generation) {
      mesh.destroy();
      delete parentElement.__ebrainMesh;
    }
  };
}
