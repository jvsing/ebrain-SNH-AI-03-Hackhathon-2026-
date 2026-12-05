# SCR-003: ADR-001 — record owner decisions on sign-in, BYOK and retention
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- ADR-001 proposes "Google/GitHub OAuth" and says that "Owner approval required for ... the proposed Google/GitHub OAuth sign-in". D-02 makes GitHub OAuth primary, requires a *verified* managed-auth fallback, and forbids disabling email verification. The concrete fallback is still open (D-11: Google OAuth proposed; email + SMTP needs a new third-party provider and approval).
- ADR-001 says "Prefer session-only keys in MVP unless...". D-05 makes BYOK session-only with Anthropic and OpenAI. This is consistent, but the ADR does not record the decision.
- ADR-001 does not record retention or backup behavior. D-08 and BR-033 need a free-tier backup and restore capability that is not yet verified (SPIKE-5).

## Options (with consequences)
1. Append a dated "Decisions 2 Dec 2026" note to ADR-001: sign-in primary and fallback, BYOK session-only and providers, retention and backup requirement as a SPIKE-5 item.
2. Write a new ADR-002 for identity. This adds a document; the playbook allows ADRs for auth provider decisions.

## Recommendation
Option 1 now. Move to ADR-002 only if D-11 introduces a new provider (SMTP).

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026); dated decisions note appended (D-02/D-11, D-05, D-08/D-13/D-16, SCR-007 replay). No ADR-002 needed (no SMTP provider).

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/adr/ADR-001-stack.md` (section 'Owner decisions recorded 2 Dec 2026').
