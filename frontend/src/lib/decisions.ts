import labels from "../content/decision-labels.json";
import reasons from "../content/decision-reasons.json";
import type { Schema } from "./api/types";

const knownReasons = new Set(reasons);

export function decisionCopy(decision: Pick<Schema<"DecisionView">, "explanation" | "reason_code"> & { action: string }) {
  const copy = knownReasons.has(decision.reason_code) && Object.hasOwn(labels.actions, decision.action)
    ? labels.actions[decision.action as keyof typeof labels.actions]
    : { label: "Recorded outcome", changed: undefined };
  return { ...copy, why: decision.explanation };
}

export function statusDescription(status: Schema<"ClaimStatus">) {
  return labels.statuses[status];
}

export function relationSentence(relation: Pick<Schema<"RelationView">, "type" | "direction">) {
  return labels.relations[relation.type][relation.direction];
}
