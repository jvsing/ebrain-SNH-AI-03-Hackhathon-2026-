import { describe, expect, it } from "vitest";
import labels from "../content/decision-labels.json";
import { decisionCopy, relationSentence, statusDescription } from "./decisions";

describe("decision copy", () => {
  it.each(Object.entries(labels.actions))("labels the %s outcome and preserves the explanation", (action, copy) => {
    const explanation = "Source text.\nKeep spacing intact.";
    expect(decisionCopy({ action, explanation, reason_code: "NEW_KNOWLEDGE" })).toEqual({ ...copy, why: explanation });
  });

  it.each(["FUTURE_ACTION", "constructor"])("uses a neutral label for %s", (action) => {
    expect(decisionCopy({ action, explanation: "Future reason.", reason_code: "NEW_KNOWLEDGE" }))
      .toEqual({ label: "Recorded outcome", changed: undefined, why: "Future reason." });
  });

  it("keeps the explanation for a recognized action with an unfamiliar reason", () => {
    expect(decisionCopy({ action: "ACCEPT", explanation: "Future reason.", reason_code: "FUTURE_REASON" }))
      .toEqual({ label: "Recorded outcome", changed: undefined, why: "Future reason." });
  });

  it("describes recorded status and the direction of a relation", () => {
    expect(statusDescription("ACCEPTED")).toBe("Accepted as current knowledge when in effect.");
    expect(relationSentence({ type: "SUPERSEDES", direction: "IN" })).toBe("The other record replaces this one.");
  });
});
