import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router";
import { RequestError, RequestPending } from "../../components/RequestState";
import PageHeader from "../../components/PageHeader";
import { PAGE_HELP } from "../../content/page-help";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { fmtTime, statusLabel } from "../../lib/format";
import MeshCanvas from "./MeshCanvas";
import { BAD_SEARCH_TEXT, CHANGED_TEXT, detailData, detailMessage, findData, findMessage,
  GONE_TEXT, remember, SEARCH_UNAVAILABLE_TEXT, type Found } from "./panels";
import { detailView, findView, inAppQuery, offeredLinks, parseMeshEvent, viewModel } from "./view-model";

type Ask = Schema<"AskRequest">;
type Graph = Schema<"GraphPayload">;
type Find = { seq: number; request?: Ask; message: string }
  | { seq: number; request: Ask; found: Found; revision?: number };

function pins(ids: string[]) {
  return [...new Set(ids)].slice(0, 10);
}

async function fetchGraph(pin: string[], signal: AbortSignal) {
  return responseData(await api.GET("/api/v1/graph", {
    signal, params: { query: { grouping: "source", include_evidence: true, limit: 1000, pin } },
  }));
}

function MemoryList({ graph }: { graph: Graph }) {
  const [selected, setSelected] = useState("");
  const list = graph.nodes.filter((node) => node.kind === "MEMORY" && node.memory_id);
  const memory = list.find((node) => node.memory_id === selected);
  const label = (node: typeof list[number]) => node.subject ? `${node.subject} · ${node.label}` : node.label;
  if (!list.length) return null;
  return <details className="card">
    <summary>Open a record without the canvas</summary>
    <div className="field-row"><label>Memory<select value={memory?.memory_id ?? ""} onChange={(event) => setSelected(event.target.value)}>
      <option value="">Choose a memory</option>
      {list.map((node) => <option value={node.memory_id ?? ""} key={node.id}>{label(node).trim().replace(/\s+/g, " ").slice(0, 80) || "(no label)"}</option>)}
    </select></label></div>
    {memory && <>
      {memory.status && <p>{statusLabel(memory.status, memory.stale)}</p>}
      <p>{label(memory)}</p><Link to={`/records/memory/${memory.memory_id}`}>Open record and evidence</Link>
    </>}
  </details>;
}

export default function MeshPage() {
  const navigate = useNavigate();
  const findSeq = useRef(0);
  const openSeq = useRef(0);
  const [find, setFind] = useState<Find>();
  const [opened, setOpened] = useState<{ id: string; seq: number }>();
  const [badLink, setBadLink] = useState(false);
  const [asking, setAsking] = useState(false);
  const found = find && "found" in find ? find.found : undefined;
  const pinned = pins([...(opened ? [opened.id] : []), ...(found?.answerIds ?? [])]);
  const graphQuery = useQuery({
    queryKey: ["graph", "mesh", opened?.seq, found ? find?.seq : undefined, pinned],
    placeholderData: keepPreviousData,
    queryFn: ({ signal }) => fetchGraph(pinned, signal),
  });
  const base = graphQuery.isSuccess ? graphQuery.data : undefined;
  const baseRevision = graphQuery.isPlaceholderData ? undefined : base?.revision;
  const snapshot = useQuery({
    queryKey: ["snapshot", found?.snapshotId], enabled: !!found,
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/evidence/{snapshot_id}", {
      signal, params: { path: { snapshot_id: found!.snapshotId } },
    })),
  });
  const detail = useQuery({
    queryKey: ["memories", "detail", opened?.id], enabled: !!opened,
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories/{memory_id}", {
      signal, params: { path: { memory_id: opened!.id } },
    })),
  });
  const related = detail.isSuccess ? detail.data.relations.map((relation) => relation.memory_id) : [];
  const shown = new Set(base?.nodes.filter((node) => node.kind === "MEMORY").map((node) => node.memory_id));
  const needsRelated = !!base?.truncated && related.some((id) => !shown.has(id));
  const relatedPins = pins([...pinned, ...related]);
  const extra = useQuery({
    queryKey: ["graph", "related", baseRevision, relatedPins], enabled: needsRelated && baseRevision !== undefined,
    queryFn: ({ signal }) => fetchGraph(relatedPins, signal),
  });
  const graph = extra.isSuccess && extra.data.revision === baseRevision ? extra.data : base;
  const view = graph ? viewModel(graph) : undefined;
  const expectedRevision = find && "revision" in find ? find.revision : undefined;
  const revisionChanged = baseRevision !== undefined && expectedRevision !== undefined && baseRevision !== expectedRevision;

  useEffect(() => {
    if (baseRevision === undefined) return;
    setFind((current) => {
      if (!current || !("found" in current)) return current;
      if (current.revision === undefined) return { ...current, revision: baseRevision };
      if (current.revision !== baseRevision) return { seq: ++findSeq.current, request: current.request, message: CHANGED_TEXT };
      return current;
    });
  }, [baseRevision, found]);

  useEffect(() => {
    if (!found || !find || (!snapshot.isError && !snapshot.data?.unavailable)) return;
    const gone = snapshot.data?.unavailable || snapshot.error instanceof ApiFailure && snapshot.error.status === 404;
    setFind({ seq: ++findSeq.current, request: find.request, message: gone ? GONE_TEXT : SEARCH_UNAVAILABLE_TEXT });
  }, [find, found, snapshot.isError, snapshot.error, snapshot.data?.unavailable]);

  useEffect(() => () => { findSeq.current++; }, []);

  async function ask(request: Ask) {
    const seq = ++findSeq.current;
    setAsking(true);
    setFind(undefined);
    try {
      const result = responseData(await api.POST("/api/v1/ask", { body: request }));
      if (seq !== findSeq.current) return;
      const remembered = remember(request, result);
      setFind(remembered ? { seq, request, found: remembered } : { seq, request, message: SEARCH_UNAVAILABLE_TEXT });
    } catch {
      if (seq === findSeq.current) setFind({ seq, request, message: SEARCH_UNAVAILABLE_TEXT });
    } finally {
      if (seq === findSeq.current) setAsking(false);
    }
  }

  const panel = find && "message" in find ? findMessage(find.seq, find.message, find.request)
    : revisionChanged && find ? findMessage(find.seq, CHANGED_TEXT, find.request)
      : find && found && snapshot.isSuccess && graph && (baseRevision !== undefined || expectedRevision === graph.revision)
        ? findData(find.seq, found, snapshot.data, graph) : undefined;
  const recordMissing = detail.error instanceof ApiFailure && detail.error.status === 404;
  const record = opened ? detail.isSuccess ? detailData(opened.seq, detail.data)
    : recordMissing ? detailMessage(opened.seq, opened.id) : undefined : undefined;
  const hardenedFind = panel ? findView(panel) : undefined;
  const hardenedDetail = record ? detailView(record) : undefined;

  function onEvent(name: string, value: unknown) {
    if (name === "navigate" && view) {
      const target = inAppQuery(value, view, offeredLinks(hardenedFind, hardenedDetail));
      if (target) void navigate(`/records/${target.kind}/${target.id}`);
      else setBadLink(true);
      return;
    }
    const event = parseMeshEvent(name, value);
    if (event?.kind === "find") void ask(event.value);
    else if (event?.kind === "open") setOpened({ id: event.value, seq: ++openSeq.current });
    else if (event?.kind === "close" && event.value === "detail") setOpened(undefined);
    else if (event?.kind === "close" || (event?.kind === "invalid" && event.value === "find")) {
      const seq = ++findSeq.current;
      setAsking(false);
      setFind(event.kind === "invalid" ? { seq, message: BAD_SEARCH_TEXT } : undefined);
    }
  }

  function refresh() {
    void graphQuery.refetch();
    if (found) void snapshot.refetch();
    if (opened) void detail.refetch();
    if (needsRelated) void extra.refetch();
  }

  const count = graph?.nodes.filter((node) => node.kind === "MEMORY").length ?? 0;
  return <div className="stack page-stack">
    <PageHeader title="Memory Mesh" badge="Read-only" help={PAGE_HELP.mesh} />
    {graphQuery.isPending && <RequestPending label="Loading the graph" />}
    {graphQuery.isError && <RequestError error={graphQuery.error} retry={refresh} />}
    {graph && view && !graph.nodes.length && <div>
      <p>Nothing is stored yet, so there is no mesh to draw.</p><Link to="/connect">Connect your coding agent</Link>
    </div>}
    {graph && view && !!graph.nodes.length && <>
      {graph.synthetic && <p className="notice"><strong>Synthetic demonstration data.</strong></p>}
      {graph.truncated && <p className="notice">Showing {count} of {count + (graph.omitted_memories ?? 0)} memories: <strong>not everything is shown.</strong></p>}
      <p className="muted">Knowledge revision {graph.revision} · generated {fmtTime(graph.generated_at)}</p>
      {asking && <RequestPending label="Searching your memory" />}
      {badLink && <p className="notice notice-error" role="alert">That link does not name a record that can be opened here.</p>}
      {detail.isError && !recordMissing && <RequestError error={detail.error} retry={() => void detail.refetch()} />}
      <MeshCanvas graph={JSON.stringify(view)} find={hardenedFind ? JSON.stringify(hardenedFind) : null}
        detail={hardenedDetail ? JSON.stringify(hardenedDetail) : null} onEvent={onEvent} />
      <MemoryList graph={graph} />
    </>}
    <button onClick={refresh}>Refresh</button>
  </div>;
}
