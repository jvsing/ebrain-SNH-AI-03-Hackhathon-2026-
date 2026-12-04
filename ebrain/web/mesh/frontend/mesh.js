// E-BRAIN Memory Mesh (S06). Runs after the vendored 3d-force-graph build in the same module.
// Rules: draw only the payload's nodes, edges and clusters. User text reaches the page only through
// textContent or canvas fillText, never as HTML. The library is given integer ids and no labels, so its
// own HTML tooltips never see user text.

const KIND_TEXT = { SUBJECT: "Subject", MEMORY: "Memory", EVIDENCE: "Evidence", SESSION: "Session" };
const KIND_STYLE = {
  SUBJECT: { rgb: [201, 204, 209], size: 9, shape: "double" },
  MEMORY: { rgb: [155, 158, 163], size: 3.5, shape: "circle" },
  EVIDENCE: { rgb: [141, 144, 149], size: 1.8, shape: "square" },
  SESSION: { rgb: [119, 122, 128], size: 2.2, shape: "diamond" },
};
// Status is carried by text first; luminance, size, outline dash and opacity repeat it. Never colour.
const STATUS_STYLE = {
  ACCEPTED: { text: "Accepted", rgb: [244, 245, 246], size: 6, dash: [], alpha: 1 },
  PROPOSAL: { text: "Proposal", rgb: [194, 197, 201], size: 3.5, dash: [7, 4], alpha: 0.95 },
  DISPUTED: { text: "Disputed", rgb: [226, 228, 230], size: 5, dash: [9, 3, 2, 3], alpha: 1 },
  NEEDS_REVIEW: { text: "Needs review", rgb: [169, 172, 177], size: 4.5, dash: [3, 3], alpha: 0.95 },
  HISTORICAL: { text: "Historical", rgb: [108, 111, 116], size: 2.6, dash: [1, 3], alpha: 0.85 },
  REJECTED: { text: "Rejected", rgb: [96, 99, 104], size: 2.2, dash: [1, 6], alpha: 0.75 },
  QUARANTINED: { text: "Quarantined", rgb: [104, 107, 113], size: 2.2, dash: [2, 8], alpha: 0.7 },
  RETRACTED: { text: "Retracted", rgb: [82, 85, 90], size: 1.8, dash: [1, 9], alpha: 0.65 },
};
const CONFIDENCE_TEXT = { HIGH: "High", MEDIUM: "Medium", LOW: "Low", UNKNOWN: "Unknown" };
const EDGE_PHRASE = {
  ABOUT: "is about",
  FROM_SESSION: "came from session",
  SUPPORTED_BY: "is supported by",
  OPPOSED_BY: "is opposed by",
  SUPERSEDES: "supersedes",
  REFINES: "refines",
  CONTRADICTS: "contradicts",
  DEPENDS_ON: "depends on",
  RELATED: "is related to",
};
const BASIS_TEXT = { PROJECT: "project", SUBJECT: "subject", RELATIONS: "stored relations", UNCLASSIFIED: "unclassified" };
const NODE_REL = 4;
const ALL_LABELS_LIMIT = 60;
const CROWDED_ABOVE = 150;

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

const rgba = (rgb, alpha) => `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${alpha})`;
const clip = (text, max) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);
const plural = (count, one, many) => `${count} ${count === 1 ? one : many}`;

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

function styleOf(node) {
  const kind = KIND_STYLE[node.kind];
  const status = node.kind === "MEMORY" && node.status ? STATUS_STYLE[node.status] : null;
  const base = status
    ? { rgb: status.rgb, size: status.size, dash: status.dash, alpha: status.alpha, shape: kind.shape }
    : { rgb: kind.rgb, size: kind.size, dash: [], alpha: 1, shape: kind.shape };
  if (node.stale) base.alpha *= 0.8;
  return base;
}

function statusLine(node) {
  const parts = [];
  if (node.kind === "MEMORY") parts.push(node.status ? STATUS_STYLE[node.status].text : "Status unknown");
  else parts.push(KIND_TEXT[node.kind]);
  if (node.stale) parts.push("Stale");
  return parts.join(" · ");
}

function buildModel(graph) {
  const nodes = graph.nodes;
  const indexById = new Map(nodes.map((node, index) => [node.id, index]));
  const incident = nodes.map(() => []);
  const edges = graph.edges.map((edge, index) => {
    const from = indexById.get(edge.source);
    const to = indexById.get(edge.target);
    incident[from].push(index);
    if (to !== from) incident[to].push(index);
    return { ...edge, from, to };
  });
  const clusters = graph.clusters.map((cluster) => ({
    ...cluster,
    members: nodes.map((node, index) => (node.cluster_id === cluster.id ? index : -1)).filter((index) => index >= 0),
  }));
  return { nodes, edges, incident, indexById, clusters, synthetic: graph.synthetic, truncated: graph.truncated,
    revision: graph.revision };
}

function createMesh(host, graphText, height, remembered) {
  const model = buildModel(JSON.parse(graphText));
  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
  const state = {
    selected: null,
    hoverNode: null,
    hoverEdge: null,
    autoRotate: remembered?.autoRotate ?? !reducedMotion,
    active: null,
  };
  const api = { text: graphText, generation: 0, navigate: () => {} };
  let graph = null;
  let frame = 0;
  let observer = null;
  let simNodes = [];
  let framed = false;

  // ---------------------------------------------------------------- layout
  const root = el("div", "mesh");
  root.dataset.state = "starting";
  root.tabIndex = -1;
  if (model.synthetic) root.appendChild(el("div", "banner", "SYNTHETIC DEMONSTRATION DATA"));
  if (model.truncated) root.appendChild(el("div", "notice", "Truncated: not every stored record is shown in this view."));
  const relations = model.edges.filter((edge) => !edge.grouping).length;
  root.appendChild(el("div", "summary", [
    plural(model.nodes.length, "node", "nodes"),
    plural(relations, "stored relation", "stored relations"),
    plural(model.edges.length - relations, "grouping link", "grouping links"),
    plural(model.clusters.length, "cluster", "clusters"),
    `revision ${model.revision}`,
  ].join(" · ")));

  const toolbar = el("div", "toolbar");
  const findBox = el("div", "find");
  const findInput = el("input", "find-input");
  findInput.type = "search";
  findInput.placeholder = "Find in this view";
  findInput.setAttribute("aria-label", "Find in this view");
  findInput.autocomplete = "off";
  const findResults = el("div", "find-results");
  findResults.hidden = true;
  findBox.append(findInput, findResults);
  const rotateButton = button("control rotate", "", () => setAutoRotate(!state.autoRotate));
  const zoomIn = button("control zoom-in", "Zoom in", () => zoom(0.72));
  const zoomOut = button("control zoom-out", "Zoom out", () => zoom(1 / 0.72));
  const resetButton = button("control reset", "Reset", () => reset());
  toolbar.append(findBox, rotateButton, zoomIn, zoomOut, resetButton);

  const body = el("div", "body");
  const stage = el("div", "stage");
  stage.style.height = `${height}px`;
  const canvasHost = el("div", "canvas-host");
  const overlay = el("canvas", "overlay");
  const hint = el("div", "hint", "Drag: rotate · Scroll or pinch: zoom · Right-drag: pan · Click a node or line: inspect");
  stage.append(canvasHost, overlay, hint);
  const inspector = el("aside", "inspector");
  inspector.style.maxHeight = `${height}px`;
  inspector.setAttribute("aria-live", "polite");
  body.append(stage, inspector);
  root.append(toolbar, body);

  if (model.clusters.length) {
    const list = el("div", "clusters");
    list.appendChild(el("span", "legend-title", "Clusters from stored data"));
    model.clusters.forEach((cluster) => {
      const shown = cluster.members.length;
      const count = shown === cluster.size ? plural(shown, "record", "records") : `${shown} of ${cluster.size} shown`;
      list.appendChild(button("chip cluster", `${cluster.label} · ${BASIS_TEXT[cluster.basis]} · ${count}`,
        () => select({ type: "cluster", id: cluster.id })));
    });
    root.appendChild(list);
  }
  root.appendChild(legend());
  host.appendChild(root);

  function legend() {
    const box = el("div", "legend");
    box.appendChild(el("span", "legend-title", "Key"));
    const item = (swatchClass, text) => {
      const entry = el("span", "legend-item");
      entry.append(el("span", `swatch ${swatchClass}`), el("span", null, text));
      box.appendChild(entry);
      return entry;
    };
    const statuses = new Set(model.nodes.filter((n) => n.kind === "MEMORY" && n.status).map((n) => n.status));
    Object.keys(STATUS_STYLE).filter((key) => statuses.has(key)).forEach((key) => {
      const entry = item(`status-${key.toLowerCase()}`, `${STATUS_STYLE[key].text} memory`);
      entry.firstChild.style.background = rgba(STATUS_STYLE[key].rgb, STATUS_STYLE[key].alpha);
    });
    const kinds = new Set(model.nodes.map((n) => n.kind));
    if (kinds.has("SUBJECT")) item("kind-subject", "Subject (double ring)");
    if (kinds.has("EVIDENCE")) item("kind-evidence", "Evidence (square)");
    if (kinds.has("SESSION")) item("kind-session", "Session (diamond)");
    item("line-relation", "Thick line with arrow: stored relation");
    item("line-grouping", "Thin faint line: grouping only");
    return box;
  }

  // ---------------------------------------------------------------- selection
  function activeSet(selection) {
    if (!selection) return null;
    const nodes = new Set();
    const edges = new Set();
    if (selection.type === "node") {
      nodes.add(selection.index);
      model.incident[selection.index].forEach((i) => {
        edges.add(i);
        nodes.add(model.edges[i].from);
        nodes.add(model.edges[i].to);
      });
    } else if (selection.type === "edge") {
      edges.add(selection.index);
      nodes.add(model.edges[selection.index].from);
      nodes.add(model.edges[selection.index].to);
    } else {
      const cluster = model.clusters.find((c) => c.id === selection.id);
      cluster.members.forEach((i) => nodes.add(i));
      model.edges.forEach((edge, i) => {
        if (nodes.has(edge.from) && nodes.has(edge.to)) edges.add(i);
      });
    }
    return { nodes, edges };
  }

  function select(selection, options = {}) {
    state.selected = selection;
    state.active = activeSet(selection);
    if (selection) setAutoRotate(false);
    root.dataset.selected = !selection ? "" : selection.type === "node" ? model.nodes[selection.index].id
      : selection.type === "edge" ? model.edges[selection.index].id : selection.id;
    renderInspector();
    restyle();
    if (options.focus && selection?.type === "node") focusNode(selection.index);
  }

  const selectNode = (index, focus = true) => select({ type: "node", index }, { focus });
  const selectEdge = (index) => select({ type: "edge", index });

  // ---------------------------------------------------------------- inspector
  function field(list, name, value) {
    list.append(el("dt", null, name), el("dd", `value-${name.toLowerCase().replace(/\s+/g, "-")}`, value));
  }

  function section(title, className) {
    const box = el("section", className);
    box.appendChild(el("h4", null, title));
    inspector.appendChild(box);
    return box;
  }

  function nodeRow(prefix, index) {
    const node = model.nodes[index];
    return button("row", `${prefix}: ${node.label} (${statusLine(node)})`, () => selectNode(index));
  }

  function provenance(index) {
    const node = model.nodes[index];
    const rows = [];
    const sessions = new Map();
    const addSession = (session, via) => {
      if (!sessions.has(session)) sessions.set(session, via);
    };
    const sessionsOf = (evidence, via) => model.incident[evidence].forEach((i) => {
      const edge = model.edges[i];
      if (edge.kind === "FROM_SESSION" && edge.from === evidence) addSession(edge.to, via);
    });
    model.incident[index].forEach((i) => {
      const edge = model.edges[i];
      if (node.kind === "MEMORY" && edge.from === index && (edge.kind === "SUPPORTED_BY" || edge.kind === "OPPOSED_BY")) {
        rows.push(nodeRow(edge.kind === "SUPPORTED_BY" ? "Supporting evidence" : "Opposing evidence", edge.to));
        sessionsOf(edge.to, model.nodes[edge.to].label);
      }
      if (node.kind === "SESSION" && edge.kind === "FROM_SESSION" && edge.to === index) {
        rows.push(nodeRow("Evidence from this session", edge.from));
      }
    });
    if (node.kind === "EVIDENCE") sessionsOf(index, null);
    if (node.kind !== "SESSION" && node.session_id) {
      const own = model.nodes.findIndex((n) => n.kind === "SESSION" && n.session_id === node.session_id);
      if (own >= 0) addSession(own, null);
    }
    sessions.forEach((via, session) => rows.push(nodeRow(via ? `Session (via ${via})` : "Session", session)));
    return rows;
  }

  function renderNode(index) {
    const node = model.nodes[index];
    inspector.append(el("div", "eyebrow", KIND_TEXT[node.kind]), el("h3", "title", node.label));
    const list = el("dl", "fields");
    const memory = node.kind === "MEMORY";
    field(list, "Kind", KIND_TEXT[node.kind]);
    field(list, "Status", memory ? (node.status ? STATUS_STYLE[node.status].text : "Unknown") : "Not a memory: no status");
    field(list, "Confidence", memory ? CONFIDENCE_TEXT[node.confidence ?? "UNKNOWN"] : "Not applicable");
    if (node.stale) field(list, "Stale", "Yes: needs re-checking");
    if (node.detail) field(list, "Context", node.detail);
    const cluster = model.clusters.find((c) => c.id === node.cluster_id);
    field(list, "Cluster", cluster ? cluster.label : "Not in a cluster");
    inspector.appendChild(list);

    const from = section("Provenance", "provenance");
    const rows = provenance(index);
    if (rows.length) from.append(...rows);
    else from.appendChild(el("p", "muted", node.kind === "SUBJECT"
      ? "A subject only groups memories. Select a memory to see its evidence."
      : "No evidence or session is linked directly to this record in this view."));

    const links = section(`Connected (${model.incident[index].length})`, "connected");
    model.incident[index].forEach((i) => {
      const edge = model.edges[i];
      const outgoing = edge.from === index;
      const other = model.nodes[outgoing ? edge.to : edge.from];
      const text = `${outgoing ? "→" : "←"} ${edge.kind} ${outgoing ? "to" : "from"} ${other.label}`;
      links.appendChild(button("row relation", edge.grouping ? `${text} (grouping)` : text, () => selectEdge(i)));
    });
    if (!model.incident[index].length) links.appendChild(el("p", "muted", "No lines connect this record in this view."));

    const evidence = section("Evidence on demand", "evidence");
    const path = safeOpenPath(node.open_path);
    if (path) {
      const link = el("a", "evidence-link", "Evidence");
      link.setAttribute("href", path);
      link.target = "_self";
      const refusal = el("p", "muted link-refusal",
        "Not opened: loading this link here would sign you out. Use the Evidence page instead.");
      refusal.hidden = true;
      // A plain click never loads a new document: that would end the session. Modified clicks open elsewhere.
      link.addEventListener("click", (event) => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        event.stopPropagation();
        if (followableInSession(path)) api.navigate(path);
        else refusal.hidden = false;
      });
      evidence.append(link, el("div", "path", path), refusal);
    } else {
      evidence.appendChild(el("p", "muted", node.open_path_rejected || node.open_path
        ? "The stored link was rejected: only links within this site are opened."
        : "No evidence link is stored for this record."));
    }
  }

  function renderEdge(index) {
    const edge = model.edges[index];
    inspector.append(el("div", "eyebrow", edge.grouping ? "Grouping link" : "Stored relation"),
      el("h3", "title", edge.kind),
      el("p", "meaning", `${model.nodes[edge.from].label} ${EDGE_PHRASE[edge.kind]} ${model.nodes[edge.to].label}`));
    const ends = section("Endpoints", "endpoints");
    ends.append(nodeRow("From", edge.from), nodeRow("To", edge.to));
    const backing = section("Backing records", "backing");
    if (edge.grouping) {
      backing.appendChild(el("p", "muted", "Grouping only. It is not a relation between facts."));
      return;
    }
    edge.evidence_ids.forEach((id) => {
      const found = model.indexById.get(`evidence:${id}`);
      backing.appendChild(found === undefined ? el("p", "muted", `Record ${id} (not in this view)`) : nodeRow("Record", found));
    });
  }

  function renderCluster(id) {
    const cluster = model.clusters.find((c) => c.id === id);
    inspector.append(el("div", "eyebrow", `Cluster by ${BASIS_TEXT[cluster.basis]}`), el("h3", "title", cluster.label));
    const members = section(`Records shown (${cluster.members.length} of ${cluster.size})`, "members");
    cluster.members.slice(0, 50).forEach((i) => members.appendChild(nodeRow(KIND_TEXT[model.nodes[i].kind], i)));
    if (cluster.members.length > 50) members.appendChild(el("p", "muted", `${cluster.members.length - 50} more: use Find.`));
  }

  function renderInspector() {
    inspector.replaceChildren();
    inspector.scrollTop = 0;
    const selection = state.selected;
    if (!selection) {
      inspector.append(el("div", "eyebrow", "Inspector"),
        el("p", "muted", "Nothing selected. Click a node or a line, or use Find."));
      return;
    }
    if (selection.type === "node") renderNode(selection.index);
    else if (selection.type === "edge") renderEdge(selection.index);
    else renderCluster(selection.id);
    inspector.appendChild(button("control clear", "Clear selection", () => select(null)));
  }

  // ---------------------------------------------------------------- find
  const haystack = model.nodes.map((node) => [node.label, node.detail ?? "", KIND_TEXT[node.kind], statusLine(node),
    node.confidence ? `${CONFIDENCE_TEXT[node.confidence]} confidence` : ""].join(" ").toLowerCase());

  function matches() {
    const words = findInput.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return null;
    return haystack.map((text, i) => (words.every((word) => text.includes(word)) ? i : -1)).filter((i) => i >= 0);
  }

  function pick(index) {
    findResults.hidden = true;
    selectNode(index);
  }

  function renderFind() {
    const found = matches();
    findResults.replaceChildren();
    findResults.hidden = found === null;
    if (found === null) return;
    if (!found.length) {
      findResults.appendChild(el("p", "muted", "No match in this view. Try a label, a status or a kind."));
      return;
    }
    found.slice(0, 8).forEach((i) => findResults.appendChild(
      button("row result", `${model.nodes[i].label} (${KIND_TEXT[model.nodes[i].kind]}, ${statusLine(model.nodes[i])})`,
        () => pick(i))));
    if (found.length > 8) findResults.appendChild(el("p", "muted", `${found.length - 8} more: type more to narrow.`));
  }

  findInput.addEventListener("input", renderFind);
  findInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      const found = matches();
      if (found?.length) pick(found[0]);
    }
  });
  // Typing here must not reach Streamlit's page-wide shortcuts.
  ["keydown", "keyup", "keypress"].forEach((type) => root.addEventListener(type, (event) => {
    event.stopPropagation();
    if (type === "keydown" && event.key === "Escape") {
      findInput.value = "";
      findResults.hidden = true;
      select(null);
    }
  }));

  // ---------------------------------------------------------------- 3D scene
  function nodeColor(datum) {
    const style = styleOf(model.nodes[datum.id]);
    const dimmed = state.active && !state.active.nodes.has(datum.id);
    return rgba(style.rgb, dimmed ? 0.12 : style.alpha);
  }

  function linkColor(datum) {
    const edge = model.edges[datum.index_];
    if (state.hoverEdge === datum.index_) return "rgba(255,255,255,1)";
    const rgb = edge.grouping ? [132, 136, 142] : [214, 217, 221];
    if (!state.active) return rgba(rgb, edge.grouping ? 0.45 : 0.85);
    return rgba(rgb, state.active.edges.has(datum.index_) ? (edge.grouping ? 0.75 : 1) : 0.06);
  }

  function linkWidth(datum) {
    const edge = model.edges[datum.index_];
    const chosen = state.selected?.type === "edge" && state.selected.index === datum.index_;
    if (edge.grouping) return chosen ? 0.7 : 0;
    if (chosen) return 2.2;
    return state.hoverEdge === datum.index_ ? 1.6 : 0.9;
  }

  function restyle() {
    if (!graph) return;
    graph.nodeColor((d) => nodeColor(d)).linkColor((d) => linkColor(d)).linkWidth((d) => linkWidth(d))
      .linkDirectionalArrowColor((d) => linkColor(d));
  }

  function setAutoRotate(on) {
    state.autoRotate = on;
    rotateButton.textContent = `Auto-rotate: ${on ? "ON" : "OFF"}`;
    rotateButton.setAttribute("aria-pressed", String(on));
    root.dataset.autorotate = String(on);
    applyRotation();
  }

  function applyRotation() {
    // Holding still under the pointer keeps the target clickable.
    if (graph) graph.controls().autoRotate = state.autoRotate && state.hoverNode === null && state.hoverEdge === null;
  }

  const point = (v) => ({ x: v.x, y: v.y, z: v.z });

  function zoom(factor) {
    if (!graph) return;
    const camera = point(graph.camera().position);
    const target = point(graph.controls().target);
    graph.cameraPosition({
      x: target.x + (camera.x - target.x) * factor,
      y: target.y + (camera.y - target.y) * factor,
      z: target.z + (camera.z - target.z) * factor,
    }, target, 220);
  }

  // Distance from which a sphere of this radius fits the view, whatever its shape.
  function fitDistance(radius) {
    const camera = graph.camera();
    const vertical = (camera.fov * Math.PI) / 360;
    const horizontal = Math.atan(Math.tan(vertical) * camera.aspect);
    return (radius / Math.sin(Math.min(vertical, horizontal))) * 1.08;
  }

  const apart = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

  function frameAll(duration) {
    if (!graph || !simNodes.length) return;
    const axis = (key) => {
      const values = simNodes.map((n) => n[key] ?? 0);
      return [Math.min(...values), Math.max(...values)];
    };
    const [x, y, z] = ["x", "y", "z"].map(axis);
    const centre = { x: (x[0] + x[1]) / 2, y: (y[0] + y[1]) / 2, z: (z[0] + z[1]) / 2 };
    const radius = Math.max(30, ...simNodes.map((n) => apart(n, centre))) + 12;
    graph.cameraPosition({ x: centre.x, y: centre.y, z: centre.z + fitDistance(radius) }, centre, duration);
  }

  // Centres a record, keeping the viewing direction and its direct neighbours in sight.
  function focusNode(index) {
    if (!graph) return;
    const node = simNodes[index];
    const camera = graph.camera().position;
    const target = graph.controls().target;
    const away = { x: camera.x - target.x, y: camera.y - target.y, z: camera.z - target.z };
    const length = Math.hypot(away.x, away.y, away.z) || 1;
    const reach = Math.max(35, ...model.incident[index].map((i) => {
      const edge = model.edges[i];
      return apart(node, simNodes[edge.from === index ? edge.to : edge.from]);
    })) + 12;
    const needed = fitDistance(reach);
    const distance = Math.min(Math.max(length, needed), needed * 1.5);
    graph.cameraPosition({
      x: node.x + (away.x / length) * distance,
      y: node.y + (away.y / length) * distance,
      z: node.z + (away.z / length) * distance,
    }, point(node), 600);
  }

  function reset() {
    findInput.value = "";
    findResults.hidden = true;
    select(null);
    setAutoRotate(!reducedMotion);
    if (graph) graph.camera().up.set(0, 1, 0);
    frameAll(400);
  }

  // Pulls records of one stored cluster together. Layout only: it adds no node and no line.
  function clusterForce(strength) {
    let items = [];
    const force = (alpha) => {
      const sums = new Map();
      items.forEach((n) => {
        const key = model.nodes[n.id].cluster_id;
        if (!key) return;
        const sum = sums.get(key) ?? { x: 0, y: 0, z: 0, count: 0 };
        sum.x += n.x; sum.y += n.y; sum.z += n.z; sum.count += 1;
        sums.set(key, sum);
      });
      items.forEach((n) => {
        const sum = sums.get(model.nodes[n.id].cluster_id);
        if (!sum) return;
        n.vx += (sum.x / sum.count - n.x) * alpha * strength;
        n.vy += (sum.y / sum.count - n.y) * alpha * strength;
        n.vz += (sum.z / sum.count - n.z) * alpha * strength;
      });
    };
    force.initialize = (all) => { items = all; };
    return force;
  }

  function project(index) {
    const node = simNodes[index];
    if (!graph || node?.x === undefined) return null;
    const camera = graph.camera();
    const m = camera.matrixWorld.elements;
    const depth = -((node.x - camera.position.x) * m[8] + (node.y - camera.position.y) * m[9]
      + (node.z - camera.position.z) * m[10]);
    if (depth <= 1) return null;
    const screen = graph.graph2ScreenCoords(node.x, node.y, node.z);
    const world = NODE_REL * Math.cbrt(styleOf(model.nodes[index]).size);
    const r = (world * (graph.height() / 2)) / (Math.tan((camera.fov * Math.PI) / 360) * depth);
    return { x: screen.x, y: screen.y, r };
  }
  api.screenPosition = (id) => project(model.indexById.get(id)); // read by the browser test

  function outline(ctx, shape, p, r) {
    ctx.beginPath();
    if (shape === "square") ctx.rect(p.x - r, p.y - r, 2 * r, 2 * r);
    else if (shape === "diamond") {
      ctx.moveTo(p.x, p.y - r * 1.35); ctx.lineTo(p.x + r * 1.35, p.y);
      ctx.lineTo(p.x, p.y + r * 1.35); ctx.lineTo(p.x - r * 1.35, p.y); ctx.closePath();
    } else ctx.arc(p.x, p.y, r, 0, 2 * Math.PI);
    ctx.stroke();
  }

  function caption(ctx, text, x, y, colour, font) {
    ctx.font = font;
    ctx.lineWidth = 3;
    ctx.setLineDash([]);
    ctx.strokeStyle = "rgba(5,6,7,0.9)";
    ctx.strokeText(text, x, y);
    ctx.fillStyle = colour;
    ctx.fillText(text, x, y);
  }

  function draw() {
    frame = requestAnimationFrame(draw);
    const width = graph.width();
    const tall = graph.height();
    const ratio = window.devicePixelRatio || 1;
    if (overlay.width !== Math.round(width * ratio) || overlay.height !== Math.round(tall * ratio)) {
      overlay.width = Math.round(width * ratio);
      overlay.height = Math.round(tall * ratio);
    }
    const ctx = overlay.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, tall);
    ctx.textAlign = "center";
    const positions = model.nodes.map((_, i) => project(i));

    model.clusters.forEach((cluster) => {
      const members = cluster.members.map((i) => positions[i]).filter(Boolean);
      if (!members.length) return;
      const x = members.reduce((sum, p) => sum + p.x, 0) / members.length;
      const y = members.reduce((sum, p) => sum + p.y, 0) / members.length;
      const r = Math.max(...members.map((p) => Math.hypot(p.x - x, p.y - y) + p.r)) + 16;
      const chosen = state.selected?.type === "cluster" && state.selected.id === cluster.id;
      ctx.setLineDash([2, 6]);
      ctx.lineWidth = chosen ? 1.6 : 1;
      ctx.strokeStyle = chosen ? "rgba(225,228,232,0.8)" : "rgba(150,154,160,0.35)";
      ctx.beginPath();
      ctx.arc(x, y, r, 0, 2 * Math.PI);
      ctx.stroke();
      caption(ctx, clip(`Cluster: ${cluster.label}`, 40), x, Math.max(12, y - r - 5), "rgba(185,189,195,0.85)",
        "11px sans-serif");
    });

    model.edges.forEach((edge, i) => {
      const highlighted = state.active?.edges.has(i) || state.hoverEdge === i;
      const standing = !state.active && !edge.grouping && model.edges.length <= 30;
      if (!highlighted && !standing) return;
      const a = positions[edge.from];
      const b = positions[edge.to];
      if (a && b) {
        caption(ctx, edge.kind, (a.x + b.x) / 2, (a.y + b.y) / 2, edge.grouping ? "#8d9197" : "#dcdfe3",
          "10px sans-serif");
      }
    });

    const everyLabel = model.nodes.length <= ALL_LABELS_LIMIT;
    const crowded = model.nodes.length > CROWDED_ABOVE;
    let labelled = 0;
    const placed = [];
    // Moves a label below any label already drawn there, so close nodes stay readable.
    const clearOf = (x, y, half) => {
      let top = y;
      for (let attempt = 0; attempt < 4; attempt += 1) {
        const hit = placed.find((box) => Math.abs(box.x - x) < box.half + half && Math.abs(box.top - top) < 28);
        if (!hit) break;
        top = hit.top + 28;
      }
      placed.push({ x, top, half });
      return top;
    };
    model.nodes.forEach((node, i) => {
      const p = positions[i];
      if (!p) return;
      const style = styleOf(node);
      const dimmed = state.active && !state.active.nodes.has(i);
      const hovered = state.hoverNode === i;
      const chosen = state.selected?.type === "node" && state.selected.index === i;
      // In a crowded view the outlines are tightened and softened so that the lines stay visible.
      const ring = p.r + (crowded ? 1.5 : 3.5);
      if (hovered || chosen) {
        const glow = ctx.createRadialGradient(p.x, p.y, p.r * 0.6, p.x, p.y, p.r * 3 + 10);
        glow.addColorStop(0, `rgba(235,238,242,${hovered ? 0.5 : 0.3})`);
        glow.addColorStop(1, "rgba(235,238,242,0)");
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 3 + 10, 0, 2 * Math.PI);
        ctx.fill();
      }
      ctx.strokeStyle = rgba(style.rgb, dimmed ? 0.14 : crowded ? 0.4 : 0.9);
      ctx.lineWidth = crowded ? 0.8 : 1.3;
      ctx.setLineDash(style.dash);
      outline(ctx, style.shape === "double" ? "circle" : style.shape, p, ring);
      if (style.shape === "double") outline(ctx, "circle", p, ring + 3.5);
      if (chosen) {
        ctx.setLineDash([]);
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#ffffff";
        outline(ctx, "circle", p, ring + 7);
      }
      const wanted = hovered || chosen || (!dimmed && (state.active || everyLabel || node.kind === "SUBJECT"));
      if (!wanted || (!hovered && !chosen && labelled >= ALL_LABELS_LIMIT)) return;
      labelled += 1;
      const title = clip(node.label, 34);
      const font = `${chosen || hovered ? "bold " : ""}12px sans-serif`;
      ctx.font = font;
      const top = clearOf(p.x, p.y + ring + 18, ctx.measureText(title).width / 2);
      caption(ctx, title, p.x, top, rgba([232, 234, 237], dimmed ? 0.3 : 1), font);
      caption(ctx, statusLine(node), p.x, top + 13, rgba([158, 162, 168], dimmed ? 0.3 : 1), "10px sans-serif");
    });
  }

  function unavailable(message) {
    cancelAnimationFrame(frame);
    root.dataset.state = "no-webgl";
    canvasHost.replaceChildren(el("p", "unavailable", message));
    overlay.hidden = true;
    hint.hidden = true;
    [rotateButton, zoomIn, zoomOut].forEach((control) => { control.disabled = true; });
  }

  function startScene() {
    const probe = document.createElement("canvas").getContext("webgl2");
    if (!probe) {
      unavailable("The 3D view cannot start because WebGL 2 is not available in this browser. "
        + "No substitute picture is shown. Find and the inspector still work.");
      return;
    }
    probe.getExtension("WEBGL_lose_context")?.loseContext();
    const width = () => Math.max(1, Math.floor(stage.clientWidth || host.host?.clientWidth || 640));
    simNodes = model.nodes.map((_, id) => ({ id }));
    const links = model.edges.map((edge, index_) => ({ source: edge.from, target: edge.to, index_ }));
    try {
      graph = new globalThis.ForceGraph3D(canvasHost, { controlType: "orbit" });
      graph.width(width()).height(height).backgroundColor("#050607").showNavInfo(false)
        .nodeLabel(() => "").linkLabel(() => "")
        .nodeRelSize(NODE_REL).nodeVal((d) => styleOf(model.nodes[d.id]).size).nodeResolution(16).nodeOpacity(1)
        .linkOpacity(1).linkHoverPrecision(3)
        .linkDirectionalArrowLength((d) => (model.edges[d.index_].grouping ? 0 : 4.5))
        .linkDirectionalArrowRelPos(0.86)
        .enableNodeDrag(false)
        .warmupTicks(model.nodes.length > 600 ? 60 : 160).cooldownTicks(0)
        .onNodeHover((d) => { state.hoverNode = d ? d.id : null; root.dataset.hover = d ? model.nodes[d.id].id : ""; applyRotation(); })
        .onLinkHover((d) => { state.hoverEdge = d ? d.index_ : null; applyRotation(); restyle(); })
        .onNodeClick((d) => selectNode(d.id, false))
        .onLinkClick((d) => selectEdge(d.index_))
        .onBackgroundClick(() => select(null))
        .onEngineStop(() => {
          if (framed) return;
          framed = true;
          frameAll(0);
          root.dataset.state = "ready";
        });
      restyle();
      graph.d3Force("link").distance((link) => (model.edges[link.index_].grouping ? 52 : 68));
      graph.d3Force("charge").strength(-110);
      if (model.clusters.length > 1) graph.d3Force("cluster", clusterForce(0.12));
      graph.graphData({ nodes: simNodes, links });
      graph.controls().autoRotateSpeed = 0.9;
    } catch (error) {
      console.error("Memory Mesh could not start", error);
      graph = null;
      unavailable("The 3D view could not start. No substitute picture is shown. Find and the inspector still work.");
      return;
    }
    observer = new ResizeObserver(() => graph.width(width()));
    observer.observe(stage);
    draw();
  }

  api.destroy = () => {
    cancelAnimationFrame(frame);
    observer?.disconnect();
    if (graph) {
      const renderer = graph.renderer();
      graph.pauseAnimation();
      graph._destructor();
      renderer.dispose();
      renderer.forceContextLoss();
      graph = null;
    }
    root.remove();
  };
  api.remember = () => ({
    autoRotate: state.autoRotate,
    selectedId: state.selected?.type === "node" ? model.nodes[state.selected.index].id : null,
  });
  api.resize = (next) => {
    height = next;
    stage.style.height = `${next}px`;
    inspector.style.maxHeight = `${next}px`;
    graph?.height(next);
  };

  renderInspector();
  setAutoRotate(state.autoRotate);
  startScene();
  const again = remembered?.selectedId ? model.indexById.get(remembered.selectedId) : undefined;
  if (again !== undefined) select({ type: "node", index: again });
  return api;
}

export default function memoryMesh({ data, parentElement, setTriggerValue }) {
  let mesh = parentElement.__ebrainMesh;
  if (!mesh || mesh.text !== data.graph) {
    const remembered = mesh?.remember();
    mesh?.destroy();
    mesh = createMesh(parentElement, data.graph, data.height, remembered);
    parentElement.__ebrainMesh = mesh;
  } else {
    mesh.resize(data.height);
  }
  mesh.navigate = (path) => setTriggerValue("navigate", path);
  const generation = ++mesh.generation;
  // Streamlit calls this on unmount; a newer call for the same element keeps the scene alive.
  return () => {
    if (parentElement.__ebrainMesh === mesh && mesh.generation === generation) {
      mesh.destroy();
      delete parentElement.__ebrainMesh;
    }
  };
}
