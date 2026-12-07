import { useState } from "react";

type Result = "" | "checking" | "ok" | "no-mcp" | "down";

export default function Troubleshooting({ login }: { login?: string }) {
  const [result, setResult] = useState<Result>("");
  async function check() {
    setResult("checking");
    try {
      const health = await fetch("/api/health", { cache: "no-store", signal: AbortSignal.timeout(90_000) });
      if (!health.ok) return setResult("down");
      const metadata = await fetch("/.well-known/oauth-protected-resource/mcp", { cache: "no-store" });
      setResult(metadata.ok ? "ok" : "no-mcp");
    } catch {
      setResult("down");
    }
  }
  return <details className="card">
    <summary>Not working?</summary>
    <ul>
      <li><strong>No sign-in window:</strong> allow pop-ups for your tool, then add the address again.</li>
      <li><strong>It timed out:</strong> the free server was asleep. Press Check the server, wait, then try again.</li>
      <li><strong>Address refused:</strong> copy it again with the Copy button. Check for extra spaces.</li>
      <li><strong>Company or school plan:</strong> your admin may need to allow custom connectors. Trying again will not help until then.</li>
      <li><strong>No place to add an address:</strong> your tool may not support remote MCP.</li>
      <li><strong>Wrong account:</strong> {login ? <>this website is signed in as <strong>{login}</strong>. </> : null}
        The E-BRAIN consent page names the account the tool will use. Accounts are never merged.</li>
      <li><strong>Reloading this website</strong> does not disconnect your tools.</li>
    </ul>
    <button type="button" onClick={() => void check()} disabled={result === "checking"}>Check the server</button>
    <p role="status">
      {result === "checking" && "Checking. Waking the free server can take up to a minute."}
      {result === "ok" && "The server is awake and the connection address is ready."}
      {result === "no-mcp" && "The server is awake, but remote connections are not switched on. Tell the operator."}
      {result === "down" && "The server did not answer. Wait a minute and check again."}
    </p>
  </details>;
}
