import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import oldSample from "../../docs/contracts/examples/mvp-graph.sample.json";
import groupedSample from "../../docs/contracts/examples/mesh-v2-graph.sample.json";
import MeshCanvas from "./features/mesh/MeshCanvas";
import { viewModel } from "./features/mesh/view-model";
import type { Schema } from "./lib/api/types";

type Graph = Schema<"GraphPayload">;
const memory = (number: number) => `memory:00000000-0000-0000-0000-000000000${number}`;
const M102 = memory(102), M103 = memory(103), M105 = memory(105), M107 = memory(107);
const HOSTILE = '</script><script>window.__pwned=1</script><img src=x onerror="window.__pwned=2">';
const query = new URLSearchParams(location.search);
const sample = (query.has("v1") ? oldSample : groupedSample) as Graph;

function Harness() {
  const [step, setStep] = useState(0);
  const [benchmark, setBenchmark] = useState<Graph>();
  useEffect(() => {
    if (query.has("benchmark")) void fetch("/benchmark-graph.json").then((result) => result.json()).then(setBenchmark);
  }, []);
  if (query.has("benchmark") && !benchmark) return <p>Loading the benchmark graph.</p>;
  const graph = structuredClone(benchmark ?? sample);
  const find = (id: string) => graph.nodes.find((node) => node.id === id)!;
  if (query.has("hostile")) {
    find(M103).label = HOSTILE;
    find(M102).open_path = "//evil.example/steal";
    graph.clusters.find((cluster) => cluster.id === "source:codex")!.label = HOSTILE;
  }
  if (step >= 1) graph.nodes.push({ ...find(M105), id: M107, label: "SYNTHETIC added: yes", status: "ACCEPTED" });
  if (step >= 2) {
    const moved = find(M102);
    moved.cluster_id = "source:shared|project:synthetic-shop";
    moved.sources = ["source:claude-code", "source:codex"];
  }
  if (step >= 3) {
    graph.nodes = graph.nodes.filter((node) => node.id !== M102);
    graph.edges = graph.edges.filter((edge) => ![edge.source, edge.target].includes(M102));
  }
  graph.revision += Math.min(step, 3);
  return <main style={{ maxWidth: "1280px", margin: "auto" }}>
    {!benchmark && <button onClick={() => setStep(step + 1)}>Next data</button>}
    <MeshCanvas graph={JSON.stringify(viewModel(graph))} height={benchmark ? 640 : 520} onEvent={() => {}} />
  </main>;
}

createRoot(document.getElementById("root")!).render(<StrictMode><Harness /></StrictMode>);
