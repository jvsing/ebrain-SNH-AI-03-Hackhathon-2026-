# SCR-001: Page 01 Sign In — GitHub OAuth, verified fallback, open sign-up
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- `page01_sign_in.md` shows email/username + password fields and says "No automatic account creation".
- PRD FR-001 (owner decision D-02) requires GitHub OAuth as the primary method, a verified managed-auth fallback, email verification never disabled, and open sign-up with an automatic Personal workspace (FR-002).
- PRD FR-050 requires a pilot retention notice before first use. Page 01 has no such element.

## Options (with consequences)
1. Update Page 01: a "Sign in with GitHub" button, the fallback method shown only if D-11 activates it, the retention notice, and a generic failure message. This keeps the spec in line with the PRD.
2. Keep Page 01 as is. Agents would build email/password against the owner decision. Rejected.

## Recommendation
Option 1. Keep Page 01's states, refresh, deep-link and expiry behavior unchanged.

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026). Fallback = Google OAuth via Supabase Auth (D-11). Retention dates per D-13.

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/ebrain_all_pages_except_page9_mvp1/page01_sign_in.md`, `docs/ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md` (Personal always exists), `docs/01-prd.md` FR-001/FR-050.
