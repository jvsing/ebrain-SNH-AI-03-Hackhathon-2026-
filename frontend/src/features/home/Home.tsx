import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { Link } from "react-router";
import CodeBlock from "../../components/CodeBlock";
import Decisions from "../../components/Decisions";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { CONFIDENCE_LABELS, fmtTime, statusLabel, words } from "../../lib/format";

const ART_POINTS = [[18, 22], [60, 12], [122, 18], [146, 54], [124, 92], [60, 100], [16, 78]];
const LOCKED = [
  {
    name: "Add Memory",
    guidance: <>Today you add memory by asking a connected agent. It uses the E-BRAIN <code>submit</code> tool.</>,
    prompt: "Save this to E-BRAIN with the submit tool, for the project <project-name>: we decided <decision> because <reason>. Quote my words as the evidence.",
  },
  {
    name: "Ask Memory",
    guidance: <>Today you ask through a connected agent. It uses <code>ask</code> or <code>get_context</code>, then <code>get_evidence</code> for the quotes.</>,
    prompt: "Using E-BRAIN, what do we know about <topic> in the project <project-name>? Use ask or get_context, then get_evidence to show the supporting quotes and the evidence link.",
  },
];

function KnowledgeMap() {
  return <section className="knowledge" aria-labelledby="knowledge-heading">
    <div>
      <p className="eyebrow">Knowledge Map</p>
      <h2 id="knowledge-heading">Explore your memory.</h2>
      <p>Discover connections and trace evidence.</p>
      <Link to="/mesh">Open Memory Mesh →</Link>
    </div>
    <svg width="160" height="110" viewBox="0 0 160 110" aria-hidden="true" focusable="false">
      <g stroke="currentColor" opacity="0.5">
        {ART_POINTS.map(([x, y]) => <line key={x} x1="80" y1="55" x2={x} y2={y} />)}
        <line x1="18" y1="22" x2="60" y2="12" />
        <line x1="122" y1="18" x2="146" y2="54" />
      </g>
      <g fill="currentColor">
        <circle cx="80" cy="55" r="7" />
        {ART_POINTS.map(([x, y]) => <circle key={x} cx={x} cy={y} r="5" />)}
      </g>
    </svg>
  </section>;
}

function Demo() {
  const [consent, setConsent] = useState(false);
  const sending = useRef(false);
  const queryClient = useQueryClient();
  const demo = useMutation({
    mutationFn: async () => responseData(await api.POST("/api/v1/demo/load")),
    onSuccess: () => Promise.all(["memories", "sessions", "conflicts", "agent-status"].map(
      (key) => queryClient.invalidateQueries({ queryKey: [key] }),
    )),
    onSettled: () => { sending.current = false; setConsent(false); },
  });
  return <div className="card">
    <h3>See it working with synthetic data</h3>
    <p>Invented, clearly labelled records are submitted through the normal pipeline into your own private workspace.
      They are stored like any others and can be forgotten later.</p>
    <p><label><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
      {" "}I understand this data is synthetic</label></p>
    <button disabled={!consent || demo.isPending} onClick={() => {
      if (consent && !sending.current) { sending.current = true; demo.mutate(); }
    }}>Load demonstration data</button>
    {demo.isPending && <RequestPending label="Submitting the demonstration data" />}
    {demo.isError && <RequestError error={demo.error} message={
      demo.error instanceof ApiFailure && demo.error.status < 500
        ? "The demonstration submission was refused."
        : "The demonstration outcome is unknown. Refresh Home to see what was stored."
    } />}
    {demo.data && <div>
      <p role="status">The server processed the <strong>synthetic</strong> dataset.</p>
      <p>Sessions submitted: {demo.data.sessions_submitted}</p>
      <Decisions items={demo.data.decisions} links />
    </div>}
  </div>;
}

function WorkspaceTools({ me, demo }: { me: Schema<"Me">; demo: boolean }) {
  const [open, setOpen] = useState(false);
  const ready = useQuery({
    queryKey: ["ready"], enabled: open,
    queryFn: async ({ signal }) => {
      const response = await api.GET("/api/ready", { signal });
      if (response.response.status === 503 && response.error && "sign_in" in response.error) return response.error;
      return responseData(response);
    },
  });
  return <details className="card" onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>Workspace tools</summary>
    {demo && <Demo />}
    <p>Account ID: {me.user_id}<br />Personal workspace ID: {me.workspace_id ?? "not created"}</p>
    {open && ready.isPending && <RequestPending label="Checking system status" />}
    {open && ready.isError && <RequestError error={ready.error} retry={() => void ready.refetch()} message="The API did not answer." />}
    {open && ready.data && <p>Sign-in: {ready.data.sign_in} · Database: {ready.data.database}</p>}
  </details>;
}

export default function Home({ me }: { me: Schema<"Me"> }) {
  const [memory, sessions, conflicts, agents] = useQueries({ queries: [
    {
      queryKey: ["memories", "home"],
      queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories", { signal, params: { query: { limit: 5 } } })),
    },
    {
      queryKey: ["sessions", "home"],
      queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/sessions", { signal, params: { query: { limit: 5 } } })),
    },
    { queryKey: ["conflicts", "home"], queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/conflicts", { signal })) },
    { queryKey: ["agent-status", "home"], queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/agents/status", { signal })) },
  ] });
  const reads = [memory, sessions, conflicts, agents];
  const error = reads.find((read) => read.isError);
  const ready = !error && memory.data && sessions.data && conflicts.data && agents.data;
  const dashboard = ready && agents.data?.items.some((item) => item.session_count > 0);

  return <div className="stack page-stack">
    <header><h1>Home</h1><p className="muted">Your personal memory workspace.</p></header>
    <KnowledgeMap />
    <div className="two-columns">
      {LOCKED.map(({ name, guidance, prompt }) => <section key={name} className="card">
        <h2>{name}</h2>
        <p className="muted">Coming soon on the website</p>
        <p>{guidance}</p>
        <CodeBlock text={prompt} label={`${name} prompt`} />
      </section>)}
    </div>
    {error && <section className="stack"><RequestError error={error.error} retry={() => {
      for (const read of reads.filter((item) => item.isError)) void read.refetch();
    }} /><Link to="/connect">Connect your coding agent →</Link></section>}
    {!error && !ready && <RequestPending label="Loading workspace" />}
    {ready && !dashboard && <section className="stack" aria-labelledby="get-started">
      <h2 id="get-started">Get started</h2>
      <p>Connect a coding agent, or load clearly labelled synthetic data to look around.</p>
      <Link className="button primary" to="/connect">Connect your agent</Link>
      <Demo />
    </section>}
    {dashboard && <>
      <section className="stack" aria-labelledby="recent-memories">
        <div className="row"><h2 id="recent-memories">Recent memories</h2><Link to="/activity/history">View all →</Link></div>
        {memory.data?.items.length === 0 && <p>No memories are listed. <Link to="/connect">Connect an agent</Link> to save knowledge.</p>}
        {memory.data?.items.slice(0, 5).map((item) => <div className="card row" key={item.memory_id}>
          <div><strong>{statusLabel(item.status, item.stale, false, item.in_effect)}</strong> · {CONFIDENCE_LABELS[item.confidence]}
            <div>{item.subject} · {item.predicate}: {item.value}</div></div>
          <Link to={`/records/memory/${item.memory_id}`}>Open record →</Link>
        </div>)}
      </section>
      <section className="stack" aria-labelledby="recent-sessions">
        <h2 id="recent-sessions">Recent sessions</h2>
        {sessions.data?.items.length === 0 && <p>No sessions are listed. <Link to="/connect">Connect an agent</Link> to start.</p>}
        {sessions.data?.items.slice(0, 5).map((item) => <div className="card row" key={item.session_id}>
          <span>{item.title || "(no title)"} · {words(item.agent_kind)} · project {item.project} · {fmtTime(item.submitted_at)}</span>
          <Link to={`/activity/sessions/${item.session_id}`}>Open source →</Link>
        </div>)}
      </section>
      <section aria-labelledby="attention">
        <h2 id="attention">Conflicts / Needs attention</h2>
        {conflicts.data?.items.length ? <p>Conflicts or held claims listed: {conflicts.data.items.length}
          {" · "}<Link to="/activity/conflicts">Review conflicts →</Link></p> : <p>No conflicts are listed.</p>}
      </section>
    </>}
    <WorkspaceTools me={me} demo={!!dashboard} />
  </div>;
}
