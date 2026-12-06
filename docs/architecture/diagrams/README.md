# Architecture diagrams

Editable sources of the diagrams shown in the [README](../../../README.md). Each `.mmd` file is the only source;
the fenced copies in the README and in this page are generated from them:

```powershell
python scripts/sync_diagrams.py            # rewrite the copies from the .mmd files
python scripts/sync_diagrams.py --check    # fail if a copy is out of date (a test runs this)
```

**Standard.** Structure follows the [C4 model](https://c4model.com): context and containers in the high-level design,
components in the low-level design. Behaviour uses UML sequence and entity-relationship notation. The diagrams are
[Mermaid](https://mermaid.js.org), which GitHub renders. To render one to an image locally:
`npx @mermaid-js/mermaid-cli -i hld.mmd -o hld.svg`.

**Legend (flowcharts).** Solid border: implemented and verified. Dotted, grey fill: implemented with an unverified
part. Dashed, grey text: planned and not built. Black fill: a person or an outcome.

**Evidence.** The diagrams are derived from `ebrain/` (server, api, auth, db, engine, mcp, cli), the migration
`ebrain/db/migrations/versions/0002_mvp_memory.py`, the contract `docs/contracts/openapi-mvp.yaml` and the notes in
[docs/architecture](../README.md). Where a note and the code differed, the code was followed.

| Diagram | Level | Source |
|---|---|---|
| [High-level design](#high-level-design) | C4 context and containers | [hld.mmd](hld.mmd) |
| [Components](#components) | C4 components | [lld-components.mmd](lld-components.mmd) |
| [Write path](#write-path) | UML sequence | [lld-write-pipeline.mmd](lld-write-pipeline.mmd) |
| [Conflict decisions](#conflict-decisions) | Decision flow | [lld-conflict-decision.mmd](lld-conflict-decision.mmd) |
| [Read path and evidence](#read-path-and-evidence) | UML sequence | [lld-read-and-evidence.mmd](lld-read-and-evidence.mmd) |
| [Sign-in and isolation](#sign-in-and-isolation) | UML sequence | [lld-auth-and-isolation.mmd](lld-auth-and-isolation.mmd) |
| [Data model](#data-model) | Entity relationship | [lld-data-model.mmd](lld-data-model.mmd) |

## High-level design

<!-- diagram: hld -->
```mermaid
flowchart TB
  person(["Person: developer or reviewer"])

  subgraph local["User's computer"]
    agents["Coding agents<br/>Claude Code, Codex"]
    bridge["ebrain command line<br/>and local MCP bridge"]
  end

  browser["Web browser"]

  subgraph service["E-BRAIN service: one process on Render"]
    react["React website<br/>/new/ today, / after gate G6"]
    streamlit["Streamlit website<br/>/ by default, rollback path"]
    installer["Installer and client download"]
    api["HTTP API /api/v1<br/>FastAPI"]
    engine["Memory engine<br/>rule set mvp-1, in-process library"]
  end

  subgraph supabase["Supabase"]
    auth["Supabase Auth"]
    db[("PostgreSQL<br/>row-level security")]
  end

  github["GitHub<br/>identity provider"]

  webassist["Claude Web, ChatGPT Web<br/>remote MCP connectors"]
  org["Organization workspaces"]
  vector["Semantic vector search"]

  person --> agents
  person --> browser
  agents -- "MCP over stdio" --> bridge
  bridge -- "HTTPS" --> api
  browser -- "HTTPS" --> react
  browser -- "HTTPS" --> streamlit
  browser -. "one command" .-> installer
  react -- "HTTPS" --> api
  streamlit -- "in process" --> api
  api -- "Python call" --> engine
  api -- "scoped SQL" --> db
  api -- "live session check" --> auth
  auth -- "OAuth" --> github

  webassist -.-> api
  org -.-> db
  vector -.-> db

  classDef implemented fill:#ffffff,stroke:#111111,color:#111111,stroke-width:1.5px
  classDef unverified fill:#f2f2f2,stroke:#555555,color:#111111,stroke-dasharray:2 3,stroke-width:1.5px
  classDef planned fill:#ffffff,stroke:#8a8a8a,color:#666666,stroke-dasharray:6 4
  classDef actor fill:#111111,stroke:#111111,color:#ffffff
  class person actor
  class agents,bridge,browser,react,installer,api,engine,auth,db,github implemented
  class streamlit unverified
  class webassist,org,vector planned
```

## Components

<!-- diagram: lld-components -->
```mermaid
flowchart TB
  subgraph clients["Clients"]
    direction LR
    mcp["ebrain/mcp<br/>get_context, ask, get_evidence,<br/>submit, restore_history, save_history"]
    cli["ebrain/cli<br/>connect, login, capture, hook,<br/>history, loopback sign-in"]
    spa["frontend (React)<br/>Home, Mesh, Activity, Connect"]
  end

  subgraph svc["ebrain service: uvicorn ebrain.server:app"]
    direction TB
    server["server.py<br/>security headers, routes,<br/>UI mode switch"]
    subgraph apilayer["ebrain/api"]
      direction LR
      routes["app.py<br/>operations of the OpenAPI contract"]
      guard["errors.py<br/>problem responses, request guard"]
      service["service.py<br/>submit, retrieve, evidence, Forget"]
      present["present.py, mesh.py<br/>views, graph payload"]
    end
    subgraph authlayer["ebrain/auth"]
      direction LR
      live["supabase.py<br/>live session check, one GitHub identity"]
      pkce["browser.py, web_session.py<br/>single-use PKCE, opaque sessions"]
    end
    subgraph enginelayer["ebrain/engine: pure, deterministic"]
      direction LR
      submit["submit.py<br/>validate, screen, resolve"]
      screening["screening.py, evidence.py<br/>secrets, injection, trust, independence"]
      rules["rules.py, identity.py, normalize.py<br/>rule set mvp-1, subjects, scopes"]
      project["projection.py, intervals.py<br/>valid time, known time"]
      commit["commit.py, apply.py<br/>relations, self-healing, events"]
      query["query.py<br/>keyword ranking, evidence"]
      forget["forget.py, exclusions.py<br/>purge, keyed fingerprints"]
    end
    subgraph datalayer["ebrain/db"]
      direction LR
      access["access.py<br/>restricted role, per-request scope"]
      store["store.py<br/>persist change sets under workspace lock"]
    end
  end

  subgraph pg["Supabase PostgreSQL, schema ebrain"]
    direction LR
    tables[("17 tables<br/>forced row-level security")]
  end

  authsrv["Supabase Auth<br/>GitHub"]

  mcp --> cli
  cli -- "HTTPS, per-agent session" --> server
  spa -- "HTTPS, browser session" --> server
  server --> routes
  routes --> guard
  routes --> live
  routes --> pkce
  routes --> service
  routes --> present
  live --> authsrv
  service --> submit
  service --> query
  service --> forget
  submit --> screening
  submit --> rules
  submit --> project
  submit --> commit
  service --> access
  access --> store
  store --> tables

  classDef implemented fill:#ffffff,stroke:#111111,color:#111111,stroke-width:1.5px
  classDef external fill:#f2f2f2,stroke:#555555,color:#111111
  class mcp,cli,spa,server,routes,guard,service,present,live,pkce,submit,screening,rules,project,commit,query,forget,access,store,tables implemented
  class authsrv external
```

## Write path

<!-- diagram: lld-write-pipeline -->
```mermaid
sequenceDiagram
  autonumber
  participant AG as Coding agent
  participant BR as Local MCP bridge
  participant API as API and service
  participant EN as Memory engine
  participant DB as PostgreSQL

  AG->>BR: submit(session, evidence[], candidates[]) over stdio
  BR->>API: POST /api/v1/submissions with the agent's own session
  API->>API: check the live session, resolve user and workspace, require the notice
  API->>DB: begin one transaction, set scope, lock the workspace
  API->>DB: read the workspace state and the idempotency receipt
  alt the same submission was received before
    DB-->>API: stored receipt
    API-->>BR: replay the stored receipt
  else new submission
    API->>EN: submit(state, input) with injected clock and ids
    EN->>EN: screen evidence for secrets and injection, check forgotten fingerprints
    EN->>EN: verify each excerpt occurs in the cited evidence
    EN->>EN: normalize subject, predicate, value and scope, then resolve identity
    EN->>EN: decide per claim with rule set mvp-1, confidence and valid and known time
    EN-->>API: change set with a decision and reason code per claim
    alt dry run
      API-->>BR: preview only, nothing stored
    else commit
      API->>DB: write evidence, claims, versions, relations, event, receipt and audit rows
      DB-->>API: committed revision
      API-->>BR: receipt with status, reason and evidence references
    end
  end
  BR-->>AG: accepted, quarantined, disputed or rejected, with the reason
```

## Conflict decisions

<!-- diagram: lld-conflict-decision -->
```mermaid
flowchart TD
  start(["Candidate claim with a quoted excerpt"])
  gate{"Refused before comparison?"}
  refuse["REJECT<br/>FORGOTTEN_EXCLUDED, INJECTION_BLOCKED,<br/>EXCERPT_MISMATCH, SECRET_IN_CLAIM"]
  held{"Held for missing context,<br/>below the threshold or outranked?"}
  quarantine["QUARANTINE<br/>ambiguous subject or context, uncertain,<br/>unverified, weak conflict or outranked"]
  idea{"Plan, proposal or<br/>turned-down option?"}
  coexist_idea["COEXIST or REJECT<br/>recorded, never treated as fact"]
  retracted{"Does it correct an<br/>earlier belief?"}
  replace_corr["REPLACE<br/>CORRECTION_APPLIED"]
  equal{"Equal standing<br/>and different value?"}
  dispute["DISPUTE<br/>DISPUTED_EQUAL_STANDING"]
  relation{"Justified change?"}
  modify["MODIFY<br/>REFINES_EARLIER"]
  replace["REPLACE<br/>SUPERSEDES_EARLIER,<br/>NEGATION_ENDED_INTERVAL"]
  known{"Same memory seen before?"}
  corroborate["CORROBORATE<br/>INDEPENDENT_SUPPORT_ADDED,<br/>NO_NEW_INDEPENDENT_SUPPORT"]
  context{"Different context<br/>or temporary override?"}
  coexist["COEXIST<br/>DIFFERENT_CONTEXT, TEMPORARY_OVERRIDE"]
  accept["ACCEPT<br/>NEW_KNOWLEDGE"]
  heal["Self-healing: dependents of a changed memory<br/>are flagged NEEDS_REVIEW"]

  start --> gate
  gate -- yes --> refuse
  gate -- no --> held
  held -- yes --> quarantine
  held -- no --> idea
  idea -- yes --> coexist_idea
  idea -- no --> retracted
  retracted -- yes --> replace_corr
  retracted -- no --> equal
  equal -- yes --> dispute
  equal -- no --> relation
  relation -- refines --> modify
  relation -- supersedes --> replace
  relation -- none --> known
  known -- yes --> corroborate
  known -- no --> context
  context -- yes --> coexist
  context -- no --> accept
  replace_corr --> heal
  modify --> heal
  replace --> heal

  classDef step fill:#ffffff,stroke:#111111,color:#111111
  classDef outcome fill:#111111,stroke:#111111,color:#ffffff
  classDef note fill:#f2f2f2,stroke:#555555,color:#111111
  class gate,held,idea,retracted,equal,relation,known,context step
  class refuse,quarantine,coexist_idea,replace_corr,dispute,modify,replace,corroborate,coexist,accept outcome
  class start,heal note
```

## Read path and evidence

<!-- diagram: lld-read-and-evidence -->
```mermaid
sequenceDiagram
  autonumber
  participant AG as Coding agent
  participant BR as Local MCP bridge
  participant API as API and service
  participant EN as Memory engine
  participant DB as PostgreSQL
  participant UI as Website

  AG->>BR: ask(question, project?, valid_at?, known_at?)
  BR->>API: POST /api/v1/ask with the agent's own session
  API->>API: take user and workspace from the verified session, never from the request
  API->>DB: one scoped read transaction under row-level security
  DB-->>API: workspace state
  API->>EN: query(state, question, clocks)
  EN->>EN: keyword match with aliases, status policy and ranking
  EN-->>API: answers with status, confidence, scope and needs_context
  API->>DB: store an evidence snapshot of what was returned
  API-->>BR: answers and an evidence link
  BR-->>AG: labelled context for the agent's own reasoning
  UI->>API: GET /api/v1/evidence/{snapshot_id} with the viewer's session
  API->>DB: re-check the viewer's scope and forgotten records
  API-->>UI: stored quotes, sources and versions, or Unavailable
```

## Sign-in and isolation

<!-- diagram: lld-auth-and-isolation -->
```mermaid
sequenceDiagram
  autonumber
  participant P as Person
  participant CLI as ebrain command line
  participant B as Browser
  participant SB as Supabase Auth
  participant GH as GitHub
  participant API as API
  participant DB as PostgreSQL

  P->>CLI: ebrain login (after reading and accepting the pilot notice)
  CLI->>CLI: start a loopback listener on 127.0.0.1 and make a PKCE verifier
  CLI->>B: open the authorize address
  B->>SB: authorize with the PKCE challenge
  SB->>GH: OAuth
  GH-->>SB: identity with a verified e-mail
  SB-->>B: redirect to the loopback callback with a one-time code
  B->>CLI: one-time code
  CLI->>SB: exchange the code with the verifier
  SB-->>CLI: session, stored for that agent only
  Note over CLI,API: the website uses the same PKCE flow with a browser-bound state and an opaque, process-local session
  CLI->>API: request with the session as bearer
  API->>SB: is this session still live?
  SB-->>API: user id and identity
  API->>DB: begin a transaction on the restricted role
  API->>DB: set app.user_id and app.workspace_id for this transaction only
  DB-->>API: rows visible to that user only (forced row-level security)
  Note over API,DB: a superuser or bypass-RLS role is refused at start, and queries also filter by workspace
```

## Data model

<!-- diagram: lld-data-model -->
```mermaid
erDiagram
  user_profile ||--o| workspace : "owns one personal"
  workspace ||--o{ memory_session : "contains"
  memory_session ||--o{ evidence_item : "holds"
  evidence_item ||--o{ assertion : "quotes"
  workspace ||--o{ claim : "contains"
  claim ||--o{ claim_version : "versioned by"
  claim ||--o{ claim_support : "backed by"
  assertion ||--o{ claim_support : "supports"
  claim ||--o{ claim_relation : "relates through"
  assertion ||--o{ claim_relation : "justifies"
  workspace ||--o{ memory_event : "ordered log"
  workspace ||--o{ submission_receipt : "idempotency"
  workspace ||--o{ evidence_snapshot : "answers"
  evidence_snapshot ||--o{ evidence_snapshot_item : "lists"
  workspace ||--o{ forget_operation : "records"
  workspace ||--o{ forget_exclusion : "keyed stubs"
  workspace ||--o{ audit_event : "audited by"

  workspace {
    uuid workspace_id
    uuid owner_user_id
    bigint event_head_seq
  }
  claim {
    uuid id
    text project
    text subject_norm
    text predicate
    text scope
    text value
    text layer
  }
  claim_version {
    uuid id
    uuid claim_id
    text status
    text confidence
    text reason_code
    timestamptz valid_from
    timestamptz valid_to
    timestamptz known_from
    timestamptz known_to
  }
  evidence_item {
    uuid id
    uuid session_id
    text source_kind
    text trust_class
    text content_hash
    boolean is_ebrain_echo
    boolean injection_flagged
  }
```
