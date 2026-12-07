# API, MCP and command line

## MCP tools

Started by the agent as `python -P -m ebrain.cli mcp --agent claude-code|codex` (stdio). Code:
`ebrain/mcp/server.py`.

| Tool | Does | Main arguments |
|---|---|---|
| `get_context` | Accepted, current knowledge; counts what is disputed or in review | `project?`, `limit?` |
| `ask` | Keyword retrieval with a status per answer and an evidence link | `question`, `project?`, `valid_at?`, `known_at?` |
| `get_evidence` | Records and exact quotes behind an earlier `ask` | `snapshot_id` |
| `submit` | Sends evidence and claims; E-BRAIN decides | `session`, `evidence[]`, `candidates[]`, `dry_run?` |
| `restore_history` | Next part of the earlier sessions the user approved | none |
| `save_history` | Saves that part with claims that quote it | `part_id`, `candidates[]`, `dry_run?` |

Rules that matter for good results:

- Reuse the same `project`, subject, predicate and scope names, or an update will not match. Read with
  `get_context` first.
- Each claim quotes its evidence exactly (`excerpt`), or it is rejected.
- Say when something changed (`valid_from` or `change_hint`). Without it, two different values become a dispute.
- Declare `depends_on` when the source says one fact relies on another; only then can it be flagged later.
- Mark text that came from E-BRAIN with `is_ebrain_echo`.
- `ask` takes no scope argument; the answers carry their scope, and `needs_context` lists what to narrow.

Example prompts:

```text
Save this to E-BRAIN with the submit tool, for the project <name>: we decided <decision> because <reason>.
Quote my words as the evidence.

Using E-BRAIN, what do we know about <topic> in the project <name>? Use ask or get_context, then get_evidence
to show the supporting quotes and the evidence link.
```

## Deciding a conflict

On the website the owner can keep one claim, write their own answer or reject a held claim. The server copies the
project, subject, property and scope from the conflict, takes the answer exactly as given and stores the free text as
evidence; no text is interpreted. The competing claims recorded before the decision are set aside and kept. Claims
supported afterwards are judged normally, so newer evidence can reopen a conflict. Agents cannot decide: a bearer
request is refused, and an `origin_ref` starting with `ebrain:` is refused on submissions.

## Command line

| Command | Does |
|---|---|
| `ebrain connect --server <url>` | Signs in each agent found and registers the MCP server (what the one-line installer runs) |
| `ebrain login --agent <a> --server <url>` / `logout --agent <a>` | One agent's session |
| `ebrain whoami` | What the server confirms for each agent |
| `ebrain setup --server <url>` | Prints the registration lines to run by hand |
| `ebrain capture on\|off\|status\|flush` | Opt-in session-end capture (Claude Code only, off by default) |
| `ebrain history preview\|approve\|status\|clear` | Restoring earlier sessions, only after approval |

Sessions are kept outside the repository, encrypted with the Windows user's key on Windows and in
owner-only files elsewhere (`ebrain/cli/storage.py`).

## HTTP API

Contract: [contracts/openapi-mvp.yaml](contracts/openapi-mvp.yaml). Served under `/api`; the schema is not
exposed by the running service. Private operations use `Authorization: Bearer <user session>` for agents and
Streamlit, or an HttpOnly browser session cookie for React. If an Authorization header is present, it selects the
bearer path. Browser writes require same-origin checks and `X-CSRF-Token`. Workspace selection comes from the
principal verified on the request.

| Operation | Route |
|---|---|
| health, readiness | `GET /api/health`, `GET /api/ready` |
| notice, client configuration | `GET /api/v1/notice`, `GET /api/v1/client-config` |
| account | `GET /api/v1/me`, `POST /api/v1/me/notice` |
| browser session | `GET /api/v1/session`, `POST /api/v1/session/logout`, `POST /api/v1/session/logout-all` |
| Connect | `GET /api/v1/setup`, `GET /api/v1/agents/status` |
| write | `POST /api/v1/submissions` (`dry_run` previews) |
| read | `GET /api/v1/memories`, `/memories/{id}`, `/context`, `/conflicts`, `/sessions`, `/sessions/{id}` |
| decide a conflict (website only) | `POST /api/v1/conflicts/resolve` |
| retrieval | `POST /api/v1/ask`, `GET /api/v1/evidence/{snapshot_id}` |
| mesh | `GET /api/v1/graph` |
| forget | `POST /api/v1/forget/preview`, `POST /api/v1/forget/confirm` |
| synthetic demo data | `POST /api/v1/demo/load` |

Other public routes of the same process: `/ebrain-auth/start`, `/ebrain-auth/callback`, `/connect.ps1`,
`/connect.sh`, `/download/<wheel>` (client code only).

React sign-in uses `/auth/web/start` and `/auth/web/callback`. The session lives in one server process and lasts at
most seven days with a 24-hour idle limit. Visible Connect background polls do not extend the idle limit.
`agents/status` reports stored session counts and latest non-forgotten evidence observation times per agent.
Sign-out confirms provider revocation only when the provider accepts the call and refuses the old token.

## Remote MCP

With `EBRAIN_REMOTE_MCP=on`, clients connect to `/mcp` over stateless Streamable HTTP. Start discovery at
`/.well-known/oauth-protected-resource/mcp`. The issuer publishes `/.well-known/oauth-authorization-server`
with `/register`, `/authorize`, `/token` and `/revoke`. Approval uses the E-BRAIN browser session and the
current pilot notice. Authorization codes use S256 PKCE. The default `ebrain` scope can be requested with
`offline_access` for clients that use that scope to discover refresh support. The remote token audience is the canonical `/mcp`
URL. Each remote request and token exchange revalidates the authorizing browser session with Supabase. A confirmed account ban or deletion revokes the account?s remote credentials. The installed CLI keeps its separate bearer session.

The six tool names are shared with stdio. Remote `restore_history` returns `nothing_pending` in Phase 1.
`save_history` refuses when no import part is available. A remote submission uses the connection's tool
label and its own session and idempotency namespaces. The public submissions route reserves `MCP` and
`IMPORT` for server-controlled identity.

| Phase 1 operation | Wire behavior |
|---|---|
| `GET /api/v1/client-config?include_features=true` | Adds `features` and `mcp_url`. The default response keeps the installed CLI shape. |
| `GET /api/v1/connections` | Lists the signed-in owner's label, state and activity timestamps. |
| `DELETE /api/v1/connections/{grant_id}` | Revokes the connection and its credentials. Browser requests use the usual CSRF rules. |
| `POST /api/v1/session/logout-all` | Revokes all of the user's remote grants, including while the remote feature is disabled. |
| `GET /api/v1/evidence/{snapshot_id}?agent_labels=true` | Opt-in remote provenance for bearer callers. Browser cookie responses already include it. |
| `GET /api/ready` | Reports the `0003` baseline and the storage guard state. |

A connection's `state` is `connected`, `working`, `reconnect` (the browser session that approved it is gone, so the
tool is refused until it signs in again) or `disconnected`. `features.verified_tools` names the tools the operator
has tested.

## Import

Exists only with `EBRAIN_IMPORT=on`. Nothing here writes memory before `save`.

| Step | Route under `/api/v1` |
|---|---|
| list, budget, paused | `GET /imports` |
| start; add text; read a repository; finish staging | `POST /imports`, `/imports/{id}/parts`, `/github`, `/ready` |
| agent: next part; offer claims (bearer only) | `POST /imports/next-part`, `/imports/parts/{id}/extraction` |
| review; save; drop; undo | `POST /imports/{id}/preview`, `/save`, `/discard`, `/undo` |

Agents use `restore_history` and `save_history`: a part id starting `srv:` is a website import. `get_context` mentions
a waiting import. One tool holds an import at a time, for 15 minutes per part.

**Remote access list.** With `EBRAIN_REMOTE_MCP=on`, `EBRAIN_REMOTE_ALLOW` says who may connect: user ids separated by
commas, or `*` for every account. Empty admits nobody.
