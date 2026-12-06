import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import ForgetDialog from "../../components/ForgetDialog";
import PageHeader from "../../components/PageHeader";
import { EvidenceCard, MemoryCard, Versions } from "../../components/RecordCards";
import { RequestError, RequestPending } from "../../components/RequestState";
import StatusChip from "../../components/StatusChip";
import TechnicalDetails from "../../components/TechnicalDetails";
import { PAGE_HELP } from "../../content/page-help";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { relationSentence } from "../../lib/decisions";
import { fmtTime } from "../../lib/format";
import { isRecordId, pastedRecord, type RecordTarget } from "../../lib/links";

function PasteRecord() {
  const [pasted, setPasted] = useState("");
  const [kind, setKind] = useState<RecordTarget["kind"]>("snapshot");
  const [invalid, setInvalid] = useState(false);
  const navigate = useNavigate();
  return <form className="stack record-paste" onSubmit={(event) => {
    event.preventDefault();
    const target = pastedRecord(pasted, kind);
    if (target) void navigate(`/records/${target.kind}/${target.id}`);
    else setInvalid(true);
  }}>
    <label className="stack">Evidence link or ID<input maxLength={500} value={pasted} aria-invalid={invalid}
      onChange={(event) => { setPasted(event.target.value); setInvalid(false); }} /></label>
    <fieldset className="radio-group">
      <legend>If you pasted only an ID, it is</legend>
      <label><input type="radio" name="record-kind" checked={kind === "snapshot"} onChange={() => setKind("snapshot")} /> An answer’s evidence snapshot</label>
      <label><input type="radio" name="record-kind" checked={kind === "memory"} onChange={() => setKind("memory")} /> A memory record</label>
    </fieldset>
    {invalid && <p role="alert">That is not an E-BRAIN evidence link or record ID.</p>}
    <button className="primary">Open</button>
  </form>;
}

function Unavailable() {
  return <p role="status"><strong>Unavailable.</strong></p>;
}

function MemoryRecord({ id }: { id: string }) {
  const query = useQuery({
    queryKey: ["memories", "detail", id],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories/{memory_id}", {
      signal, params: { path: { memory_id: id } },
    })),
  });
  if (query.isPending) return <RequestPending label="Loading the record" />;
  if (query.isError) return query.error instanceof ApiFailure && query.error.status === 404 && query.error.code === "NOT_FOUND"
    ? <Unavailable /> : <RequestError error={query.error} retry={() => void query.refetch()} />;
  const detail = query.data;
  return <>
    <section className="stack">
      <h2>Memory record</h2>
      <MemoryCard memory={detail.memory} link={false} />
    </section>
    <section className="stack">
      <h2>Evidence</h2>
      {!detail.evidence.length && <p>No evidence is available for this record.</p>}
      {detail.evidence.map((item, index) => <EvidenceCard key={`${item.evidence_id}-${index}`} item={item} />)}
    </section>
    <section className="stack">
      <h2>Relations</h2>
      {!detail.relations.length && <p>No stored relations.</p>}
      {detail.relations.map((relation, index) => <article className="card stack record-card" key={`${relation.memory_id}-${index}`}>
        <p><strong>{relationSentence(relation)}</strong></p>
        <div className="actions"><StatusChip status={relation.status} /><span>{relation.label}</span></div>
        <Link to={`/records/memory/${relation.memory_id}`}>Open related record</Link>
        <TechnicalDetails items={[
          { label: "Relation", value: relation.type },
          { label: "Direction", value: relation.direction },
          { label: "Related memory ID", value: relation.memory_id },
        ]} />
      </article>)}
    </section>
    <Versions items={detail.versions} />
    <section className="stack">
      <h2>Forget</h2>
      <p className="record-warning"><strong>Forgetting is irreversible.</strong></p>
      <ForgetDialog kind="MEMORY" id={id} label="Forget this memory…" />
    </section>
  </>;
}

const SNAPSHOT_ROLES: [Schema<"EvidenceRole">, string][] = [["SUPPORTING", "Supporting"], ["OPPOSING", "Opposing"], ["MISSING", "Missing"]];

function SnapshotRecord({ id }: { id: string }) {
  const query = useQuery({
    queryKey: ["snapshot", id],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/evidence/{snapshot_id}", {
      signal, params: { path: { snapshot_id: id } },
    })),
  });
  if (query.isPending) return <RequestPending label="Loading the evidence" />;
  if (query.isError) return query.error instanceof ApiFailure && query.error.status === 404 && query.error.code === "NOT_FOUND"
    ? <Unavailable /> : <RequestError error={query.error} retry={() => void query.refetch()} />;
  const snapshot = query.data;
  return <section className="stack">
    <h2>Evidence for an answer, as answered</h2>
    {snapshot.question != null && <p>Question: {snapshot.question}</p>}
    <p>Answered: {fmtTime(snapshot.created_at)}<br />Valid at: {fmtTime(snapshot.valid_at)} · Known at: {fmtTime(snapshot.known_at)}
      <br />Rule set: {snapshot.rule_set_version}<br />Snapshot ID: {snapshot.snapshot_id}</p>
    <p className="muted">These are the records used then. Open a record to see its current state.</p>
    {snapshot.unavailable && <p role="status"><strong>Unavailable:</strong> some content of this answer can no longer be shown.</p>}
    {!snapshot.items.length && <p>No evidence items can be shown.</p>}
    {SNAPSHOT_ROLES.map(([role, title]) => {
      const items = snapshot.items.filter((item) => item.role === role);
      if (!items.length) return null;
      return <section className="stack" key={role}>
        <h3>{title}</h3>
        {items.map((item, index) => <div className="stack" key={index}>
          {item.description && <div className="card">{role === "MISSING" && <strong>✕ Missing evidence</strong>}<p>{item.description}</p></div>}
          {item.memory && <MemoryCard memory={item.memory} historical />}
          {item.evidence && <EvidenceCard item={item.evidence} />}
        </div>)}
      </section>;
    })}
  </section>;
}

export default function Records() {
  const { id, kind } = useParams();
  return <div className="stack page-stack">
    <PageHeader title="Evidence" badge="Read-only" help={PAGE_HELP.evidence} />
    {id && <Link to="/records">Close this record</Link>}
    {!id ? <PasteRecord /> : !isRecordId(id) ? <Unavailable />
      : kind === "memory" ? <MemoryRecord id={id} key={id} />
        : kind === "snapshot" ? <SnapshotRecord id={id} key={id} /> : <Unavailable />}
  </div>;
}
