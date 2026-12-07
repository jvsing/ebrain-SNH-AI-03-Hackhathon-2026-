// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import type { Schema } from "../../lib/api/types";
import ConflictCard, { SolvedCard } from "./ConflictCard";

type Kind = Schema<"Conflict">["kind"];

function makeSide(status: Schema<"ClaimStatus">, value: string, reason = "EXAMPLE"): Schema<"ConflictSide"> {
  const quote: Schema<"EvidenceView"> = {
    evidence_id: `source-${value}`, session_id: `session-${value}`, agent_kind: "CODEX",
    source_kind: "DOCUMENT", source_label: "Synthetic log", trust_class: "TRUSTED",
    author_label: null, origin_ref: null, observed_at: "2026-12-01T00:00:00Z", excerpt: `Quote for ${value}.`,
    role: "SUPPORTS", independent: true, is_ebrain_echo: false,
  };
  return {
    memory: {
      memory_id: value, project: "example", subject: "Queue", predicate: "region", value, scope: {},
      layer: "BASE", status, confidence: "MEDIUM", stale: false, reason_code: reason,
      explanation: "Backend explanation.", valid_from: null, valid_to: null, in_effect: true,
    },
    evidence: [quote],
  };
}

function show(kind: Kind, sides: Schema<"ConflictSide">[]) {
  return render(<MemoryRouter><QueryClientProvider client={new QueryClient()}>
    <ConflictCard item={{ subject: "Queue", predicate: "region", scope: {}, kind, sides }} onAdd={() => {}} />
  </QueryClientProvider></MemoryRouter>);
}

afterEach(cleanup);

it("puts one card per answer under a plain summary", () => {
  show("DISPUTED", ["east", "west", "north"].map((value) => makeSide("DISPUTED", value)));
  expect(screen.getByText("There are 3 different answers for the region of Queue: east, west, north.")).toBeTruthy();
  expect(screen.getByText("so E-BRAIN did not pick one", { exact: false })).toBeTruthy();
  expect(screen.getAllByRole("button", { name: "Choose this" })).toHaveLength(3);
  expect(screen.getAllByRole("link", { name: "Sources (1)" })).toHaveLength(3);
  expect(screen.getByRole("button", { name: "Write my own decision" })).toBeTruthy();
});

it("says why a claim is held and lets it be rejected, but not the current answer", () => {
  show("QUARANTINED", [makeSide("ACCEPTED", "east"), makeSide("QUARANTINED", "west", "QUARANTINED_UNVERIFIED")]);
  expect(screen.getByText("Something says the region of Queue is “west”. The current answer is “east”.")).toBeTruthy();
  expect(screen.getByText("It is held back because it comes from only one unverified source.")).toBeTruthy();
  expect(screen.getAllByRole("button", { name: "Reject" })).toHaveLength(1);
});

it("keeps a solved conflict covered until asked", () => {
  render(<MemoryRouter><SolvedCard item={{ memory_id: "m", kind: "DISPUTED", project: "example", subject: "Queue",
    predicate: "region", scope: {}, chosen: "east", set_aside: ["west"], note: "We moved.",
    decided_at: "2026-12-01T00:00:00Z", session_id: "s" }} /></MemoryRouter>);
  expect(screen.queryByText("We moved.")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Click to know more" }));
  expect(screen.getByText("We moved.")).toBeTruthy();
});
