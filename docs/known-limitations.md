# Known security and retention limitations (deadline MVP)

State on 4 Dec 2026, deployed application `eafb7fe`. Found in the account tests of that day (T5).
Account tests used a designated second account; the commands below name no real user.

## F1. Unbanning an account restores its earlier sessions (security)

**What happens.** While an account is banned, the web, the API and the agent bridge refuse it and a new sign-in
is refused. After an unban, a session that was issued **before** the ban works again. A ban suspends access; it
does not revoke sessions.

**Observed.** On the deployed service: banned → refused everywhere; unbanned → the same command-line session
worked again on the API and the agent bridge.

**Risk.** If an account is banned because a session or this computer's stored session was stolen, unbanning it
gives the thief access again.

| Mitigation | State |
|---|---|
| Do not unban an account whose session may be stolen; keep it banned | Banned refusal **verified** on live |
| Delete the account instead. Its sessions and refresh tokens are refused | **Verified** on live (but see F2) |
| Before unbanning, revoke its sessions in the Supabase SQL editor: `delete from auth.sessions where user_id = '<user id>';` | **Not tested.** Verify afterwards that the old session is refused |
| A user who can still sign in ends a session they hold with web **Sign out** or `ebrain logout --agent <name>` | **Verified** on live; it cannot end a session the user no longer holds |

## F2. Deleting an account does not delete its E-BRAIN data (retention)

**What happens.** Deleting the user at the authentication provider removes the sign-in account only. E-BRAIN's
tables have no link to it, so the account's workspace stays stored until the pilot's data deletion on
**9 Jan 2027, 08:00 IST**. That deletion is a manual operator action: automated shutdown is not built.

**Observed.** The deleted test account was refused everywhere. Its data was not removed by the deletion (by
design of the schema; the stored rows were not read back on live). One synthetic note of that account remains.

**Exposure.** No other user can read it: access is per account, and the deleted account is refused. Whoever
operates the database can. Signing in again with the same GitHub account creates a **new** account with a new,
empty workspace (not tested here).

| Mitigation | State |
|---|---|
| Before deletion, the account's owner uses **Forget** on each session, which blocks and purges the content | Forget **verified** on live |
| After deletion, the operator removes the workspace in the SQL editor: `delete from ebrain.user_profile where user_id = '<user id>';` Check the id twice: it cannot be undone | **Tried on a disposable local database only**, as superuser: all 91 rows of that account in 15 tables went, another account's 91 rows were unchanged. **Not tried on the hosted database**; afterwards confirm the count is zero |
| Carry out the pilot-wide data deletion on 9 Jan 2027 | **Not rehearsed** |

The retention notice shown before use states the deletion date. It does not say that deleting a sign-in account
leaves the data until then.

## Owner observation

Neither GitHub account used in testing received a confirmation e-mail from Supabase at sign-in (4 Dec,
owner-observed; with the Email provider off and "Confirm email" on).
