import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import Disclosure from "../../components/Disclosure";
import PageHeader from "../../components/PageHeader";
import { MemoryCard, Versions } from "../../components/RecordCards";
import { RequestError, RequestPending } from "../../components/RequestState";
import { PAGE_HELP } from "../../content/page-help";
import { api, ApiFailure, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { clock, fmtTime, STATUS_LABELS } from "../../lib/format";
import { topicOf } from "../../lib/sentence";

type Clock = { day: string; time: string };
const NOW = { day: "", time: "" };

function ClockFields({ title, value, onChange }: { title: string; value: Clock; onChange: (value: Clock) => void }) {
  return <div>
    <div className="field-row">
      <label>{title}: date (empty = current)<input type="date" value={value.day}
        onChange={(event) => onChange({ ...value, day: event.target.value })} /></label>
      <label>{title}: time, IST (empty = 00:00)<input type="time" value={value.time}
        onChange={(event) => onChange({ ...value, time: event.target.value })} /></label>
    </div>
    {value.time && !value.day && <p role="status">{title}: a time without a date is ignored.</p>}
  </div>;
}

function HistoryDetail({ id, close }: { id: string; close: () => void }) {
  const query = useQuery({
    queryKey: ["memories", "detail", id],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories/{memory_id}", {
      signal, params: { path: { memory_id: id } },
    })),
  });
  const unavailable = query.error instanceof ApiFailure && query.error.status === 404 && query.error.code === "NOT_FOUND";
  return <section className="stack card" aria-label="Record versions detail">
    <button onClick={close}>Close detail</button>
    {query.isPending && <RequestPending label="Loading versions" />}
    {unavailable && <p role="status"><strong>Unavailable.</strong></p>}
    {query.isError && !unavailable && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {query.isSuccess && <>
      <p>History of the {topicOf(query.data.memory)}</p>
      <Versions items={query.data.versions} />
      <Link to={`/records/memory/${id}`}>Open the current record and its evidence</Link>
    </>}
  </section>;
}

export default function History() {
  const [text, setText] = useState("");
  const [project, setProject] = useState("");
  const [status, setStatus] = useState<Schema<"ClaimStatus"> | "">("");
  const [valid, setValid] = useState(NOW);
  const [known, setKnown] = useState(NOW);
  const [selected, setSelected] = useState<string>();
  const filters = {
    q: text.trim() || undefined,
    project: project.trim() || undefined,
    status: status || undefined,
    valid_at: clock(valid.day, valid.time),
    known_at: clock(known.day, known.time),
  };
  const historical = !!(filters.valid_at || filters.known_at);
  const query = useQuery({
    queryKey: ["memories", "history", filters],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories", { signal, params: { query: filters } })),
  });

  return <div className="stack page-stack">
    <PageHeader title="History" badge="Read-only" help={PAGE_HELP.history} />
    <section className="stack" aria-label="History filters">
      <Link to="/records">Open an evidence link</Link>
      <div className="field-row">
        <label>Search words (optional)<input type="search" maxLength={200} value={text} onChange={(event) => setText(event.target.value)} /></label>
        <label>Project label (optional)<input maxLength={200} value={project} onChange={(event) => setProject(event.target.value)} /></label>
        <label>Status<select value={status} onChange={(event) => setStatus(event.target.value as Schema<"ClaimStatus"> | "")}>
          <option value="">Any status</option>
          {Object.entries(STATUS_LABELS).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </select></label>
      </div>
      <Disclosure title="Look at a past time" defaultOpen={Boolean(valid.day || valid.time || known.day || known.time)}>
        <ClockFields title="Valid at" value={valid} onChange={setValid} />
        <ClockFields title="Known at" value={known} onChange={setKnown} />
        <button onClick={() => { setValid(NOW); setKnown(NOW); setSelected(undefined); }}>Reset to current</button>
      </Disclosure>
    </section>
    {historical && <p className="notice"><strong>Historical view · read-only.</strong> This is not necessarily what is true now.</p>}
    {selected && <HistoryDetail id={selected} key={selected} close={() => setSelected(undefined)} />}
    {query.isPending && <RequestPending label="Loading memories" />}
    {query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {query.isSuccess && <section className="stack" aria-label="History results">
      <p>Showing: valid at {fmtTime(query.data.valid_at)} · known at {fmtTime(query.data.known_at)}</p>
      {!query.data.items.length && <p><strong>Unknown.</strong> Nothing stored matches at these times.</p>}
      {query.data.items.map((memory) => <div className="stack" key={memory.memory_id}>
        <MemoryCard memory={memory} historical={historical} link={false} plain
          origin={query.data.origins?.[memory.memory_id]} />
        <button onClick={() => setSelected(memory.memory_id)}>Show recorded versions</button>
      </div>)}
    </section>}
  </div>;
}
