# SCR-013: Project management grants, member removal and S01/S02 scope (Stage 1.5 API contract)
Raised by: agent (Stage 1.5 API contract)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
Drafting `docs/contracts/openapi.yaml` surfaced gaps in the approved texts:
1. **Project visibility vs grant management.** BR-003 lets Owners and Admins manage grants and projects. An Owner can hold no project grants (FB "Acme Owner"). But FB privacy assertion 1 says Platform-Restricted is "not listed by name" for the Admin and that Owner (FR-003). Nothing says who may see an ungranted project's name in order to manage its grants. Nothing says what happens to a new project's creator, either.
2. **Member removal.** BR-003 says Admin "yes (not Owners)" for members, grants and projects, and makes promote/demote of Owners or Admins Owner-only. Removing a member is not assigned. P13 says only that the last Owner cannot be removed.
3. **Lock-out.** If projects are visible only to grant holders, a grant or membership change could leave a project with no one able to manage its grants.
4. **Slice scope.** No approved document defines S01 or S02. The playbook defines S01 (identity and tenancy) but leaves S02 to the product.

## Options (with consequences)
- A: Owner/Admin see all Org project names on a P13-only management list. Simple, but it contradicts FB assertion 1.
- B (chosen): Granted-only visibility everywhere, with a creator grant and READ_WRITE needed to manage. FB assertion 1 holds unchanged. Fixtures seed grants explicitly.
- C: Leave the management listing out of the contract. P13 could not work.

## Decision (owner, 3 Dec 2026)
**Project management and permissions (BR-037, BR-038; D-33)**
1. Every newly created project gives its authorized creator an explicit READ_WRITE grant, in the same transaction as the project.
2. An Owner or Admin may manage a project's grants only while they already hold READ_WRITE on that project.
3. Organization roles never grant access to a project automatically (confirms BR-005). Projects without the caller's grant are never listed, named or counted on any surface, including for Owners and Admins (FR-003, FB assertion 1).
4. There is no self-grant bypass. A project the caller holds no grant on is invisible to them, so they cannot grant themselves access.
5. **Last project manager.** A project manager is an Org Owner or Admin holding READ_WRITE on the project. A grant change (revoke, or downgrade to READ) or a membership change (removal, or demotion to Member) that would leave a project with no manager is rejected. An authorized transfer must come first: another Owner or Admin receives READ_WRITE on that project. The rejection names no project and gives no count.
6. The Final Boss privacy assertions stay unchanged. Synthetic fixtures (FR-051) are seeded through authorized project creation and explicit grant assignment, never by weakening security.

**Member removal (BR-039; D-34)**
7. An Owner may remove Members, Admins and other Owners, subject to the last-Owner rule (BR-004) and the last-project-manager rule (BR-038).
8. An Admin may remove Members only.
9. Removal immediately ends the removed user's grants in that Organization and revokes their agent connections bound to it (BR-006). Committed memory stays.
10. The removed user's Personal workspace and their memberships in other Organizations are unaffected.

**Slice scope and contract values (D-36)**
11. **S01: identity and tenancy.** Profile bootstrap after managed sign-in, the Personal workspace, Organization creation, the workspace and project picker, members by verified identifier, roles, member removal, projects and per-project grants.
12. **S02: agent connections.** Device-code authorization, per-connection scoped credentials, connection state vs runtime activity, per-project capture consent, verification and revocation.
13. Name limits: workspace and project names ≤ 100 characters, connection labels ≤ 80 characters.
14. The remaining provisional contract values are marked `x-ebrain-provisional` in the contract. They are finalized in their slice specs before implementation: credential lifetime, device-code expiry, polling interval, rate limits, the active-runtime threshold, connection-state transitions and code formats.

## Docs updated in PR
- `docs/01-prd.md`: status line; BR-003 matrix (grants need READ_WRITE; member-removal row); new BR-037, BR-038, BR-039; B6 decisions D-33, D-34, D-36.
- `docs/03-data-model.md`: status line; `project` row (creator grant); §3 lock rule; §8 removal revokes connections.
- `docs/ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md`: validation and change log.
- `docs/contracts/openapi.yaml`: created with these decisions (Stage 1.5).
