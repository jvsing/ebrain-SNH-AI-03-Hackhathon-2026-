import { expect, it } from "vitest";
import type { Schema } from "./api/types";
import { sentenceParts, topicOf } from "./sentence";

const memory: Schema<"MemorySummary"> = {
  memory_id: "m", project: "demo", subject: "test project", predicate: "log_retention", value: "11 days",
  scope: { project: "demo", environment: "production" }, layer: "BASE", status: "ACCEPTED", confidence: "MEDIUM",
  stale: false, reason_code: "X", explanation: "", valid_from: null, valid_to: null, in_effect: true,
};

it("names the topic and leaves out a scope that only repeats the project", () => {
  expect(topicOf(memory)).toBe("log retention of test project (environment: production)");
});

it("never words a record that is not current as current", () => {
  expect(sentenceParts(memory).lead).toMatch(/\) is$/);
  expect(sentenceParts({ ...memory, status: "HISTORICAL" }).lead).toMatch(/\) was$/);
  expect(sentenceParts({ ...memory, stale: true }).lead).toMatch(/was last known as$/);
  expect(sentenceParts({ ...memory, in_effect: false }).lead).toMatch(/is not currently$/);
});
