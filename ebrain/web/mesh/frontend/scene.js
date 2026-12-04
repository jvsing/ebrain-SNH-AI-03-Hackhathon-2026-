// E-BRAIN Memory Mesh V2 scene: deterministic layout, camera, drawing and picking on one canvas.
// It creates no DOM besides off-screen sprites. It draws only the records and clusters it is given; user text
// reaches the screen only through canvas fillText. Plain script: it is concatenated before mesh.js.

const EBrainScene = (() => {
  const BACKGROUND = "#07080b";
  const ACCENT = "127,212,255"; // #7fd4ff: find results, selection and focus only
  const IDLE_DUST = [170, 175, 185, 0.35];
  const LIT_DUST = [200, 205, 215, 0.9];
  const IDLE_HUB = [90, 94, 102];
  const LIT_HUB = [239, 242, 249];
  const IDLE_LABEL = [139, 144, 153]; // #8b9099
  const LIT_LABEL = [238, 241, 247]; // #eef1f7
  const LINE = "205,210,220";
  const SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
  const MONO = "ui-monospace, 'Cascadia Mono', Consolas, monospace";

  const HUB_RADIUS = 260;
  const HUB_DIRECTIONS = {
    "claude-code": [-0.94, 0.2, 0.28],
    codex: [0.94, 0.2, -0.28],
    documents: [0.1, -0.93, 0.35],
    demo: [-0.1, 0.93, -0.35],
    "demo:claude-code": [-0.45, -0.45, -0.77],
    "demo:codex": [0.45, -0.45, 0.77],
    "demo:documents": [-0.45, 0.5, 0.74],
    "demo:team-notes": [0.45, 0.5, -0.74],
    unclassified: [0.55, 0.0, -0.83],
  };

  const DEFAULT_PITCH = 0.25;
  const CAMERA_DISTANCE = 1600;
  const FOCAL = 2.2;
  const MIN_ZOOM = 0.8;
  const MAX_ZOOM = 8;
  const PITCH_LIMIT = (85 * Math.PI) / 180;
  const ROTATE_PER_PIXEL = 0.006;
  const AUTO_ROTATE = (4 * Math.PI) / 180 / 1000; // radians per millisecond
  const ZOOM_EASE = 120;
  const FLY_MS = 700;
  const HOVER_MS = 180;
  const MOVE_MS = 900;
  const BORN_MS = 400;
  const GHOST_MS = 300;
  const NEUTRAL = 0.46; // brightness of a cluster while none is pointed at
  const DIMMED = 0.35;
  const BUCKETS = 16;
  const SHADES = 16;
  const MAX_NAMES = 40;
  const SPOKES_PER_COLLECTION = 30;
  const LENS_MS = 450;
  const LENS_RING = 0.28; // radius of the evidence ring, in stage heights
  const LENS_EVIDENCE = 12;
  const VERB = {
    SUPPORTED_BY: "supports", OPPOSED_BY: "opposes", FROM_SESSION: "session", SUPERSEDES: "supersedes",
    REFINES: "refines", CONTRADICTS: "contradicts", DEPENDS_ON: "depends on", RELATED: "related",
  };
  const FIRST_SPOKES = 14; // per collection, from the source hub, while collections are not yet named
  const RELATIONS = new Set(["SUPERSEDES", "REFINES", "CONTRADICTS", "DEPENDS_ON"]);
  const DASHES = { SUPERSEDES: [], REFINES: [9, 5], CONTRADICTS: [3, 3], DEPENDS_ON: [1, 4] };
  const STATUS_WORD = {
    ACCEPTED: "Accepted", PROPOSAL: "Proposal", DISPUTED: "Disputed", NEEDS_REVIEW: "Needs review",
    HISTORICAL: "Historical", REJECTED: "Rejected", QUARANTINED: "Quarantined", RETRACTED: "Retracted",
  };

  // ------------------------------------------------------------------ deterministic layout
  function fnv1a32(text) {
    let value = 0x811c9dc5;
    for (let i = 0; i < text.length; i += 1) {
      value ^= text.charCodeAt(i);
      value = Math.imul(value, 0x01000193) >>> 0;
    }
    return value >>> 0;
  }

  // Without this final mix, salts give nearly equal values and every cloud collapses into a thin spiral.
  function fmix32(input) {
    let x = input;
    x ^= x >>> 16;
    x = Math.imul(x, 0x85ebca6b);
    x ^= x >>> 13;
    x = Math.imul(x, 0xc2b2ae35);
    x ^= x >>> 16;
    return x >>> 0;
  }

  const hash = (id, salt) => fmix32(fnv1a32(`${id}#${salt}`)) / 4294967296;

  function direction(id) {
    const u = 2 * hash(id, "u") - 1;
    const t = 2 * Math.PI * hash(id, "t");
    const flat = Math.sqrt(Math.max(0, 1 - u * u));
    return [flat * Math.cos(t), u, flat * Math.sin(t)];
  }

  const offset = (base, unit, length) => [base[0] + unit[0] * length, base[1] + unit[1] * length,
    base[2] + unit[2] * length];

  function hubPosition(id) {
    const key = id.startsWith("source:") ? id.slice(7) : id;
    if (key === "shared") return [0, 0, 0];
    const known = Object.prototype.hasOwnProperty.call(HUB_DIRECTIONS, key) ? HUB_DIRECTIONS[key] : null;
    const unit = known ?? direction(id);
    const length = Math.hypot(unit[0], unit[1], unit[2]) || 1;
    return offset([0, 0, 0], unit, HUB_RADIUS / length);
  }

  // Positions depend only on ids, so they survive reloads and new records.
  function layout(view) {
    const clusters = new Map();
    view.clusters.filter((c) => !c.parent_id).forEach((c) => clusters.set(c.id, hubPosition(c.id)));
    view.clusters.filter((c) => c.parent_id).forEach((c) => {
      const parent = clusters.get(c.parent_id) ?? hubPosition(c.parent_id);
      clusters.set(c.id, offset(parent, direction(c.id), 18 + 26 * hash(c.id, "r")));
    });
    const nodes = new Map();
    view.nodes.forEach((n) => {
      const centre = (n.cluster_id && clusters.get(n.cluster_id)) || [0, 0, 0];
      nodes.set(n.id, offset(centre, direction(n.id), 5 + 80 * hash(n.id, "r") ** 1.5));
    });
    return { clusters, nodes };
  }

  // ------------------------------------------------------------------ small helpers
  const clamp = (v, low, high) => Math.min(high, Math.max(low, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (from, to, v) => {
    const t = clamp((v - from) / (to - from), 0, 1);
    return t * t * (3 - 2 * t);
  };
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
  const mix = (a, b, t) => `${Math.round(lerp(a[0], b[0], t))},${Math.round(lerp(a[1], b[1], t))},`
    + `${Math.round(lerp(a[2], b[2], t))}`;
  const clip = (text, max) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);
  const count = (value) => value.toLocaleString("en-US");

  function sprite(size, paint) {
    const surface = document.createElement("canvas");
    surface.width = size;
    surface.height = size;
    paint(surface.getContext("2d"), size / 2);
    return surface;
  }

  const disc = (colour) => sprite(24, (ctx, mid) => {
    ctx.fillStyle = colour;
    ctx.beginPath();
    ctx.arc(mid, mid, mid - 1, 0, 2 * Math.PI);
    ctx.fill();
  });

  const glow = (rgb, strength) => sprite(256, (ctx, mid) => {
    const fill = ctx.createRadialGradient(mid, mid, 0, mid, mid, mid);
    fill.addColorStop(0, `rgba(${rgb},${strength})`);
    fill.addColorStop(0.18, `rgba(${rgb},${strength * 0.55})`);
    fill.addColorStop(0.45, `rgba(${rgb},${strength * 0.16})`);
    fill.addColorStop(1, `rgba(${rgb},0)`);
    ctx.fillStyle = fill;
    ctx.fillRect(0, 0, 2 * mid, 2 * mid);
  });

  function sprites() {
    const dust = [];
    const hub = [];
    const label = [];
    for (let i = 0; i <= SHADES; i += 1) {
      const t = i / SHADES;
      dust.push(disc(`rgba(${mix(IDLE_DUST, LIT_DUST, t ** 1.3)},${lerp(IDLE_DUST[3], LIT_DUST[3], t ** 1.3)})`));
      hub.push(disc(`rgb(${mix(IDLE_HUB, LIT_HUB, t ** 2.2)})`));
      label.push(`rgb(${mix(IDLE_LABEL, LIT_LABEL, t ** 2)})`);
    }
    return { dust, hub, label, accent: disc(`rgb(${ACCENT})`), soft: glow("222,228,238", 0.74),
      tinted: glow(ACCENT, 0.55), pip: disc("rgba(205,210,220,0.7)") };
  }

  // ------------------------------------------------------------------ scene
  function create(canvas, options = {}) {
    // Not opaque on purpose: an opaque canvas gets coloured sub-pixel text smoothing on Windows.
    const context = canvas.getContext("2d");
    if (!context) throw new Error("canvas-2d-unavailable");
    const ctx = context;
    const art = sprites();
    const reduced = options.reducedMotion
      ?? window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    const handlers = {};
    const emit = (name, value) => handlers[name]?.(value);

    let width = 0;
    let height = 0;
    let ratio = 1;
    // inset: pixels covered at the right by a panel; the view is centred in what is left.
    const camera = { yaw: 0, pitch: DEFAULT_PITCH, zoom: 1, target: [0, 0, 0], inset: 0 };
    let zoomTarget = 1;
    let anchor = null;
    let fly = null;
    const velocity = { yaw: 0, pitch: 0 };
    let autoRotate = !reduced;
    let level = 1;

    let nodes = [];
    let clusters = [];
    let edges = [];
    let aggregates = [];
    const nodeById = new Map();
    const clusterById = new Map();
    const edgeById = new Map();
    let ghosts = [];
    let previous = options.previous ?? null;
    let loaded = false;

    let lit = null; // id of the top cluster pointed at last; it stays until replaced
    let hovered = null; // {type, item}
    let highlight = null; // {nodes:Set, edges:Set, accent, counts}
    let focus = null; // Set of node ids
    let focusAmount = 0;
    let lens = null; // {id, inset, chosen, satellites, links, hidden}
    let lensAmount = 0;
    let notes = {}; // evidence record id -> stored excerpt, shown in the evidence view
    let highlightAmount = 0;

    let frame = 0;
    let last = 0;
    let destroyed = false;
    const pointers = new Map();
    let drag = null;

    // -------------------------------------------------------------- data
    function setGraph(view) {
      const now = performance.now();
      const places = layout(view);
      const before = new Map(nodes.map((n) => [n.id, { c: n.clusterId, p: n.pos.slice() }]));
      if (!loaded && previous) previous.forEach((value, id) => before.set(id, value));
      const known = loaded || previous !== null;
      const clusterBefore = new Map(clusters.map((c) => [c.id, c]));

      clusterById.clear();
      clusters = view.clusters.map((raw) => {
        const old = clusterBefore.get(raw.id);
        const item = {
          id: raw.id, label: raw.label, basis: raw.basis, parentId: raw.parent_id ?? null, size: raw.size,
          total: raw.total ?? null, pos: places.clusters.get(raw.id), top: null, records: 0, memories: 0,
          disputed: 0, matches: 0, born: old ? old.born : now, from: old ? old.from : NEUTRAL,
          to: old ? old.to : NEUTRAL, since: old ? old.since : 0, light: old ? old.light : NEUTRAL,
          sx: 0, sy: 0, sr: 0, depth: 0, shown: false,
        };
        clusterById.set(item.id, item);
        return item;
      });
      clusters.forEach((c) => { c.top = c.parentId ? clusterById.get(c.parentId) ?? c : c; });

      nodeById.clear();
      nodes = view.nodes.map((raw) => {
        const target = places.nodes.get(raw.id);
        const own = raw.cluster_id ? clusterById.get(raw.cluster_id) ?? null : null;
        const old = before.get(raw.id);
        const moved = old && old.c !== (raw.cluster_id ?? null) && !reduced;
        const item = {
          id: raw.id, kind: raw.kind, label: raw.label, subject: raw.subject ?? null, status: raw.status ?? null,
          sources: raw.sources ?? [], clusterId: raw.cluster_id ?? null, cluster: own, top: own?.top ?? null,
          memoryId: raw.memory_id ?? null, size: hash(raw.id, "s"), pos: moved ? old.p.slice() : target.slice(),
          start: moved ? old.p.slice() : null, goal: target, since: moved ? now : 0,
          born: old || reduced ? 0 : known ? now : now - BORN_MS * 0.4,
          sx: 0, sy: 0, sr: 0, depth: 0, shown: false,
        };
        nodeById.set(item.id, item);
        return item;
      });
      // A record that is gone keeps no data: only a fading point for a moment.
      ghosts = reduced ? [] : [...before].filter(([id]) => !nodeById.has(id))
        .map(([, value]) => ({ pos: value.p, since: now }));
      previous = null;
      loaded = true;

      edgeById.clear();
      edges = view.edges.map((raw) => {
        const item = { id: raw.id, kind: raw.kind, from: nodeById.get(raw.source), to: nodeById.get(raw.target),
          relation: RELATIONS.has(raw.kind) };
        edgeById.set(item.id, item);
        return item;
      }).filter((e) => e.from && e.to);

      const pairs = new Map();
      const link = (a, b) => {
        if (!a || !b || a === b) return;
        const key = a.id < b.id ? `${a.id}\n${b.id}` : `${b.id}\n${a.id}`;
        const entry = pairs.get(key) ?? { a, b, count: 0 };
        entry.count += 1;
        pairs.set(key, entry);
      };
      edges.filter((e) => e.relation).forEach((e) => link(e.from.top, e.to.top));
      nodes.forEach((n) => {
        if (n.top) {
          n.top.records += 1;
          if (n.cluster !== n.top) n.cluster.records += 1;
        }
        if (n.kind !== "MEMORY" || !n.top) return;
        n.top.memories += 1;
        if (n.cluster !== n.top) n.cluster.memories += 1;
        if (n.status === "DISPUTED") n.top.disputed += 1;
        if (n.top.basis === "SHARED") n.sources.forEach((source) => link(n.top, clusterById.get(source)));
      });
      aggregates = [...pairs.values()];

      if (lit && !clusterById.has(lit)) lit = null;
      hovered = null;
      if (highlight) setHighlight([...highlight.nodes], [...highlight.edges], highlight.accent, highlight);
      if (focus) setFocus([...focus]);
      if (lens) setLens(lens.id, { inset: lens.inset });
      invalidate();
    }

    // -------------------------------------------------------------- state set by the controller
    function setHighlight(nodeIds, edgeIds, accent, extra = {}) {
      const chosen = new Set((nodeIds ?? []).filter((id) => nodeById.has(id)));
      const lines = new Set((edgeIds ?? []).filter((id) => edgeById.has(id)));
      highlight = chosen.size || lines.size
        ? { nodes: chosen, edges: lines, accent: Boolean(accent), counts: Boolean(extra.counts) } : null;
      clusters.forEach((c) => { c.matches = 0; });
      chosen.forEach((id) => {
        const n = nodeById.get(id);
        if (n.kind !== "MEMORY" || !n.top) return;
        n.top.matches += 1;
        if (n.cluster !== n.top) n.cluster.matches += 1;
      });
      if (reduced) highlightAmount = highlight ? 1 : 0;
      invalidate();
    }

    function setFocus(nodeIds) {
      const chosen = nodeIds ? new Set(nodeIds.filter((id) => nodeById.has(id))) : null;
      focus = chosen?.size ? chosen : null;
      if (reduced) focusAmount = focus ? 1 : 0;
      invalidate();
    }

    // The evidence lens: the chosen memory with what stored edges join to it, laid out on screen. Earlier
    // values sit left, later ones right, contradictions and dependencies above, evidence below with its session.
    function setLens(id, extra = {}) {
      const chosen = id ? nodeById.get(id) : null;
      if (!chosen || chosen.kind !== "MEMORY") {
        lens = null;
        if (reduced) lensAmount = 0;
        invalidate();
        return;
      }
      const groups = { left: [], right: [], top: [], bottom: [] };
      for (const e of edges) {
        if (e.from === chosen && (e.kind === "SUPPORTED_BY" || e.kind === "OPPOSED_BY")) {
          groups.bottom.push({ node: e.to, edge: e });
        } else if (e.relation && (e.from === chosen || e.to === chosen)) {
          const out = e.from === chosen;
          const timed = e.kind === "SUPERSEDES" || e.kind === "REFINES";
          groups[timed ? (out ? "left" : "right") : "top"].push({ node: out ? e.to : e.from, edge: e });
        }
      }
      const satellites = [];
      const links = [];
      const place = (list, from, to, reach) => list.forEach((entry, i) => {
        const angle = list.length === 1 ? (from + to) / 2 : from + ((to - from) * i) / (list.length - 1);
        const item = { node: entry.node, angle, reach: reach + (list.length > 2 && i % 2 ? 0.065 : 0), x: 0, y: 0 };
        satellites.push(item);
        links.push({ a: entry.edge.from === chosen ? null : item, b: entry.edge.to === chosen ? null : item,
          edge: entry.edge });
      });
      const turn = (degrees) => (degrees * Math.PI) / 180;
      const spread = (count, half) => Math.min(half, 16 * Math.max(0, count - 1));
      for (const [side, middle, half] of [["left", 180, 34], ["right", 0, 34], ["top", 90, 48]]) {
        const list = groups[side].slice(0, 6);
        place(list, turn(middle - spread(list.length, half)), turn(middle + spread(list.length, half)), LENS_RING);
      }
      const evidence = groups.bottom.slice(0, LENS_EVIDENCE);
      const arc = Math.min(66, 22 * Math.max(0, evidence.length - 1));
      place(evidence, turn(270 - arc), turn(270 + arc), LENS_RING);
      const sessions = new Map();
      for (const item of satellites.filter((s) => s.node.kind === "EVIDENCE")) {
        for (const e of edges) {
          if (e.kind !== "FROM_SESSION" || e.from !== item.node) continue;
          let session = sessions.get(e.to);
          if (!session) {
            session = { node: e.to, angle: item.angle, reach: item.reach + 0.15, x: 0, y: 0 };
            sessions.set(e.to, session);
            satellites.push(session);
          }
          links.push({ a: item, b: session, edge: e });
        }
      }
      const fresh = !lens || lens.id !== id;
      lens = { id, inset: extra.inset ?? 0, chosen: { node: chosen, x: 0, y: 0 }, satellites, links,
        hidden: groups.bottom.length - evidence.length };
      if (fresh) lensAmount = reduced ? 1 : 0;
      hovered = null;
      invalidate();
    }

    function setNotes(next) {
      notes = next ?? {};
      invalidate();
    }

    function light(clusterId) {
      lit = clusterId && clusterById.has(clusterId) ? clusterById.get(clusterId).top.id : null;
      invalidate();
    }

    // -------------------------------------------------------------- camera
    const focal = () => FOCAL * height;
    const baseScale = () => focal() / CAMERA_DISTANCE;

    function project(position, out) {
      const x = position[0] - camera.target[0];
      const y = position[1] - camera.target[1];
      const z = position[2] - camera.target[2];
      const cy = Math.cos(camera.yaw);
      const sy = Math.sin(camera.yaw);
      const cp = Math.cos(camera.pitch);
      const sp = Math.sin(camera.pitch);
      const x1 = x * cy + z * sy;
      const z1 = -x * sy + z * cy;
      const y2 = y * cp + z1 * sp;
      const depth = -y * sp + z1 * cp;
      const away = CAMERA_DISTANCE / camera.zoom + depth;
      out.depth = depth;
      out.shown = away >= 40;
      if (!out.shown) return 0;
      const scale = focal() / away;
      out.sx = (width - camera.inset) / 2 + x1 * scale;
      out.sy = height / 2 - y2 * scale;
      return scale;
    }

    // The world vector that moves a point at the target depth by one screen pixel right and down.
    function screenAxes() {
      const unit = 1 / (baseScale() * camera.zoom);
      const cy = Math.cos(camera.yaw);
      const sy = Math.sin(camera.yaw);
      const cp = Math.cos(camera.pitch);
      const sp = Math.sin(camera.pitch);
      return {
        right: [cy * unit, 0, sy * unit],
        down: [sy * sp * unit, -cp * unit, -cy * sp * unit],
      };
    }

    function startFly(target, zoom, angles = null, inset = camera.inset) {
      const goal = clamp(zoom, MIN_ZOOM, MAX_ZOOM);
      anchor = null;
      velocity.yaw = 0;
      velocity.pitch = 0;
      zoomTarget = goal;
      if (reduced) {
        camera.target = target.slice();
        camera.zoom = goal;
        camera.inset = inset;
        if (angles) Object.assign(camera, angles);
        fly = null;
        updateLevel();
      } else {
        const turn = angles ? Math.atan2(Math.sin(angles.yaw - camera.yaw), Math.cos(angles.yaw - camera.yaw)) : 0;
        fly = { since: performance.now(), from: { target: camera.target.slice(), zoom: camera.zoom,
          yaw: camera.yaw, pitch: camera.pitch, inset: camera.inset }, to: { target: target.slice(), zoom: goal,
          yaw: camera.yaw + turn, pitch: angles ? angles.pitch : camera.pitch, inset }, angles: Boolean(angles) };
      }
      invalidate();
    }

    const flyTo = (point, zoom, inset) => startFly(point, zoom, null, inset);

    function setInset(value) {
      if (fly) fly.to.inset = value;
      else if (Math.abs(camera.inset - value) > 0.5) startFly(camera.target, zoomTarget, null, value);
    }

    function zoomTo(zoom, from = null) {
      fly = null;
      zoomTarget = clamp(zoom, MIN_ZOOM, MAX_ZOOM);
      anchor = from;
      if (reduced) applyZoom(zoomTarget);
      invalidate();
    }

    // Zooming in keeps the hub under the pointer in place; zooming out returns to the whole universe.
    function applyZoom(next) {
      const old = camera.zoom;
      if (next === old) return;
      if (next > old && anchor) {
        const k = 1 - old / next;
        camera.target = camera.target.map((v, i) => v + (anchor[i] - v) * k);
      } else if (next < old) {
        const k = 1 - next / old;
        camera.target = camera.target.map((v) => v * (1 - k));
      }
      camera.zoom = next;
    }

    function anchorAt(x, y) {
      const reach = 0.15 * height;
      let best = null;
      let distance = reach;
      const hubs = camera.zoom < 1.8 ? clusters.filter((c) => !c.parentId) : clusters.filter((c) => c.parentId);
      hubs.forEach((c) => {
        const d = Math.hypot(c.sx - x, c.sy - y);
        if (c.shown && d < distance) {
          best = c;
          distance = d;
        }
      });
      return best ? best.pos : null;
    }

    function reset() {
      lit = null;
      startFly([0, 0, 0], 1, { yaw: 0, pitch: DEFAULT_PITCH }, 0);
    }

    // Brings the given records into view without turning the camera.
    function fit(ids, inset = 0) {
      const points = ids.map((id) => nodeById.get(id)?.goal ?? clusterById.get(id)?.pos).filter(Boolean);
      if (!points.length) return;
      const centre = [0, 1, 2].map((i) => {
        const values = points.map((p) => p[i]);
        return (Math.min(...values) + Math.max(...values)) / 2;
      });
      const radius = Math.max(45, ...points.map((p) => Math.hypot(p[0] - centre[0], p[1] - centre[1],
        p[2] - centre[2])));
      const tall = (0.34 * CAMERA_DISTANCE) / (FOCAL * radius);
      const wide = (0.4 * (width - inset) * CAMERA_DISTANCE) / (FOCAL * height * radius);
      startFly(centre, Math.min(tall, wide), null, inset);
    }

    function snapshot() {
      return { yaw: camera.yaw, pitch: camera.pitch, zoom: camera.zoom, target: camera.target.slice(),
        inset: camera.inset, level };
    }

    function restore(state, animate = false) {
      if (!state) return;
      const angles = { yaw: state.yaw ?? camera.yaw, pitch: state.pitch ?? camera.pitch };
      if (animate) {
        startFly(state.target ?? camera.target, state.zoom ?? camera.zoom, angles, state.inset ?? camera.inset);
        return;
      }
      fly = null;
      anchor = null;
      Object.assign(camera, angles);
      camera.inset = state.inset ?? camera.inset;
      camera.zoom = clamp(state.zoom ?? camera.zoom, MIN_ZOOM, MAX_ZOOM);
      zoomTarget = camera.zoom;
      camera.target = (state.target ?? camera.target).slice();
      updateLevel();
      invalidate();
    }

    function setAutoRotate(on) {
      autoRotate = Boolean(on);
      invalidate();
    }

    const rotating = () => autoRotate && !drag && !pointers.size && !hovered && !focus && !lens
      && !(highlight?.accent);

    function updateLevel() {
      const z = camera.zoom;
      let next = level;
      if (level < 3 && z >= 3.2) next = 3;
      else if (level === 3 && z < 2.95) next = 2;
      if (next === 1 && z >= 1.8) next = 2;
      if (next === 2 && z < 1.65) next = 1;
      if (next !== level) {
        level = next;
        emit("level", level);
      }
    }

    // The cluster and collection the camera is looking at, for the path line.
    function where() {
      const nearest = (list, reach) => {
        let best = null;
        let distance = reach;
        list.forEach((c) => {
          const d = Math.hypot(c.pos[0] - camera.target[0], c.pos[1] - camera.target[1], c.pos[2] - camera.target[2]);
          if (d < distance) {
            best = c;
            distance = d;
          }
        });
        return best;
      };
      if (level === 1) return { level, top: null, collection: null };
      const collection = nearest(clusters.filter((c) => c.parentId), 70);
      const top = collection?.top ?? nearest(clusters.filter((c) => !c.parentId), 150);
      return { level, top: top?.id ?? null, collection: level === 3 ? collection?.id ?? null : null };
    }

    // -------------------------------------------------------------- time
    function advance(now) {
      const dt = last ? Math.min(100, now - last) : 16;
      last = now;
      let busy = false;
      if (fly) {
        const t = clamp((now - fly.since) / FLY_MS, 0, 1);
        const k = easeInOut(t);
        camera.target = fly.from.target.map((v, i) => lerp(v, fly.to.target[i], k));
        camera.zoom = Math.exp(lerp(Math.log(fly.from.zoom), Math.log(fly.to.zoom), k));
        camera.inset = lerp(fly.from.inset, fly.to.inset, k);
        if (fly.angles) {
          camera.yaw = lerp(fly.from.yaw, fly.to.yaw, k);
          camera.pitch = lerp(fly.from.pitch, fly.to.pitch, k);
        }
        if (t >= 1) fly = null;
        busy = true;
      } else if (Math.abs(camera.zoom - zoomTarget) > 1e-4) {
        const k = reduced ? 1 : 1 - Math.exp(-dt / ZOOM_EASE);
        applyZoom(Math.abs(camera.zoom - zoomTarget) < 0.002 ? zoomTarget : lerp(camera.zoom, zoomTarget, k));
        busy = true;
      }
      if (!fly && zoomTarget <= 1.2 && camera.zoom <= 1.25 && !drag && !focus) {
        const length = Math.hypot(...camera.target);
        if (length > 0.05 && !anchor && zoomTarget < 1.2001 && camera.panned !== true) {
          const k = 1 - Math.exp(-dt / ZOOM_EASE);
          camera.target = camera.target.map((v) => v * (1 - k));
          busy = true;
        }
      }
      if (!drag && (velocity.yaw || velocity.pitch)) {
        const steps = dt / 16;
        camera.yaw += velocity.yaw * steps;
        camera.pitch = clamp(camera.pitch + velocity.pitch * steps, -PITCH_LIMIT, PITCH_LIMIT);
        const decay = 0.92 ** steps;
        velocity.yaw *= decay;
        velocity.pitch *= decay;
        if (Math.hypot(velocity.yaw, velocity.pitch) < 0.0003) {
          velocity.yaw = 0;
          velocity.pitch = 0;
        }
        busy = true;
      }
      if (rotating()) {
        camera.yaw += AUTO_ROTATE * dt;
        busy = true;
      }
      for (const n of nodes) {
        if (n.start) {
          const t = clamp((now - n.since) / MOVE_MS, 0, 1);
          const k = easeInOut(t);
          for (let i = 0; i < 3; i += 1) n.pos[i] = lerp(n.start[i], n.goal[i], k);
          if (t >= 1) {
            n.pos = n.goal.slice();
            n.start = null;
          }
          busy = true;
        }
        if (n.born && now - n.born < BORN_MS) busy = true;
      }
      for (const c of clusters) {
        if (c.parentId) continue;
        const wanted = lit === null ? NEUTRAL : lit === c.id ? 1 : DIMMED;
        if (wanted !== c.to) {
          c.from = c.light;
          c.to = wanted;
          c.since = now;
        }
        const t = reduced ? 1 : clamp((now - c.since) / HOVER_MS, 0, 1);
        c.light = lerp(c.from, c.to, t * t * (3 - 2 * t));
        if (t < 1) busy = true;
      }
      const ease = (value, wanted) => {
        const step = reduced ? 1 : dt / 220;
        return value < wanted ? Math.min(wanted, value + step) : Math.max(wanted, value - step);
      };
      const nextLens = reduced ? (lens ? 1 : 0) : clamp(lensAmount + (lens ? dt : -dt) / LENS_MS, 0, 1);
      if (nextLens !== lensAmount) busy = true;
      lensAmount = nextLens;
      const nextFocus = ease(focusAmount, focus ? 1 : 0);
      const nextHighlight = ease(highlightAmount, highlight ? 1 : 0);
      if (nextFocus !== focusAmount || nextHighlight !== highlightAmount) busy = true;
      focusAmount = nextFocus;
      highlightAmount = nextHighlight;
      if (ghosts.length) {
        ghosts = ghosts.filter((g) => now - g.since < GHOST_MS);
        busy = true;
      }
      updateLevel();
      return busy;
    }

    // -------------------------------------------------------------- drawing
    const lightOf = (n) => (n.top ? n.top.light : NEUTRAL);
    const shade = (light) => clamp(Math.round(((light - DIMMED) / (1 - DIMMED)) * SHADES), 0, SHADES);
    const focusFactor = (id) => (focus && !focus.has(id) ? lerp(1, 0.08, focusAmount) : 1);
    const veil = () => lerp(1, 0.12, lensAmount); // everything behind the lens
    const depthAlpha = (depth) => clamp(1.15 - (0.35 * (depth + 360)) / 720, 0.55, 1.1);
    const sizing = (scale, power) => (scale / baseScale()) ** power;

    function clusterFocus(c) {
      if (!focus) return 1;
      for (const id of focus) {
        const n = nodeById.get(id);
        if (n && (n.cluster === c || n.top === c)) return 1;
      }
      return lerp(1, 0.08, focusAmount);
    }

    function line(a, b) {
      ctx.moveTo(a.sx, a.sy);
      ctx.lineTo(b.sx, b.sy);
    }

    function spokes(alpha, limit, centreOf) {
      if (alpha < 0.004) return;
      ctx.strokeStyle = `rgba(${LINE},${alpha})`;
      ctx.beginPath();
      const used = new Map();
      for (const n of nodes) {
        if (!n.shown || !n.cluster || !centreOf(n)?.shown) continue;
        const drawn = used.get(n.cluster) ?? 0;
        if (drawn >= limit) continue;
        used.set(n.cluster, drawn + 1);
        line(centreOf(n), n);
      }
      ctx.stroke();
    }

    function drawLines(now) {
      const z = camera.zoom;
      ctx.lineWidth = 1;
      ctx.setLineDash([]);
      const dimAll = lerp(1, 0.15, focusAmount) * veil();

      // Membership spokes: structure only.
      ctx.strokeStyle = `rgba(${LINE},${0.055 * dimAll})`;
      ctx.beginPath();
      clusters.forEach((c) => {
        if (c.parentId && c.shown && c.top.shown) line(c.top, c);
      });
      ctx.stroke();
      // Membership spokes to records: from the source hub in the universe view, from the collection when it is named.
      const named = smooth(1.5, 2.0, z);
      spokes((1 - named) * 0.05 * dimAll, FIRST_SPOKES, (n) => n.top);
      spokes(named * (1 - 0.6 * smooth(2.8, 3.4, z)) * 0.05 * dimAll, SPOKES_PER_COLLECTION, (n) => n.cluster);

      const aggregate = 1 - smooth(1.6, 2.4, z) * 0.75;
      for (const pair of aggregates) {
        if (!pair.a.shown || !pair.b.shown) continue;
        const weight = clamp(Math.log(1 + pair.count) / Math.log(41), 0, 1);
        const boost = lit && (pair.a.id === lit || pair.b.id === lit) ? 1.35 : 1;
        const alpha = Math.min(0.14, (0.06 + 0.08 * weight) * boost) * aggregate * dimAll;
        ctx.strokeStyle = `rgba(${LINE},${alpha})`;
        ctx.beginPath();
        line(pair.a, pair.b);
        ctx.stroke();
      }

      const exact = smooth(2.8, 3.4, z);
      for (const e of edges) {
        if (!e.from.shown || !e.to.shown) continue;
        const chosen = highlight?.edges.has(e.id);
        const focused = focus && focus.has(e.from.id) && focus.has(e.to.id);
        let alpha = 0;
        if (e.relation) alpha = exact * (e.from.top === e.to.top ? 0.55 : 0.28);
        else if (e.kind === "SUPPORTED_BY" || e.kind === "OPPOSED_BY") alpha = exact * 0.07;
        alpha *= dimAll;
        let rgb = LINE;
        if (chosen) {
          rgb = highlight.accent ? ACCENT : "239,242,249";
          alpha = Math.max(alpha, 0.7 * highlightAmount * veil());
        }
        if (focused) {
          rgb = ACCENT;
          alpha = Math.max(alpha, 0.7 * focusAmount * veil());
        }
        if (alpha < 0.01) continue;
        drawEdge(e, rgb, alpha);
      }
      ctx.setLineDash([]);
      for (const g of ghosts) {
        const point = {};
        if (!project(g.pos, point)) continue;
        ctx.globalAlpha = 1 - (now - g.since) / GHOST_MS;
        ctx.drawImage(art.dust[0], point.sx - 2, point.sy - 2, 4, 4);
      }
      ctx.globalAlpha = 1;
    }

    function drawEdge(e, rgb, alpha) {
      const a = e.from;
      const b = e.to;
      ctx.strokeStyle = `rgba(${rgb},${alpha})`;
      ctx.fillStyle = ctx.strokeStyle;
      ctx.setLineDash(e.relation ? DASHES[e.kind] ?? [] : []);
      ctx.beginPath();
      line(a, b);
      ctx.stroke();
      if (!e.relation) return;
      const dx = b.sx - a.sx;
      const dy = b.sy - a.sy;
      const length = Math.hypot(dx, dy);
      if (length < 18) return;
      if (e.kind === "CONTRADICTS") {
        ctx.font = `12px ${SANS}`;
        ctx.textAlign = "center";
        ctx.fillText("≠", (a.sx + b.sx) / 2, (a.sy + b.sy) / 2 - 3);
        return;
      }
      const ux = dx / length;
      const uy = dy / length;
      const tip = Math.max(5, b.sr + 3);
      const x = b.sx - ux * tip;
      const y = b.sy - uy * tip;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x - ux * 7 - uy * 3.5, y - uy * 7 + ux * 3.5);
      ctx.lineTo(x - ux * 7 + uy * 3.5, y - uy * 7 - ux * 3.5);
      ctx.closePath();
      ctx.fill();
    }

    function image(picture, x, y, radius) {
      ctx.drawImage(picture, x - radius, y - radius, 2 * radius, 2 * radius);
    }

    function drawNode(n, now, shapes) {
      const light = lightOf(n);
      const index = shade(light);
      let alpha = Math.min(1, depthAlpha(n.depth)) * focusFactor(n.id) * veil();
      if (n.born) alpha *= clamp((now - n.born) / BORN_MS, 0, 1);
      const chosen = highlight?.nodes.has(n.id);
      if (highlight?.accent && !chosen) alpha *= lerp(1, 0.55, highlightAmount);
      if (focus?.has(n.id)) alpha = Math.min(1, lerp(alpha, 1, focusAmount));
      const radius = n.sr;
      const memory = n.kind === "MEMORY";
      const shape = memory ? shapes : 0;
      if (!memory) alpha *= 1 - 0.6 * shapes;
      if (chosen) {
        const big = Math.max(radius * 1.35, 2.6);
        ctx.globalAlpha = alpha;
        if (highlight.accent) {
          ctx.globalAlpha = alpha * 0.7;
          image(art.tinted, n.sx, n.sy, big * 5);
          ctx.globalAlpha = alpha;
          image(art.accent, n.sx, n.sy, big);
        } else {
          image(art.dust[SHADES], n.sx, n.sy, big);
        }
        if (highlight.nodes.size <= 12) ring(n.sx, n.sy, big + 5, highlight.accent ? ACCENT : "239,242,249", alpha, []);
      } else if (shape < 0.99) {
        ctx.globalAlpha = alpha * (1 - shape);
        image(focus?.has(n.id) ? art.dust[SHADES] : art.dust[index], n.sx, n.sy, radius);
      }
      if (shape > 0.01 && !chosen) drawShape(n, alpha * shape, light);
      if (hovered?.item === n) {
        ctx.globalAlpha = 0.8;
        image(art.soft, n.sx, n.sy, Math.max(14, n.sr * 5));
        ring(n.sx, n.sy, Math.max(7, n.sr + 4), "239,242,249", 0.8, []);
      }
      ctx.globalAlpha = 1;
    }

    function ring(x, y, radius, rgb, alpha, dash) {
      ctx.globalAlpha = 1;
      ctx.strokeStyle = `rgba(${rgb},${alpha})`;
      ctx.lineWidth = 1;
      ctx.setLineDash(dash);
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, 2 * Math.PI);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    const shapeRadius = (n) => n.radius ?? (n.status === "ACCEPTED" ? 4.5 : 3.5)
      * clamp(n.scale / (baseScale() * 3.2), 0.7, 1.9);

    // Status is told by shape (and by its word beside the name), never by colour.
    function drawShape(n, alpha, light) {
      const r = shapeRadius(n);
      const strength = alpha * (0.55 + 0.45 * light);
      const fill = (radius, a) => {
        ctx.globalAlpha = a;
        image(art.hub[SHADES], n.sx, n.sy, radius);
      };
      if (n.status === "ACCEPTED") fill(r, strength);
      else if (n.status === "DISPUTED") {
        fill(r * 0.55, strength);
        ring(n.sx, n.sy, r, "230,234,242", strength, []);
        ring(n.sx, n.sy, r + 3, "230,234,242", strength, []);
      } else if (n.status === "NEEDS_REVIEW" || n.status === "PROPOSAL") {
        fill(r * 0.45, strength * 0.8);
        ring(n.sx, n.sy, r + 1, "230,234,242", strength, [2.5, 2.5]);
      } else if (n.status === "HISTORICAL") {
        fill(r * 0.35, strength * 0.4);
        ring(n.sx, n.sy, r * 0.85, "190,195,205", strength * 0.6, []);
      } else ring(n.sx, n.sy, r, "190,195,205", strength * 0.35, []);
    }

    function drawHub(c, now) {
      const top = !c.parentId;
      const presence = top ? 1 : smooth(1.5, 2.0, camera.zoom);
      if (presence <= 0.01) return;
      const light = c.top.light;
      const index = shade(light);
      const strength = Math.max(0, (light - DIMMED) / (1 - DIMMED));
      let alpha = presence * clusterFocus(c) * clamp((now - c.born) / BORN_MS, 0, 1) * veil();
      const settled = top ? 0 : smooth(2.8, 3.4, camera.zoom);
      if (!top) alpha *= 0.85;
      const radius = c.sr;
      ctx.globalAlpha = alpha * (top ? 0.34 + 0.66 * strength ** 1.6 : 0.12 + 0.35 * strength);
      image(art.soft, c.sx, c.sy, radius * (top ? lerp(4.4, 6.8, strength) : 3.2));
      if (highlight?.accent && highlight.counts && c.matches && (top ? level === 1 : level > 1)) {
        ctx.globalAlpha = alpha * highlightAmount;
        image(art.tinted, c.sx, c.sy, radius * 4.5);
        ring(c.sx, c.sy, radius + 4, ACCENT, alpha * highlightAmount, []);
      }
      ctx.globalAlpha = alpha * (1 - 0.72 * settled);
      image(art.hub[index], c.sx, c.sy, radius);
      if (settled > 0.01) ring(c.sx, c.sy, radius + 2, "205,210,220", 0.4 * alpha * settled, []);
      ctx.globalAlpha = alpha * (1 - strength);
      image(art.pip, c.sx, c.sy, Math.max(1, radius * 0.22));
      if (hovered?.item === c) ring(c.sx, c.sy, radius + 5, "239,242,249", 0.55 * alpha, []);
      ctx.globalAlpha = 1;
    }

    function measure() {
      const scaleOf = {};
      for (const c of clusters) {
        const scale = project(c.pos, c);
        const share = clamp(Math.log(1 + c.records) / Math.log(401), 0, 1);
        c.sr = height * (0.0097 + 0.0058 * share) * (c.parentId ? 0.6 : 1) * clamp(sizing(scale, 0.5), 0.6, 1.7);
        scaleOf[c.id] = scale;
      }
      for (const n of nodes) {
        const scale = project(n.pos, n);
        n.scale = scale;
        const light = Math.max(0, (lightOf(n) - DIMMED) / (1 - DIMMED));
        n.sr = Math.min(height * 0.0095,
          height * (0.0022 + 0.0015 * n.size) * (1 + 0.3 * light) * clamp(sizing(scale, 0.55), 0.5, 3));
        if (n.shown && (n.sx < -60 || n.sx > width + 60 || n.sy < -60 || n.sy > height + 60)) n.shown = false;
      }
    }

    const bins = Array.from({ length: BUCKETS }, () => []);

    function drawBodies(now) {
      let near = Infinity;
      let far = -Infinity;
      const visit = (list, apply) => { for (const item of list) if (item.shown) apply(item); };
      const range = (item) => {
        near = Math.min(near, item.depth);
        far = Math.max(far, item.depth);
      };
      visit(nodes, range);
      visit(clusters, range);
      for (const bin of bins) bin.length = 0;
      const span = Math.max(1, far - near);
      // Source hubs are drawn a little forward, so their own dust does not bury them.
      const order = (item) => item.depth - (item.records !== undefined && !item.parentId ? 45 : 0);
      const put = (item) => bins[clamp(Math.floor(((far - order(item)) / span) * BUCKETS), 0, BUCKETS - 1)].push(item);
      visit(nodes, put);
      visit(clusters, put);
      const shapes = smooth(2.8, 3.4, camera.zoom);
      for (const bin of bins) {
        for (const item of bin) {
          if (item.records === undefined) drawNode(item, now, shapes);
          else drawHub(item, now);
        }
      }
    }

    const widths = new Map();
    function textWidth(font, text) {
      const key = `${font}|${text}`;
      let value = widths.get(key);
      if (value === undefined) {
        ctx.font = font;
        value = ctx.measureText(text).width;
        if (widths.size > 4000) widths.clear();
        widths.set(key, value);
      }
      return value;
    }

    function write(text, x, y, font, colour, alpha) {
      if (alpha < 0.02) return;
      ctx.globalAlpha = Math.min(1, alpha);
      ctx.font = font;
      ctx.lineWidth = 3;
      ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(7,8,11,0.85)";
      ctx.strokeText(text, x, y);
      ctx.fillStyle = colour;
      ctx.fillText(text, x, y);
      ctx.globalAlpha = 1;
    }

    const placed = [];
    const free = (box) => !placed.some((o) => box.x < o.x + o.w && o.x < box.x + box.w && box.y < o.y + o.h
      && o.y < box.y + box.h);

    function drawNames() {
      placed.length = 0;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      const tops = clusters.filter((c) => !c.parentId && c.shown).sort((a, b) => b.light - a.light);
      for (const c of tops) {
        const font = `${c.light > 0.8 ? 13.5 : 12.5}px ${SANS}`;
        const x = c.sx + c.sr * 0.75 + 3;
        const y = c.sy - c.sr * 0.55;
        const alpha = clusterFocus(c) * veil();
        placed.push({ x, y: y - 12, w: textWidth(font, c.label), h: 16 });
        write(c.label, x, y, font, art.label[shade(c.light)], alpha);
        let below = y + 13;
        const note = (text, colour) => {
          write(text, x, below, `10px ${SANS}`, colour, alpha);
          below += 12;
        };
        if (c.disputed) note(`${c.disputed} disputed`, art.label[Math.max(0, shade(c.light) - 4)]);
        const shown = c.memories;
        if (c.total !== null && c.total > shown) note(`+${count(c.total - shown)} more`, art.label[shade(c.light)]);
        if (highlight?.counts && c.matches) note(`${c.matches} ${c.matches === 1 ? "match" : "matches"}`, `rgb(${ACCENT})`);
      }
      const collections = smooth(1.5, 2.0, camera.zoom);
      if (collections > 0.01 && !lens) {
        const list = clusters.filter((c) => c.parentId && c.shown && c.sx > 0 && c.sx < width && c.sy > 0
          && c.sy < height).sort((a, b) => a.depth - b.depth);
        for (const c of list) {
          const font = `11px ${SANS}`;
          const text = clip(c.label, 36);
          const box = { x: c.sx + c.sr + 4, y: c.sy - 9, w: textWidth(font, text), h: 13 };
          if (!free(box) || clusterFocus(c) < 0.5) continue;
          placed.push(box);
          const accented = highlight?.accent && c.matches && level > 1;
          write(text, box.x, c.sy + 2, font, accented ? `rgb(${ACCENT})` : art.label[shade(c.top.light)],
            collections * 0.95);
          if (c.total !== null && c.total > c.memories) {
            write(`+${count(c.total - c.memories)} more`, box.x, c.sy + 14, `10px ${SANS}`, art.label[4], collections);
          }
        }
      }
      drawMemoryNames();
    }

    function drawMemoryNames() {
      if (lens) return;
      const names = smooth(3.0, 3.5, camera.zoom);
      const marked = highlight && highlight.nodes.size <= 12;
      if (names <= 0.01 && !marked && !hovered && !focus) return;
      const wanted = [];
      for (const n of nodes) {
        if (!n.shown || n.sx < 0 || n.sx > width || n.sy < 0 || n.sy > height) continue;
        const forced = hovered?.item === n || (marked && highlight.nodes.has(n.id))
          || (focus?.has(n.id) && n.kind === "MEMORY");
        if (!forced && (names <= 0.01 || n.kind !== "MEMORY" || focusFactor(n.id) < 0.9)) continue;
        wanted.push({ n, forced, rank: (n.sx - width / 2) ** 2 + (n.sy - height / 2) ** 2 });
      }
      wanted.sort((a, b) => Number(b.forced) - Number(a.forced) || a.rank - b.rank);
      let used = 0;
      for (const { n, forced } of wanted) {
        if (used >= MAX_NAMES) break;
        const title = clip(n.subject ? `${n.subject} · ${n.label}` : n.label, 46);
        const status = n.kind === "MEMORY" ? STATUS_WORD[n.status] ?? "Status unknown" : "";
        const font = `11px ${SANS}`;
        const x = n.sx + Math.max(n.sr, 4) + 7;
        const box = { x, y: n.sy - 10, w: Math.max(textWidth(font, title), 60), h: status ? 25 : 14 };
        if (!forced && !free(box)) continue;
        for (let step = 0; forced && step < 5 && !free(box); step += 1) box.y += box.h;
        placed.push(box);
        used += 1;
        const alpha = forced ? 1 : names * (0.55 + 0.45 * lightOf(n));
        write(title, x, box.y + 11, font, art.label[SHADES], alpha);
        if (status) write(status, x, box.y + 23, `10px ${SANS}`, art.label[2], alpha);
      }
    }

    const memoryTitle = (n) => (n.subject ? `${n.subject} · ${n.label}` : n.label);

    function caption(n) {
      const kind = n.kind === "MEMORY" ? STATUS_WORD[n.status] ?? "Status unknown"
        : n.kind === "EVIDENCE" ? "Evidence" : "Session";
      const source = n.top && !n.top.parentId ? n.top.label : null;
      return source ? `${kind} · ${source}` : kind;
    }

    function drawLens() {
      if (!lens) return;
      const open = easeInOut(lensAmount);
      const centre = lens.chosen;
      centre.x = (width - Math.min(lens.inset, width / 2)) / 2;
      const across = clamp((centre.x - 175) / (LENS_RING * height), 0.6, 1.15); // leaves room for side labels
      centre.y = height / 2 - height * 0.04;
      for (const s of lens.satellites) {
        const reach = s.reach * height * open;
        s.x = centre.x + Math.cos(s.angle) * reach * across;
        s.y = Math.min(height - 58, centre.y - Math.sin(s.angle) * reach);
      }
      ctx.textAlign = "center";
      for (const link of lens.links) {
        const a = link.a ?? centre;
        const b = link.b ?? centre;
        const relation = link.edge.relation;
        ctx.strokeStyle = `rgba(${LINE},${(relation ? 0.6 : 0.32) * open})`;
        ctx.fillStyle = ctx.strokeStyle;
        ctx.lineWidth = 1;
        ctx.setLineDash(relation ? DASHES[link.edge.kind] ?? [] : []);
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
        ctx.setLineDash([]);
        const length = Math.hypot(b.x - a.x, b.y - a.y);
        if (relation && link.edge.kind !== "CONTRADICTS" && length > 40) {
          const ux = (b.x - a.x) / length;
          const uy = (b.y - a.y) / length;
          const x = b.x - ux * 18;
          const y = b.y - uy * 18;
          ctx.beginPath();
          ctx.moveTo(x, y);
          ctx.lineTo(x - ux * 8 - uy * 4, y - uy * 8 + ux * 4);
          ctx.lineTo(x - ux * 8 + uy * 4, y - uy * 8 - ux * 4);
          ctx.closePath();
          ctx.fill();
        }
        const verb = link.edge.kind === "CONTRADICTS" ? "≠ contradicts" : VERB[link.edge.kind];
        const share = link.edge.kind === "FROM_SESSION" ? 0.66 : 0.56;
        write(verb, lerp(a.x, b.x, share), lerp(a.y, b.y, share) + 3, `10px ${SANS}`, art.label[7], open);
      }
      const body = (n, x, y, radius) => {
        if (hovered?.item === n) {
          ctx.globalAlpha = 0.8;
          image(art.soft, x, y, radius * 4);
        }
        if (n !== centre.node && highlight?.accent && highlight.nodes.has(n.id)) ring(x, y, radius + 5, ACCENT, open, []);
        if (n === centre.node) {
          ctx.globalAlpha = 0.75 * open;
          image(art.tinted, x, y, radius * 4);
          ring(x, y, radius + 7, ACCENT, open, []);
        }
        if (n.kind === "MEMORY") {
          drawShape({ status: n.status, sx: x, sy: y, radius }, open, 1);
        } else {
          ctx.globalAlpha = open;
          ctx.fillStyle = "#c8cdd7";
          const r = radius * 0.8;
          ctx.beginPath();
          if (n.kind === "EVIDENCE") ctx.rect(x - r, y - r, 2 * r, 2 * r);
          else {
            ctx.moveTo(x, y - r * 1.4);
            ctx.lineTo(x + r * 1.4, y);
            ctx.lineTo(x, y + r * 1.4);
            ctx.lineTo(x - r * 1.4, y);
            ctx.closePath();
          }
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      };
      const words = (n, x, y, align, max, big) => {
        ctx.textAlign = align;
        const title = clip(n.kind === "MEMORY" ? memoryTitle(n) : n.label, max);
        write(title, x, y, `${big ? 13.5 : 11}px ${SANS}`, art.label[SHADES], open);
        write(clip(caption(n), max + 8), x, y + 13, `10px ${SANS}`, art.label[3], open);
        if (Object.prototype.hasOwnProperty.call(notes, n.id)) {
          write(`"${clip(notes[n.id], max + 14)}"`, x, y + 26, `10px ${SANS}`, art.label[10], open);
        }
      };
      for (const s of lens.satellites) {
        body(s.node, s.x, s.y, s.node.kind === "MEMORY" ? 6.5 : 5);
        const side = Math.cos(s.angle);
        const letters = (room) => clamp(Math.floor(room / 6), 12, 26);
        if (side < -0.75) words(s.node, s.x - 13, s.y - 2, "right", letters(s.x - 18), false);
        else if (side > 0.75) words(s.node, s.x + 13, s.y - 2, "left", letters(width - lens.inset - s.x - 18), false);
        else if (Math.sin(s.angle) > 0) words(s.node, s.x, s.y - 25, "center", 30, false);
        else words(s.node, s.x, s.y + 21, "center", 24, false);
      }
      body(centre.node, centre.x, centre.y, 12);
      words(centre.node, centre.x, centre.y - 40, "center", 54, true);
      if (lens.hidden > 0) {
        ctx.textAlign = "center";
        write(`+${lens.hidden} more evidence: see the panel`, centre.x, height - 40, `11px ${SANS}`, art.label[7], open);
      }
      ctx.textAlign = "left";
    }

    function drawCaptions() {
      if (options.captions === false) return;
      ctx.textAlign = "left";
      const font = `10px ${MONO}`;
      const colour = art.label[2];
      const top = options.captionTop ?? 22;
      if ("letterSpacing" in ctx) ctx.letterSpacing = "1.5px";
      write("E / BRAIN", 18, top, font, colour, 0.9);
      write("SPATIAL MEMORY SYSTEM", 18, top + 14, font, colour, 0.7);
      const tops = clusters.filter((c) => !c.parentId).length;
      const words = `${count(nodes.length)} ${nodes.length === 1 ? "RECORD" : "RECORDS"} / ${tops} `
        + `${tops === 1 ? "CLUSTER" : "CLUSTERS"} · ${Math.round(camera.zoom * 100)}%`;
      write(words, 18, height - 16, font, colour, 0.85);
      if (width > 620) {
        ctx.textAlign = "right";
        write("DRAG TO ROTATE · SCROLL TO ZOOM", width - 18, height - 16, font, colour, 0.6);
        ctx.textAlign = "left";
      }
      if ("letterSpacing" in ctx) ctx.letterSpacing = "0px";
    }

    function draw(now) {
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.globalAlpha = 1;
      ctx.fillStyle = BACKGROUND;
      ctx.fillRect(0, 0, width, height);
      if (!width || !height) return;
      measure();
      drawLines(now);
      drawBodies(now);
      drawNames();
      drawLens();
      drawCaptions();
    }

    function tick(now) {
      frame = 0;
      if (destroyed) return;
      try {
        const busy = advance(now);
        draw(now);
        if (busy) invalidate();
        else last = 0;
      } catch (error) {
        destroyed = true;
        emit("error", error);
      }
    }

    function invalidate() {
      if (!frame && !destroyed) frame = requestAnimationFrame(tick);
    }

    // -------------------------------------------------------------- picking and input
    function pick(x, y) {
      let best = null;
      let distance = Infinity;
      if (lens) {
        for (const s of [lens.chosen, ...lens.satellites]) {
          const d = Math.hypot(s.x - x, s.y - y);
          if (d <= 16 && d < distance) {
            best = { type: "node", item: s.node, satellite: true };
            distance = d;
          }
        }
        return best;
      }
      for (const c of clusters) {
        if (!c.shown || (c.parentId && camera.zoom < 1.6) || clusterFocus(c) < 0.5) continue;
        const d = Math.hypot(c.sx - x, c.sy - y);
        if (d <= Math.max(8, c.sr) && d < distance) {
          best = { type: "cluster", item: c };
          distance = d;
        }
      }
      if (best) return best;
      for (const n of nodes) {
        if (!n.shown || focusFactor(n.id) < 0.9) continue;
        const d = Math.hypot(n.sx - x, n.sy - y);
        if (d <= Math.max(8, n.sr) && d < distance) {
          best = { type: "node", item: n };
          distance = d;
        }
      }
      return best;
    }

    function describe(hit) {
      if (!hit) return null;
      const item = hit.item;
      return { type: hit.type, id: item.id, level, topId: item.top?.id ?? null,
        clusterId: hit.type === "node" ? item.clusterId : item.id, parentId: item.parentId ?? null,
        kind: item.kind ?? null, satellite: Boolean(hit.satellite) };
    }

    function setHover(hit) {
      if (hit?.item === hovered?.item) return;
      hovered = hit;
      if (hit && (hit.type === "cluster" ? !hit.item.parentId || level === 1 : level === 1) && hit.item.top) {
        lit = hit.item.top.id;
      }
      canvas.style.cursor = hit ? "pointer" : "grab";
      emit("hover", describe(hit));
      invalidate();
    }

    const local = (event) => {
      const box = canvas.getBoundingClientRect();
      return { x: event.clientX - box.left, y: event.clientY - box.top };
    };

    function onDown(event) {
      const point = local(event);
      pointers.set(event.pointerId, point);
      canvas.setPointerCapture?.(event.pointerId);
      canvas.focus?.({ preventScroll: true });
      velocity.yaw = 0;
      velocity.pitch = 0;
      fly = null;
      anchor = null;
      zoomTarget = camera.zoom;
      if (pointers.size === 1) {
        drag = { x: point.x, y: point.y, startX: point.x, startY: point.y, at: performance.now(), moved: false,
          pan: event.button === 2 || event.shiftKey, button: event.button };
      } else drag = null;
      invalidate();
    }

    function onMove(event) {
      const point = local(event);
      if (!pointers.has(event.pointerId)) {
        if (loaded) setHover(pick(point.x, point.y));
        return;
      }
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        const old = Math.hypot(a.x - b.x, a.y - b.y);
        pointers.set(event.pointerId, point);
        const [c, d] = [...pointers.values()];
        const next = Math.hypot(c.x - d.x, c.y - d.y);
        if (old > 8 && next > 8) zoomTo(zoomTarget * (next / old), anchorAt((c.x + d.x) / 2, (c.y + d.y) / 2));
        return;
      }
      pointers.set(event.pointerId, point);
      if (!drag) return;
      const dx = point.x - drag.x;
      const dy = point.y - drag.y;
      if (!drag.moved && Math.hypot(point.x - drag.startX, point.y - drag.startY) < 4) return;
      drag.moved = true;
      const now = performance.now();
      const elapsed = Math.max(8, now - drag.at);
      drag.x = point.x;
      drag.y = point.y;
      drag.at = now;
      canvas.style.cursor = "grabbing";
      if (drag.pan) {
        const axes = screenAxes();
        camera.target = camera.target.map((v, i) => v - axes.right[i] * dx - axes.down[i] * dy);
        camera.panned = true;
      } else {
        const yaw = -dx * ROTATE_PER_PIXEL;
        const pitch = dy * ROTATE_PER_PIXEL;
        camera.yaw += yaw;
        camera.pitch = clamp(camera.pitch + pitch, -PITCH_LIMIT, PITCH_LIMIT);
        velocity.yaw = clamp(lerp(velocity.yaw, (yaw * 16) / elapsed, 0.6), -0.06, 0.06);
        velocity.pitch = clamp(lerp(velocity.pitch, (pitch * 16) / elapsed, 0.6), -0.06, 0.06);
      }
      invalidate();
    }

    function onUp(event) {
      if (!pointers.has(event.pointerId)) return;
      pointers.delete(event.pointerId);
      const done = drag;
      drag = null;
      canvas.style.cursor = "grab";
      if (done && performance.now() - done.at > 90) {
        velocity.yaw = 0;
        velocity.pitch = 0;
      }
      if (reduced || done?.pan) {
        velocity.yaw = 0;
        velocity.pitch = 0;
      }
      if (done && !done.moved && done.button === 0 && event.type === "pointerup") {
        const point = local(event);
        const hit = pick(point.x, point.y);
        if (hit) emit("click", describe(hit));
        else {
          lit = null;
          emit("background", null);
        }
      }
      invalidate();
    }

    function onLeave() {
      if (!pointers.size) setHover(null);
    }

    function onWheel(event) {
      event.preventDefault();
      const point = local(event);
      const delta = event.deltaMode === 1 ? event.deltaY * 16 : event.deltaY;
      const next = zoomTarget * Math.exp(-delta * 0.0015 * (event.ctrlKey ? 4 : 1));
      camera.panned = false;
      zoomTo(next, delta < 0 ? anchorAt(point.x, point.y) : null);
    }

    const block = (event) => event.preventDefault();
    const listeners = [["pointerdown", onDown], ["pointermove", onMove], ["pointerup", onUp],
      ["pointercancel", onUp], ["pointerleave", onLeave], ["contextmenu", block]];
    listeners.forEach(([type, handler]) => canvas.addEventListener(type, handler));
    canvas.addEventListener("wheel", onWheel, { passive: false });
    canvas.style.touchAction = "none";
    canvas.style.cursor = "grab";

    function resize(nextWidth, nextHeight) {
      width = Math.max(1, Math.floor(nextWidth));
      height = Math.max(1, Math.floor(nextHeight));
      ratio = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      if (loaded) {
        draw(performance.now()); // setting the size clears the canvas
        invalidate();
      }
    }

    // -------------------------------------------------------------- queries
    const worldPosition = (id) => {
      const item = nodeById.get(id) ?? clusterById.get(id);
      return item ? item.pos.slice() : null;
    };

    function screenPosition(id) {
      if (lens) {
        const s = [lens.chosen, ...lens.satellites].find((entry) => entry.node.id === id);
        if (s) return { x: s.x, y: s.y, r: 12 };
      }
      const item = nodeById.get(id) ?? clusterById.get(id);
      if (!item) return null;
      const point = {};
      project(item.pos, point);
      return point.shown ? { x: point.sx, y: point.sy, r: item.sr } : null;
    }

    function alphaOf(id) {
      const n = nodeById.get(id);
      if (n && lens) {
        return [lens.chosen, ...lens.satellites].some((s) => s.node === n) ? 1 : veil();
      }
      if (n) return focus && !focus.has(id) ? focusFactor(id) : focus ? 1 : lightOf(n);
      const c = clusterById.get(id);
      return c ? c.top.light * clusterFocus(c) : null;
    }

    resize(options.width ?? canvas.clientWidth ?? 640, options.height ?? canvas.clientHeight ?? 640);

    return {
      setGraph, setHighlight, setFocus, setLens, setInset, setNotes, light, flyTo, zoomTo: (z) => zoomTo(z), reset, fit, setAutoRotate,
      resize, worldPosition, screenPosition, alphaOf, snapshot, restore, where,
      zoomTargetValue: () => zoomTarget,
      autoRotateOn: () => autoRotate,
      positions: () => new Map(nodes.map((n) => [n.id, { c: n.clusterId, p: n.pos.slice() }])),
      on: (name, handler) => { handlers[name] = handler; },
      destroy() {
        destroyed = true;
        cancelAnimationFrame(frame);
        listeners.forEach(([type, handler]) => canvas.removeEventListener(type, handler));
        canvas.removeEventListener("wheel", onWheel);
      },
    };
  }

  return { create, hash, direction, layout };
})();
