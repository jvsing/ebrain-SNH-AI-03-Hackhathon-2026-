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

## Memory intelligence limits (rule set mvp-1)

M1 to M3 were reproduced on 4 Dec by running the engine on synthetic data in memory; M4 is read from the code.

| ID | Limit | Consequence | What helps |
|---|---|---|---|
| M1 | The engine compares values as text. `PostgreSQL` and `PostgreSQL 17` are different values | Sent without a hint, the second one makes both **Disputed**; sent as the agent's own observation, it is **Quarantined**. With `change_hint=REFINES` it is a MODIFY | Agents send `REFINES`; a later trusted statement can resolve the dispute |
| M2 | Replacement depends on the agent: a changed value with no `change_hint` and no `valid_from` is a dispute, not a REPLACE. Different project, subject or predicate names create separate memories | False disputes or duplicates | `get_context` first; reuse names; send hints and dates |
| M3 | Echo protection needs `is_ebrain_echo`, or a verbatim copy of 40 or more characters. Reworded E-BRAIN content that is not marked counts as independent support | Confidence can be higher than justified | Agents mark echoes, including reworded ones |
| M4 | Dependencies exist only when an agent declares `depends_on`; the bridge's instructions do not ask for it | Self-healing does not reach undeclared dependents | An instruction text change (optional task in `memory-mesh-v2.md`) |

Retrieval is by keyword: a question that shares no word with a memory finds nothing.

## Memory Mesh V2 (deployed 4 Dec)

| ID | Limit |
|---|---|
| V1 | Search in the Mesh is keyword search; it shows stored records and quotes and does not reason |
| V2 | A view holds at most 1,000 records (about 250 to 300 memories with their evidence); an open page shows what it loaded until it reruns |
| V3 | Occasional brief stutters: on one laptop with integrated graphics the typical frame rate was about 60 fps at 1,000 synthetic records, but single frames of up to about 0.3 s appeared in some runs. A browser trace put them in frame presentation; the cause was not isolated. **Accepted by the owner for this release** |
| V4 | Not tested: other browser engines, phones and touch, screen readers |
| V5 | The installer scripts and the command-line package are public addresses that need no sign-in; they hold client code only |
| V6 | Connecting an agent runs a script from this site on the user's computer, which fetches `uv`, Python and libraries from third parties |
| V7 | Connecting still needs a terminal paste. A button without a terminal needs a hosted agent server with its own sign-in, which is not built |

## Capture and restore (SCR-027, deployed 4 Dec)

| ID | Limit |
|---|---|
| R1 | Saving during a conversation depends on the agent calling `submit`: best effort |
| R2 | Automatic capture is for Claude Code only. It was seen working with headless `claude -p`; ending a chat in the VS Code panel was not tried. A killed session may not be captured |
| R3 | Capture keeps every unsaved typed message and final answer, also from sessions that only asked questions. Screening does not catch every secret |
| R4 | A session that could not be sent waits until another session ends or the bridge starts again |
| R5 | Restore reads only session files still on this computer. Claude Code removes old ones by default (30 days unless changed), so a longer period may find less |
| R6 | The original date of a restored message is in its source label; the stored time is the time of restoring. Without a date or change hint, an old value that differs from a current one is recorded as a dispute |
| R7 | What is worth keeping from a restored part is the agent's judgement; it uses the user's agent allowance |
| R8 | The session file formats belong to the agents and can change; what is not understood is skipped |
| R9 | Forget permanently refuses the distinctive sentences and values of what was forgotten, in that workspace |
| R10 | The Codex `/hooks` trust path, macOS, and Linux capture with a real agent were not tried |

## Owner observation

Neither GitHub account used in testing received a confirmation e-mail from Supabase at sign-in (4 Dec,
owner-observed; with the Email provider off and "Confirm email" on).

## Repository handoff (5 Dec 2026)

| ID | Limit |
|---|---|
| H1 | Add Memory and Ask Memory are locked on the website. The pages remain reachable from a conflict or a stored session (add) and by their addresses; they are hidden, not removed or blocked |
| H2 | Reloading the page still signs the user out: the website session lives in the server process |
| H3 | The server image is fully locked (`requirements.lock`); the client installed on a user's computer pins only its direct dependencies |
| H4 | One server process; every request opens a database connection and loads the whole workspace. Performance beyond demonstration size is unmeasured |
| H5 | Retrieval is keyword matching in the engine. The `claim.search` full-text index in the schema is not queried |
| H6 | Not tested: macOS, the interactive agent panels for the demonstrations, non-Chromium browsers, phones, screen readers, rollback |
| H7 | Windows: stored sign-in and setting files can become unreadable ("Access is denied") to a normal process. Seen once on 5 Dec on the owner's computer; writing them from an Administrator window is the probable cause, not proven. Recover with `logout` and `login` ([onboarding](onboarding.md)) |

## Roadmap (proposed, none started)

1. **Security and retention:** revoke sessions on unban (F1); delete E-BRAIN data with the account (F2);
   automate the pilot data deletion; rate limiting; rehearse rollback and restore.
2. **Website:** replace Streamlit with React, TypeScript and Vite, served as static files by the same FastAPI
   service on Render (a Node build stage in the Dockerfile). Keep the API contract, and generate types from it.
   Reuse `mesh/frontend/scene.js`. The main work is a secure cookie session with CSRF protection, which also ends
   the sign-out on reload. Then unlock Add Memory and Ask Memory.
3. **Memory quality:** a scope argument on the agents' `ask`; instructions that make agents declare
   dependencies; query the database full-text index; later, vector search.
4. **Agents:** Codex session capture; remote MCP for web assistants.

