import type { Schema } from "./api/types";

export const STATUS_LABELS: Record<Schema<"ClaimStatus">, string> = {
  ACCEPTED: "● Accepted", PROPOSAL: "◇ Proposal", REJECTED: "⊘ Rejected", QUARANTINED: "▢ Quarantined",
  DISPUTED: "◐ Disputed", NEEDS_REVIEW: "◌ Needs review", HISTORICAL: "◷ Historical", RETRACTED: "⊗ Retracted",
};

export const CONFIDENCE_LABELS: Record<Schema<"Confidence">, string> = {
  HIGH: "Confidence: High", MEDIUM: "Confidence: Medium", LOW: "Confidence: Low", UNKNOWN: "Confidence: Unknown",
};

export const ACTION_LABELS: Record<Schema<"ResolutionAction">, string> = {
  ACCEPT: "● Accept", REPLACE: "↻ Replace", MODIFY: "✎ Modify", COEXIST: "‖ Coexist",
  CORROBORATE: "＋ Corroborate", REJECT: "⊘ Reject", QUARANTINE: "▢ Quarantine", DISPUTE: "◐ Dispute",
};

export const SOURCE_LABELS: Record<Schema<"SourceKind">, string> = {
  DOCUMENT: "Authoritative document or record", LOG: "Deployment, test or system log", USER_STATEMENT: "My own statement",
  AGENT_OBSERVATION: "Agent observation", TOOL_OUTPUT: "Tool output", CHAT_SUMMARY: "Chat summary",
};

export function words(value: string) {
  const lowered = value.replaceAll("_", " ").toLowerCase();
  return lowered.charAt(0).toUpperCase() + lowered.slice(1);
}

export function statusLabel(status: Schema<"ClaimStatus">, stale = false, historical = false, inEffect = true) {
  if (status === "ACCEPTED") {
    if (stale) return "◌ Stale · Needs review (not current truth)";
    if (!inEffect) return "◌ Accepted · not in effect now (not current truth)";
    return historical ? "● Accepted at the selected times" : "● Accepted · current";
  }
  return `${STATUS_LABELS[status]}${stale ? " · stale" : ""}`;
}

export function isCurrentTruth(memory: Schema<"MemorySummary">) {
  return memory.status === "ACCEPTED" && !memory.stale && (memory.in_effect ?? true);
}

const year = { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" } as const;
const ist = new Intl.DateTimeFormat("en-GB", { ...year, timeZone: "Asia/Kolkata" });
const utc = new Intl.DateTimeFormat("en-GB", { ...year, timeZone: "UTC" });
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function fmtTime(stamp?: string | null, unknown = "Unknown") {
  if (!stamp) return unknown;
  const zoned = /(?:Z|[+-]\d{2}:\d{2})$/i.test(stamp);
  const date = new Date(zoned ? stamp : `${stamp}Z`);
  if (Number.isNaN(date.valueOf())) return unknown;
  const parts = Object.fromEntries((zoned ? ist : utc).formatToParts(date).map(({ type, value }) => [type, value]));
  return `${parts.day} ${months[Number(parts.month) - 1]} ${parts.year.padStart(4, "0")}, ${parts.hour}:${parts.minute} ${zoned ? "IST" : "(timezone not given)"}`;
}

export function fmtRange(start?: string | null, end?: string | null) {
  return `${fmtTime(start)} → ${fmtTime(end, "no end recorded")}`;
}

export function fmtScope(scope: Record<string, string>) {
  return Object.keys(scope).sort().map((key) => `${key}=${scope[key]}`).join(", ") || "none";
}

export function clock(day: string, time: string) {
  return day ? `${day}T${time || "00:00"}:00+05:30` : undefined;
}
