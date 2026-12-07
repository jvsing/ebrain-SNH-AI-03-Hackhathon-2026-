import { describe, expect, it } from "vitest";
import { awaited, cursorLink, onePerTool, TOOLS, visibleTools, type Connection } from "./connect-state";

const row = (id: string, label: string, state: Connection["state"]): Connection => ({
  id, label, state, created_at: "2026-12-07T00:00:00Z", last_used_at: null, last_write_at: null,
});

describe("connect state", () => {
  it("hides web tools until they are verified", () => {
    expect(visibleTools([]).map((tool) => tool.id)).toEqual(["claude-code", "codex", "other", "gemini"]);
    expect(visibleTools(["claude"]).map((tool) => tool.id)).toContain("claude");
  });

  it("shows one card per tool, preferring a live connection", () => {
    const items = [row("a", "Claude", "disconnected"), row("b", "Claude", "working"), row("c", "Cursor", "disconnected")];
    expect(onePerTool(items).map((item) => item.id)).toEqual(["b", "c"]);
  });

  it("waits for the named tool, or for a new one under Other", () => {
    const claude = TOOLS.find((tool) => tool.id === "claude")!;
    const other = TOOLS.find((tool) => tool.id === "other")!;
    const items = [row("old", "Claude", "disconnected"), row("new", "Other: Owl", "connected")];
    expect(awaited(items, claude, new Set())).toBeUndefined();
    expect(awaited(items, other, new Set(["old"]))?.id).toBe("new");
    expect(awaited(items, other, new Set(["old", "new"]))).toBeUndefined();
  });

  it("builds the Cursor link from the address only", () => {
    const config = new URL(cursorLink("https://x.example/mcp")).searchParams.get("config")!;
    expect(JSON.parse(atob(config))).toEqual({ url: "https://x.example/mcp" });
  });
});
