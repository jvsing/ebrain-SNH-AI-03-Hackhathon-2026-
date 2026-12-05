# SCR-016: Execution contexts and missing authoritative storage (Stage 1.6 audit, Group B)
Raised by: agent (Stage 1.6 foundation audit, F-05, F-06, F-07, F-21, F-25)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021), as amended by SCR-020 and SCR-021

## What conflicts or is unclear
1. **F-05.** The three RLS contexts could not perform device authorization, credential lookup, membership administration, revocation on hidden projects, job recovery or cross-workspace sharing.
2. **F-06.** Session summaries and semantic review outputs had no storage.
3. **F-07.** Context, effective date and correction target of a pending submission, and free-text retraction reasons, had no storage.
4. **F-21.** Workspace name, device authorization metadata and connection failure reasons were missing.
5. **F-25.** Retention did not cover managed authentication accounts, and the verified-identifier lookup was undefined.

## Options (with consequences)
- A: Give the backend role an RLS bypass for these operations. Removes the second isolation barrier.
- B (chosen): Narrow privileged database functions per operation, plus the minimum missing storage.

## Recommendation
Option B.

## Decision (owner, 3 Dec 2026; D-38)
1. Define an operation-to-execution-context matrix covering user, engine, maintenance and narrowly privileged operations, including pre-auth device authorization, credential lookup, membership administration, hidden-project permission revocation, job recovery and cross-workspace sharing.
2. Privileged paths are narrowly scoped, audited and not directly accessible to clients. No general RLS bypass.
3. Define policies for membership, project grants and control records.
4. Add the minimum authoritative storage for session summaries and accepted semantic review outputs, including provenance, replay inputs and Forget behavior.
5. Preserve the original submission context, effective date and correction target while extraction is pending.
6. Store user-entered retraction reasons as purgeable authorized content, separate from safe machine-readable reason codes.
7. Add the missing workspace name, device authorization metadata and safe connection failure reasons.
8. Define a narrow verified-identifier lookup without account enumeration.
9. Include pilot-specific managed authentication accounts in the retention lifecycle. Do not claim deletion of external OAuth provider accounts.

## Applied interpretations (agent; reviewed in SCR-020)
**Review outcome:** 3 **replaced** by invitations with no account lookup on the invite path (D-47); decision 8 is met that way. The table count is now 39.

1. Privileged paths are `SECURITY DEFINER` functions owned by dedicated non-login, non-superuser roles without `BYPASSRLS`, matching the existing Vault pattern. Their behaviour on Supabase is unverified (SPIKE-2, SPIKE-5).
2. Three new tables: `inference_record`, `inference_record_input`, `retraction_note` (35 → 38). Submission metadata, notice acknowledgment, sealing and import provenance are columns.
3. "Without account enumeration" means exact-match lookup only inside an authorized add, no search or listing, one identical refusal for every non-match, rate limits and audit. A successful add necessarily confirms that the exact identifier has an account, because FR-004 requires adding it and refusing others.

## Docs updated
- `docs/03-data-model.md`: §§1–13.
- `docs/01-prd.md`: FR-004, FR-023, FR-024, FR-036, FR-050, B6 (D-38), B8.
- `docs/contracts/openapi.yaml`: `Workspace`, device authorization, `Connection`, `addMember`.
- `docs/02-architecture.md` §§5, 6; `docs/adr/ADR-003-tenancy-and-permissions.md`.
- P05, P06, P07, P08; `docs/04-ux.md`; `docs/acceptance-scenarios.md` EX-31…EX-34, EX-53.
