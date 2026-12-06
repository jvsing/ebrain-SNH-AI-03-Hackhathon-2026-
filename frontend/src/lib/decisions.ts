import labels from "../content/decision-labels.json";
import type { Schema } from "./api/types";

export function decisionCopy(decision: Pick<Schema<"DecisionView">, "explanation"> & { action: string }) {
  const copy = Object.hasOwn(labels.actions, decision.action)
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
