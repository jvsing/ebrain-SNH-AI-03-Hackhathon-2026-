import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { EvidenceCard, MemoryCard } from "../../components/RecordCards";
import { RequestError, RequestPending } from "../../components/RequestState";
import { useAddContext } from "../../lib/add-context";
import { api, responseData } from "../../lib/api/client";
import { fmtScope, STATUS_LABELS } from "../../lib/format";

export default function Conflicts() {
  const [project, setProject] = useState("");
  const { openAdd } = useAddContext();
  const filter = project.trim() || undefined;
  const query = useQuery({
    queryKey: ["conflicts", filter],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/conflicts", { signal, params: { query: { project: filter } } })),
  });
  return <div className="stack page-stack">
    <header><h1>Conflicts</h1><p className="muted">Disagreements are kept, not resolved · Read-only</p>
      <p>Nobody picks a winner here. A conflict changes only when new evidence is evaluated.</p></header>
    <div className="field-row">
      <label>Project label filter (optional)<input maxLength={200} value={project} onChange={(event) => setProject(event.target.value)} /></label>
      <button onClick={() => void query.refetch()}>Refresh</button>
    </div>
    {query.isPending && <RequestPending label="Loading conflicts" />}
    {query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {query.isSuccess && <>
      {!query.data.items.length && <p>No conflicts or held claims are listed.</p>}
      {query.data.items.map((item) => <section key={item.sides.map((side) => side.memory.memory_id).join("-")} className="card stack">
        <h2>{STATUS_LABELS[item.kind]}</h2>
        <p>{item.subject} · {item.predicate}<br />Scope: {fmtScope(item.scope)}</p>
        <div className={item.sides.length === 2 ? "two-columns" : "stack"}>
          {item.sides.map((side, index) => <section key={side.memory.memory_id}>
            <h3>Side {index + 1}</h3>
            <MemoryCard memory={side.memory} />
            <details>
              <summary>Evidence for this side</summary>
              {!side.evidence.length && <p>No evidence is available for this side.</p>}
              {side.evidence.map((evidence, number) => <EvidenceCard item={evidence} key={`${evidence.evidence_id}-${number}`} />)}
            </details>
          </section>)}
        </div>
        <button onClick={() => {
          const projects = new Set(item.sides.map((side) => side.memory.project));
          openAdd({
            project: projects.size === 1 ? [...projects][0] : "general",
            subject: item.subject, predicate: item.predicate,
            scope: Object.keys(item.scope).sort().map((key) => `${key}=${item.scope[key]}`).join("\n"),
          });
        }}>Add evidence about this</button>
      </section>)}
    </>}
  </div>;
}
