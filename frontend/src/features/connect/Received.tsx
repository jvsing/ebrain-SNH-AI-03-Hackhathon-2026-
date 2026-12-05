import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { fmtTime } from "../../lib/format";

const FAST_UNTIL = 2 * 60_000;
const STOP_AFTER = 10 * 60_000;
type Status = Schema<"AgentStatus">;

function later(received: string, baseline: string | null | undefined) {
  if (!baseline) return true;
  const normalize = (stamp: string) => stamp.replace(/(?:\.(\d+))?Z$/, (_, fraction = "") => `.${fraction.padEnd(6, "0")}Z`);
  return normalize(received) > normalize(baseline);
}

export default function Received() {
  const baseline = useRef<Status[] | null>(null);
  const [items, setItems] = useState<Status[]>();
  const [error, setError] = useState<unknown>();
  const [stopped, setStopped] = useState(false);
  const [check, setCheck] = useState(0);

  useEffect(() => {
    const started = performance.now();
    let disposed = false;
    let scheduled: number | undefined;
    let running: AbortController | undefined;

    function stop() {
      window.clearTimeout(scheduled);
      running?.abort();
      running = undefined;
    }

    async function poll() {
      if (disposed || running || document.visibilityState !== "visible" || performance.now() - started >= STOP_AFTER) return;
      const request = new AbortController();
      running = request;
      try {
        const status = responseData(await api.GET("/api/v1/agents/status", {
          signal: request.signal, headers: { "X-EBrain-Background": "1" },
        }));
        if (disposed || request.signal.aborted) return;
        baseline.current ??= status.items;
        setItems(status.items);
        setError(undefined);
      } catch (failure) {
        if (!disposed && !request.signal.aborted) setError(failure);
      } finally {
        if (running === request) running = undefined;
        const elapsed = performance.now() - started;
        if (!disposed && !request.signal.aborted && elapsed < STOP_AFTER) {
          scheduled = window.setTimeout(() => void poll(), elapsed < FAST_UNTIL ? 5000 : 15000);
        }
      }
    }

    function visibility() {
      if (document.visibilityState === "visible") void poll();
      else stop();
    }

    const cutoff = window.setTimeout(() => { stop(); setStopped(true); }, STOP_AFTER);
    document.addEventListener("visibilitychange", visibility);
    void poll();
    return () => {
      disposed = true;
      stop();
      window.clearTimeout(cutoff);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [check]);

  const retry = () => { setStopped(false); setError(undefined); setCheck((value) => value + 1); };
  return <section aria-labelledby="received-heading">
    <h3 id="received-heading">What E-BRAIN has received</h3>
    {!items && !error && !stopped && <RequestPending label="Checking what E-BRAIN has received" />}
    {error !== undefined && <RequestError error={error} retry={retry} message="This could not be checked just now." />}
    {items && error === undefined && <ul aria-live="polite">
      {items.map((item) => {
        const name = item.agent_kind === "CLAUDE_CODE" ? "Claude Code" : "Codex";
        const received = item.last_received_at;
        const previous = baseline.current?.find((original) => original.agent_kind === item.agent_kind)?.last_received_at;
        return <li key={item.agent_kind}>{received
          ? `${name}: ${later(received, previous) ? "✓ Received just now" : `Received before: ${fmtTime(received)}`}`
          : `Waiting for the first thing from ${name}…`}</li>;
      })}
    </ul>}
    {stopped && <button onClick={retry}>Check again</button>}
    <p className="muted">Connecting an agent creates no memory, so a new workspace is empty until something is saved.
      A stored session is not yet knowledge, and knowledge counts only when E-BRAIN accepts it.</p>
    <Link to="/activity/sessions">See stored sessions and their evidence</Link>
  </section>;
}
