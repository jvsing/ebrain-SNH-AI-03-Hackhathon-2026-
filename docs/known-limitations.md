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

## K-MCP-1. Remote account revalidation

Every remote MCP request and OAuth code or refresh exchange checks Supabase with the original authorizing
browser session. A confirmed ban or deletion revokes the account's E-BRAIN grants and pending codes.
An auth outage denies requests and preserves credentials for retry. A completed sign-out, session expiry or
process restart requires a new consent flow. Remote traffic does not extend browser idle expiry.

The check protects requests made while the account is disabled. It cannot observe a ban that starts and
ends between requests. Before lifting a ban, revoke remote credentials in SQL Editor. Verify the account
UUID and use the same value in each statement.

```sql
begin;
select 1 from ebrain.user_profile where user_id = '<verified user UUID>' for no key update;
update ebrain.mcp_grant set revoked_at = now() where user_id = '<verified user UUID>' and revoked_at is null;
update ebrain.mcp_token set revoked_at = now() where user_id = '<verified user UUID>' and revoked_at is null;
commit;
```

Verify that a previously connected tool is refused. An operation already admitted before a ban may finish.
[Phase 1 developer manual](phase-1-remote-mcp-manual.md)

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

## React release and Streamlit rollback (5 Dec 2026)

| ID | Limit |
|---|---|
| H1 | Add Memory and Ask Memory are locked on Home. React offers Add only from a conflict or stored session. Ask from a connected agent |
| H2 | React keeps the session in one server process and survives a page reload. Sleep, restart or redeploy ends the session. Streamlit signs out on reload |
| H3 | The server image uses `requirements.lock` and `frontend/package-lock.json`. The installed command-line client pins its direct dependencies |
| H4 | One server process and no database connection pool. Most memory reads load the workspace. Connect uses a scoped aggregate for receipt status |
| H5 | Retrieval is keyword matching in the engine. The `claim.search` full-text index in the schema is not queried |
| H6 | See [compatibility](compatibility.md) for browser and installer checks. Production rollback is pending the approved rehearsal |
| H7 | Windows: stored sign-in and setting files can become unreadable ("Access is denied") to a normal process. Seen once on 5 Dec on the owner's computer; writing them from an Administrator window is the probable cause, not proven. Recover with `logout` and `login` ([onboarding](onboarding.md)) |
| H8 | Submission actions are available in submission results. Stored records and versions carry the resulting status and reason, which are what History and Evidence display. |

## Roadmap (proposed, none started)

1. **Security and retention:** revoke sessions on unban (F1); delete E-BRAIN data with the account (F2);
   automate the pilot data deletion; rate limiting; rehearse rollback and restore.
2. **Website:** prove the React release and production rollback. The 2D map, a web Ask page, export and unlocking
   the Home cards are outside this release.
3. **Memory quality:** a scope argument on the agents' `ask`; instructions that make agents declare
   dependencies; query the database full-text index; later, vector search.
4. **Agents:** Codex session capture; remote MCP for web assistants.

The pilot has no rate limiting. Secret and prompt-injection screening match known patterns and can miss sensitive
material. The unban limitation above still applies to sessions whose refusal has never been observed during a ban.

React clears its local sessions even if the provider cannot confirm sign-out. Supabase revokes refresh tokens
at sign-out, and access JWTs can remain valid until expiry. E-BRAIN checks the provider before reporting that the
old token was refused. [Supabase sign-out behavior](https://supabase.com/docs/guides/auth/signout)

When the owner decides a conflict, only the answer changes memory. Other facts written in the reason are kept as text
and do not become memories. A decision can be undone by a newer decision or by forgetting its session. The older
Streamlit pages cannot decide conflicts.

## Universal Connect and Import (built 7 Dec 2026, not released)

The first release ships remote MCP and the Connect page only. Import is off; U3 to U9 and U11 apply once it is on.

| ID | Limit |
|---|---|
| U1 | A remote tool must sign in again after the server sleeps or restarts, among other events ([DR-4](decision-register.md#dr-4-reconnecting-after-sleep-or-restart)) |
| U2 | No real vendor tool, install link or chat export format has been tried. Gemini is not offered |
| U3 | Import: one `conversations.json` (not the zip), the newest 200 parts, one public repository you own without forks, documentation files only. No pull requests, issues or commits |
| U4 | Extraction quality depends on the user's agent and uses its allowance. Command-line installs made before this release must be reinstalled to process website imports |
| U5 | Undo forgets for good: the same text, and later messages of the same chat, are refused afterwards |
| U6 | Only import Save checks the per-account budget; agent saves are stopped only by the shared storage guard |
| U7 | One project name per import; no name mapping, sensitive-category marks or bulk conflict actions |
| U8 | Repository files carry no date, so an old document is not dated as old |
| U9 | Expired staged text is deleted when the server next runs. While it sleeps, expired text remains stored but unreachable |
| U10 | The Coming soon page still lists repository attachment and import as not built |
| U11 | One import keeps at most 200 claims; import the same source again for the rest. At 1,000 claims, preview took over 20 seconds on a laptop. Timing on the free server is unmeasured, and slower with more stored memory |
