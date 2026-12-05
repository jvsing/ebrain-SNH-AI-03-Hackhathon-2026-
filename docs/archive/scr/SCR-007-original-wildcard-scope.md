# SCR-007: Original Wildcard items outside the approved scope
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Decided — applied 2 Dec 2026

## What conflicts or is unclear
`docs/ebrain-original-edge-cases.md` (from the original handoff) includes items that no approved brief, ADR or page requirement covers. The PRD maps everything else. These three items are neither dropped nor silently added:
1. **W-2 What-if trust (counterfactual):** a dry run with a changed source-trust policy, labelled hypothetical, with no live change. No page or FR offers this.
2. **Full rewindable-replay contract:** canonical JSON identical across two replays, a persisted event sequence, and replay tooling. PRD NFR-017 already requires the *behavior* (deterministic recomputation without inference, restart-identical results, previews with no effect, revision conflict, atomic commit). The replay *tooling and contract* are not specified.
3. **Final Boss baseline comparison:** recording the outputs of a per-session-summary-merge baseline on the same inputs. This is an evaluation activity, not a product feature.

## Options (with consequences)
- A. Add all three to MVP 1 as hard-gated FRs. This adds substantial scope against a ~3-day deadline.
- B. Add (2) as a CI-only regression harness requirement (no UI); make (1) a CLI/API-only dry run without UI; run (3) as a non-gating evaluation record. Moderate scope.
- C. Record all three as post-5-Dec follow-ups, with explicit owner sign-off that they are not release gates. No deadline impact.

## Recommendation
B for (2): the 21 regression cases already need deterministic replay in CI, so the marginal cost is low. C for (1) and (3), with explicit owner sign-off. Nothing is dropped silently.

## Decision (human fills):
Owner decision (2 Dec 2026): deterministic replay, retraction, dependency restoration, surgical forget, restart persistence and replay determinism are **mandatory MVP 1**, verified via backend functionality + CI regression harness (PRD FR-052, NFR-017); **no replay admin UI**. Page 09 historical rewind stays MVP 2 (FR-046). **W-2 counterfactual trust deferred until after 5 Dec 2026** (recorded, not dropped). **LLM baseline comparison = non-gating evaluation, if time permits.**

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/01-prd.md` (FR-052, NFR-017, B5, B6), `docs/acceptance-scenarios.md` §1, `docs/adr/ADR-001-stack.md`.
