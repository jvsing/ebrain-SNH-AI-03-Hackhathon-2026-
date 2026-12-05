import { Link } from "react-router";
import type { Schema } from "../lib/api/types";
import { CONFIDENCE_LABELS, fmtRange, fmtScope, fmtTime, STATUS_LABELS, statusLabel, words } from "../lib/format";

export function MemoryCard({ memory, historical = false, link = true }: {
  memory: Schema<"MemorySummary">;
  historical?: boolean;
  link?: boolean;
}) {
  return <article className="card">
    <p><strong>{statusLabel(memory.status, memory.stale, historical, memory.in_effect)}</strong> · {CONFIDENCE_LABELS[memory.confidence]}</p>
    <p>{memory.subject} · {memory.predicate}</p>
    <pre className="plain-text">{memory.value}</pre>
    <p>Project label: {memory.project}<br />Scope: {fmtScope(memory.scope)}<br />Layer: {words(memory.layer)}
      <br />Valid: {fmtRange(memory.valid_from, memory.valid_to)}<br />Why: {memory.explanation} [{memory.reason_code}]</p>
    {link && <Link to={`/records/memory/${memory.memory_id}`}>Open record, evidence and history</Link>}
  </article>;
}

export function EvidenceCard({ item }: { item: Schema<"EvidenceView"> }) {
  return <article className="card">
    <p><strong>{item.role === "SUPPORTS" ? "Supports" : "Opposes"}</strong> · Trust: {words(item.trust_class)}
      {item.independent ? " · independent" : " · not independent"}</p>
    {item.is_ebrain_echo && <p>◌ Echo of E-BRAIN's own text: it never counts as support.</p>}
    <p>Source: {item.source_label} ({words(item.source_kind)})<br />Submitted via: {words(item.agent_kind)}
      <br />Author label: {item.author_label || "not given"}<br />Origin: {item.origin_ref || "not given"}
      <br />Observed: {fmtTime(item.observed_at)}<br />Evidence ID: {item.evidence_id}</p>
    <blockquote className="plain-text">{item.excerpt}</blockquote>
    <Link to={`/activity/sessions/${item.session_id}`}>Open source session</Link>
  </article>;
}

export function Versions({ items }: { items: Schema<"MemoryVersionView">[] }) {
  return <section className="stack" aria-label="Recorded versions">
    <h2>Recorded versions</h2>
    <p className="muted">Valid = true in the world. Known = when E-BRAIN held this. History is read-only.</p>
    {!items.length && <p>No versions were returned.</p>}
    {[...items].sort((left, right) => Date.parse(right.known_from) - Date.parse(left.known_from)).map((item, index) => <article className="card" key={index}>
      <p><strong>{STATUS_LABELS[item.status]} · {item.known_to == null ? "latest recorded version" : "earlier version"}</strong>
        {` · ${CONFIDENCE_LABELS[item.confidence]}`}</p>
      <p>Known: {fmtTime(item.known_from)} → {fmtTime(item.known_to, "still known")}
        <br />Valid: {fmtRange(item.valid_from, item.valid_to)}<br />Why: {item.explanation} [{item.reason_code}]</p>
    </article>)}
  </section>;
}
