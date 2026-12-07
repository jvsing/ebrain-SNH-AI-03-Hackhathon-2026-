import { useQuery } from "@tanstack/react-query";
import { type ReactNode, useRef, useState } from "react";
import { Link } from "react-router";
import CodeBlock from "../../components/CodeBlock";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import { awaited, cardState, cursorLink, remoteOffered, TOOLS, type Connection, type Tool } from "./connect-state";
import Connections from "./Connections";
import ToolIcon from "./ToolIcon";
import Troubleshooting from "./Troubleshooting";

const WAIT_MS = 3 * 60_000;

const BADGES = { working: "Working", connected: "Connected", reconnect: "Reconnect", disconnected: "" };

export function ToolCards({ tools, items = [], selected, choose }: {
  tools: Tool[]; items?: Connection[]; selected?: string; choose: (id: string) => void;
}) {
  return <div className="tool-cards" role="group" aria-label="Which tool do you use?">
    {tools.map((tool) => {
      const state = tool.label ? cardState(items, tool) : undefined;
      return <button key={tool.id} type="button" className="tool-card"
        aria-pressed={tool.soon ? undefined : selected === tool.id} aria-disabled={tool.soon || undefined}
        onClick={() => { if (!tool.soon) choose(tool.id); }}>
        <ToolIcon id={tool.id} />
        <strong>{tool.name}</strong>
        <span className="muted">{tool.kind}</span>
        {state && <span className={`tool-badge tool-badge-${state}`}>{BADGES[state]}</span>}
      </button>;
    })}
  </div>;
}

export default function Universal({ url, verified, login, local }: {
  url: string; verified: string[]; login?: string; local: ReactNode;
}) {
  const [selected, setSelected] = useState<string>();
  const [since, setSince] = useState(0);
  const before = useRef<Set<string>>(new Set());
  const connections = useQuery({
    queryKey: ["connections"],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/connections", {
      signal, headers: { "X-EBrain-Background": "1" },
    })),
    refetchInterval: () => selected && Date.now() - since < WAIT_MS ? 5000 : false,
  });
  const items = connections.data?.items ?? [];
  const tool = TOOLS.find((entry) => entry.id === selected);
  const found = tool ? awaited(items, tool, before.current) : undefined;

  function choose(id: string) {
    before.current = new Set(items.map((item) => item.id));
    setSelected(id);
    setSince(Date.now());
    void connections.refetch();
  }

  const offered = tool && remoteOffered(tool, verified);
  return <>
    <section className="stack" aria-labelledby="choose-heading">
      <h2 id="choose-heading">Which tool do you use?</h2>
      <ToolCards tools={TOOLS} items={items} selected={selected} choose={choose} />
      {!tool && <p className="muted">Pick one to see its steps. Connecting creates no memory by itself.</p>}
    </section>
    {tool && offered && <section className="card step" aria-labelledby="how-heading">
      <h2 id="how-heading">Connect {tool.id === "other" ? "your tool" : tool.name}</h2>
      {tool.id === "other" ? <p className="muted">Not verified with your tool. It works only if the tool supports remote MCP with OAuth.</p>
        : !verified.includes(tool.id) && <p className="muted">Not tested with E-BRAIN yet. If a step looks different in your tool, tell the owner.</p>}
      <CodeBlock text={url} label="connection address" />
      <ol>{tool.steps.map((step) => <li key={step}>{step}</li>)}</ol>
      {tool.command && <CodeBlock text={tool.command.replaceAll("{url}", url)} label={`${tool.name} command`} />}
      {tool.id === "cursor" && verified.includes("cursor-link") &&
        <p><a className="button" href={cursorLink(url)}>Add to Cursor</a></p>}
      <div role="status">
        {!found && <p>Waiting for {tool.id === "other" ? "your tool" : tool.name}. The free server can take up to a minute to wake up.</p>}
        {found?.state === "connected" && <>
          <p><strong>Connected.</strong> Nothing is saved yet. Now say this in {found.label}:</p>
          <CodeBlock text={`Save this in E-BRAIN: I connected ${found.label} today.`} label="test sentence" />
        </>}
        {found?.state === "working" && <p><strong>Working.</strong> {found.label} saved to your memory.{" "}
          <Link to="/activity/sessions">See what it saved</Link></p>}
        {found?.state === "reconnect" && <p>This connection ended. Add the address in {found.label} again, or sign in there again.</p>}
      </div>
    </section>}
    {tool?.local && <>
      <h2>Set up {tool.name} on this computer</h2>
      <p className="muted">This is the tested way for {tool.name}. It also offers automatic capture and restoring old sessions.</p>
      {local}
    </>}
    {connections.isPending && <RequestPending label="Loading connected tools" />}
    {connections.isError && <RequestError error={connections.error} retry={() => void connections.refetch()} />}
    {connections.isSuccess && <Connections items={items}
      reconnect={(label) => choose(TOOLS.find((entry) => entry.label === label)?.id ?? "other")} />}
    <p className="muted">For your safety, a browser-approved connection ends when this free server sleeps or restarts,
      when you sign out, after 24 hours without using this website, or 7 days after you signed in. Your tool then asks
      you to sign in and press Allow again. Nothing in your memory is lost.</p>
    <Troubleshooting login={login} />
    <p className="muted">E-BRAIN is running on free hosting. To keep it fair for everyone, each account can store about 1,000
      memories (about 5 MB of notes). This is a limit of our current free plan, not of the product.</p>
  </>;
}
