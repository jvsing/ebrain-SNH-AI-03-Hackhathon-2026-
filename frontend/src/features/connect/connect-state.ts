import tools from "../../content/connect-tools.json";
import type { Schema } from "../../lib/api/types";

export type Tool = {
  id: string; name: string; label: string | null; steps: string[];
  command?: string; computer?: boolean; local?: boolean; soon?: boolean;
};
export type Connection = Schema<"ConnectionView">;

export const TOOLS: Tool[] = tools;

/** A web tool is offered only after the operator tested it. Local agents, "Other" and Gemini always show. */
export function visibleTools(verified: string[]): Tool[] {
  return TOOLS.filter((tool) => tool.local || tool.soon || tool.id === "other" || verified.includes(tool.id));
}

export function remoteOffered(tool: Tool, verified: string[]): boolean {
  return !tool.soon && (!tool.local || verified.includes(tool.id));
}

/** One card per tool: its live connection, otherwise the newest ended one. The API lists newest first. */
export function onePerTool(items: Connection[]): Connection[] {
  const kept = new Map<string, Connection>();
  for (const item of items) {
    const known = kept.get(item.label);
    if (!known || (known.state === "disconnected" && item.state !== "disconnected")) kept.set(item.label, item);
  }
  return [...kept.values()];
}

/** The connection this attempt is waiting for. "Other" waits for one that did not exist when the card opened. */
export function awaited(items: Connection[], tool: Tool, before: ReadonlySet<string>): Connection | undefined {
  return items.find((item) => item.state !== "disconnected" &&
    (tool.label ? item.label === tool.label : !before.has(item.id)));
}

export function cursorLink(url: string): string {
  const config = btoa(JSON.stringify({ url }));
  return `cursor://anysphere.cursor-deeplink/mcp/install?name=ebrain&config=${encodeURIComponent(config)}`;
}
