import { useId, useState } from "react";
import { Link } from "react-router";
import type { Schema } from "../../lib/api/types";
import { fmtTime, words } from "../../lib/format";
import { topicOf } from "../../lib/sentence";
import DecisionPanel, { type Choice } from "./DecisionPanel";

type Conflict = Schema<"Conflict">;
type Side = Schema<"ConflictSide">;

export const KINDS = {
  DISPUTED: { slug: "disputed", label: "Disputed", meaning: "Sources of equal strength disagree." },
  QUARANTINED: { slug: "quarantined", label: "Quarantined", meaning: "Claims held back because they are not trusted enough." },
  NEEDS_REVIEW: { slug: "needs-review", label: "Needs review", meaning: "Answers that may no longer be true." },
} as const;

const HELD_BECAUSE: Record<string, string> = {
  QUARANTINED_UNVERIFIED: "it comes from only one unverified source",
  QUARANTINED_WEAK_CONFLICT: "it comes from a weaker source than the current answer",
  QUARANTINED_UNCERTAIN: "it was said with uncertainty",
  QUARANTINED_OUTRANKED: "stronger evidence says otherwise",
  AMBIGUOUS_SUBJECT: "the name matches more than one thing",
  AMBIGUOUS_CONTEXT: "it does not say which context it is about",
};

/** What happened and why, from the records alone. */
export function summarise({ kind, sides, ...item }: Conflict) {
  const topic = topicOf({ project: sides[0].memory.project, ...item });
  const current = sides.find(({ memory }) => memory.status === "ACCEPTED")?.memory.value;
  const others = sides.filter(({ memory }) => memory.status !== "ACCEPTED").map(({ memory }) => memory);
  if (kind === "DISPUTED") return {
    topic,
    what: `There are ${sides.length} different answers for the ${topic}: ${sides.map(({ memory }) => memory.value).join(", ")}.`,
    why: "The sources are equally strong, so E-BRAIN did not pick one. You decide.",
  };
  if (kind === "QUARANTINED") {
    const said = others.map((memory) => `“${memory.value}”`).join(" and ");
    const reasons = [...new Set(others.map((memory) => HELD_BECAUSE[memory.reason_code] ?? memory.explanation))];
    return {
      topic,
      what: `Something says the ${topic} is ${said}.${current ? ` The current answer is “${current}”.` : ""}`,
      why: `It is held back because ${reasons.join("; ")}.`,
    };
  }
  return {
    topic,
    what: `The ${topic} was “${sides[0].memory.value}”. It may no longer be true.`,
    why: sides[0].memory.stale ? "Its evidence is old and nothing has confirmed it since." : sides[0].memory.explanation,
  };
}

function Sources({ side, back }: { side: Side; back: string }) {
  const [open, setOpen] = useState(false);
  const sessions = [...new Map(side.evidence.filter((item) => item.role === "SUPPORTS").map((item) => [item.session_id, item])).values()];
  const to = (session: string) => `/activity/sessions/${session}?from=${encodeURIComponent(back)}`;
  if (!sessions.length) return <p className="muted">No sources</p>;
  if (sessions.length === 1) return <Link to={to(sessions[0].session_id)}>Sources (1)</Link>;
  return <div>
    <button type="button" className="link-button" aria-expanded={open} onClick={() => setOpen(!open)}>Sources ({sessions.length})</button>
    {open && <ul>{sessions.map((item) => <li key={item.session_id}>
      <Link to={to(item.session_id)}>{item.source_label} · {fmtTime(item.observed_at)}</Link>
    </li>)}</ul>}
  </div>;
}

export default function ConflictCard({ item, onAdd }: { item: Conflict; onAdd: () => void }) {
  const id = useId();
  const [decision, setDecision] = useState<Choice>();
  const { kind, sides } = item;
  const { topic, what, why } = summarise(item);
  const back = `/activity/conflicts/${KINDS[kind].slug}`;

  return <article className="card stack conflict-card" aria-labelledby={id}>
    <header className="stack">
      <h2 id={id}>{topic.charAt(0).toUpperCase() + topic.slice(1)}</h2>
      <p>{what}</p>
      <p className="muted">{why}</p>
      <p className="muted">Project: {[...new Set(sides.map(({ memory }) => memory.project))].join(", ")}</p>
    </header>
    <div className="conflict-grid">
      {sides.map((side) => {
        const { memory, evidence } = side;
        const said = evidence.find((entry) => entry.role === "SUPPORTS" && !entry.is_ebrain_echo)
          ?? evidence.find((entry) => entry.role === "SUPPORTS");
        const current = memory.status === "ACCEPTED";
        const keep = (text: string) => <button type="button" className="primary"
          onClick={() => setDecision({ choice: "KEEP", memoryId: memory.memory_id, value: memory.value })}>{text}</button>;
        return <section className="conflict-side stack" key={memory.memory_id} aria-label={memory.value}>
          {current && <span className="chip">Current answer</span>}
          <pre className="plain-text">{memory.value}</pre>
          {said && <>
            <blockquote className="plain-text conflict-quote">{said.excerpt}</blockquote>
            <p className="muted">{said.source_label} · {words(said.agent_kind)} · {fmtTime(said.observed_at)}</p>
          </>}
          <Sources side={side} back={back} />
          <div className="actions">
            {kind === "DISPUTED" && keep("Choose this")}
            {kind === "NEEDS_REVIEW" && keep("Still true")}
            {kind === "QUARANTINED" && keep(current ? "Keep this" : "Use this")}
            {kind === "QUARANTINED" && !current && <button type="button"
              onClick={() => setDecision({ choice: "REJECT", memoryId: memory.memory_id, value: memory.value })}>Reject</button>}
          </div>
        </section>;
      })}
    </div>
    {decision && <DecisionPanel key={`${decision.choice}-${decision.memoryId}`} decision={decision} topic={topic}
      close={() => setDecision(undefined)} />}
    <div className="actions">
      <button type="button" onClick={() => setDecision({ choice: "OWN_ANSWER", memoryId: sides[0].memory.memory_id })}>
        Write my own decision</button>
      <button type="button" className="link-button" onClick={onAdd}>Add evidence about this</button>
    </div>
  </article>;
}

export function SolvedCard({ item }: { item: Schema<"ResolvedConflict"> }) {
  const [open, setOpen] = useState(false);
  const topic = topicOf(item);
  return <article className="card stack solved-card">
    <div className="actions"><span className="chip">✓ Solved</span><h3>{topic.charAt(0).toUpperCase() + topic.slice(1)}</h3></div>
    <div className={open ? "stack" : "stack solved-blur"} aria-hidden={!open}>
      <p>{item.chosen ? <>You decided: <strong className="verbatim">{item.chosen}</strong></> : "You rejected the claim."}</p>
      {open && <>
        {item.set_aside.length > 0 && <p>Set aside: {item.set_aside.join(", ")}</p>}
        <p className="muted">Your evidence:</p>
        <pre className="plain-text">{item.note}</pre>
        <p className="muted">{fmtTime(item.decided_at)}</p>
        <Link to={`/activity/sessions/${item.session_id}`}>Open the decision record</Link>
      </>}
    </div>
    <button type="button" className="link-button" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? "Show less" : "Click to know more"}</button>
  </article>;
}
