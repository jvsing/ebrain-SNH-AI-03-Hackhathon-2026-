# SCR-015: Project sealing, member removal and Owner grants (Stage 1.6 audit, Group A)
Raised by: agent (Stage 1.6 foundation audit, F-01, F-02, F-03, F-04, F-22)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021), as amended by SCR-020 and SCR-021

## What conflicts or is unclear
1. **F-01.** The Final Boss grants (`acceptance-scenarios.md` §2) leave Platform-Restricted and Payments with no Owner/Admin manager, which BR-038 forbids and which authorized seeding cannot produce.
2. **F-02.** An Admin who is the only grantee of a project they created could not be removed or demoted by anyone.
3. **F-03.** An Admin manager could not grant an Owner, so no Owner could obtain Forget authority on an Admin-created project.
4. **F-04.** `LAST_PROJECT_MANAGER_REQUIRED` on member removal or demotion disclosed that a hidden project exists.
5. **F-22.** Member removal had no P13 control and no acceptance criteria; the UX spec predated SCR-013.

## Options (with consequences)
- A: Keep BR-038 absolute and record the disclosure as accepted. Departed or hostile managers keep access.
- B: Give the acting Owner a recovery grant automatically. Exposes content the Owner was never granted.
- C (chosen): Removal and demotion always proceed; a project left without a manager is sealed.

## Recommendation
Option C.

## Decision (owner, 3 Dec 2026; D-37)
1. Add a separate synthetic authorized Admin manager to the affected Final Boss projects. Preserve all original privacy assertions.
2. Organization membership removal or demotion is not prevented solely because the affected person manages a hidden project.
3. Access is revoked immediately when an authorized membership removal succeeds.
4. If no eligible manager remains, the project is securely locked. Its content and metadata are not automatically granted to the acting Owner.
5. Recovery is permitted through an already authorized eligible manager or a previously authorized recovery arrangement. Otherwise the project stays sealed. There is no unrestricted Owner self-grant.
6. This is an explicit exception to BR-038. Normal project grant changes still protect the last manager.
7. An authorized Admin manager with READ_WRITE may explicitly grant access to a verified Owner. This does not permit reducing or revoking an Owner's existing grant.
8. Errors and removal results disclose no hidden project's existence, identity, counts or relationships.
9. P13, UX, the role matrix, OpenAPI and acceptance tests are updated for project creation, role changes, member removal, last-Owner protection and project-manager protection.

## Applied interpretations (agent; reviewed in SCR-020)
**Review outcome:** 1 confirmed (D-42). 2 **rejected**: Forget is not blocked by sealing (D-43). 3 **replaced**: both routes need explicit acceptance, and the designee must accept the designation (D-42, D-44).

1. **Uniform exception.** No membership removal or demotion is ever rejected for a project-manager reason, whether or not the caller can see the project. A rule that differed by visibility would itself reveal hidden projects. `LAST_PROJECT_MANAGER_REQUIRED` now arises only from grant changes, where it can only concern the caller's own grant.
2. **Sealed means fully locked** (BR-040): no read, Ask, write, capture, import, inference, export, share or user Forget. Agent connections bound to the project are revoked and capture consent is turned off. Grant holders still see the project, marked Sealed. Retention deletion and already-confirmed purges still run. A privacy removal on sealed content therefore needs recovery first.
3. **Recovery paths.** (a) An Owner promotes a current member who already holds READ_WRITE on the project, making that member an eligible manager. (b) A **recovery designee**: an Owner or Admin who already holds a grant on the project and was designated by a manager before the sealing activates recovery and receives READ_WRITE. The designation is one flag on the existing grant.

## Docs updated
- `docs/01-prd.md`: B0, FR-004, BR-003, BR-019, BR-037…BR-040, B6 (D-37), B9.
- `docs/03-data-model.md`: `project`, `project_grant`, §3, §4, §8.
- `docs/contracts/openapi.yaml`: sealed state, recovery, grant, role and removal operations.
- `docs/04-ux.md`, P02, P13.
- `docs/acceptance-scenarios.md`: §2, EX-22…EX-30.
- `docs/02-architecture.md` §5; `docs/adr/ADR-003-tenancy-and-permissions.md`.
- Amends SCR-013 decisions 5 and 7.
