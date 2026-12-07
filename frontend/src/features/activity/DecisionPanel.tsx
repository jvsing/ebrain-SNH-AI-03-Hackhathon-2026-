import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { randomHex } from "../../lib/submission";

export type Choice = { choice: Schema<"ResolveRequest">["choice"]; memoryId: string; value?: string };
type Result = Schema<"ResolveResult">;

/** Shows what a decision will change before it is saved. Only the answer changes memory. */
export default function DecisionPanel({ decision, topic, close }: { decision: Choice; topic: string; close: () => void }) {
  const own = decision.choice === "OWN_ANSWER";
  const [answer, setAnswer] = useState("");
  const [why, setWhy] = useState("");
  const [preview, setPreview] = useState<{ answer: string; result: Result }>();
  const [error, setError] = useState<unknown>();
  const [pending, setPending] = useState(false);
  const busy = useRef(false);
  const queryClient = useQueryClient();
  // The same decision keeps its key, so a retry after a lost response is not stored twice.
  const key = useMemo(() => ({ id: `web-decide-${randomHex(12)}`, for: `${answer}\n${why}` }), [answer, why]).id;

  async function send(dryRun: boolean) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setError(undefined);
    try {
      const result = responseData(await api.POST("/api/v1/conflicts/resolve", {
        body: { memory_id: decision.memoryId, choice: decision.choice, value: own ? answer.trim() : null,
          evidence: why, dry_run: dryRun, idempotency_key: key },
      }));
      if (dryRun || result.problem) setPreview({ answer, result });
      else {
        for (const name of ["memories", "sessions", "conflicts", "graph", "agent-status"]) {
          void queryClient.invalidateQueries({ queryKey: [name] });
        }
        close();
      }
    } catch (failure) { setError(failure); }
    finally { busy.current = false; setPending(false); }
  }

  const started = useRef(false);
  useEffect(() => {
    if (!own && !started.current) { started.current = true; void send(true); }
  });

  const result = preview && preview.answer === answer ? preview.result : undefined;
  const title = own ? "Your own decision" : decision.choice === "REJECT" ? `Reject “${decision.value}”` : `Choose “${decision.value}”`;

  return <section className="decision-panel stack" aria-label={title}>
    <h3>{title}</h3>
    {own && <label className="field">Your answer: the {topic} is<input autoFocus maxLength={2000} value={answer}
      onChange={(event) => setAnswer(event.target.value)} /></label>}
    <label className="field">Why? Any evidence, in your own words (optional)<textarea rows={3} maxLength={20000}
      value={why} onChange={(event) => setWhy(event.target.value)} /></label>
    {own && <p className="muted">Only your answer changes memory. The text above is kept as your evidence.</p>}
    {pending && <RequestPending label="Checking" />}
    {!!error && <RequestError error={error} />}
    {result && (result.problem
      ? <p className="notice notice-error" role="alert">Nothing was saved. {result.problem}</p>
      : <p className="notice" role="status">
        {result.current ? <>Current answer will be <strong>{result.current}</strong>.</> : "There will be no current answer."}
        {result.set_aside.length > 0 && ` Set aside: ${result.set_aside.join(", ")}.`}
        {!result.settled && " Something on this topic will still be unsettled."}
      </p>)}
    <div className="actions">
      {result && !result.problem
        ? <button type="button" className="primary" disabled={pending} onClick={() => void send(false)}>Save decision</button>
        : <button type="button" className="primary" disabled={pending || (own && !answer.trim())}
          onClick={() => void send(true)}>Check what changes</button>}
      <button type="button" onClick={close}>Cancel</button>
    </div>
  </section>;
}
