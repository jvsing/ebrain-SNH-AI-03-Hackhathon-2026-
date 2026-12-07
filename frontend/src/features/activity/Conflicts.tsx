import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router";
import PageHeader from "../../components/PageHeader";
import { RequestError, RequestPending } from "../../components/RequestState";
import { PAGE_HELP } from "../../content/page-help";
import { useAddContext } from "../../lib/add-context";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import ConflictCard, { KINDS, SolvedCard } from "./ConflictCard";

type Kind = Schema<"Conflict">["kind"];

export default function Conflicts() {
  const { kind: slug } = useParams();
  const { openAdd } = useAddContext();
  const query = useQuery({
    queryKey: ["conflicts"],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/conflicts", { signal })),
  });
  const items = query.data?.items ?? [];
  const resolved = query.data?.resolved ?? [];
  const kind = (Object.keys(KINDS) as Kind[]).find((name) => KINDS[name].slug === slug);

  const add = (item: Schema<"Conflict">) => {
    const projects = new Set(item.sides.map((side) => side.memory.project));
    openAdd({
      project: projects.size === 1 ? [...projects][0] : "general",
      subject: item.subject, predicate: item.predicate,
      scope: Object.keys(item.scope).sort().map((key) => `${key}=${item.scope[key]}`).join("\n"),
    });
  };

  return <div className="stack page-stack">
    <PageHeader title="Conflicts" help={PAGE_HELP.conflicts} />
    {query.isPending && <RequestPending label="Loading conflicts" />}
    {query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {query.isSuccess && !kind && <>
      <nav className="stack" aria-label="Kinds of conflict">
        {(Object.keys(KINDS) as Kind[]).map((name) => {
          const open = items.filter((item) => item.kind === name).length;
          return <Link className="card row conflict-row" to={`/activity/conflicts/${KINDS[name].slug}`} key={name}>
            <span><strong>{KINDS[name].label}</strong>
              {open > 0 && <sup className="count-badge">{open}<span className="visually-hidden"> to solve</span></sup>}
              <span className="muted"> {KINDS[name].meaning}</span></span>
            <span aria-hidden="true">→</span>
          </Link>;
        })}
      </nav>
      {!items.length && <p><strong>No conflicts or held claims are listed.</strong> There is nothing to decide.</p>}
    </>}
    {query.isSuccess && kind && <>
      <Link to="/activity/conflicts">← All conflicts</Link>
      <h2>{KINDS[kind].label}</h2>
      {!items.some((item) => item.kind === kind) && <p>Nothing to solve here.</p>}
      {items.filter((item) => item.kind === kind).map((item) => <ConflictCard
        key={item.sides.map((side) => side.memory.memory_id).join("-")} item={item} onAdd={() => add(item)} />)}
      {resolved.filter((item) => item.kind === kind).map((item) => <SolvedCard
        key={`${item.session_id}-${item.memory_id}`} item={item} />)}
    </>}
  </div>;
}
