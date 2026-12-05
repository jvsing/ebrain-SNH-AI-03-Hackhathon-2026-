# SCR-023: Identity lookup, browser-bound sign-in and live sessions
Raised by: agent, from SPIKE-2     Task: Stage 2 SPIKE-2     Status: Owner approved D-52…D-56 on 3 Dec 2026 (Q1 option A, Q2 account-level revocation); D-57 approves TESTING Q3 option A, which is not yet accepted; the Option C test is OPEN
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

## Q1 and Q2, as raised

- **Q1 — Account contaminated by an unverified identity.** A refused unverified sign-in leaves an auth account carrying the claimed address, and the auth server e-mails that address a confirmation link. After the address owner clicked it, the auth server issued the unverified identity a session, and the owner's later verified sign-in joined the same account. The identity stayed marked unverified. A leftover record also blocked a real user from linking a second provider. Options: **A** refuse any account carrying an unverified identity; B refuse only sessions that used it (relies on undocumented behaviour); C make the confirmation e-mail unusable through provider settings, as extra protection.
- **Q2 — CLI credentials after an out-of-band ban or deletion.** E-BRAIN connection credentials survived both in the spike.

## Decision (owner, 3 Dec 2026)

- **D-55 — Unverified identities (Q1: option A).** Application access is denied to any account carrying an unverified identity. A secure, audited recovery process is defined, and legitimate user data is never deleted automatically. Option C is to be tested as additional protection if the provider supports it; it never replaces the denial.
- **D-56 — Account-level CLI revocation (Q2).** Banned or deleted accounts retain no usable agent connection. This does not rely on manual operator action alone. Access fails closed when the account's required authorization state cannot be verified.

### Applying D-55 and D-56

1. "Application access" covers web and agent connections. The account state required for any call is: the account exists, is not banned, and carries no identity that is not marked verified.
2. A banned or deleted account's connections are revoked permanently and its unused device authorizations discarded. Lifting a ban revives nothing (BR-006).
3. A contaminated account is denied on every surface and its connections are revoked, because one may have been approved before the contamination was seen.
4. State that cannot be verified denies the call. That alone revokes nothing and deletes nothing.

### Recovery process for a contaminated account (defines D-55)

1. **Deny and record.** Access is refused and a content-free audit event records account ID, reason code and time. The denial shows no account detail. Nothing is removed.
2. **Preserve.** The account's E-BRAIN data stays untouched and unreadable through the account. Retention and authorized Forget still apply.
3. **Request.** The claimant asks the operator for recovery. No self-service path exists in the pilot.
4. **Establish authority.** The claimant shows control of a **verified** identity already on the account through a fresh sign-in at that provider. An unverified identity, an e-mail address alone or a username never counts. If authority cannot be established, the account stays denied until retention.
5. **Repair, restricted and audited.** After explicit confirmation of the exact account and identity, the operator removes only the unverified identity, ends every session and removes any password. The account and its data are not deleted. The audit records operator, time, account ID, identity provider and reason, with no content.
6. **Account with no verified identity.** It cannot be recovered. Its auth record may be removed, as a separate explicit and audited step, only after confirming it holds no E-BRAIN data.
7. **Return.** Access returns only when a later check shows the required state. Revoked connections stay revoked; each needs a new device authorization.

Whether an operator can remove a single identity on the hosted service is not verified; if it cannot, the account stays denied and this is raised again.

## Q3 — how agent calls learn the account state (D-56)

An agent call carries no user token, so the D-52 lookup cannot serve it, and D-52 introduces no privilege on the auth schema. Options, none tested or adopted:
- **A (recommended to test first):** a database trigger on the auth account and identity tables, installed once at setup, writes the account state into an E-BRAIN table and revokes connections in the same transaction. The runtime roles gain nothing on the auth schema; a missing or unreadable state denies. Needs trigger creation on provider-owned tables, unverified hosted, and your agreement that setup-time trigger access is compatible with D-52.
- B: the backend asks the auth server's administrative interface on each call. Direct and current, but needs the project's secret key at run time, which can read and delete every account.
- C: periodic reconciliation only. Leaves a window in which a banned account still works; does not meet D-56 alone.

### Decision (owner, 3 Dec 2026)

- **D-57 — Test Q3 option A.** A narrowly scoped database trigger for account-state synchronization and automatic credential revocation is approved **for testing**. The runtime backend receives no broad auth-schema privilege. An unverifiable account state denies. Trigger reliability, account deletion, bans and credential revocation are tested before the design is accepted.

### What was tested (local stack, mock providers; not hosted)

Two triggers on the auth account and identity tables, installed once, copy state into E-BRAIN tables and revoke connections in the auth server's own transaction. Their functions are owned by a role with no privilege on the auth schema and read only the changed row; the setup role reads existing accounts once. The synchronization suite passed 43 of 43: no false revocation in ordinary activity; bans and hard and soft deletion through the auth administration interface; uncollected device codes; lifted bans reviving nothing; installation over existing accounts; 25 bans racing 200 approvals and collections; 20 sequential bans and deletions; missing state and disabled or replaced triggers denying without revoking; no runtime access to auth tables or synchronized state. One earlier run stopped when an administrative ban or delete request timed out after 30 seconds; two reruns did not reproduce it and the cause is **unknown**.

### Findings that limit the design

1. **Changes made while triggers do not fire are lost.** After a trigger was disabled and re-enabled, or a change made in replica mode as some restores do, a banned account's agent connection still worked. The integrity check sees a trigger that is disabled now, not one that was. Required control if accepted: trigger maintenance and every restore (BR-044) deny agent access until synchronization is reinstalled from current state. No application control can detect an unannounced disable and re-enable by the platform.
2. **A synchronization failure blocks the auth server's writes**, including sign-in. State never diverges, at the cost of availability.
3. **The auth server's verification marker is rewritten by the confirmation click.** After the address owner clicked and then signed in, both the owner's identity and the never-verified one read as verified, so the D-52 lookup alone does not meet D-55. In the test, the synchronized state remembers an identity **created** unverified until recovery removes it, and web calls apply that state too. A legitimate identity first created unverified therefore also needs recovery. Identities rewritten before installation cannot be recognized.
4. Not covered or not tested: emptying the auth tables, hosted permission to create these triggers, platform upgrades that change the auth tables.

### Open before acceptance

Hosted trigger behaviour; the unexplained timeout; the controls for finding 1; your confirmation of finding 3's rule (remember identities created unverified, and apply account state to web calls); recovery on the hosted service.

## Open: Option C test

Not tested. Candidates: remove the usable link from the confirmation message, and check whether the hosted default mailer delivers to addresses outside the project team. Whether either is supported on the free plan is unverified.

## Follow-up for SPIKE-5

The retention requirement deletes pilot auth accounts through the maintenance path. Given finding 1, that path may not be able to delete from the auth schema directly and may need the auth server's administrative interface. Not tested; no change made here.

## Docs updated

PRD (FR-001, BR-050, NFR-005, D-52…D-54, SPIKE-2 row, scenario ranges), architecture, data model, global UX, ADR-003, OpenAPI (descriptions only; no operation, schema or response added), acceptance scenarios EX-67…EX-73, and P01. D-55 and D-56 amend BR-006 and add D-55, D-56, EX-72 and EX-73. SPIKE-2 stays open until hosted integration and security checks pass. The canonical foundation audit is a dated record and is not rewritten; the items above arose after it.
