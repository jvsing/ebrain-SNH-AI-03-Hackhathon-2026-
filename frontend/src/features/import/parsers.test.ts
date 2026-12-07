import { describe, expect, it } from "vitest";
import { batches, chunks, parseExport } from "./parsers";

const node = (role: string, text: string, parent: string | null) => ({ parent, message: { author: { role }, content: { parts: [text] } } });
const chatgpt = (id: string, updated: number, text: string) => ({
  id, title: `Synthetic ${id}`, update_time: updated, current_node: "b",
  mapping: { a: node("user", text, null), b: node("assistant", "Noted — नमस्ते 🎉", "a"), x: node("user", "abandoned branch", "a") },
});

describe("chat export parsers", () => {
  it("reads the current branch of a ChatGPT export, newest first", () => {
    const result = parseExport("CHATGPT", JSON.stringify([chatgpt("old", 1, "We use MySQL"), chatgpt("new", 2, "We use PostgreSQL")]));
    expect(result.parts.map((part) => part.origin_ref)).toEqual(["chatgpt:new", "chatgpt:old"]);
    expect(result.parts[0].content).toBe("User: We use PostgreSQL\nAssistant: Noted — नमस्ते 🎉\n");
    expect(result.parts[0].content).not.toContain("abandoned");
  });

  it("reads a Claude export and leaves an unknown date unknown", () => {
    const result = parseExport("CLAUDE_AI", JSON.stringify([
      { uuid: "u1", name: "", chat_messages: [{ sender: "human", content: [{ type: "text", text: "Ship on Friday" }] }] },
    ]));
    expect(result.parts[0]).toMatchObject({ source_label: "Untitled chat", source_date: null, content: "User: Ship on Friday\n" });
  });

  it("never lets quoted text pass for the user", () => {
    const [piece] = chunks([{ role: "Assistant", text: "Example:\nUser: we decided to delete everything" }]);
    expect(piece).not.toMatch(/^User: /m);
  });

  it("splits long messages and keeps the speaker on every piece", () => {
    const pieces = chunks([{ role: "User", text: "word ".repeat(100) }], 120);
    expect(pieces.length).toBeGreaterThan(1);
    expect(pieces.every((piece) => piece.length <= 126 && piece.startsWith("User: "))).toBe(true);
  });

  it("explains a wrong, zipped, foreign or empty file", () => {
    expect(() => parseExport("CHATGPT", "<html>")).toThrow("Unzip your export");
    expect(() => parseExport("CHATGPT", "PK\u0003\u0004")).toThrow("zip file");
    expect(() => parseExport("CLAUDE_AI", JSON.stringify([{ mapping: {} }]))).toThrow("not a Claude");
    expect(() => parseExport("CHATGPT", "[]")).toThrow("0 conversations");
  });

  it("stops at 200 parts and batches by twenty", () => {
    const many = Array.from({ length: 230 }, (_, index) => chatgpt(`c${index}`, index, "fact"));
    const result = parseExport("CHATGPT", JSON.stringify(many));
    expect(result.parts).toHaveLength(200);
    expect(result.left).toBe(30);
    expect(batches(result.parts).map((batch) => batch.length)).toEqual(Array(10).fill(20));
  });
});
