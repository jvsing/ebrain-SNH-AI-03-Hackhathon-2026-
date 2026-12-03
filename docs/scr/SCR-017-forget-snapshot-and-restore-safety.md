# SCR-017: Forget, history and backup safety (Stage 1.6 audit, Group C)
Raised by: agent (Stage 1.6 foundation audit, F-08, F-09, F-10, F-12, F-20)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021), as amended by SCR-020 and SCR-021

## What conflicts or is unclear
1. **F-08.** Exclusion by content HMAC alone let a changed version of forgotten content return.
2. **F-09.** Confirm blocked only evidence and assertions, no purge executor existed, and previews were not revalidated.
3. **F-10.** Snapshot questions, summaries and per-item `Unavailable` rows could expose hidden content or its count.
4. **F-12.** A restore could revive revoked access and keys, and an unmirrored Forget.
5. **F-20.** Claim identity depended on a founding event that Forget skips.

## Options (with consequences)
- A: Narrow BR-020 to byte-identical content and leave the rest to slice specs. Forgotten content returns through ordinary sync.
- B (chosen): Layered exclusions, atomic block, durable purge, fail-closed restore.

## Recommendation
Option B.

## Decision (owner, 3 Dec 2026; D-39)
1. Strengthen Forget exclusions with stable origin identity, session identity, content fingerprints and appropriate segment matching.
2. Block re-import of excluded source versions until a separate explicitly authorized reintroduction decision.
3. Do not promise perfect detection of arbitrary paraphrases or transformed personal information.
4. Keep sensitive exclusion fingerprints keyed and access-restricted.
5. At Forget confirmation, atomically block affected authoritative and derived content from all retrieval surfaces.
6. Define a durable deterministic maintenance purge job that remains tracked until completed.
7. Revalidate authorization and preview revision for Forget and Share confirmation.
8. Preserve surviving independent evidence.
9. Do not reveal the number of hidden snapshot items; return one generic Unavailable response when necessary.
10. Show stored snapshot questions and summaries only while the viewer is authorized for all contributing content.
11. Preserve stable content-free identity seeds when originating events are forgotten.
12. A Forget is not reported fully completed until the required external forget-ledger mirror is confirmed.
13. Before serving restored data, reconcile post-backup forgets, membership removals, grant revocations and credential revocations from trustworthy surviving records.
14. Revoke restored agent credentials and invalidate restored BYOK keys.
15. If current authorization or deletion state cannot be established safely, keep restored data unavailable.
16. Free-tier backup, ledger durability and restore feasibility stay unverified under SPIKE-5.

## Applied interpretations (agent; for owner review)
1. Access reductions are mirrored outside the backups together with the forget ledger, using content-free `audit_event` rows.
2. State is "established" only when surviving records prove there is no unapplied forget or access reduction between the backup point and the loss point. **Consequence:** if the failed database cannot be read and an unmirrored tail cannot be ruled out, restored data stays unavailable. SPIKE-5 must show how this proof is obtained.
3. Revocations take effect at once and are mirrored afterwards; they never wait for the mirror.
4. Independent records that existed before a Forget and are not in its closure survive. The preview lists same-project matches so the requester can add them; nothing is removed silently.

## Docs updated
- `docs/01-prd.md`: B0, FR-032, FR-038, FR-052, BR-020, BR-033, BR-043, BR-044, B6 (D-39), B8.
- `docs/03-data-model.md`: §§3, 6, 7, 9, 11.
- `docs/02-architecture.md` §§3H, 5, 8; `docs/adr/ADR-002-job-execution.md`, `ADR-003-tenancy-and-permissions.md`.
- P04, P06, P09, P12, P14; `docs/04-ux.md`; `docs/acceptance-scenarios.md` EX-35…EX-39.
- Extends SCR-012 decision 3.
- Amended by SCR-020 (D-43): Forget on sealed projects, lodged requests and deletion evidence.
