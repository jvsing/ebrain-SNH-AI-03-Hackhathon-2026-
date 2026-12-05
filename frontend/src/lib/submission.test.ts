import { describe, expect, it } from "vitest";
import fixtures from "./submission-fixtures.json";
import { buildSubmission, type Draft, saveKey, submissionIdentity } from "./submission";

describe("Streamlit form parity", () => {
  for (const entry of fixtures.cases) {
    it(entry.name, async () => {
      const result = buildSubmission(entry.draft as Draft, fixtures.nonce, "probe-key-only", true);
      if (entry.payload) {
        expect(result.data).toEqual(entry.payload);
        expect(await saveKey(fixtures.nonce, submissionIdentity(result.data!))).toBe(entry.save_key);
      } else expect(result.errors).toEqual(entry.errors);
    });
  }
});
