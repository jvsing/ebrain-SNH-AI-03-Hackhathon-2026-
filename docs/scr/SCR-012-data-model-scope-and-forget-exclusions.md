# SCR-012: Capture scope, Unclassified, and Forget exclusions (Stage 1.3 data model review)
Raised by: agent (Stage 1.3 data model)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
Drafting `docs/03-data-model.md` surfaced three questions. The approved texts either leave them open or allow more than one behavior:
1. **Connection scope.** BR-029 says a credential is bound to "an explicit scope". It does not say whether that scope may be several projects.
2. **Out-of-scope captures.** FR-021 AC and EX-01 allow an unbound project, repo or branch to be "sent to Unclassified". The P09 spec says a session whose source or workspace is unclear goes to **Unclassified** until it is confirmed. A shared Unclassified bucket could hold knowledge that no project grant covers, which would bypass BR-003/BR-005.
3. **Forgotten content reappearing.** BR-020 makes Forget irreversible and overrides historical cutoffs, and BR-033 re-applies it on restore. Nothing says whether a later sync or import of the same content may bring it back.

## Options (with consequences)
- A: Leave the texts as they are. Slice specs would choose differently, and an Unclassified bucket could leak.
- B (recommended): Record the owner decisions below and make narrow wording corrections. No other scope change.

## Decision (owner, 3 Dec 2026)
1. **One explicit project scope per agent connection.** A user may hold several connections (A-014). This confirms BR-029; no text change is needed.
2. **Out-of-scope captures are rejected.** That covers unauthorized captures and captures to an unbound project, repo or branch. Unclassified holds only authorized knowledge, inside a project the submitter is granted, that organization could not yet place (FR-029, BR-025). It never bypasses project permissions.
3. **Forgotten content does not reappear automatically** through sync, import, replay or restore. The Forget exclusion of its scope is preserved. Bringing the content back on purpose requires a separate, explicit, authorized decision. No such path exists in MVP 1.

## Docs updated in PR:
- `docs/01-prd.md`: FR-021 AC (EX-01 wording); BR-020 (no automatic reappearance).
- `docs/acceptance-scenarios.md`: EX-01 required behavior.
- `docs/ebrain_page9_mvp2/ebrain_page9_mvp2.md`: "Knowledge kaise banti hai": unclear source or workspace is rejected, not routed to Unclassified.
- `docs/03-data-model.md`: §§4, 8, 9, 11, 13.
