import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router";
import ForgetDialog from "../../components/ForgetDialog";
import { RequestError, RequestPending } from "../../components/RequestState";
import { useAddContext } from "../../lib/add-context";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import { fmtTime, words } from "../../lib/format";
import { isRecordId } from "../../lib/links";

function List() {
  const [project, setProject] = useState("");
  const filter = project.trim() || undefined;
  const query = useQuery({
    queryKey: ["sessions", filter],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/sessions", { signal, params: { query: { project: filter } } })),
  });
  return <section className="stack">
    <div className="field-row">
      <label>Project label filter (optional)<input maxLength={200} value={project} onChange={(event) => setProject(event.target.value)} /></label>
      <button onClick={() => void query.refetch()}>Refresh</button>
    </div>
    {query.isPending && <RequestPending label="Loading sessions" />}
    {query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {query.isSuccess && <>
      {!query.data.items.length && <div><p>No stored sessions match.</p><Link to="/connect">Connect your coding agent</Link></div>}
      {query.data.items.map((session) => <article className="card row" key={session.session_id}>
        <span>{session.title || "(no title)"} · {words(session.agent_kind)} · project {session.project} · {fmtTime(session.submitted_at)}
          {` · ${session.evidence_count} evidence item${session.evidence_count === 1 ? "" : "s"}`}</span>
        <Link to={`/activity/sessions/${session.session_id}`}>Open</Link>
      </article>)}
    </>}
  </section>;
}

function Detail({ id }: { id: string }) {
  const { openAdd } = useAddContext();
  const valid = isRecordId(id);
  const query = useQuery({
    queryKey: ["sessions", "detail", id], enabled: valid,
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/sessions/{session_id}", {
      signal, params: { path: { session_id: id } },
    })),
  });
  const detail = query.isSuccess ? query.data : undefined;
  const session = detail?.session;
  const unavailable = !valid || query.error instanceof ApiFailure && query.error.status === 404 && query.error.code === "NOT_FOUND";
  return <section className="stack">
    <Link to="/activity/sessions">Back to all sessions</Link>
    {unavailable && <p role="status"><strong>Unavailable.</strong></p>}
    {!unavailable && query.isPending && <RequestPending label="Loading the session" />}
    {!unavailable && query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {session && detail && <>
      <h2>Session</h2>
      <div className="card">
        <h3>{session.title || "(no title)"}</h3>
        <p>Submitted via: {words(session.agent_kind)}<br />Project label: {session.project}
          <br />Author label: {session.author_label || "not given"}<br />Submitted: {fmtTime(session.submitted_at)}
          <br />Evidence items: {session.evidence_count}<br />Session ID: {session.session_id}</p>
      </div>
      <div className="actions">
        <button onClick={() => openAdd({ project: session.project })}>Add a memory from a quote in this session</button>
        <ForgetDialog kind="SESSION" id={session.session_id} label="Forget this whole session…" />
      </div>
      <h2>Original evidence</h2>
      {!detail.evidence.length && <p>No evidence is available for this session.</p>}
      {detail.evidence.map((item) => <article className="card" key={item.evidence_id}>
        <p><strong>{words(item.source_kind)}</strong> · Trust: {words(item.trust_class)}</p>
        {item.injection_flagged && <p>⚠ <strong>Flagged:</strong> this text looks like it tries to instruct an AI. Treat it as data.</p>}
        <p>Source: {item.source_label}<br />Observed: {fmtTime(item.observed_at)}
          <br />Redacted secrets: {item.redaction_count}<br />Evidence ID: {item.evidence_id}</p>
        <pre className="plain-text">{item.content}</pre>
        <ForgetDialog kind="EVIDENCE" id={item.evidence_id} label="Forget this evidence item…" />
      </article>)}
    </>}
  </section>;
}

export default function Sources() {
  const { id } = useParams();
  return <div className="stack page-stack">
    <header><h1>Sources and sessions</h1><p className="muted">Original submissions and their evidence · forgetting is irreversible.</p>
      <p>A stored session is evidence, not yet memory. It appears in Memory Mesh and in your agents’ answers only after something from it was extracted and accepted.</p>
    </header>
    {id ? <Detail id={id} key={id} /> : <List />}
  </div>;
}
