# SCR-018: Share authorization and outbound endpoint security (Stage 1.6 audit, Group D)
Raised by: agent (Stage 1.6 foundation audit, F-11, F-13)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021), as amended by SCR-020 and SCR-021

## What conflicts or is unclear
1. **F-11.** BR-003 had no Share row, and BR-021 "both grants" named no role or access level. A Read-only member could have copied Organization knowledge into Personal.
2. **F-13.** The backend calls a user-supplied OpenAI-compatible endpoint, sign-up is open, and no document restricted the destination (server-side request forgery).

## Options (with consequences)
- A: Allow Share with any grant and any direction. Bypasses the export limit.
- B (chosen): Explicit Share matrix and a mandatory outbound request policy.

## Recommendation
Option B.

## Decision (owner, 3 Dec 2026; D-40)
**Share**
1. Share authorization is defined in BR-003.
2. Personal → Organization requires the Personal owner, READ_WRITE on the destination, a sanitized preview and explicit confirmation.
3. Organization sharing requires an authorized Owner/Admin with READ_WRITE on the source and READ_WRITE on the destination.
4. Organization → Personal is not permitted in MVP by default. This scope decision is recorded here and affected requirements are reconciled.
5. Sharing never bypasses export, Forget or tenant isolation rules.

**Outbound security**
6. SSRF protection is mandatory for custom BYOK provider endpoints.
7. Require HTTPS, reject unsafe URL formats, validate resolved addresses, prohibit loopback, private, link-local and internal infrastructure destinations, and prevent DNS-rebinding bypasses.
8. Disable redirects or securely validate every redirect destination.
9. Never forward provider keys to an unapproved destination.
10. Bounded timeouts and response limits; raw provider response bodies are never exposed in errors.
11. If safe generic endpoint execution cannot be demonstrated, supported endpoints are restricted until it can be verified.

## Applied interpretations (agent; reviewed in SCR-020)
**Review outcome:** 1 and 2 confirmed, with cross-kind imports explicitly rejected and both recorded as intentional scope limitations (D-46).

1. Allowed directions are exactly Personal → Organization project and Organization project → Organization project (same or another Organization). Personal → Personal is not offered. The Owner/Admin role is that of the source Organization.
2. To stop bundles being used around decision 4 and BR-001, E-BRAIN imports an Organization-origin bundle only into an Organization project and a Personal-origin bundle only into the Personal workspace. Files outside E-BRAIN cannot be controlled (BR-020).
3. Redirects are disabled rather than followed. The custom endpoint is limited to HTTPS on port 443 with a DNS host name.
4. "Restricted" in decision 11 means the generic OpenAI-compatible adapter accepts only an operator-maintained allow-list (empty by default) until the safety tests pass on the deployed stack. Anthropic and OpenAI adapters use fixed vendor endpoints and stay release-gated.

## Docs updated
- `docs/01-prd.md`: FR-008, FR-019, FR-038, BR-003, BR-021, BR-041, BR-042, B5, B6 (D-40), B8.
- `docs/03-data-model.md`: `byok_key`, `share`, §§4, 8, 9.
- `docs/02-architecture.md` §§5, 9; `docs/adr/ADR-002-job-execution.md`, `ADR-003-tenancy-and-permissions.md`.
- P08, P14; `docs/04-ux.md`; `docs/acceptance-scenarios.md` EX-40, EX-41.
- Amends the gating of D-30 for the generic adapter only (decision 11).
