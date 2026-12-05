# SCR-004: Brief — release-gate reference and status line
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- `00-brief.md` success metric: "100% of the 8 release acceptance gates pass (defined in the execution review)". There is no execution-review document in the repo. The gates are now RG-1…RG-8 in PRD B7 (D-01 approved), including bidirectional Claude Code ↔ Codex tests and destructive tests on isolated data.
- The brief says Supabase is "recommended pending ADR approval", while ADR-001 says "owner approved". The two docs disagree on the approval state.
- Core journey step 4 does not mention per-project capture consent (D-04) or the original edge-case register (`docs/ebrain-original-edge-cases.md`).

## Options (with consequences)
1. Change the brief's success metric to reference "RG-1…RG-8 in docs/01-prd.md B7", and update the status line to match ADR-001.
2. Leave as is. Agents will look for a missing document.

## Recommendation
Option 1. Make no other changes to the brief.

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026). Status line and success metric updated; no other brief change.

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/00-brief.md` (status line, success metric, stack-approval sentence).
