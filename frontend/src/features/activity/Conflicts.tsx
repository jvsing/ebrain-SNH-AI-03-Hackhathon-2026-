import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import PageHeader from "../../components/PageHeader";
import { RequestError, RequestPending } from "../../components/RequestState";
import { PAGE_HELP } from "../../content/page-help";
import { useAddContext } from "../../lib/add-context";
import { api, responseData } from "../../lib/api/client";
import ConflictCard from "./ConflictCard";

export default function Conflicts() {
  const [project, setProject] = useState("");
  const { openAdd } = useAddContext();
  const filter = project.trim() || undefined;
  const query = useQuery({
    queryKey: ["conflicts", filter],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/conflicts", { signal, params: { query: { project: filter } } })),
  });
  const items = query.data?.items ?? [];
  const counts = { DISPUTED: 0, QUARANTINED: 0, NEEDS_REVIEW: 0 };
  for (const item of items) counts[item.kind] += 1;

  return <div className="stack page-stack">
    <PageHeader title="Conflicts" help={PAGE_HELP.conflicts} />
    <div className="stack">
      <div className="field-row conflict-filters">
        <label>Project label filter (optional)<input maxLength={200} value={project} onChange={(event) => setProject(event.target.value)} /></label>
        <button onClick={() => void query.refetch()}>Refresh</button>
      </div>
      {query.isPending && <RequestPending label="Loading conflicts" />}
      {query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
      {query.isSuccess && (items.length > 0
        ? <p className="muted" role="status">{counts.DISPUTED} disputed · {counts.QUARANTINED} held · {counts.NEEDS_REVIEW} {counts.NEEDS_REVIEW === 1 ? "needs" : "need"} review</p>
        : <p><strong>No conflicts or held claims are listed.</strong> Nothing in this view is awaiting more evidence.</p>)}
    </div>
    {items.map((item) => <ConflictCard key={item.sides.map((side) => side.memory.memory_id).join("-")} item={item} onAdd={() => {
      const projects = new Set(item.sides.map((side) => side.memory.project));
      openAdd({
        project: projects.size === 1 ? [...projects][0] : "general",
        subject: item.subject, predicate: item.predicate,
        scope: Object.keys(item.scope).sort().map((key) => `${key}=${item.scope[key]}`).join("\n"),
      });
    }} />)}
  </div>;
}
