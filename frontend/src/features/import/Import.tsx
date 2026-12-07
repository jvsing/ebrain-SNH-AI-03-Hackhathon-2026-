import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import CodeBlock from "../../components/CodeBlock";
import Modal from "../../components/Modal";
import PageHeader from "../../components/PageHeader";
import { RequestError, RequestPending } from "../../components/RequestState";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { fmtTime } from "../../lib/format";
import BudgetMeter from "./BudgetMeter";
import { importMessage, PAUSED, REASONS } from "./messages";
import NewImport from "./NewImport";
import Preview from "./Preview";
import { isActive, useImports } from "./use-imports";

type Job = Schema<"ImportJobView">;

const STATUS: Record<Job["status"], string> = {
  STAGING: "Upload not finished", WAITING_AGENT: "Waiting for your agent", READY: "Waiting for your review",
  SAVED: "Saved", UNDONE: "Undone", DISCARDED: "Discarded", EXPIRED: "Expired", FAILED: "Stopped",
};

function Notes({ job }: { job: Job }) {
  return <ul className="muted">
    {job.redactions > 0 && <li>{job.redactions} secrets were redacted.</li>}
    {job.skipped_injection > 0 && <li>{job.skipped_injection} parts held instructions aimed at an AI and were left out.</li>}
    {job.already_imported > 0 && <li>{job.already_imported} parts were already imported
      {job.already_imported_on ? ` on ${fmtTime(job.already_imported_on)}` : ""}.</li>}
    {job.over_limit > 0 && <li>{job.over_limit} items did not fit in one import (200 claims or 200 parts). Save this one, then import
      the same source again for the rest.</li>}
    {job.rejected_claims > 0 && <li>{job.rejected_claims} proposed claims had no matching quote and were refused.</li>}
    {job.skipped_files.length > 0 && <li><details><summary>{job.skipped_files.length} files skipped</summary>
      <ul>{job.skipped_files.map((file) => <li key={file}>{file}</li>)}</ul></details></li>}
  </ul>;
}

function Waiting({ job, connected }: { job: Job; connected: boolean }) {
  const [opened] = useState(() => Date.now());
  const hours = Math.max(0, Math.ceil((Date.parse(job.expires_at) - opened) / 3_600_000));
  return <section className="card stack" aria-labelledby="waiting-heading">
    <h2 id="waiting-heading">Waiting for your agent</h2>
    <p>E-BRAIN runs no AI of its own. Open a connected tool and say:</p>
    <CodeBlock text="Process my pending E-BRAIN import." label="import sentence" />
    <p role="status">{job.parts_done} of {job.parts_total} parts processed.</p>
    <p>Nothing happens until your agent is open. Staged text is deleted in about {hours} hours if you do not finish.</p>
    {!connected && <p role="alert">No tool is connected yet. <Link to="/connect">Connect a tool first</Link>.</p>}
  </section>;
}

export default function Import() {
  const queries = useQueryClient();
  const { config, imports, enabled } = useImports(5000);
  const [undoing, setUndoing] = useState<Job>();
  const changed = () => queries.invalidateQueries({ queryKey: ["imports"] });
  const act = useMutation({
    mutationFn: async ({ job, action }: { job: Job; action: "discard" | "undo" }) => {
      const params = { path: { import_id: job.id } };
      return responseData(action === "undo"
        ? await api.POST("/api/v1/imports/{import_id}/undo", { params })
        : await api.POST("/api/v1/imports/{import_id}/discard", { params }));
    },
    onSettled: () => Promise.all(["imports", "memories", "sessions", "conflicts"].map(
      (key) => queries.invalidateQueries({ queryKey: [key] }),
    )),
  });
  const data = imports.data;
  const active = data?.items.find(isActive);
  const earlier = data?.items.filter((job) => !isActive(job)) ?? [];
  return <div className="stack page-stack">
    <PageHeader title="Import" purpose="Bring chat history or your public repository into E-BRAIN." />
    <p>E-BRAIN is running on free hosting. To keep it fair for everyone, each account can store about 1,000 memories
      (about 5 MB of notes). This is a limit of our current free plan, not of the product.</p>
    {config.isSuccess && !enabled && <p>Import is not switched on for this server.</p>}
    {imports.isLoading && <RequestPending label="Loading your imports" />}
    {imports.isError && <RequestError error={imports.error} retry={() => void imports.refetch()} />}
    {data && <>
      <BudgetMeter before={data.budget} />
      {data.paused && <p role="alert">{PAUSED}</p>}
      {!active && !data.paused && <NewImport changed={changed} />}
      {active && <>
        <p><strong>{active.label}</strong> → project {active.project}</p>
        <Notes job={active} />
        {active.status === "STAGING" && <p>An upload did not finish. Discard it and start again.</p>}
        {active.status === "WAITING_AGENT" && <Waiting job={active} connected={data.has_connection} />}
        {active.status === "READY" && <Preview key={active.id} job={active} changed={changed} />}
        <div><button onClick={() => act.mutate({ job: active, action: "discard" })}>Discard this import</button></div>
      </>}
      {act.isError && <p role="alert">{importMessage(act.error)}</p>}
      {earlier.length > 0 && <section className="card" aria-labelledby="earlier-heading">
        <h2 id="earlier-heading">Earlier imports</h2>
        <ul className="connection-list">{earlier.map((job) => <li key={job.id} className="row">
          <div><strong>{job.label}</strong> <span className="chip">{STATUS[job.status]}</span>
            <p className="muted">{fmtTime(job.created_at)}{job.reason ? ` · ${REASONS[job.reason] ?? job.reason}` : ""}
              {job.status === "SAVED" && ` · ${Object.entries(job.saved).map(([group, n]) => `${n} ${group}`).join(", ")}`}
              {job.status === "SAVED" && job.saved.conflict ? <> · <Link to="/activity/conflicts">Settle conflicts</Link></> : null}</p>
            <Notes job={job} />
          </div>
          {job.status === "SAVED" && <button onClick={() => setUndoing(job)} aria-label={`Undo import ${job.label}`}>Undo import</button>}
        </li>)}</ul>
      </section>}
    </>}
    {undoing && <Modal title="Undo this import?" onClose={() => setUndoing(undefined)}>
      <p>Everything this import added is forgotten and cannot be brought back. E-BRAIN will also refuse the same text if you import it again.</p>
      <div className="actions">
        <button autoFocus onClick={() => setUndoing(undefined)}>Cancel</button>
        <button className="primary" onClick={() => { act.mutate({ job: undoing, action: "undo" }); setUndoing(undefined); }}>Forget it</button>
      </div>
    </Modal>}
  </div>;
}
