# SCR-020: Stage 1.6 review decisions on the audit corrections
Raised by: owner-supplied supervisor review of SCR-015…019     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021); the open contradiction is resolved there.

## What conflicts or is unclear
The review of the audit round 1 corrections accepted, changed or rejected six interpretations made in SCR-015…019.

## Options (with consequences)
- A: Keep the interpretations as written. Sealing would block privacy erasure, and a member add would confirm that an account exists.
- B (chosen): Apply the six review decisions.

## Recommendation
Option B.

## Decision (3 Dec 2026)
**D-42 — Removal and demotion (approved with safeguards).** Removal and demotion, including self-demotion, do not fail merely because a project would lose its last manager. The project is sealed, the operation is recorded in an immutable audit record, the recovery process is documented, and manager privileges are never silently transferred.

**D-43 — Forget on sealed projects (the earlier interpretation is rejected).** Sealing does not prevent a user's Forget request. Normal project operations stay blocked. Forget is accepted and processed through an authorized, durable deletion workflow; it stays pending while dependencies are unavailable and is never reported complete until the required deletion evidence exists. Existing privacy guarantees are preserved.

**D-44 — Recovery designee (approved with conditions).** A recovery-designee flag on an existing eligible grant, with explicit acceptance by the designee. Recovery authority does not automatically provide unrestricted content access. Every recovery action is audited. Promoting an existing Read+Write member is documented as the alternative route.

**D-45 — Pilot end (approved with clarification).** A controlled pilot shutdown: new pilot accounts, Organizations, projects and connections are disabled; new capture and processing stop; existing connection credentials are revoked; Forget, retraction, deletion and retention obligations and the required privacy and compliance operations continue; the lifecycle of existing data after termination is documented.

**D-46 — Personal sharing and bundle import (approved).** Personal-to-Personal sharing is not offered in the current scope. Bundles import only into the same workspace kind; cross-kind imports are explicitly rejected. Both are intentional scope limitations.

**D-47 — Member account enumeration (revised).** A caller cannot determine whether an exact identifier has an account. Responses are generic invitation responses, with no distinguishable account-existence errors, with rate limits and abuse protections, and with exact matching performed internally.

## Applied interpretations (agent; confirmed or tightened in SCR-021)
1. **Explicit recovery on both routes (D-42, D-44).** A sealed project stays sealed, even after someone becomes eligible, until that person explicitly accepts recovery. A promotion no longer unseals by itself.
2. **Designation (D-44).** A manager flags an existing grant of an Owner or Admin; the designee accepts or declines, before or after sealing. The flag gives no access or authority until recovery. Accepting recovery raises only that grant to Read+Write, which managing requires; it never creates a grant or opens a project the designee could not already read.
3. **Forget on sealed projects (D-43).** The existing authority (BR-003) is unchanged. The sealed preview shows identifiers, kinds, dates and counts for the chosen target, never record content. A grant holder without Forget authority may lodge a request that stays pending.
4. **Pilot shutdown (D-45).** Member invitations and their acceptance also stop; grants on existing projects among existing members continue, so that viewing, export, retraction and Forget remain possible. Organization review and share stay stopped. The auth provider's new sign-ups are disabled at shutdown (unverified capability, SPIKE-2).
5. **Invitations (D-47).** Direct member add is replaced by invitation and acceptance. The invite path performs no account lookup at all. This supersedes the "add is refused" criterion of FR-004 and the provisioning control of SCR-005. No email is sent.
6. **Audit immutability (D-42).** Audit rows are insert-only; the sole later write is the mirror delivery stamp. Retention deletion still removes them on 9 Jan 2027.

## Open contradiction (resolved by SCR-021, D-48)
**Resolution:** option A for verified lodged requests, with a restricted compliance fallback when no grant holder remains. The text below is the record of the question.

**D-43 against D-37 and BR-003.** Org Forget needs an Owner holding a grant on the project. If a sealed project has no such Owner, nobody can authorize the Forget: no Owner may grant themselves, and no manager exists to grant one. A grant holder can lodge a request, but it stays pending until recovery lets an Owner be granted, or until retention deletion. If the project has no grant holder at all, nobody can even lodge one.

Options:
- A: Let any Org Owner approve a lodged request without seeing content or gaining a grant. Reveals to Owners that a sealed project has a pending request.
- B: A maintenance-context Forget run by the operator on a documented, audited written request. Adds an operator authority outside BR-003.
- C: Accept that such requests stay pending until recovery or retention deletion.

Recommendation: A for lodged requests, with B as the fallback when no grant holder exists. Until decided, the documents specify C, which deletes nothing without authority and never reports completion, but does not fully satisfy D-43.

## Supersedes
SCR-015 interpretations 2 and 3; SCR-016 decision 8 as implemented and interpretation 3; SCR-019 interpretation 1; the direct-add provisioning of FR-004 and SCR-005. SCR-015 interpretation 1 and SCR-018 interpretations 1 and 2 are confirmed.

## Docs updated
- `docs/01-prd.md`: B0, FR-004, FR-008, FR-024, FR-038, FR-050, BR-003, BR-019, BR-038…BR-041, BR-046, BR-050, BR-051, B5, B6 (D-42…D-47), B8, B9.
- `docs/02-architecture.md` §§3H, 5, 8–10; `docs/03-data-model.md` §§1–4, 7–9, 11–13.
- `docs/contracts/openapi.yaml`: invitations replace member add; recovery designation and acceptance; sealed grant operations; pilot shutdown.
- `docs/04-ux.md`; P01, P02, P06, P08, P12, P13, P14.
- SCR-015…019: review outcomes annotated.
- `docs/adr/ADR-002-job-execution.md`, `ADR-003-tenancy-and-permissions.md`.
- `docs/acceptance-scenarios.md`: §2, EX-27…EX-29, EX-32, EX-40, EX-52, EX-54…EX-56.
- `docs/foundation-audit.md`: consolidated findings, final decisions and decision trace (original resolution matrix preserved in Git history).
