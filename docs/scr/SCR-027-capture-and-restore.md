# SCR-027: honest first use, session-end capture and restoring earlier sessions

Date: 4 Dec 2026. Requested by the owner after testing the one-command connect (SCR-026). Built on
`task/capture-safety`. Released 4 Dec 23:16 IST with the owner's approval as an exception to the feature freeze.

## Why

Both agents answered "nothing stored" for project `ebrain`. All sign-ins reached the same account and
workspace, which held memories only under `synthetic-t4-655152` and `demo-payments (synthetic)`. Nothing had
ever been submitted for `ebrain`. The answers were correct; the product did not say that connecting creates
no memory, nor which project labels hold knowledge.

## Decisions

| ID | Decision |
|---|---|
| D-78 | The agent instructions ask to read before working and save before finishing, with the T-11 rules; an empty `get_context` says so and names other project labels |
| D-79 | Session-end capture: opt-in, default off, Claude Code only, through a `SessionEnd` hook. Evidence only (`candidates=[]`), from the moment it was turned on, after the last committed save |
| D-80 | No Codex hook: Codex runs a hook only after its own trust step, and that path was not verified |
| D-81 | Restore: local preview, typed `yes`, then the connected agent takes parts of at most 12,000 characters (`restore_history`, `save_history`). The bridge builds the evidence from the file |
| D-82 | Capture and restore use one record per local session under the original agent (`local:<session id>`) |
| D-83 | The demonstration uses an invented database (OrchidDB). Forgetting it must not block real words such as "PostgreSQL 17" from being saved later |
| D-84 | No change to the engine, database, API contract or server routes |

## Settings the client edits

The agents have no command to register a hook. `ebrain capture on` adds one `SessionEnd` entry to Claude
Code's `settings.json`: only if the file can be read as it is, keeping everything else, with a copy kept as
`settings.json.bak-ebrain`. `ebrain capture off` removes it.
