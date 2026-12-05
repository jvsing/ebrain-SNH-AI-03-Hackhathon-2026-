# SCR-005: Page 13 Organization Settings (and Page 06 Retract) — roles, provisioning, lockout
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- Page 13: "New account/project provisioning not specified"; "owner-lockout rule TBD"; the role dropdown shows only "Member".
- D-03 / PRD BR-003, BR-004 and FR-004:
  - Roles are Owner, Admin and Member, with explicit per-project grants.
  - Existing users are added by a verified account identifier.
  - Owner/Admin create projects.
  - The last Owner cannot be removed.
- D-03 restricts **source retraction** and **Org export** to Owner/Admin with a grant. Page 06 says "authorized only" and its example uses an admin, so it is consistent but unspecific.
- Forget authority for Org content is still open (D-12).
- Concurrent grant edit: the stale save must be rejected (FR-004 AC).

## Options (with consequences)
1. Update Page 13 with an "Add member by verified identifier" control, the Owner/Admin/Member role list, project creation, and a last-Owner rule message. Update Page 06 so Retract shows only for Owner/Admin with write.
2. Keep "TBD". Agents would invent the provisioning UX.

## Recommendation
Option 1.

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026). Org Forget = Owner with project grant; Personal Forget = workspace owner (D-12).

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md`, `docs/ebrain_all_pages_except_page9_mvp1/page06_sources.md` (retract authority, formats), `docs/ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md` (Forget authority, retention), `docs/01-prd.md` BR-003.
