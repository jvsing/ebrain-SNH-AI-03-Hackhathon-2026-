import type { Schema } from "../../lib/api/types";

/** Chat exports are read here, in the browser. The file itself never reaches the server. */
export type Part = Schema<"ImportPartInput">;
export type ChatKind = "CHATGPT" | "CLAUDE_AI";

export const MAX_FILE = 200 * 1024 * 1024;
export const MAX_PARTS = 200;
export const CHUNK = 20_000;
export const PARSER_VERSION: Record<ChatKind, string> = { CHATGPT: "chatgpt-1", CLAUDE_AI: "claude-1" };

export class ExportProblem extends Error {}

type Message = { role: "User" | "Assistant"; text: string };
type Conversation = { id: string; title: string; updated: number; messages: Message[] };
type Json = Record<string, unknown>;

const object = (value: unknown): Json => value !== null && typeof value === "object" && !Array.isArray(value) ? value as Json : {};
const string = (value: unknown) => typeof value === "string" ? value : "";

function unrecognised(kind: ChatKind): ExportProblem {
  const name = kind === "CHATGPT" ? "ChatGPT" : "Claude";
  return new ExportProblem(`This is not a ${name} conversations.json file. Unzip your export and choose conversations.json.`);
}

function chatgpt(raw: Json): Conversation {
  const mapping = object(raw.mapping);
  const path: Json[] = [];
  const visited = new Set<string>();
  let node = string(raw.current_node);
  while (node && mapping[node] && !visited.has(node)) {
    visited.add(node);
    path.push(object(mapping[node]));
    node = string(object(mapping[node]).parent);
  }
  const nodes = path.length ? path.reverse() : Object.values(mapping).map(object)
    .sort((a, b) => Number(object(a.message).create_time ?? 0) - Number(object(b.message).create_time ?? 0));
  const messages: Message[] = [];
  for (const entry of nodes) {
    const message = object(entry.message);
    const role = string(object(message.author).role);
    const parts = object(message.content).parts;
    const text = Array.isArray(parts) ? parts.filter((part) => typeof part === "string").join("\n").trim() : "";
    if (text && (role === "user" || role === "assistant")) messages.push({ role: role === "user" ? "User" : "Assistant", text });
  }
  return {
    id: string(raw.id) || string(raw.conversation_id) || string(raw.title),
    title: string(raw.title), updated: Number(raw.update_time ?? raw.create_time ?? 0) * 1000, messages,
  };
}

function claude(raw: Json): Conversation {
  const messages: Message[] = [];
  for (const item of Array.isArray(raw.chat_messages) ? raw.chat_messages : []) {
    const message = object(item);
    const content = Array.isArray(message.content) ? message.content.map(object)
      .filter((block) => block.type === "text").map((block) => string(block.text)).join("\n") : "";
    const text = (content || string(message.text)).trim();
    const sender = string(message.sender);
    if (text && (sender === "human" || sender === "assistant")) messages.push({ role: sender === "human" ? "User" : "Assistant", text });
  }
  return {
    id: string(raw.uuid), title: string(raw.name),
    updated: Date.parse(string(raw.updated_at) || string(raw.created_at)) || 0, messages,
  };
}

/** Lines of one conversation in pieces of at most `size` characters, each starting with whose words it holds. */
export function chunks(messages: Message[], size = CHUNK): string[] {
  const pieces: string[] = [];
  let current = "";
  for (const { role, text } of messages) {
    // Indented continuation lines can never pass for another speaker.
    let rest = `${role}: ${text.replaceAll("\n", "\n  ")}\n`;
    while (rest) {
      if (current.length + rest.length <= size) {
        current += rest;
        break;
      }
      if (current) {
        pieces.push(current);
        current = "";
        continue;
      }
      let cut = rest.lastIndexOf("\n", size - 1) + 1;
      if (cut <= role.length + 2) cut = size;
      pieces.push(rest.slice(0, cut));
      const tail = rest.slice(cut);
      rest = tail && `${role}: ${tail.trimStart()}`;
    }
  }
  if (current) pieces.push(current);
  return pieces;
}

export function parseExport(kind: ChatKind, text: string): { parts: Part[]; conversations: number; left: number } {
  if (text.startsWith("PK")) throw new ExportProblem("This is a zip file. Unzip it and choose conversations.json.");
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw unrecognised(kind);
  }
  const key = kind === "CHATGPT" ? "mapping" : "chat_messages";
  if (!Array.isArray(data) || (data.length && !data.some((item) => key in object(item)))) throw unrecognised(kind);
  const found = data.map((item) => (kind === "CHATGPT" ? chatgpt : claude)(object(item)))
    .filter((conversation) => conversation.messages.length)
    .sort((a, b) => b.updated - a.updated);
  if (!found.length) throw new ExportProblem("0 conversations with text were found in this file.");
  const parts: Part[] = [];
  let used = 0;
  for (const conversation of found) {
    const pieces = chunks(conversation.messages);
    if (parts.length + pieces.length > MAX_PARTS) break;
    used += 1;
    for (const content of pieces) {
      parts.push({
        source_label: conversation.title.trim().slice(0, 200) || "Untitled chat",
        origin_ref: `${kind === "CHATGPT" ? "chatgpt" : "claude"}:${conversation.id}`.slice(0, 200),
        source_date: conversation.updated > 0 ? new Date(conversation.updated).toISOString() : null,
        content,
      });
    }
  }
  return { parts, conversations: used, left: found.length - used };
}

/** Groups of at most 20 parts and about 2.5 MB, inside the server's request limits. */
export function batches(parts: Part[]): Part[][] {
  const out: Part[][] = [];
  let size = 0;
  for (const part of parts) {
    const bytes = new TextEncoder().encode(JSON.stringify(part)).length;
    const last = out.at(-1);
    if (!last || last.length >= 20 || size + bytes > 2_500_000) {
      out.push([part]);
      size = bytes;
    } else {
      last.push(part);
      size += bytes;
    }
  }
  return out;
}
