# Local-first memory for E-BRAIN: research note

Date: 4 Dec 2026. Research only. Nothing in code, schema or configuration was changed.

How to read the labels:

- **[Code]** checked in this repository.
- **[n]** stated by source n in the reference list. "(summary)" there means only a search summary was read.
- **[Inf]** my inference or design proposal. Not tested.
- **[Est]** my estimate. Not measured.

## 0. Owner decisions (4 Dec 2026, SCR-025 D-74)

Accepted as **future direction**. Nothing here is implemented, and no storage change is made for the 5 Dec release.

| Users | Direction |
|---|---|
| Hosted | Existing Supabase architecture |
| Privacy-conscious | Local SQLite with the existing memory engine; Obsidian only as an optional readable projection, never the authoritative store |
| Organizations | Organization-controlled infrastructure first, then explicit publication and sharing |

Limitations that stay stated: privacy and metadata (section 5); the operator of the hosted service can read stored data (sections 2 and 3.1); a cloud AI agent receives whatever it reads (section 10); backups and copies limit Forget (sections 4.2 and 11); a migration with a new fingerprint key loses protection for content forgotten earlier (section 13).

**Not accepted:** silently losing earlier Forget protection in a migration. It needs its own design and product decision before any migration is built. This replaces the "accept and disclose" option in section 13 until then.

**Priority roadmap:** export for hosted users, and account-level data deletion (closes F2 in `known-limitations.md`). Export matters before the pilot data is deleted on 9 Jan 2027.

## 1. Summary and recommendation

- **Recommended:** run the existing memory engine on the user's own device with a local **SQLite** store (model C). Keep the same stdio MCP bridge. Show the web pages and the Mesh from a **local-only** web app on the same device. Offer Obsidian as an **optional, one-way, readable copy**, not as the memory store. [Inf]
- **Owner's idea (Obsidian vault as the store):** good as a human-readable view. **Not sufficient as the store.** Markdown and backlinks enforce none of E-BRAIN's rules, and copies of notes make Forget much weaker. [Inf, reasons in sections 3 and 4]
- **Organizations:** the simplest safe path is the current server and PostgreSQL **on organization infrastructure** (model E below). Add "private local memory plus explicit publication" later. [Inf]
- **Biggest honest limit:** local storage is not AI privacy. A cloud agent still receives every memory it reads. [7]
- **A CDN does not solve this problem** (section 8).

Why this is cheap to attempt: the engine is a pure library with no database, network or model call; it takes a `WorkspaceState` and returns a `ChangeSet` (`ebrain/contracts/engine.py`, `ebrain/engine/`). [Code] The persistence and service layers are tied to PostgreSQL and must get a second implementation. [Code]

## 2. Where data is today (model A)

- Sessions, source text, assertions, claims, claim versions (history), relations, events, Forget fingerprints, audit events and question snapshots are rows in PostgreSQL (`ebrain/db/store.py`, migration `0002`). [Code]
- Content is written to ordinary columns. I saw no application-level encryption of content. [Code] Whoever operates the database can read it (`docs/known-limitations.md`, F2). [Code]
- The web app is **Streamlit**: page logic runs in a Python process on the server, and calls the API on the loopback of that same process (`ebrain/web/client.py`). [Code] All content shown or typed in the web app passes through the Render process. [Code]
- The Mesh is drawn in the browser, but its graph data is sent to the browser by that server process (`ebrain/web/mesh/component.py`). [Code]
- The agent connection stores a session locally, protected by Windows DPAPI, and refuses synchronized folders and Git repositories (`ebrain/cli/storage.py`). [Code]
- Deleting the sign-in account does not delete memory data (F2). The pilot notice says the build offers **no export**; data is deleted on 9 Jan 2027 (`ebrain/api/notice.py`). [Code]

## 3. The storage models

- **A. Hosted Supabase** (current).
- **B. Obsidian vault only:** Markdown files with backlinks; the agent writes and edits notes.
- **C. Local engine + SQLite**, optionally with a generated Obsidian view.
- **D. Hybrid:** C on the device, plus explicit publication of chosen items to a shared server.
- **E. Added: self-hosted E-BRAIN** (current server and PostgreSQL on organization infrastructure). It is materially better than A-D for organizations that need one shared, governed memory.

### 3.1 Decision matrix A-D

| Topic | A. Hosted | B. Vault only | C. Local engine | D. Hybrid |
|---|---|---|---|---|
| Data location | Supabase; passes through Render [Code] | Files on device (and wherever they sync) | One database on device | Private on device; published items on server |
| Who controls it | Operator and user | User; also plugins and sync tools | User | User; recipients control published copies |
| Reaches E-BRAIN server | Everything submitted, questions, GitHub login [Code] | Nothing, if there is no server [Inf] | Nothing, if there is no server [Inf] | Only what is published, plus account metadata |
| Privacy guarantee | Isolation between users [Code]; none against operator | Not held by us | Not held by us | Same as C for unpublished items |
| Privacy limits | Trust in operator and providers | Sync, plugins, backups, AI provider | Same-user processes, backups, AI provider | Publication cannot be recalled |
| Actions, confidence, healing | Full [Code] | Not enforced | Full engine, new store needed [Inf] | Full on each side; not across sides |
| Provenance and history | Full [Code] | Weak: links and file versions only | Full [Inf] | Full locally; published copy carries its own |
| Forget and re-ingestion block | Yes, with known limits [Code] | Weak | Yes, with local-copy limits [Inf] | Per side; must be requested on each |
| Architecture change | None | New write and read tools; rules left to the model | SQLite store, local bridge mode, local UI, key handling | C, plus publication, org accounts, permissions |
| User experience | Easiest; any device | Familiar and readable; easy to break | Install and run locally; one device | Most capable; most concepts to learn |
| Effort, one developer [Est] | 0 | 2-4 days naive; still lacks the engine | 8-15 days with tests, no sync | C plus 3-6 weeks |
| Hosting cost | Free tiers today | Zero; Obsidian is free, also for work [15]; its Sync is paid | Zero | Free tier possible for a small pilot [Est] |
| Security | Central target; mature controls | Plain text; plugins have wide access [12] | Device security is the boundary | Two surfaces |
| Multi-device | Yes | Through third-party sync, with conflicts | No (export/import) | Published items only |
| Scale | Free-tier limits; whole workspace loaded per operation [Code] | Degrades as the model must read many files [Inf] | Fine for personal use; thousands of claims, unmeasured [Est] | Same as C, plus server |
| Backup | Provider and operator | User | User; must be built | User and server |

### 3.2 Model E in short

- Data stays on organization servers. All current functionality is kept because the server code is the same. [Inf]
- Changes needed: sign-in against the organization identity provider (today GitHub through Supabase [Code]; Supabase self-hosting was not researched), packaging, backups, and real organization permissions. The current build gives each user one Personal workspace (`ebrain/db/access.py`). [Code]
- Effort: 1-3 weeks to deploy for individual users; shared workspaces and roles are extra. [Est] Cost: organization hardware and staff time. [Est]

## 4. Memory intelligence: is Markdown enough?

| Capability | Markdown + backlinks alone (B) | Engine + store (C) |
|---|---|---|
| ACCEPT, REPLACE, MODIFY, COEXIST, CORROBORATE, REJECT, QUARANTINE, DISPUTE | Depends on the model following instructions; differs between runs and agents | Same deterministic rules [Code: engine] |
| Confidence from trust and independence | A word in frontmatter; nothing computes it | Computed |
| Echo protection (memory must not confirm itself) | None | `is_ebrain_echo` rule [Code] |
| Self-healing of dependents | A backlink has no type and no evidence; nothing updates dependents | Evidence-backed `depends_on` [Code] |
| "What was true / known at time T" | File versions are not a model of valid time | Two clocks [Code] |
| Exact-quote check, secret and injection screening | None | Enforced on submit [Code] |
| Atomic change across many records | No: many files | One transaction [Inf] |
| Retry without duplicates | No | Content-derived key and receipts [Code] |
| Forget and no return | Delete files and hope | Purge plus keyed fingerprints [Code] |

**Answer:** a structured engine is required. [Inf] The engine could read records stored as Markdown frontmatter, but then the files are a database without transactions, constraints or locks, and any manual edit can break it. [Inf]

### 4.1 Where the owner's idea needs to change

1. **"Claude writes summaries into notes."** A summary is a paraphrase. E-BRAIN requires exact quotes, and Forget does not detect paraphrased text (`ebrain/engine/exclusions.py`). [Code] Store the evidence and claims through `submit`; generate notes from the result. [Inf]
2. **"Claude updates notes."** Overwriting text destroys the earlier state and lets a model silently pick a winner in a conflict. [Inf]
3. **"Codex reads the notes."** Reading files directly skips status: a rejected or quarantined statement looks like fact, and note text can carry instructions to the agent. The bridge labels results as data and returns status [Code], which lowers (does not remove) this risk.
4. **"Links make the graph."** The Mesh needs typed nodes and edges (`ebrain/contracts/graph.py`) [Code], not untyped links.

What the idea gets right: local, readable, portable, no recurring cost, and a good place for a human to browse. Obsidian vaults are ordinary folders of Markdown files [11].

### 4.2 Forget on a local system

A database Forget does not reach these copies:

| Copy | What is known |
|---|---|
| Obsidian File recovery | Snapshots kept **outside the vault**; 7 days by default, changeable [13] |
| Obsidian Sync | Old versions kept 1 month (Standard) or 12 months (Plus) [14] |
| OneDrive | Version history and recycle bin; about 30 days for personal accounts, work accounts differ [16] |
| iCloud, Dropbox, Git, backup tools | Keep their own history; not researched individually [Inf] |
| Obsidian community plugins | Can read files, use the internet and install programs; Obsidian cannot reliably restrict them [12] |
| Claude Code transcripts | Plaintext on disk, 30 days by default [7]; retrieved memory appears in them [Inf] |
| AI provider | Its own retention rules [7][8] |
| Disk remains | SQLite does not zero deleted data by default; use `secure_delete` or `VACUUM`. Full-text index tables may keep traces [10]. SSDs and snapshots may keep more [Inf] |

Design rules for C [Inf]:

- Keep the database and fingerprint key **outside synchronized folders and vaults**, reusing the check in `cli/storage.py`. On Windows, Desktop and Documents are often inside OneDrive.
- Forget runs the engine purge, clears receipts and question snapshots (as `_purge_derived` does today), turns on `secure_delete`, truncates the write-ahead log, and regenerates the projection.
- The projection is **off by default**, holds accepted claims only (no raw evidence), and warns if the chosen folder is synchronized.
- The preview lists what Forget cannot reach. Never promise full erasure.
- **Restoring an old backup brings forgotten content back.** Keep a separate record of Forget operations and fingerprints, and reapply it after any restore before serving reads.
- **Losing or changing the fingerprint key silently disables re-ingestion protection.** The key needs its own backup and a startup check.

## 5. Data ownership and privacy

### 5.1 Metadata can disclose too

- Even without content, a server can learn: account identity, times and frequency of use, sizes, record counts, graph shape, IP address. [Inf]
- Project labels are often repository names; subjects and predicates often describe the secret itself. A "cloud index of local memory" is therefore **not private**. [Inf]
- Plain hashes of content allow guessing attacks on short or predictable text. [Inf] (The engine keeps a plain `content_hash` for live evidence and empties it on Forget [Code].)
- Recommendation: local mode needs **no account, no server call and no telemetry**. Streamlit usage statistics are already off (`.streamlit/config.toml`) and the Mesh library is served inline [Code]. A test with the network blocked should prove it. [Inf]

### 5.2 Protection at rest on the device

- **Full-disk encryption** protects a lost or powered-off device. Windows device encryption also exists on Home on suitable hardware (TPM, Secure Boot); it is not turned on automatically for local accounts, and the recovery key is attached to the Microsoft or work account when one is used [17]. An organization may care who holds that key.
- **Database or field encryption** (for example SQLCipher, not researched here) with a DPAPI-protected key helps against copied files. [Inf]
- **Neither stops software running as the same user.** A coding agent with shell access, or injected instructions, could read or edit the database or vault directly and bypass the engine. [Inf] In model A the agent can reach memory only through the API, unless it takes the stored session. Mitigations: a separate OS account or service for the store, agent deny rules for the data folder, an event-log integrity check. None is complete. [Inf]
- A Markdown vault is plain text. [11]

## 6. Agent continuity

### 6.1 Reusing the bridge

- The four tools (`get_context`, `ask`, `get_evidence`, `submit`) and their descriptions can stay unchanged. [Inf]
- `build_server` talks to memory only through `connection.call(...)` on four paths. A local connection can answer those calls in-process. [Code for the seam; Inf for the change]
- `api/service.py` imports the PostgreSQL store directly, so a small storage interface and a SQLite store are needed. `store.py` uses PostgreSQL-specific SQL. [Code]
- stdio means the client starts the server as a subprocess and no network port is needed [6]. **Agents should never need a local HTTP service.** [Inf]
- Other MCP clients with stdio support can use the same tools [6], but E-BRAIN currently names only `claude-code` and `codex` as agents (`cli/storage.py`, `AgentKind`). [Code] Adding agents needs a small contract change.
- `get_evidence` and `ask` return web links built from the server address [Code]; local mode must point them to the local UI or omit them.

### 6.2 Failure cases for C [Inf unless marked]

| Case | Handling |
|---|---|
| Two agents at once (two bridge processes) | SQLite write transaction taken at the start (`BEGIN IMMEDIATE`), replacing today's row lock. `ask` writes a snapshot, so it needs it too. The engine already refuses a change computed from an old revision [Code] |
| Partial write or crash | One transaction per submission. Never delete journal or log files after a crash [9] |
| Duplicate submit | Existing derived idempotency key and receipts [Code] |
| Manual edit of a note | Never write it into the database. Detect it, show it, and let the user submit it as a `USER_STATEMENT` through the engine. Regeneration must not silently destroy it |
| Manual edit of the database | Unsupported. Check integrity and invariants at start; restore from backup |
| Sync conflict | Do not sync a live database. Copying during a write can give a corrupt copy; network file systems have locking risks [9] |
| Invalid agent output | Strict schema, exact-quote check, screening, rule decisions [Code]. A well-formed but **false** claim with a real quote can still pass; trust rules limit it, they do not verify truth |
| Two devices changed offline | Not supported. The engine assumes one ordered event line per workspace [Code]. Merging databases would need a new design, such as replaying submissions through one authority. Generic merge methods (CRDTs) merge edits [18] but do not decide which claim is true |

## 7. Claude-to-Codex example (proposed local mode)

All data is invented. Command names and file paths are proposals. [Inf]

```text
 Claude Code                                                     Codex
     |  stdio                                                      |  stdio
     v                                                             v
 bridge process (local mode)                      bridge process (local mode)
     |            \                                      /         |
     |             +--> engine (pure rules) <-----------+          |
     |                          |                                  |
     |                 SQLite database  (+ fingerprint key,        |
     |                          |         protected, not synced)   |
     |          +---------------+----------------+                 |
     |          v                                v                 |
     |   local web UI + Mesh               optional one-way        |
     |   (127.0.0.1 only)                  Markdown view (Obsidian)|
     +---- model calls ----> AI provider <----- model calls -------+
              (what the agent reads leaves the device here)
```

1. **Claude Code** calls `submit` for project `demo-shop`: evidence is the user's words "We decided the demo database is PostgreSQL 15."; one candidate (subject `demo database`, predicate `version`, value `PostgreSQL 15`, modality `DECISION`) quotes it exactly.
2. The local bridge runs the engine and commits one transaction. Expected decision: ACCEPT. Claude reports it.
3. Later the user says "From 1 December the demo database is PostgreSQL 16." Claude submits with `valid_from` and `change_hint: SUPERSEDES`. The rules decide; the expected result is REPLACE, with version 15 kept as history.
4. **Codex**, in a new session, calls `get_context(project="demo-shop")` and receives version 16 as accepted and current. `ask` with an earlier `valid_at` returns the older value.
5. Optional generated note (read-only by convention):

```markdown
---
ebrain_id: <memory id>
status: ACCEPTED
confidence: <engine value>
valid_from: 2026-12-01T00:00:00Z
generated: true   # edits here are not memory; use submit
---
# demo database: version
PostgreSQL 16

Project: [[demo-shop]]   Earlier value: see history in E-BRAIN
```

## 8. Website, Mesh and CDNs

### 8.1 Can the hosted site show local knowledge?

| Option | Does content stay off our server? | Verdict |
|---|---|---|
| 1. Hosted Streamlit pages show local data | **No.** Anything rendered or typed through Streamlit passes through our Python process [Code] | Reject |
| 2. Hosted page; browser-only JavaScript fetches from a local companion and draws it | Possibly, if no value ever returns to Python. This is a promise about code we serve, not a technical barrier: a later or compromised deploy could send it | Not for the first version |
| 3. **Local-only app:** run the web app and API on the device | Yes [Inf] | **Recommended** |
| 4. Export a self-contained Mesh file and open it locally | Yes; it is a private snapshot that Forget cannot reach | Optional |

So with today's frontend, "private content never reaches our server" is **not achievable on the hosted site** without rebuilding the content pages as client-side code. [Inf]

### 8.2 Browser rules if option 2 is ever built

- Chrome's **Local Network Access** requires the user's permission before a public site may call local or loopback addresses; the prompt launched around Chrome 142. It replaced the earlier Private Network Access plan [1]. Only secure contexts may ask [1][2].
- Current documentation splits `loopback-network` from `local-network` permission [2]. Edge [4] and Firefox [5] have their own rollouts. Safari behaviour was **not verified**.
- Loopback is treated as a secure origin in mixed-content rules [3], but requests from HTTPS pages to local HTTP need the right permission handling, for example `targetAddressSpace` [1][2]. Rules are still changing; test each browser.
- CORS and the permission prompt are not authentication. A local service must also: bind `127.0.0.1` only; check `Origin` and reject unknown values; check the `Host` header against an allow-list (DNS rebinding); require a random pairing token on every request; allow exactly one origin, never `*`; expose read-only graph data, never submit or Forget. The MCP specification requires `Origin` checks and advises localhost binding and authentication for local HTTP servers [6].
- **Never** expose the memory service on the network, through a tunnel or with unrestricted localhost access.

### 8.3 Recommended local UI (option 3)

- Reuse the Streamlit pages and Mesh. Replace GitHub sign-in with a one-time local token; keep XSRF protection; add `Host` and `Origin` checks and test them against Streamlit's own connection. [Inf]
- Loopback is not private from other local users or programs, so the token is required. [Inf]
- Works offline (except the AI model). No cross-device access; offer encrypted export and import instead. For an organization, cross-device access belongs in model E behind its own network and sign-in. [Inf]

### 8.4 CDN, cloud storage, local-first

| Idea | What it does | Effect on this problem |
|---|---|---|
| CDN | Delivers copies of files from servers near users | Fine for public app files or installers. Putting private memory on it only adds copies [Inf] |
| Cloud storage or database | Holds the main copy on a provider | That is model A. Encryption at rest does not hide data from a server that must read it [Inf] |
| Local-first | The device holds the primary copy; servers, if any, hold secondary copies [18] | The relevant idea. Our engine reads plain content, so a sync server could stay blind only if it just carried client-encrypted data [Inf] |

## 9. Organizations

- **Private local knowledge:** model C on a managed device. Nothing is shared by default. [Inf]
- **Explicit publication:** the user selects claims, sees the exact text and evidence excerpts to be sent, removes what must not go, and confirms. The server treats it as a **new submission** with author and origin, screens it and decides. No automatic background sync. [Inf]
- Published text pulled back into local memory must be marked as an echo, so it cannot confirm itself. [Inf, rule exists: Code]
- **Permissions:** project roles, enforced on the server, are new work for this build. [Code: only Personal workspaces] An organization policy should be able to forbid publication, or restrict it to its own server.
- **Revocation and its limits:** removing a role stops future reads. Forget on the shared server purges and blocks matching content there. Neither recalls copies already downloaded, shown, exported, written to agent transcripts or sent to an AI provider; the product already warns about copies that left [Code: notice]. Paraphrases are not detected. [Code]
- **Offboarding:** local private stores need device management; a server cannot erase a device it cannot reach. [Inf]
- **Confidential organizations** need all of: organization-hosted storage (E) or managed devices (C), an approved model route, controlled devices, and no unmanaged sync folders or plugins. [Inf]

## 10. AI and cost

- The engine makes **no model call** [Code]. The connected agent already does extraction: it sends evidence and candidates, and E-BRAIN decides [Code]. Retrieval is keyword-based [Code]. So C needs **no extra API, model or subscription** beyond the agent the user already runs. [Inf]
- Do not assume a consumer AI subscription gives API access for a hosted or background extractor. The design does not need one. [Inf]
- Extra process: the bridge (exists) and, only while browsing, the local UI. SQLite ships with Python. [Inf]
- **Storage privacy is not AI-provider privacy:**
  - Claude Code sends prompts and outputs to the model provider; consumer retention is 30 days, or 5 years if training use is allowed; commercial terms differ, and zero data retention applies only to qualified accounts [7].
  - For Codex signed in with a ChatGPT plan, ChatGPT data controls apply, local workflows run on the device while model requests still go to OpenAI; check current terms [8].
  - Context packs from local memory are part of what is sent. [Inf]
- For "never leaves our infrastructure": a local or organization-hosted model is needed. Hosted routes inside an organization's cloud account (for example Bedrock or Vertex [7]) are organization-**controlled** terms, not on-premises. A local model needs capable hardware, and its extraction quality with E-BRAIN is untested. [Inf]
- Cost: C is zero recurring. Optional paid items: Obsidian Sync, organization servers, AI commercial plans. [Inf]

## 11. Reliability

| Topic | Plan for C [Inf unless marked] |
|---|---|
| Backup | SQLite backup API or `VACUUM INTO`, safe on a live database [9]; encrypt; keep a short, stated retention |
| Recovery | Restore, reapply Forget records, check integrity, then serve |
| Portability | Documented export (full history) and import; the Markdown view is readable but not a complete backup |
| Consistency | One writer at a time; revision check [Code] |
| Search and scale | Today's code loads the whole workspace per operation and ranks in Python [Code]. Measure at 1k, 10k, 100k claims before promising; add indexing later |
| Version history | Held by the engine, not by file versions |
| Corruption | Local disk only, no live sync, integrity check at start [9] |
| Encryption | Disk encryption as a baseline; database encryption if the owner requires it |
| Upgrades | Local schema migrations on many machines; store the rule-set version (events already carry it [Code]) |
| Sync | None in the first version |

## 12. Recommended architecture by user

| User | Recommendation |
|---|---|
| **Hosted users** (convenience, any device) | Keep A. Add export, account-level deletion (closes F2), and a plain statement that the operator can read stored data and that submissions are stored |
| **Privacy-conscious individuals** | C: local engine + SQLite, stdio bridge, local-only UI, no account, no telemetry, optional one-way Obsidian view, full-disk encryption. State clearly that the AI provider still sees what the agent reads |
| **Confidential organizations** | E for shared governed memory on their own infrastructure; later D = C on devices plus explicit publication **into E**; an approved or local model; managed devices; rules on sync folders and plugins |

## 13. Phased path

| Phase | Work [Est effort] | Prerequisites |
|---|---|---|
| 0. Now | No code before the MVP deadline. Do not claim local or private-from-operator storage | Owner decisions 1-3 below |
| 1. Export from hosted [2-4 days] | Owner-only full export, tested | Must exist before the pilot deletion date; notice change |
| 2. Local personal mode [8-15 days] | Storage interface, SQLite store, local bridge mode, key creation and backup, location guard; run existing engine and API tests against both stores | Phase 0 decisions; supported OS list |
| 3. Local UI and Mesh [3-6 days] | Local token, loopback binding, Host and Origin tests, network-blocked test, backup and restore with Forget reapply | Phase 2 |
| 4. Obsidian view [2-4 days] | One-way projection, edit detection, synced-folder warning, Forget regeneration | Phase 3; decision on editing |
| 5. Organization self-host [1-3 weeks] | Sign-in integration, packaging, operations guide | A real organization requirement; security review |
| 6. Publication and sharing [3-6 weeks] | Roles, preview and confirm, provenance, retraction, audit | Phases 2 and 5 |
| Later | Multi-device sync | A separate conflict and Forget design |

**Migration warning.** Hosted Forget fingerprints use **one service-wide key** (`api/app.py`, `settings.py`) [Code]. It must never be given to a user, and purged content cannot be re-fingerprinted. So moving a workspace to local mode with a new key **loses protection for content forgotten while hosted**. [Inf] The owner must accept and disclose this, or keep such users' re-submission checks on the server (which sends content there).

## 14. Open questions for the owner

1. Which promise do we make: "we do not store it", "it never leaves the device", or "it never reaches any outside service, including the AI provider"?
2. Do we build export before pilot data is deleted on 9 Jan 2027?
3. Is it acceptable that migration loses earlier Forget protection (section 13)?
4. Is Obsidian view-only (recommended), or must edits there become proposed submissions?
5. Is cross-device access required for local users? If yes, who runs the sync or server?
6. Is full-disk encryption enough, or is database encryption required? Who holds recovery keys?
7. How long may backups keep content after Forget?
8. Is protection against the agent itself (direct file access) required? That changes the process design.
9. Which operating systems first? Today's credential protection is strongest on Windows (DPAPI) [Code].
10. Organizations: self-hosted server first (recommended) or publication first?
11. How is local mode installed and updated? Packaged releases are not built yet (`PROGRESS.md`). [Code]

## 15. What was not verified

- No prototype was built or run. All C, D and E behaviour is design, not test.
- Safari local-access behaviour, SQLCipher, Supabase self-hosting, local model quality, and iCloud or Dropbox retention were not researched.
- Sources marked "(summary)" should be read in full before any public privacy claim. Vendor terms change.

## 16. References

1. Chrome, Local Network Access: https://developer.chrome.com/blog/local-network-access
2. MDN, Local network access: https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Local_network_access
3. MDN, Mixed content: https://developer.mozilla.org/en-US/docs/Web/Security/Mixed_content
4. Microsoft Edge, Local Network Access (summary): https://learn.microsoft.com/en-us/deployedge/ms-edge-local-network-access
5. Mozilla Support, local network permissions in Firefox (summary): https://support.mozilla.org/en-US/kb/control-personal-device-local-network-permissions-firefox
6. Model Context Protocol, Transports (2025-11-25): https://modelcontextprotocol.io/specification/2025-11-25/basic/transports
7. Claude Code, Data usage: https://code.claude.com/docs/en/data-usage
8. OpenAI Help, how your data is used (summary): https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance
9. SQLite, How to corrupt a database file: https://www.sqlite.org/howtocorrupt.html
10. SQLite, PRAGMA secure_delete: https://www.sqlite.org/pragma.html#pragma_secure_delete
11. Obsidian Help, How Obsidian stores data (summary): https://obsidian.md/help/data-storage
12. Obsidian Help, Plugin security: https://obsidian.md/help/plugin-security
13. Obsidian Help, File recovery: https://obsidian.md/help/plugins/file-recovery
14. Obsidian Help, Sync version history (summary): https://obsidian.md/help/sync/version-history
15. Obsidian, License (summary): https://obsidian.md/license
16. Microsoft Support, restore a previous version in OneDrive (summary): https://support.microsoft.com/en-us/onedrive/restore-a-previous-version-of-a-file-stored-in-onedrive
17. Microsoft Support, Device encryption in Windows: https://support.microsoft.com/en-us/windows/device-encryption-in-windows-cf7e2b6f-3e70-4882-9532-18633605b7df
18. Ink & Switch, Local-first software: https://www.inkandswitch.com/essay/local-first/
