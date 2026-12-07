import type { Schema } from "../../lib/api/types";
import { fmtRange, fmtScope, fmtTime, words } from "../../lib/format";

type Ask = Schema<"AskRequest">;
type Memory = Schema<"MemorySummary">;
type Evidence = Schema<"EvidenceView">;

export const BAD_SEARCH_TEXT = "That search could not be run.";
export const SEARCH_UNAVAILABLE_TEXT = "Search is unavailable. Try again.";
export const CHANGED_TEXT = "Your memory changed since this search. Search again.";
export const GONE_TEXT = "Part of what answered this is no longer available.";
export const NO_RECORD_TEXT = "This record is not available.";

export type Found = {
  request: Ask; snapshotId: string; answerIds: string[]; needsContext: string[]; unknown: boolean;
};

export function remember(request: Ask, result: Schema<"AskResult">): Found | null {
  if (result.snapshot_id === null) return null;
  return {
    request,
    snapshotId: result.snapshot_id,
    answerIds: result.answers.map((memory) => memory.memory_id),
    needsContext: result.needs_context ?? [],
    unknown: result.unknown,
  };
}

function asked(request: Ask) {
  return { question: request.question, project: request.project ?? null, scope: request.scope ?? {} };
}

export function findMessage(seq: number, message: string, request?: Ask) {
  return { seq, ...(request ? asked(request) : {}), message };
}

const title = (memory: Memory) => `${memory.subject} · ${memory.predicate}: ${memory.value}`;
const openPath = (memoryId: string) => `/?memory=${memoryId}`;

function answer(memory: Memory, evidence: Evidence[], inView: boolean) {
  const ranked = [...evidence].sort((a, b) => Number(b.role === "SUPPORTS") - Number(a.role === "SUPPORTS"));
  return {
    memory_id: memory.memory_id, title: title(memory), status: memory.status, confidence: memory.confidence,
    stale: memory.stale, context: Object.keys(memory.scope).length ? `${memory.project} · ${fmtScope(memory.scope)}` : memory.project,
    in_view: inView, open_path: openPath(memory.memory_id),
    quotes: ranked.slice(0, 3).map((item) => ({
      excerpt: item.excerpt, source_label: item.source_label, source: item.agent_label ?? words(item.agent_kind),
      observed_at: fmtTime(item.observed_at), role: item.role,
    })),
  };
}

export function findData(seq: number, found: Found, snapshot: Schema<"Snapshot">, graph: Schema<"GraphPayload">) {
  const stored = new Map<string, { memory: Memory; evidence: Evidence[] }>();
  let last: Evidence[] | undefined;
  for (const item of snapshot.items) {
    if (item.memory) {
      last = [];
      stored.set(item.memory.memory_id, { memory: item.memory, evidence: last });
    } else if (item.evidence) last?.push(item.evidence);
  }
  if (snapshot.unavailable || snapshot.snapshot_id !== found.snapshotId || found.answerIds.some((id) => !stored.has(id))) {
    return findMessage(seq, GONE_TEXT, found.request);
  }
  const inView = new Set(graph.nodes.filter((node) => node.kind === "MEMORY").map((node) => node.memory_id));
  return {
    seq, ...asked(found.request), unknown: found.unknown, needs_context: found.needsContext,
    answers: found.answerIds.map((id) => {
      const item = stored.get(id)!;
      return answer(item.memory, item.evidence, inView.has(id));
    }),
    evidence_path: `/?snapshot=${found.snapshotId}`, message: null,
  };
}

export function detailMessage(seq: number, memoryId: string) {
  return { seq, memory_id: memoryId, message: NO_RECORD_TEXT };
}

export function detailData(seq: number, detail: Schema<"MemoryDetail">) {
  const { memory, versions, evidence, relations } = detail;
  return {
    seq, memory_id: memory.memory_id, title: title(memory), status: memory.status, confidence: memory.confidence,
    stale: memory.stale, in_effect: memory.in_effect ?? true, explanation: memory.explanation, project: memory.project,
    scope: fmtScope(memory.scope), valid: fmtRange(memory.valid_from, memory.valid_to),
    versions: versions.map((item) => ({
      status: item.status, confidence: item.confidence, valid: fmtRange(item.valid_from, item.valid_to),
      known: `${fmtTime(item.known_from)} → ${fmtTime(item.known_to, "still known")}`, explanation: item.explanation,
    })),
    evidence: evidence.map((item) => ({
      evidence_id: item.evidence_id, excerpt: item.excerpt, source_label: item.source_label, source_kind: words(item.source_kind),
      agent: item.agent_label ?? words(item.agent_kind), trust: words(item.trust_class), observed_at: fmtTime(item.observed_at),
      role: item.role, independent: item.independent, echo: item.is_ebrain_echo,
    })),
    relations, open_path: openPath(memory.memory_id), message: null,
  };
}

export type FindPanel = ReturnType<typeof findData>;
export type DetailPanel = ReturnType<typeof detailData> | ReturnType<typeof detailMessage>;
