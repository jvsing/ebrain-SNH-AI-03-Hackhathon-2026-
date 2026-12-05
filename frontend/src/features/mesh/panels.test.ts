import { describe, expect, it } from "vitest";
import type { Schema } from "../../lib/api/types";
import fixtures from "./fixtures.json";
import { detailData, detailMessage, findData, remember } from "./panels";
import { detailView, findView, inAppQuery, meshHeight, offeredLinks, parseMeshEvent, safeOpenPath, viewModel } from "./view-model";

const graph = fixtures.graph as Schema<"GraphPayload">;
const snapshot = fixtures.snapshot as Schema<"Snapshot">;
const detail = fixtures.detail as Schema<"MemoryDetail">;
const found = remember(fixtures.request as Schema<"AskRequest">, fixtures.result as Schema<"AskResult">)!;

describe("the shared Mesh contract", () => {
  it("matches the Streamlit graph and panel fixtures exactly", () => {
    expect(viewModel(graph)).toEqual(fixtures.expected.graph);
    expect(findData(7, found, snapshot, graph)).toEqual(fixtures.expected.find);
    expect(findData(7, found, { ...snapshot, unavailable: true }, graph)).toEqual(fixtures.expected.gone);
    expect(detailData(8, detail)).toEqual(fixtures.expected.detail);
    expect(detailMessage(8, detail.memory.memory_id)).toEqual(fixtures.expected.missing);
  });

  it("accepts only the component's expected events and opens only links currently offered", () => {
    const uuid = detail.memory.memory_id;
    const target = `/?memory=${uuid}`;
    const view = viewModel(graph);
    const also = offeredLinks(findView(findData(7, found, snapshot, graph)), detailView(detailData(8, detail)));
    expect(inAppQuery(target, view, also)).toEqual({ kind: "memory", id: uuid });
    expect(inAppQuery(`/?memory=${uuid}&embed=true`, view, also)).toBeUndefined();
    expect(inAppQuery("/?memory=00000000-0000-0000-0000-000000000000", view, also)).toBeUndefined();
    for (const value of ["//outside.example", "/\\outside.example", "/\t/outside.example", "https://outside.example", "/".repeat(2049)]) {
      expect(safeOpenPath(value)).toBeNull();
    }
    expect(parseMeshEvent("open", uuid)).toEqual({ kind: "open", value: uuid });
    expect(parseMeshEvent("open", ` ${uuid}`)).toEqual({ kind: "invalid", value: "open" });
    expect(parseMeshEvent("close", "detail")).toEqual({ kind: "close", value: "detail" });
    expect(parseMeshEvent("find", { question: " runtime ", project: null, scope: { component: "api" } })).toEqual({
      kind: "find", value: { question: "runtime", project: null, scope: { component: "api" } },
    });
    expect(parseMeshEvent("find", { question: "runtime", extra: true })).toEqual({ kind: "invalid", value: "find" });
    expect(parseMeshEvent("unknown", "anything")).toBeUndefined();
    expect([meshHeight(2), meshHeight(), meshHeight(2000)]).toEqual([360, 640, 1600]);
  });
});
