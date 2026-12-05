# SCR-025: Memory Mesh V2

Raised by: agent, from the owner's request     Task: Memory Mesh V2     Status: Owner approved D-68…D-74 on 4 Dec 2026
Date: 4 Dec 2026

## Context

The owner is not satisfied with the Mesh of the deadline MVP. The research and options are in [the proposal](../memory-mesh-v2-proposal.md); the build is specified in [memory-mesh-v2.md](../memory-mesh-v2.md).

## Decisions (owner, 4 Dec 2026)

| ID | Decision |
|---|---|
| D-68 | The feature freeze moves to **4 Dec 22:00 IST for Memory Mesh V2 only**. The release deadline (5 Dec 08:00 IST) and the deploy cutoff (5 Dec 06:00 IST) are unchanged |
| D-69 | Memory Mesh V2: source grouping, four semantic zoom levels, universal Find, Focus mode. Amends SCR-024's Mesh acceptance (one accent color is allowed for Find, selection and Focus) and Page 09 §5 (Focus dims by opacity; no blur). Keyword-based Find is acceptable when its limits are stated |
| D-70 | A canonical memory supported by several sources sits in a **Shared** centre. Shared means several contributing sources inside one authorized workspace, never access across users |
| D-71 | Real, evidence-backed project memories are prepared for the owner's approval before saving. A richer, clearly labelled synthetic dataset that reviewers load into their own workspace is wanted if time permits. No fabricated production memories; no duplicated records to add visual density |
| D-72 | The Canvas renderer is **provisionally** approved. The reference-video experience is a critical requirement. An isolated interactive prototype is shown and approved before full integration; if Canvas cannot deliver it, a practical alternative is recommended instead of lower quality |
| D-73 | Mesh V2 first; remaining time is reassessed afterwards. Stretch features and frontend refinement stay on the roadmap. Final release verification is not compromised |
| D-74 | The local-first research is accepted as future direction (section "Owner decisions" of [the note](../research/local-first-memory-architecture.md)). Losing earlier Forget protection in a migration is **not** accepted; it needs its own design and decision. Hosted export and account-level data deletion are priority roadmap items. Nothing local-first or organizational is implemented now |

## Docs updated

This SCR; one pointer line in the PRD decision log; `docs/known-limitations.md` (memory limits M1…M4); the research note. No other foundation document is changed.
