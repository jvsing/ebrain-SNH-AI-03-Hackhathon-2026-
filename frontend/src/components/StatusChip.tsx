import type { Schema } from "../lib/api/types";
import { STATUS_LABELS, statusLabel } from "../lib/format";

export default function StatusChip({ status, stale, historical, inEffect }: {
  status: Schema<"ClaimStatus">; stale?: boolean; historical?: boolean; inEffect?: boolean;
}) {
  return <span className="chip">{status === "ACCEPTED" && !stale && !historical && inEffect === undefined
    ? STATUS_LABELS[status]
    : statusLabel(status, stale, historical, inEffect)}</span>;
}
