import { Link } from "react-router";
import type { Schema } from "../lib/api/types";
import { ACTION_LABELS } from "../lib/format";

export default function Decisions({ items, links = false }: { items: Schema<"DecisionView">[]; links?: boolean }) {
  if (!items.length) return <p>No decisions were returned.</p>;
  return <ul className="stack unstyled">
    {items.map((item, index) => <li className="card" key={index}>
      <p><strong>{ACTION_LABELS[item.action]}</strong> · {item.candidate_index == null ? "Related memory" : `Claim ${item.candidate_index + 1}`}</p>
      <p>{item.explanation} [{item.reason_code}]</p>
      {!!item.affected_memory_ids?.length && <p>Other memories affected: {item.affected_memory_ids.length}</p>}
      {links && item.memory_id && <Link to={`/records/memory/${item.memory_id}`}>Open record</Link>}
    </li>)}
  </ul>;
}
