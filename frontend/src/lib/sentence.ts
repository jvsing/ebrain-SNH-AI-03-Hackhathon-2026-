import type { Schema } from "./api/types";

type Topic = { project: string; subject: string; predicate: string; scope: Record<string, string> };

/** "log retention of test project", with any context that is not just the project name. */
export function topicOf({ project, subject, predicate, scope }: Topic) {
  const context = Object.keys(scope).sort().filter((key) => !(key === "project" && scope[key] === project))
    .map((key) => `${key.replaceAll("_", " ")}: ${scope[key]}`);
  return `${predicate.replaceAll("_", " ")} of ${subject}${context.length ? ` (${context.join(", ")})` : ""}`;
}

const VERBS: Record<Schema<"ClaimStatus">, string> = {
  ACCEPTED: "is", HISTORICAL: "was", PROPOSAL: "is proposed as", REJECTED: "was not accepted as",
  QUARANTINED: "is claimed, but not confirmed, as", DISPUTED: "is disputed. One answer is",
  NEEDS_REVIEW: "was last known as", RETRACTED: "was wrongly recorded as",
};

/** A stored value said as a sentence, so that "11 days" is never shown without what it is. */
export function sentenceParts(memory: Schema<"MemorySummary">) {
  const topic = topicOf(memory);
  const current = memory.status !== "ACCEPTED" || (memory.in_effect ?? true);
  const status = memory.status === "ACCEPTED" && memory.stale ? "NEEDS_REVIEW" : memory.status;
  return {
    lead: `${topic.charAt(0).toUpperCase()}${topic.slice(1)} ${current ? VERBS[status] : "is not currently"}`,
    value: memory.value,
  };
}
