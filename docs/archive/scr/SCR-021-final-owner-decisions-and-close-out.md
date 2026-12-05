# SCR-021: Final owner decisions and Stage 1.6 close-out
Raised by: agent (Stage 1.6 close-out)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 — applied

## What conflicts or is unclear
1. SCR-020 left one contradiction: a sealed project with no Owner holding a grant could not have its Forget authorized (D-43 against D-37 and BR-003).
2. Several choices in SCR-020 needed confirmation, and invitations and imported bundles needed tighter trust rules.

## Options (with consequences)
- A: Any Organization Owner may approve a verified lodged request without seeing content.
- B: An operator runs an audited deletion on a written request.
- C: Leave such requests pending until recovery or retention.

## Recommendation
A for lodged requests, with a narrow form of B when no grant holder remains.

## Decision (owner, 3 Dec 2026)
The correction set of SCR-015…020 is approved, subject to the following.

**D-48 — Forget on sealed projects (resolves the SCR-020 contradiction).**
- An Organization Owner may approve a verified, lodged Forget request for a sealed project without holding a knowledge-access grant. This is an exception for deletion authorization only, not knowledge access.
- The approval surface reveals no project names, content, evidence, member relationships, hidden record counts or unrelated metadata. Receiving a verified deletion request is a narrow permitted disclosure.
- Approval is bound to the exact verified target and operation revision. There is no arbitrary project discovery and no deletion by guessed identifiers.
- It needs explicit confirmation and runs through a narrowly privileged, audited maintenance path. Affected content is blocked immediately on valid authorization. Completion is reported only after purge, verification and confirmed ledger mirroring.
- If no grant holder remains, a separately verified privacy/compliance request is permitted through a restricted process. The operator gains no general knowledge access, browses no confidential content and deletes nothing at their discretion.
- If authority cannot be established, the request stays unresolved, the approved retention policy applies and no successful deletion is reported. The limitations are recorded.

**D-49 — Remaining choices.**
- Invitations and acceptance stop at pilot shutdown. Authorized grant management among existing members may continue during retention.
- Recovery may raise a designee's grant to READ_WRITE only when that change was explicitly authorized at designation and is separately accepted at recovery.
- Self-demotion follows the approved role matrix and last-Owner protection.
- The pending Forget request mechanism is approved.
- Stored BYOK credentials are purged and session-only provider credentials invalidated at pilot shutdown.
- Authorized website export, viewing and Forget are preserved during retention. No approved export requirement is silently removed.

**D-50 — Invitations and imported bundles.**
- Acceptance verifies control of the intended identifier. A mutable GitHub username is not a permanent account identity. Creating an invitation reveals nothing about accounts. Joining never grants project access. Invitation metadata is minimal, access-restricted and subject to retention.
- Imported bundles are untrusted input. A self-declared bundle type never establishes authorization, trusted provenance or historical authenticity. Unsupported or unverifiable import paths are rejected. No new signing infrastructure unless an approved requirement genuinely needs it.

## How the decisions were applied (agent)
1. **Verified lodged request:** signed-in requester, current grant, and every named record belongs to that project. Targets are specific sources, sessions or evidence items; there is no whole-project target. The requester may list identifiers, kinds and dates of their own submissions.
2. **Approval view:** opaque reference, lodging time and revision only. Approval also requires that the requester still holds a grant or authored or submitted every targeted record.
3. **Compliance fallback:** the requester confirms from a signed-in session of the account that authored or submitted the records; the system alone selects those records, within sealed projects with no grant holder in the named Organization. The operator runs it and sees a reference and a state.
4. **Control of the identifier:** acceptance needs a fresh sign-in whose provider-verified identity matches, plus a one-time acceptance code that only the inviter receives and passes on. A reassigned username or mailbox without the code cannot accept. No username is stored as identity; membership binds to the account ID. No GitHub API call is added.
5. **Bundles:** the declared kind can only cause a rejection. All records of one import share one local, unverified independence root. No signing is introduced; none is required, because nothing is authorized or trusted on the declaration.
6. **Export:** CLI export ends at pilot shutdown because D-45 revokes connection credentials. Website export on P08/P14 is how FR-008 and FR-050 stay satisfied, and it is release-gated.

## Recorded limitations
- An approving Owner cannot see what will be removed, so cannot judge whether the target is appropriate.
- A requester can only target records they can name.
- The compliance fallback cannot remove mentions in records the requester neither authored nor submitted, and cannot serve people without an account.
- If no Owner approves, or authority cannot be established, content remains until retention deletion.
- Content of a sealed project cannot be exported until the project is recovered.
- A bundle relabelled outside E-BRAIN cannot be detected; it gains no trust or authority.
- Whoever obtains both control of an invited identifier and its code can accept.

## Pending technical verification (spikes, none run)
- SPIKE-2: current provider identity on a fresh sign-in; reading a user's own identities; disabling auth sign-up; privileged functions under forced RLS.
- SPIKE-3: Vault secret deletion and session-key invalidation at shutdown.
- SPIKE-5: external mirror, restore completeness proof, auth-account deletion, the privileged maintenance deletion path.

## Docs updated
- `docs/01-prd.md`: FR-004, FR-008, FR-019, FR-038, FR-050, NFR-006, BR-003, BR-019, BR-038, BR-040, BR-041, BR-046, BR-050…BR-052, B5, B6 (D-48…D-50), B8, B9.
- `docs/02-architecture.md`, `docs/03-data-model.md`, `docs/04-ux.md`, `docs/contracts/openapi.yaml`.
- `docs/adr/ADR-001-stack.md`, `ADR-002-job-execution.md`, `ADR-003-tenancy-and-permissions.md`.
- P01, P02, P08, P11, P13, P14; `docs/acceptance-scenarios.md` EX-29, EX-49, EX-52, EX-54, EX-56…EX-62.
- `docs/foundation-audit.md` (canonical audit; original resolution matrix preserved in Git history); status lines of SCR-015…020.
