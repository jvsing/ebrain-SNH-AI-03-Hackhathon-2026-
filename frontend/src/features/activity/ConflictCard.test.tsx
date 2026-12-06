// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import type { Schema } from "../../lib/api/types";
import ConflictCard from "./ConflictCard";

type Kind = Schema<"Conflict">["kind"];

function makeSide(kind: Kind, id: string, explanation: string): Schema<"ConflictSide"> {
  const quote: Schema<"EvidenceView"> = {
    evidence_id: "source-1", session_id: "session-1", agent_kind: "CODEX",
    source_kind: "DOCUMENT", source_label: "Synthetic log", trust_class: "TRUSTED",
    author_label: null, origin_ref: null, observed_at: "2026-12-01T00:00:00Z", excerpt: "Synthetic quote.",
    role: "SUPPORTS", independent: true, is_ebrain_echo: false,
  };
  return {
    memory: {
      memory_id: id, project: "example", subject: "Queue", predicate: "region", value: id, scope: {},
      layer: "BASE", status: kind, confidence: "MEDIUM", stale: false, reason_code: "EXAMPLE",
      explanation, valid_from: null, valid_to: null, in_effect: false,
    },
    evidence: [quote, { ...quote, evidence_id: "echo-1", is_ebrain_echo: true }],
  };
}

function show(kind: Kind, sides: Schema<"ConflictSide">[]) {
  return render(<MemoryRouter><QueryClientProvider client={new QueryClient()}>
    <ConflictCard item={{ subject: "Queue", predicate: "region", scope: {}, kind, sides }} onAdd={() => {}} />
  </QueryClientProvider></MemoryRouter>);
}

afterEach(cleanup);

it.each([
  ["DISPUTED", "2 sources give different values for this.", "New qualifying evidence can change the result."],
  ["QUARANTINED", "This claim is held and not treated as true.", "Stronger or independent evidence"],
  ["NEEDS_REVIEW", "This memory needs review and is not treated as current truth.", "until evidence reconfirms it."],
] as const)("explains %s without opening details", (kind, what, next) => {
  const reason = "This explanation came from the backend.";
  const sides = [makeSide(kind, "left", reason)];
  if (kind === "DISPUTED") sides.push(makeSide(kind, "right", reason));
  show(kind, sides);
  expect(screen.getByText(what)).toBeTruthy();
  expect(screen.getByText(next, { exact: false })).toBeTruthy();
  expect(screen.getByText(reason, { selector: "dd:not(details dd)" })).toBeTruthy();
  expect(screen.getByText("Scope: not specified")).toBeTruthy();
  expect(screen.getByText("Valid: unknown")).toBeTruthy();
  expect(screen.getAllByText("1 source · Trusted", { exact: false })).toHaveLength(sides.length);
  expect(screen.queryByRole("button", { name: /pick|override|resolve/i })).toBeNull();
});

it("handles three sides, differing explanations, and empty or echo-only provenance", () => {
  const kind = "DISPUTED";
  const first = makeSide(kind, "left", "Left engine explanation.");
  const second = makeSide(kind, "middle", "Middle engine explanation.");
  const third = makeSide(kind, "right", "Right engine explanation.");
  show(kind, [{ ...first, evidence: [] }, { ...second, evidence: second.evidence.slice(1) }, third]);
  expect(screen.getByRole("heading", { name: "Side 3" })).toBeTruthy();
  expect(screen.getByText("Left engine explanation.", { selector: "p" })).toBeTruthy();
  expect(screen.getByText("No evidence available")).toBeTruthy();
  expect(screen.getByText("No non-echo sources")).toBeTruthy();
});
