import type { Prefill } from "./add-context";
import type { Schema } from "./api/types";

export type ClaimDraft = {
  subject: string; aliases: string; predicate: string; value: string; scope: string; excerpt: string;
  polarity: Schema<"Polarity">; modality: Schema<"Modality">; temporal_kind: Schema<"TemporalKind">;
  fromDay: string; fromTime: string; toDay: string; toTime: string;
  change_hint: Schema<"ChangeHint"> | ""; depends_on: string;
};

export type Draft = {
  project: string; title: string; author: string; source_kind: Schema<"SourceKind">; source_label: string;
  origin_ref: string; content: string; unverified: boolean; echo: boolean; claims: ClaimDraft[];
};

export const MAX_CONTENT = 20_000;
export const MAX_FORM_CLAIMS = 5;
const MAX_QUOTE = 2000;
const REF = "source";

export function newClaim(prefill?: Prefill): ClaimDraft {
  return {
    subject: prefill?.subject ?? "", predicate: prefill?.predicate ?? "", scope: prefill?.scope ?? "",
    aliases: "", value: "", excerpt: "", polarity: "POSITIVE", modality: "STATEMENT", temporal_kind: "BASE",
    fromDay: "", fromTime: "", toDay: "", toTime: "", change_hint: "", depends_on: "",
  };
}

export function newDraft(prefill?: Prefill): Draft {
  return {
    project: prefill?.project ?? "general", title: "", author: "", source_kind: "USER_STATEMENT", source_label: "",
    origin_ref: "", content: "", unverified: false, echo: false, claims: [newClaim(prefill)],
  };
}

function short(text: string, max = 200) {
  const value = text.trim();
  if ([...value].length > max) throw new Error(`String should have at most ${max} characters`);
  if (!value) throw new Error("String should have at least 1 character");
  return value;
}

export function parseScope(text: string, separator = "\n") {
  const entries = new Map<string, string>();
  for (const line of text.split(separator)) {
    if (!line.trim()) continue;
    const equals = line.indexOf("=");
    const key = line.slice(0, equals).trim();
    const value = line.slice(equals + 1).trim();
    if (equals < 0 || !key || !value) throw new Error("write each scope entry as key=value");
    if (entries.has(key)) throw new Error("a scope key appears twice");
    entries.set(short(key), short(value));
  }
  if (entries.size > 8) throw new Error("Scope should have at most 8 items");
  return Object.fromEntries(entries);
}

export function parseDependencies(text: string): Schema<"SlotRef">[] {
  const lines = text.split(/\r?\n/u).filter((line) => line.trim());
  return lines.map((line) => {
    const [subject, predicate, scope, ...rest] = line.split("|").map((part) => part.trim());
    if (rest.length || !subject || !predicate) throw new Error("write each dependency as: subject | predicate | key=value; key=value");
    return { subject: short(subject), predicate: short(predicate), scope: parseScope(scope ?? "", ";") };
  });
}

function dateTime(day: string, time: string) {
  if (!day) return null;
  const timeOfDay = time || "00:00";
  const stamp = `${day}T${timeOfDay}${timeOfDay.length === 5 ? ":00" : ""}+05:30`;
  if (!Number.isFinite(Date.parse(stamp))) throw new Error("enter a valid date and time");
  return stamp;
}

function candidate(draft: ClaimDraft, content: string): Schema<"CandidateClaim"> {
  const missing = ["subject", "predicate", "value"].filter((label) => !draft[label as "subject" | "predicate" | "value"].trim());
  if (missing.length) throw new Error(`enter the ${missing.join(", ")}.`);
  const excerpt = draft.excerpt.trim() ? draft.excerpt : content;
  if ([...excerpt].length > MAX_QUOTE) throw new Error(`quote the part of the source text that supports it (up to ${MAX_QUOTE} characters).`);
  if (!content.includes(excerpt)) throw new Error("the quote must appear exactly in the source text.");
  const aliases = draft.aliases.split(",").map((entry) => entry.trim()).filter(Boolean).map((entry) => short(entry));
  if (aliases.length > 8) throw new Error("Subject aliases should have at most 8 items");
  const validFrom = dateTime(draft.fromDay, draft.fromTime);
  const validTo = dateTime(draft.toDay, draft.toTime);
  if (validFrom && validTo && Date.parse(validTo) <= Date.parse(validFrom)) throw new Error("valid_to must be after valid_from");
  if (draft.temporal_kind === "OVERRIDE" && !(validFrom && validTo)) throw new Error("an override needs a bounded valid range");
  const dependencies = parseDependencies(draft.depends_on);
  if (dependencies.length > 8) throw new Error("Depends on should have at most 8 items");
  return {
    subject: short(draft.subject), subject_aliases: aliases, predicate: short(draft.predicate), value: short(draft.value, 2000),
    scope: parseScope(draft.scope), evidence_ref: REF, excerpt, polarity: draft.polarity, modality: draft.modality,
    temporal_kind: draft.temporal_kind, valid_from: validFrom, valid_to: validTo, change_hint: draft.change_hint || null,
    depends_on: dependencies,
  };
}

export function buildSubmission(draft: Draft, nonce: string, key: string, dryRun: boolean):
  { data: Schema<"Submission">; errors?: never } | { data?: never; errors: string[] } {
  const errors: string[] = [];
  if (!draft.source_label.trim()) errors.push("Source: name the source.");
  if (!draft.content.trim()) errors.push("Source: enter the source text.");
  if ([...draft.content].length > MAX_CONTENT) errors.push(`Source: the text is longer than ${MAX_CONTENT} characters.`);
  if (errors.length) return { errors };

  const validate = <T,>(label: string, get: () => T): T | undefined => {
    try { return get(); }
    catch (error) { errors.push(`${label}: ${(error as Error).message}`); }
  };
  const optional = (value: string) => value.trim() ? short(value) : null;
  const session = validate<Schema<"SessionInput">>("Session", () => ({
    agent_kind: "WEB", external_session_id: `web-${nonce}`, title: optional(draft.title),
    project: draft.project.trim() ? short(draft.project) : "general", author_label: optional(draft.author),
  }));
  const evidence = validate<Schema<"EvidenceInput">>("Source", () => ({
    ref: REF, source_kind: draft.source_kind, source_label: short(draft.source_label), content: draft.content,
    origin_ref: optional(draft.origin_ref), declared_trust: draft.unverified ? "UNVERIFIED" : null,
    is_ebrain_echo: draft.echo, derived_from_evidence_id: null,
  }));
  if (draft.claims.length > MAX_FORM_CLAIMS) errors.push(`Enter up to ${MAX_FORM_CLAIMS} claims.`);
  const candidates = draft.claims.flatMap((claim, index) => {
    const parsed = validate(`Claim ${index + 1}`, () => candidate(claim, draft.content));
    return parsed ? [parsed] : [];
  });
  if (errors.length || !session || !evidence) return { errors };
  return { data: { session, evidence: [evidence], candidates, idempotency_key: key, dry_run: dryRun } };
}

function pythonJson(value: unknown): string {
  if (typeof value === "string") {
    return JSON.stringify(value).replace(/[\u007f-\uffff]/g, (character) => `\\u${character.charCodeAt(0).toString(16).padStart(4, "0")}`);
  }
  if (Array.isArray(value)) return `[${value.map(pythonJson).join(", ")}]`;
  if (value && typeof value === "object") {
    const object = value as Record<string, unknown>;
    return `{${Object.keys(object).sort().map((key) => `${pythonJson(key)}: ${pythonJson(object[key])}`).join(", ")}}`;
  }
  return JSON.stringify(value);
}

export function submissionIdentity(submission: Schema<"Submission">) {
  const { agent_kind, title, project, author_label } = submission.session;
  return pythonJson({ session: { agent_kind, title, project, author_label }, evidence: submission.evidence, candidates: submission.candidates });
}

function hex(data: Uint8Array) {
  return Array.from(data, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export function randomHex(bytes: number) {
  return hex(crypto.getRandomValues(new Uint8Array(bytes)));
}

export async function saveKey(nonce: string, identity: string) {
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(identity));
  return `web-${nonce}-${hex(new Uint8Array(hash)).slice(0, 32)}`;
}
