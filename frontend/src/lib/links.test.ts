import { describe, expect, it } from "vitest";
import { recordTarget } from "./links";

const id = "12345678-1234-4567-89ab-123456789abc";

describe("recognised record links", () => {
  it("accepts a single canonical link and both record routes", () => {
    expect(recordTarget("/", `?memory=${id}`)).toEqual({ id, kind: "memory" });
    expect(recordTarget(`/records/snapshot/${id}`, "")).toEqual({ id, kind: "snapshot" });
  });

  it("ignores duplicate, malformed and foreign targets", () => {
    for (const query of [`?memory=${id}&snapshot=${id}`, `?memory=${id.toUpperCase()}`, "?next=//outside.example"]) {
      expect(recordTarget("/", query)).toBeUndefined();
    }
    expect(recordTarget("/activity/history", `?memory=${id}`)).toBeUndefined();
  });
});
