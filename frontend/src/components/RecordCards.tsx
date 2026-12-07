import { Link } from "react-router";
import type { Schema } from "../lib/api/types";
import { statusDescription } from "../lib/decisions";
import { CONFIDENCE_LABELS, fmtRange, fmtScope, fmtTime, words } from "../lib/format";
import { sentenceParts } from "../lib/sentence";
import Hint from "./Hint";
import StatusChip from "./StatusChip";
import TechnicalDetails, { type Detail } from "./TechnicalDetails";

export function ConfidenceChip({ confidence }: { confidence: Schema<"Confidence"> }) {
  return <span className="confidence"><span className="chip">{CONFIDENCE_LABELS[confidence]}</span><Hint term="Confidence" /></span>;
}

export function memoryDetails(memory: Schema<"MemorySummary">): Detail[] {
  return [
    { label: "Memory ID", value: memory.memory_id },
    { label: "Reason code", value: memory.reason_code },
    { label: "Layer", value: <>{words(memory.layer)} <Hint term="Layer" /></> },
    { label: "Scope", value: <>{fmtScope(memory.scope, "Not specified")} <Hint term="Scope" /></> },
    { label: "Valid from", value: memory.valid_from ?? "Unknown" },
    { label: "Valid to", value: memory.valid_to ?? "Unknown" },
  ];
}

function Sentence({ memory }: { memory: Schema<"MemorySummary"> }) {
  const { lead, value } = sentenceParts(memory);
  return <p className="memory-sentence verbatim">{lead} <strong>{value}</strong></p>;
}

function From({ origin }: { origin: Schema<"Origin"> }) {
  return <p className="muted">From: <q className="verbatim">{origin.quote}</q> · {words(origin.agent_kind)}
    {" · "}{fmtTime(origin.observed_at)} · <Link to={`/activity/sessions/${origin.session_id}`}>View source</Link></p>;
}

/** `plain` says the value as a sentence and shows where it came from. */
export function MemoryCard({ memory, historical = false, link = true, plain = false, origin }: {
  memory: Schema<"MemorySummary">;
  historical?: boolean;
  link?: boolean;
  plain?: boolean;
  origin?: Schema<"Origin">;
}) {
  return <article className="card stack record-card">
    <div className="actions">
      <StatusChip status={memory.status} stale={memory.stale} historical={historical} inEffect={memory.in_effect ?? true} />
      <ConfidenceChip confidence={memory.confidence} />
    </div>
    {plain ? <>
      <Sentence memory={memory} />
      {origin && <From origin={origin} />}
      <p className="muted">Project: {memory.project}</p>
    </> : <>
      <p><strong>{memory.subject} · {memory.predicate}</strong></p>
      <pre className="plain-text">{memory.value}</pre>
      <p className="muted">{memory.project}{Object.keys(memory.scope).length > 0 && ` · ${fmtScope(memory.scope)}`}</p>
    </>}
    <TechnicalDetails title="Details" items={[
      { label: "Status", value: statusDescription(memory.status) },
      { label: "Why", value: <span className="verbatim">{memory.explanation}</span> },
      { label: "Valid range", value: <>{fmtRange(memory.valid_from, memory.valid_to)} <Hint term="Valid" /></> },
      ...memoryDetails(memory),
    ]} />
    {link && <Link to={`/records/memory/${memory.memory_id}`}>Open record, evidence and history</Link>}
  </article>;
}

export function EvidenceCard({ item }: { item: Schema<"EvidenceView"> }) {
  return <article className="card stack quote-card">
    <blockquote className="plain-text">{item.excerpt}</blockquote>
    <p className="muted"><strong>{item.role === "SUPPORTS" ? "Supports" : "Opposes"}</strong> · {item.source_label}</p>
    {item.is_ebrain_echo && <p>◌ Echo of E-BRAIN’s own text. It never counts as support.</p>}
    <TechnicalDetails title="Source details" items={[
      { label: "Source kind", value: words(item.source_kind) },
      { label: "Trust", value: <>{words(item.trust_class)} <Hint term="Trust" /></> },
      { label: "Independence", value: item.independent ? "Independent" : "Not independent" },
      { label: "Submitted via", value: words(item.agent_kind) },
      { label: "Author label", value: item.author_label || "Not given" },
      { label: "Origin", value: item.origin_ref || "Not given" },
      { label: "Observed", value: fmtTime(item.observed_at) },
      { label: "Observed timestamp", value: item.observed_at },
      { label: "Evidence ID", value: item.evidence_id },
      { label: "Session ID", value: item.session_id },
    ]} />
    <Link to={`/activity/sessions/${item.session_id}`}>Open source session</Link>
  </article>;
}

export function Versions({ items }: { items: Schema<"MemoryVersionView">[] }) {
  return <section className="stack" aria-label="Recorded versions">
    <h3>Recorded versions</h3>
    {!items.length && <p>No versions were returned.</p>}
    {[...items].sort((left, right) => Date.parse(right.known_from) - Date.parse(left.known_from)).map((item, index) => <article className="card stack record-card" key={index}>
      <div className="actions">
        <StatusChip status={item.status} />
        <strong>{item.known_to == null ? "Latest recorded version" : "Earlier version"}</strong>
        <ConfidenceChip confidence={item.confidence} />
      </div>
      <p className="verbatim">{item.explanation}</p>
      <TechnicalDetails items={[
        { label: "Status", value: statusDescription(item.status) },
        { label: "Known", value: <>{fmtTime(item.known_from)} → {fmtTime(item.known_to, "still known")} <Hint term="Known" /></> },
        { label: "Valid", value: <>{fmtRange(item.valid_from, item.valid_to)} <Hint term="Valid" /></> },
        { label: "Known from", value: item.known_from },
        { label: "Known to", value: item.known_to ?? "Still known" },
        { label: "Valid from", value: item.valid_from ?? "Unknown" },
        { label: "Valid to", value: item.valid_to ?? "Unknown" },
        { label: "Reason code", value: item.reason_code },
      ]} />
    </article>)}
  </section>;
}
