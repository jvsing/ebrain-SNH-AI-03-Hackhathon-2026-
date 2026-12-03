# SCR-010: Architecture §3H Forget actor contradicts BR-003
Raised by: agent (Stage 1.2 ADR review)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
In `docs/02-architecture.md` §3H (the diagram for retraction, replay and surgical forget), one actor labelled "Owner or Admin" performs both Retract and Forget. BR-003 (D-03/D-12) says only an **Owner with a grant on that project** may Forget Org project content, and Admin may not. Personal content is forgotten only by its owner. ADR-003 follows BR-003.

## Options (with consequences)
- A: Leave the diagram as it is. A reader could implement Admin Forget, which breaks BR-003.
- B (recommended): Split the actor in the diagram. Retract: Owner or Admin with project write. Forget: Org Owner with a grant on the project, or the Personal workspace owner.

## Recommendation
Option B. Only the diagram changes; no rule changes.

## Decision (owner, 3 Dec 2026)
Option B. Org Forget requires an Owner with explicit project authorization.

## Docs updated in PR:
- `docs/02-architecture.md` §3H diagram (actors only).
