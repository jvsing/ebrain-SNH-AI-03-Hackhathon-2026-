import { useQuery } from "@tanstack/react-query";
import { useId, useState } from "react";
import { Link } from "react-router";
import Disclosure from "../../components/Disclosure";
import { ConfidenceChip, EvidenceCard, memoryDetails, Versions } from "../../components/RecordCards";
import { RequestError, RequestPending } from "../../components/RequestState";
import StatusChip from "../../components/StatusChip";
import TechnicalDetails from "../../components/TechnicalDetails";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";
import { statusDescription } from "../../lib/decisions";
import { fmtRange, fmtScope, fmtTime, words } from "../../lib/format";

type Conflict = Schema<"Conflict">;
type Side = Schema<"ConflictSide">;

const NEXT: Record<Conflict["kind"], string> = {
  DISPUTED: "E-BRAIN does not pick a winner. New qualifying evidence can change the result.",
  QUARANTINED: "Stronger or independent evidence can change the outcome.",
  NEEDS_REVIEW: "It stays out of current truth until evidence reconfirms it.",
};

function sideLabel(kind: Conflict["kind"], count: number, index: number) {
  if (count === 1) return kind === "QUARANTINED" ? "Held claim" : "Claim";
  return count === 2 ? (index === 0 ? "Side A" : "Side B") : `Side ${index + 1}`;
}

function SourcesSummary({ evidence }: { evidence: Schema<"EvidenceView">[] }) {
  const sources = [...new Map(evidence.filter((item) => !item.is_ebrain_echo).map((item) => [item.evidence_id, item])).values()];
  if (!sources.length) return <p className="muted">{evidence.length ? "No non-echo sources" : "No evidence available"}</p>;
  const trust = [...new Set(sources.map((item) => words(item.trust_class)))].join(", ");
  const independence = sources.every((item) => item.independent) ? "independent" :
    sources.some((item) => item.independent) ? "some not independent" : "not independent";
  const latest = sources.reduce((current, item) =>
    Date.parse(item.observed_at) > Date.parse(current.observed_at) ? item : current);
  return <p className="muted">{sources.length} {sources.length === 1 ? "source" : "sources"} · {trust} · {independence}
    {" · "}latest {fmtTime(latest.observed_at)}</p>;
}

function Timeline({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const query = useQuery({
    queryKey: ["memories", "detail", id],
    enabled: open,
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/memories/{memory_id}", {
      signal, params: { path: { memory_id: id } },
    })),
  });
  return <Disclosure title="Timeline" onToggle={setOpen}>
    {open && query.isPending && <RequestPending label="Loading versions" />}
    {open && query.isError && <RequestError error={query.error} retry={() => void query.refetch()} />}
    {open && query.isSuccess && <Versions items={query.data.versions} />}
  </Disclosure>;
}

function ConflictSide({ side, label, showWhy }: { side: Side; label: string; showWhy: boolean }) {
  const { memory, evidence } = side;
  return <section className="conflict-side stack" aria-label={label}>
    <div className="actions"><h3>{label}</h3><ConfidenceChip confidence={memory.confidence} /></div>
    <pre className="plain-text">{memory.value}</pre>
    {memory.stale && <p className="record-warning">This record is stale.</p>}
    {showWhy && <p className="verbatim">{memory.explanation}</p>}
    <SourcesSummary evidence={evidence} />
    <Disclosure title="Quotes and sources">
      {!evidence.length && <p>No evidence is available for this side.</p>}
      {evidence.map((item, index) => <EvidenceCard item={item} key={`${item.evidence_id}-${index}`} />)}
    </Disclosure>
    <Timeline id={memory.memory_id} />
    <Link to={`/records/memory/${memory.memory_id}`}>Open record, evidence and history</Link>
  </section>;
}

export default function ConflictCard({ item, onAdd }: { item: Conflict; onAdd: () => void }) {
  const id = useId();
  const { kind, sides } = item;
  const projects = [...new Set(sides.map(({ memory }) => memory.project))];
  const ranges = [...new Set(sides.map(({ memory }) => memory.valid_from || memory.valid_to
    ? fmtRange(memory.valid_from, memory.valid_to) : "unknown"))];
  const explanations = [...new Set(sides.map(({ memory }) => memory.explanation))];
  const what = kind === "DISPUTED" ? (sides.length === 2 ? "2 sources give different values for this."
    : statusDescription(kind)) : kind === "NEEDS_REVIEW"
    ? "This memory needs review and is not treated as current truth." : "This claim is held and not treated as true.";

  return <article className="card stack conflict-card" aria-labelledby={id}>
    <header className="stack">
      <div className="actions"><StatusChip status={kind} /><h2 id={id}>{item.subject} · {item.predicate}</h2></div>
      <div className="actions muted conflict-context">
        {projects.map((project) => <span className="chip" key={project}>{project}</span>)}
        <span>Scope: {fmtScope(item.scope, "not specified")}</span>
        <span>Valid: {ranges.length ? ranges.join(" · ") : "unknown"}</span>
      </div>
    </header>
    <dl className="answer-list">
      <div><dt>What happened</dt><dd>{what}</dd></div>
      <div><dt>Why it is unresolved</dt><dd className="verbatim">{explanations.length > 1
        ? "The sides have different recorded explanations, shown with the values below."
        : explanations[0] || "No explanation was returned."}</dd></div>
      <div><dt>What happens next</dt><dd>{NEXT[kind]}</dd></div>
    </dl>
    <div className={sides.length === 2 ? "two-columns" : "stack"}>
      {sides.map((side, index) => <ConflictSide key={side.memory.memory_id} side={side}
        label={sideLabel(kind, sides.length, index)} showWhy={explanations.length > 1} />)}
    </div>
    <TechnicalDetails items={sides.flatMap(({ memory, evidence }, index) => {
      const label = sideLabel(kind, sides.length, index);
      return [
        ...memoryDetails(memory).map((field) => ({ ...field, label: `${label} · ${field.label}` })),
        { label: `${label} · Confidence basis`, value: <span className="verbatim">{memory.explanation}</span> },
        { label: `${label} · Evidence IDs`, value: evidence.map((source) => source.evidence_id).join(", ") || "None" },
      ];
    })} />
    <button type="button" onClick={onAdd}>Add evidence about this</button>
  </article>;
}
