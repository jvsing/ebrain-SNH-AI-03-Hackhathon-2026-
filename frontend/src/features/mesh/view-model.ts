import type { Schema } from "../../lib/api/types";
import { isRecordId, recordTarget } from "../../lib/links";
import type { DetailPanel, FindPanel } from "./panels";

type Graph = Schema<"GraphPayload">;

export function safeOpenPath(path: unknown): string | null {
  if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//") || path.length > 2048) return null;
  if (path.includes("\\") || Array.from(path).some((char) => char <= " " || char === "\x7f")) return null;
  return path;
}

export function viewModel(graph: Graph) {
  const view: Omit<Graph, "generated_at"> & Partial<Pick<Graph, "generated_at">> = { ...graph };
  delete view.generated_at;
  return { ...view, nodes: graph.nodes.map((node) => {
    const path = safeOpenPath(node.open_path);
    return { ...node, open_path: path, open_path_rejected: node.open_path != null && path === null };
  }) };
}

export function findView(find: FindPanel) {
  return "answers" in find && find.answers !== undefined ? {
    ...find, evidence_path: safeOpenPath(find.evidence_path),
    answers: find.answers.map((item) => ({ ...item, open_path: safeOpenPath(item.open_path) })),
  } : find;
}

export function detailView(detail: DetailPanel) {
  return "open_path" in detail && detail.open_path !== undefined ? { ...detail, open_path: safeOpenPath(detail.open_path) } : detail;
}

export function offeredLinks(find?: ReturnType<typeof findView>, detail?: ReturnType<typeof detailView>) {
  const recordPath = detail && "open_path" in detail ? detail.open_path : undefined;
  const results = find && "answers" in find && find.answers ? [find.evidence_path, ...find.answers.map((answer) => answer.open_path)] : [];
  return [...results, recordPath]
    .filter((path): path is string => typeof path === "string");
}

export function inAppQuery(target: unknown, view: ReturnType<typeof viewModel>, also: Iterable<string> = []) {
  const path = safeOpenPath(target);
  if (!path || !(view.nodes.some((node) => node.open_path === path) || new Set(also).has(path))) return;
  const pieces = /^\/\?([^#]+)$/.exec(path);
  if (!pieces) return;
  return recordTarget("/", `?${pieces[1]}`);
}

type MeshEvent = { kind: "find"; value: Schema<"AskRequest"> } | { kind: "open"; value: string }
  | { kind: "close"; value: "find" | "detail" } | { kind: "invalid"; value: "find" | "open" };

function object(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function text(value: unknown, max: number): value is string {
  return typeof value === "string" && !/[\uD800-\uDFFF]/u.test(value) && Array.from(value).length <= max;
}

function search(value: unknown): Schema<"AskRequest"> | undefined {
  if (!object(value) || Object.keys(value).sort().join(" ") !== "project question scope") return;
  if (!text(value.question, 500) || !value.question.trim()) return;
  if (value.project !== null && (typeof value.project !== "string" || /[\uD800-\uDFFF]/u.test(value.project))) return;
  if (!object(value.scope) || Object.keys(value.scope).length > 8) return;
  const entries = new Map<string, string>();
  for (const [key, scoped] of Object.entries(value.scope)) {
    if (!text(key.trim(), 200) || !key.trim() || typeof scoped !== "string" || !text(scoped.trim(), 200) || !scoped.trim()) return;
    entries.set(key.trim(), scoped.trim());
  }
  return { question: value.question.trim(), project: value.project, scope: Object.fromEntries(entries) };
}

export function parseMeshEvent(name: string, value: unknown): MeshEvent | undefined {
  if (name === "find") {
    const parsed = search(value);
    return parsed ? { kind: "find", value: parsed } : { kind: "invalid", value: "find" };
  }
  if (name === "open") return typeof value === "string" && isRecordId(value)
    ? { kind: "open", value } : { kind: "invalid", value: "open" };
  if (name === "close" && (value === "find" || value === "detail")) return { kind: "close", value };
}

export function meshHeight(size = 640) {
  return Math.min(1600, Math.max(360, size));
}
