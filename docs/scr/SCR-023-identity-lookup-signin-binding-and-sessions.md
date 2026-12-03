# SCR-023: Identity lookup, browser-bound sign-in and live sessions
Raised by: agent, from SPIKE-2     Task: Stage 2 SPIKE-2     Status: Owner approved D-52…D-54 on 3 Dec 2026; questions Q1 and Q2 are OPEN
Date: 3 Dec 2026

## What conflicts or is unclear

SPIKE-2 ran against a local copy of the real auth server and database with mock identity providers. Nothing was run hosted.

1. **The approved identity read cannot be built.** SCR-016/020 match invitations through a narrowly privileged database function that reads the caller's identities in the auth schema. On the Supabase image tested, `postgres` cannot grant `USAGE` on schema `auth`, so a function owned by a non-superuser role without `BYPASSRLS` gets `permission denied for schema auth`.
2. **A redirect sign-in from Streamlit was not bound to a browser.** A callback address opened in another browser signed that browser into the sender's account (login CSRF).
3. **A token that verifies is not a live session.** A signed-out access token still passes signature, issuer, audience and expiry checks until it expires.

## Options considered

Identity lookup:
- **A (approved):** the backend asks the auth server for the caller's identities using the caller's own access token. No database privilege.
- B: a narrow view owned by `postgres`. It works, but runs with an owner that has `BYPASSRLS`, against SCR-016. Rejected.

Sign-in binding:
- **PKCE with authorization state and verifier bound to the starting browser and usable once (approved).**
- Keeping the verifier on the server and naming it only in the redirect address: rejected, this is the defect above.

## Decision (owner, 3 Dec 2026)

- **D-52 — Identity lookup.** Verified identity information comes from the auth server, requested with the authenticated user's own token. No privilege on the auth schema is introduced, broad or narrow.
- **D-53 — Browser-bound sign-in.** Sign-in uses PKCE. The authorization state and verifier are bound to the browser that started the flow and are single use. A callback copied to another browser must not establish a session.
- **D-54 — Live sessions.** A valid JWT signature does not show that a session is active.

## How the decisions are applied

1. Every request with a web token checks signature, issuer, audience and expiry, and then confirms with the auth server that the session is still active. A signed-out, revoked, removed or disabled (banned) account is refused. If the check cannot be made, the request is refused and nothing is read or written. A banned account is checked explicitly, because the auth server's identity response still accepted its token.
2. Only GitHub or Google OAuth sign-ins are accepted (FR-001, ADR-001 "no custom password"). Email/password and anonymous sign-in are switched off at the auth provider, and the backend refuses a session that did not come from an OAuth sign-in.
3. Invitation listing uses the verified identities the auth server returns for the caller's token. The identity module computes the keyed hashes; the privileged function receives only hashes and reads no account table. It trusts the identity module for them, as it already does for the acting principal.
4. Acceptance uses only the identity proven by a recent interactive sign-in. The sign-in time is the authentication-method time in the token, not its issue time, which moves on every refresh. If that one identity cannot be singled out, acceptance answers `FRESH_SIGN_IN_REQUIRED`.
5. The authorization state and verifier stay on the server. The browser holds a short-lived secret in a cookie that is `HttpOnly`, `Secure`, `SameSite=Lax` and not settable by a sibling subdomain (`__Host-`). Nothing in a URL is enough to finish a sign-in. A browser without the secret neither uses nor destroys the flow. Hosting must support this; if it does not, that is reported and the binding is not weakened.
6. Linked accounts: the same verified address resolves to one account; different addresses are different accounts. Only the identity used at a sign-in is refreshed, so another linked identity may be out of date.

## Local evidence (not hosted)

97 checks passed on branch `spike/02-identity-authentication` (`spikes/02-identity/`), using Supabase CLI 2.101.0, auth server v2.188.1, Postgres 17.6 and mock providers; the second provider is a stand-in and Google was not emulated. Item 4 relies on observed behaviour: after a repeat sign-in the used identity's update time equalled the token's sign-in time. That is not a documented guarantee and must be confirmed hosted.

## Open questions for the owner

**Q1 — Account contaminated by an unverified identity.** A refused unverified sign-in leaves an auth account carrying the claimed address, and the auth server e-mails that address a confirmation link. After the address owner clicked it, the auth server issued the unverified identity a session, and the owner's later verified sign-in joined the same account. The identity stayed marked unverified. A leftover record also blocked a real user from linking a second provider.
- **A (recommended, used experimentally in the spike):** the backend refuses any account carrying an identity not marked verified, and an operator removes the contaminated auth account so the owner can sign in cleanly. Consequence: until removal the real owner is locked out. Needs a restricted, audited removal procedure.
- B: refuse only sessions whose current sign-in used the unverified identity. Less lockout; depends on singling out that identity on every request, which rests on the observed behaviour above.
- C: stop the confirmation e-mail being usable (provider mail settings). Not verified; must be tested hosted. Could complement A.

FR-001 already requires that an unverified identity is refused (EX-71). Which mechanism, and who removes leftover records, is not decided. P01 should not be built until it is.

**Q2 — CLI credentials when the auth account is disabled or deleted outside E-BRAIN.** Connection credentials are E-BRAIN's own and are not revoked by web sign-out. In the spike they also survived banning or deleting the auth account. No approved requirement covers an out-of-band auth action. Recommendation: the operator runbook revokes the account's connections when it disables an account; decide in the S02 slice spec.

## Follow-up for SPIKE-5

The retention requirement deletes pilot auth accounts through the maintenance path. Given finding 1, that path may not be able to delete from the auth schema directly and may need the auth server's administrative interface. Not tested; no change made here.

## Docs updated

PRD (FR-001, BR-050, NFR-005, D-52…D-54, SPIKE-2 row, scenario ranges), architecture, data model, global UX, ADR-003, OpenAPI (descriptions only; no operation, schema or response added), acceptance scenarios EX-67…EX-71, and P01. SPIKE-2 stays open until hosted integration and security checks pass. The canonical foundation audit is a dated record and is not rewritten; the items above arose after it.
