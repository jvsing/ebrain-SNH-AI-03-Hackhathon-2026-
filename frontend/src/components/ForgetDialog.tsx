import { useRef, useState } from "react";
import { useNavigate } from "react-router";
import { useSession } from "../app/SessionProvider";
import { api, ApiFailure, responseData } from "../lib/api/client";
import type { Schema } from "../lib/api/types";
import { fmtTime } from "../lib/format";
import Modal from "./Modal";
import { RequestError, RequestPending } from "./RequestState";

type Preview = Schema<"ForgetPreview">;
type State = { kind: "previewing" } | { kind: "preview"; data: Preview } | { kind: "confirming" }
  | { kind: "error"; error: unknown } | null;

export function ForgetResult() {
  const { forgetOutcome, dismissForgetOutcome } = useSession();
  if (!forgetOutcome) return null;
  return <div className="notice">
    {"receipt" in forgetOutcome ? <div role="status">
      <p><strong>Forgotten.</strong> The server returned this receipt.</p>
      <p>Operation: {forgetOutcome.receipt.operation_id}<br />Completed: {fmtTime(forgetOutcome.receipt.completed_at)}
        <br />Evidence items purged: {forgetOutcome.receipt.purged_evidence_items}
        <br />Memories purged: {forgetOutcome.receipt.purged_memories}</p>
      <p className="muted">This receipt does not claim that provider backups are erased.</p>
    </div> : <RequestError error={forgetOutcome.error} message="The outcome is unknown. Check the refreshed records before trying again." />}
    <button onClick={dismissForgetOutcome}>Dismiss</button>
  </div>;
}

export default function ForgetDialog({ kind, id, label }: { kind: Schema<"ForgetTargetKind">; id: string; label: string }) {
  const { clearForgottenData } = useSession();
  const navigate = useNavigate();
  const [state, setState] = useState<State>(null);
  const [agreed, setAgreed] = useState(false);
  const busy = useRef(false);
  const target = { target_kind: kind, target_id: id };

  async function preview() {
    if (busy.current) return;
    busy.current = true;
    setAgreed(false);
    setState({ kind: "previewing" });
    try {
      const data = responseData(await api.POST("/api/v1/forget/preview", { body: target }));
      setState({ kind: "preview", data });
    } catch (error) { setState({ kind: "error", error }); }
    finally { busy.current = false; }
  }

  async function confirm() {
    if (busy.current || !agreed || state?.kind !== "preview") return;
    busy.current = true;
    const revision = state.data.revision;
    setAgreed(false);
    setState({ kind: "confirming" });
    try {
      const receipt = responseData(await api.POST("/api/v1/forget/confirm", {
        body: { ...target, expected_revision: revision, confirm: true },
      }));
      setState(null);
      if (kind === "SESSION") void navigate("/activity/sessions", { replace: true });
      clearForgottenData({ receipt });
    } catch (error) {
      if (error instanceof ApiFailure && error.status < 500) {
        setState({ kind: "error", error });
      } else {
        setState(null);
        clearForgottenData({ error });
      }
    } finally { busy.current = false; }
  }

  const close = () => { if (!busy.current) setState(null); };
  return <>
    <button type="button" onClick={() => void preview()} title="Shows the effect first. Nothing is removed yet.">{label}</button>
    {state && <Modal title={`Forget preview: this ${kind.toLowerCase()}`} onClose={close}>
      {state.kind === "previewing" && <RequestPending label="Preparing the preview" />}
      {state.kind === "preview" && <>
        <p>Nothing has been removed yet.</p>
        <p>Sessions affected: {state.data.sessions}<br />Evidence items affected: {state.data.evidence_items}
          <br />Memories affected: {state.data.memories}<br />Dependent memories to re-evaluate: {state.data.dependents}</p>
        {state.data.warnings?.map((warning) => <p key={warning}>Warning: {warning}</p>)}
        <p className="notice record-warning"><strong>This is irreversible.</strong> There is no undo or restore. Copies that already left E-BRAIN, for example
          in an agent’s conversation, are not recalled. Detection of re-submitted content has limits: a reworded copy may not be recognised.</p>
        <p><label><input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} />
          {" "}I understand this cannot be undone</label></p>
        {!agreed && <p className="muted">Tick the box to enable the confirmation.</p>}
        <div className="actions">
          <button onClick={close}>Cancel</button>
          <button className="primary" disabled={!agreed} onClick={() => void confirm()}>Forget permanently (irreversible)</button>
        </div>
      </>}
      {state.kind === "confirming" && <RequestPending label="Forgetting" />}
      {state.kind === "error" && <>
        <RequestError error={state.error} message={state.error instanceof ApiFailure && state.error.code === "REVISION_CONFLICT"
          ? "The workspace changed. Prepare a new preview." : "Forget could not be completed."} />
        <div className="actions">
          <button onClick={close}>Cancel</button><button onClick={() => void preview()}>Prepare a new preview</button>
        </div>
      </>}
    </Modal>}
  </>;
}
