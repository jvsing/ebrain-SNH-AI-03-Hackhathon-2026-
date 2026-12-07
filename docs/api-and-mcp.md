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
