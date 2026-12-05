// Seeded synthetic GraphPayload for scripts/benchmark_mesh_component.py. None of it is anyone's memory.

const EBrainSynthetic = (() => {
  const TOPS = [
    { key: "shared", label: "Shared · synthetic", basis: "SHARED", weight: 1.1, collections: 6 },
    { key: "claude-code", label: "Claude Code · synthetic", basis: "SOURCE", weight: 1.35, collections: 6 },
    { key: "codex", label: "Codex · synthetic", basis: "SOURCE", weight: 1.2, collections: 6 },
    { key: "documents", label: "Documents · synthetic", basis: "SOURCE", weight: 1.05, collections: 5 },
    { key: "demo", label: "Sample 5 · synthetic", basis: "SOURCE", weight: 0.95, collections: 5 },
    { key: "demo:claude-code", label: "Sample 6 · synthetic", basis: "SOURCE", weight: 0.85, collections: 5 },
    { key: "demo:codex", label: "Sample 7 · synthetic", basis: "SOURCE", weight: 0.8, collections: 5 },
    { key: "demo:documents", label: "Sample 8 · synthetic", basis: "SOURCE", weight: 0.7, collections: 4 },
  ];
  const AREAS = ["atlas", "beacon", "cinder", "delta", "ember", "fjord", "grove", "harbor"];
  const SUBJECTS = ["billing service", "search index", "mobile app", "data pipeline", "auth gateway", "docs site",
    "build system", "queue worker", "admin console", "edge cache"];
  const FACTS = [
    ["database", ["PostgreSQL", "SQLite", "DynamoDB"]],
    ["language", ["Python", "TypeScript", "Go"]],
    ["deploy day", ["Tuesday", "Thursday", "Friday"]],
    ["retry limit", ["3", "5", "8"]],
    ["owner team", ["platform", "growth", "core"]],
    ["log format", ["JSON", "plain text"]],
    ["timeout", ["10 s", "30 s", "60 s"]],
  ];
  const STATUSES = [["ACCEPTED", 0.74], ["NEEDS_REVIEW", 0.09], ["PROPOSAL", 0.07], ["HISTORICAL", 0.07],
    ["REJECTED", 0.015], ["QUARANTINED", 0.015]];

  function random(seed) {
    let state = seed >>> 0;
    return () => {
      state = (state + 0x6d2b79f5) >>> 0;
      let x = state;
      x = Math.imul(x ^ (x >>> 15), x | 1);
      x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }

  function generate(total = 1168, seed = 41) {
    const next = random(seed);
    const pick = (list) => list[Math.floor(next() * list.length)];
    const clusters = [];
    const nodes = [];
    const edges = [];
    const weights = TOPS.reduce((sum, t) => sum + t.weight, 0);
    let remaining = total;

    TOPS.forEach((top, topIndex) => {
      const topId = `source:${top.key}`;
      const share = topIndex === TOPS.length - 1 ? remaining : Math.round((total * top.weight) / weights);
      remaining -= share;
      const parts = [];
      for (let i = 0; i < top.collections; i += 1) {
        const area = AREAS[(topIndex + i) % AREAS.length];
        const id = `${topId}|project:${area}`;
        parts.push({ id, area, memories: [], sessions: [], size: 0 });
      }
      for (let i = 0; i < share; i += 1) {
        const part = parts[Math.floor(next() ** 1.25 * parts.length)];
        const roll = next();
        const serial = nodes.length;
        part.size += 1;
        if (part.sessions.length === 0 || roll > 0.9) {
          const node = { id: `session:syn-${serial}`, kind: "SESSION", label: `Synthetic session ${serial}`,
            cluster_id: part.id, sources: [topId] };
          part.sessions.push(node);
          nodes.push(node);
        } else if (part.memories.length === 0 || roll < 0.42) {
          let status = "ACCEPTED";
          let dice = next();
          for (const [name, weight] of STATUSES) {
            if (dice < weight) {
              status = name;
              break;
            }
            dice -= weight;
          }
          const [predicate, values] = pick(FACTS);
          const node = { id: `memory:syn-${serial}`, kind: "MEMORY", label: `${predicate}: ${pick(values)}`,
            subject: pick(SUBJECTS), status, project: part.area, cluster_id: part.id, synthetic: true,
            sources: top.key === "shared" ? sharedSources() : [topId] };
          part.memories.push(node);
          nodes.push(node);
        } else {
          const node = { id: `evidence:syn-${serial}`, kind: "EVIDENCE", label: `Synthetic note ${serial}`,
            cluster_id: part.id, sources: [topId] };
          nodes.push(node);
          const memory = pick(part.memories);
          const session = pick(part.sessions);
          edges.push({ id: `SUPPORTED_BY:${serial}`, source: memory.id, target: node.id, kind: "SUPPORTED_BY",
            grouping: false, evidence_ids: [node.id] });
          edges.push({ id: `FROM_SESSION:${serial}`, source: node.id, target: session.id, kind: "FROM_SESSION",
            grouping: true, evidence_ids: [] });
        }
      }
      clusters.push({ id: topId, label: top.label, basis: top.basis, size: share });
      parts.filter((p) => p.size).forEach((p) => clusters.push({ id: p.id, label: `${p.area} (synthetic)`,
        basis: "COLLECTION", parent_id: topId, size: p.size }));
    });

    function sharedSources() {
      const first = 1 + Math.floor(next() * (TOPS.length - 1));
      const second = 1 + ((first + Math.floor(next() * (TOPS.length - 2))) % (TOPS.length - 1));
      return [`source:${TOPS[first].key}`, `source:${TOPS[second].key}`];
    }

    // About sixty stored-looking relations: two thirds inside a cluster, one third between clusters.
    const memories = nodes.filter((n) => n.kind === "MEMORY");
    const topOf = (n) => n.cluster_id.split("|")[0];
    const wanted = Math.min(60, Math.floor(memories.length / 4));
    const used = new Set();
    let guard = 0;
    while (used.size < wanted && guard < 20000) {
      guard += 1;
      const from = pick(memories);
      const inside = used.size % 3 !== 0;
      const to = pick(inside ? memories.filter((m) => m.cluster_id === from.cluster_id) : memories);
      if (from === to || (!inside && (topOf(from) === topOf(to) || topOf(from) === "source:shared"))) continue;
      const key = `${from.id}>${to.id}`;
      if (used.has(key)) continue;
      used.add(key);
      let kind = inside ? pick(["SUPERSEDES", "REFINES", "CONTRADICTS"]) : "DEPENDS_ON";
      // Disputes only in two clusters, so the opening view stays quiet.
      if (kind === "CONTRADICTS" && !["source:shared", "source:claude-code"].includes(topOf(from))) kind = "REFINES";
      if (kind === "SUPERSEDES") to.status = "HISTORICAL";
      if (kind === "CONTRADICTS") {
        from.status = "DISPUTED";
        to.status = "DISPUTED";
      }
      edges.push({ id: `${kind}:${key}`, source: from.id, target: to.id, kind, grouping: false,
        evidence_ids: ["synthetic"] });
    }

    return { revision: 1, nodes, edges, clusters, truncated: false, synthetic: true };
  }

  // One memory gains a second source and therefore belongs to Shared.
  function secondSource(view, step = 0) {
    const candidates = view.nodes.filter((n) => n.kind === "MEMORY" && n.status === "ACCEPTED"
      && n.cluster_id.startsWith("source:claude-code|"));
    if (!candidates.length) return null;
    const chosen = candidates[(step * 7) % candidates.length];
    const target = view.clusters.find((c) => c.id.startsWith("source:shared|"));
    const nodes = view.nodes.map((n) => (n.id === chosen.id
      ? { ...n, cluster_id: target.id, sources: ["source:claude-code", "source:codex"] } : n));
    const codex = view.clusters.find((c) => c.id.startsWith("source:codex|"));
    const evidence = { id: `evidence:syn-second-${step}`, kind: "EVIDENCE", label: `Synthetic second note ${step}`,
      cluster_id: codex.id, sources: ["source:codex"] };
    return {
      moved: chosen.id,
      view: { ...view, revision: view.revision + 1, nodes: [...nodes, evidence], edges: [...view.edges,
        { id: `SUPPORTED_BY:second-${step}`, source: chosen.id, target: evidence.id, kind: "SUPPORTED_BY",
          grouping: false, evidence_ids: [evidence.id] }] },
    };
  }

  return { generate, secondSource };
})();
