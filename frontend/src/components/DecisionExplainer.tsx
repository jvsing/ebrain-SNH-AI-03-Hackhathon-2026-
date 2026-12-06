import { Link } from "react-router";
import type { Schema } from "../lib/api/types";
import { decisionCopy } from "../lib/decisions";
import TechnicalDetails from "./TechnicalDetails";

export default function DecisionExplainer({ items, links = false }: { items: Schema<"DecisionView">[]; links?: boolean }) {
  if (!items.length) return <p>No decisions were returned.</p>;
  return <ul className="stack unstyled">
    {items.map((item, index) => {
      const { label, changed, why } = decisionCopy(item);
      const affected = item.affected_memory_ids ?? [];
      return <li className="card stack decision" key={index}>
        <div className="actions">
          <strong className="chip outcome">{label}</strong>
          <span>{item.candidate_index == null ? "Related memory" : `Claim ${item.candidate_index + 1}`}</span>
        </div>
        <dl className="answer-list">
          {changed && <div><dt>What changed</dt><dd>{changed}</dd></div>}
          <div><dt>Why</dt><dd className="verbatim">{why}</dd></div>
        </dl>
        {affected.length > 0 && <p>{affected.length === 1 ? "1 other memory affected" : `${affected.length} other memories affected`}</p>}
        {links && item.memory_id && <Link to={`/records/memory/${item.memory_id}`}>Open record</Link>}
        <TechnicalDetails items={[
          { label: "Engine action", value: item.action },
          { label: "Reason code", value: item.reason_code },
          { label: "Memory ID", value: item.memory_id ?? "Not given" },
          { label: "Affected memory IDs", value: affected.join(", ") || "None" },
          { label: "Candidate index", value: item.candidate_index ?? "Not given" },
        ]} />
      </li>;
    })}
  </ul>;
}
