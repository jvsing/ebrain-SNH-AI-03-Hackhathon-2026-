import { describe, expect, it } from "vitest";
import { clock, fmtScope, fmtTime, statusLabel, words } from "./format";

describe("Streamlit wording", () => {
  it("only calls an accepted, fresh, in-effect memory current", () => {
    expect(statusLabel("ACCEPTED")).toBe("● Accepted · current");
    expect(statusLabel("ACCEPTED", false, true)).toBe("● Accepted at the selected times");
    expect(statusLabel("ACCEPTED", false, false, false)).toBe("◌ Accepted · not in effect now (not current truth)");
    expect(statusLabel("ACCEPTED", true)).toBe("◌ Stale · Needs review (not current truth)");
    expect(statusLabel("QUARANTINED", true)).toBe("▢ Quarantined · stale");
  });

  it("preserves the two clocks, exact IST display, scope and enum casing", () => {
    expect(clock("2026-09-19", "")).toBe("2026-09-19T00:00:00+05:30");
    expect(clock("", "08:00")).toBeUndefined();
    expect(fmtTime("2026-09-19T20:01:00Z")).toBe("20 Sep 2026, 01:31 IST");
    expect(fmtTime("2026-09-19T20:01:00")).toBe("19 Sep 2026, 20:01 (timezone not given)");
    expect(fmtScope({ environment: "production", component: "api" })).toBe("component=api, environment=production");
    expect(words("NEEDS_REVIEW")).toBe("Needs review");
  });
});
