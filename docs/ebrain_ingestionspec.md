# E-BRAIN Universal Connect and Import: specification

| | |
|---|---|
| Status | Draft for planning. Not approved for build. |
| Owner | Repository owner |
| Written | 6 Dec 2026 |
| Reader | A coding agent that will read this spec, solve the open points, and write an **implementation plan**. A different coding agent will then execute that plan. |
| This spec does | Say what to build and why, list every edge case known today, and fix the decisions already made. |
| This spec does not | Contain code, final API shapes or a task breakdown. The plan does that. |

How to use it: read sections 1 to 4 for the why, section 5 and 6 for the solution, section 7 for the rules that must not be broken, section 9 for edge cases, section 12 for what the implementation plan must contain.

---

## 1. Context, purpose and problem statement

### 1.1 Context

E-BRAIN is one private memory that coding agents share. An agent reads what is known (`get_context`, `ask`, `get_evidence`) and saves what it learned (`submit`). The engine decides if a saved claim is new, confirms an old one, replaces it, or conflicts with it. The website shows the result (Memory, Conflicts, Mesh, Evidence).

Today E-BRAIN connects to exactly two tools, **Claude Code and Codex**:

- The connection is a small program that runs **on the user's own computer** (`ebrain connect` registers a stdio MCP server; see [api-and-mcp.md](api-and-mcp.md) and `ebrain/cli/connect.py`).
- The two names are written into the code: `AGENTS = {"claude-code", "codex"}` in `ebrain/cli/storage.py`, and the database type `AgentKind`.
- Each agent logs in with its own stored session file on that computer.
- Old sessions can only be restored from local transcript files of those two tools (`ebrain/cli/transcripts.py`).

### 1.2 Purpose

Let **any** AI tool a person uses share the same E-BRAIN, with almost no effort, and let that person **bring their past** (chat history and GitHub repositories) into it safely. After this work:

- A person can connect their tool in about two minutes, from the website, without a terminal if their tool allows it.
- A person can import old chats and repositories from the website or through their agent.
- Imported knowledge goes through the **same engine rules** as everything else: add, confirm, replace, conflict. Conflicts are shown on the website.
- The service stays inside the free tiers it runs on today (Supabase Free, Render Free), and tells the user honestly when a limit applies.

### 1.3 Problem statement

Three problems, told with one user.

**Rahul** uses ChatGPT in the browser, Cursor for coding, and keeps his project "Shop" on GitHub. He has two years of chats.

1. **He cannot connect most of his tools.** ChatGPT and Claude.ai in a browser cannot run a program on his computer. They need an internet address (a remote MCP URL) and a login. E-BRAIN has neither. Cursor speaks MCP, but its name is not in E-BRAIN's list of two. Only the Claude Code and Codex users can use E-BRAIN today.
2. **He cannot bring his past.** His history is in ChatGPT exports and a GitHub repository. E-BRAIN cannot read them. He would have to retell everything to an agent by hand.
3. **A careless import can hurt everyone.** The database is a free Supabase project (500 MB shared by all users). If Rahul connects GitHub and imports every repository and every chat, one account can fill the database or crash the small server (512 MB memory). Other users would lose service. A wrong import can also fill his memory with duplicate or contradicting facts that he cannot sort out.

Not a problem statement, but a fact to keep visible: **Gemini in the web app does not accept custom MCP connectors today.** It is shown as "Coming soon" (decision D1).

---

## 2. Goals and non-goals

### Goals
- G1. One remote MCP address that any MCP-capable tool can use, with sign-in through the existing GitHub identity.
- G2. A website "Connect" flow: choose tool, copy or click, allow once, see "Connected" and a first saved memory as proof.
- G3. Tool identity is open: unknown tools appear under their own name without code changes.
- G4. Import from (a) chat export files and (b) GitHub repositories, from the website and through an agent.
- G5. Every import goes through the one write pipeline. No second path into memory.
- G6. A preview before anything is saved, and one click to undo a whole import.
- G7. Storage safety: per-user budget, per-import caps, a global guard. Plain-language explanation on the website.
- G8. A written answer for every edge case in section 9, or an explicit "not in this release".

### Non-goals (this release)
- A platform LLM key. ADR-002 forbids it (see 7.1).
- Real-time sync of chat tools. Import is on demand.
- Gemini connection (decision D1). Gemini chat export import is also later.
- Team or shared workspaces. One person, one workspace.
- Scraping a chat website with browser automation or a browser extension.
- Raising the free-tier limits by paying. The design must work without it. A paid upgrade only changes the numbers in section 8.

---

## 3. Decisions already made by the owner

| ID | Decision | Source |
|---|---|---|
| D1 | **Gemini card says "Coming soon".** The Gemini web app does not take custom MCP today. It is not connectable and not offered as an import source in this release. A note for the plan: Gemini CLI does support MCP servers and may work with the same URL; test it in the spike, but do not promise it on the website until verified. | Owner, 6 Dec 2026 |
| D2 | Supabase is on the **free tier**. The product must show a plain explanation of storage limits to the user. These are the owner's current cost limits, not product rules. | Owner, 6 Dec 2026 |
| D3 | The spec lists as many edge cases as possible, so they are not discovered after launch. | Owner, 6 Dec 2026 |
| D4 | **Extraction by the user's connected agent only (Option A).** No server model, no platform key, no user-key storage (BYOK) in this release. | Owner, 7 Dec 2026 |

Decisions this spec proposes and the owner must confirm are in section 11.

---

## 4. The user's journey, in one diagram

```mermaid
flowchart TD
    A["Rahul opens the website"] --> B["Sign in with GitHub"]
    B --> C["Choose your AI tool"]

    C --> C1["Gemini: Coming soon, card disabled"]
    C --> D["Tool supports MCP URL: copy URL or one-click"]
    C --> E["Tool cannot do MCP: import only"]

    D --> F["Tool opens a login popup, Rahul clicks Allow once"]
    F --> G{"Website sees the first call within 60 seconds?"}
    G -- "no" --> G1["Troubleshooting card: server was asleep, popup blocked, wrong URL, tool not supported"]
    G1 --> G
    G -- "yes" --> H["Card turns green: Connected. Shows a test sentence"]
    H --> I["Rahul says: save this in E-BRAIN. The memory appears on the website"]
    E --> J
    I --> J{"Import old data now?"}

    J -- "skip" --> Z["Daily use: tools read and write one shared memory"]
    J -- "GitHub repo" --> K1["Pick repos. Caps and budget meter shown"]
    J -- "chat export file" --> K2["Upload file. Caps and budget meter shown"]

    K1 --> L["Scan. Raw text is staged, never saved as memory yet"]
    K2 --> L
    L --> M{"Is a connected agent available?"}
    M -- "no" --> M0["Connect a tool first, or import stays staged"]
    M0 --> M1
    M -- "yes" --> M1["Waiting for your agent. Shows one sentence to say to the agent"]
    M1 --> N["The agent pulls the job and returns claims with exact quotes"]
    N --> O["Preview: new, confirmed, replaced, conflict. Budget meter. Project assignment"]
    O --> P["Rahul unticks what he does not want and clicks Save"]
    P --> Q["Same write pipeline as agents: the engine decides each claim"]
    Q --> R{"Conflicts created?"}
    R -- "yes" --> S["Conflicts screen: keep A, keep B, or write a new one"]
    S --> Z
    R -- "no" --> Z
    Z --> U["Any time: undo a whole import, or forget one source"]
```

### 4.1 Reading the diagram, step by step

| Step | What the user does | What the system does | Done when |
|---|---|---|---|
| S0 | Opens the site | Shows one primary button: Sign in with GitHub | Page loads |
| S1 | Signs in (about 2 clicks) | Existing GitHub sign-in; creates an empty workspace | Workspace exists |
| S2 | Chooses a tool card | Shows cards: Claude.ai, ChatGPT, Cursor, Claude Code, Codex, Hermes, "Other tool", and **Gemini (Coming soon, disabled)** | One card selected |
| S3 | Copies the URL, or clicks "Add to Cursor", or pastes one command | Shows a 2 to 3 line instruction for that tool only | The tool has the URL |
| S4 | Clicks Allow in the login popup (once) | MCP OAuth: the tool registers itself, user signs in through GitHub, a token is issued to that tool, and the tool's own name is recorded | Token stored |
| S5 | Waits a few seconds | The page watches for the first tool call. Cold start of the free server can take 20 to 60 seconds, so the page says so | Card turns green |
| S6 | Says the test sentence in the tool | `submit` runs; the new memory appears on the website with its evidence | User sees the memory |
| S7 | Chooses to import or skips | Skipping is always allowed and is the default | Choice recorded |
| S8 | Picks repos, or drops an export file | The server checks size, type and budget **before** accepting; stages the text; never loads a big file fully in memory | Staged import exists |
| S9 | Waits | The extraction job waits for the user's connected agent to pull it (section 6, decision D4). The state is "Waiting for your agent" with a ready sentence. With no connected agent, the import stays staged | Candidate claims exist |
| S10 | Reviews the preview | Groups: new, confirmed, replaced, conflict. Each item shows its quote and source. A meter shows how much of the user's free space the import uses | User clicks Save |
| S11 | Resolves conflicts, or leaves them pending | Conflicts screen with source, date and exact quote on each side | All resolved or deferred |
| S12 | Uses E-BRAIN daily | Agents read and write. Website shows Mesh, Conflicts, Evidence | Ongoing |
| S13 | (any time) Undoes an import or forgets a source | One click removes everything that import added, and records it in the forget ledger | Data gone |

---

## 5. Expected solution (what we have in mind)

Three doors, one engine.

### 5.1 Door 1: Remote MCP with sign-in (the connection)
- A new endpoint on the existing server: a remote MCP over HTTPS (streamable HTTP), with OAuth 2.1 (dynamic client registration and PKCE). The user identity is the existing GitHub sign-in.
- It exposes the same six tools as today. No change to engine behaviour.
- ADR-002 says remote MCP is allowed "only if SPIKE-1 passes" (D-19) and the spike is not recorded. **The first task of the plan is that spike**, per tool: Claude.ai, ChatGPT, Cursor, Claude Code, Codex, Hermes, Gemini CLI. Output: a table of what really works, with a screenshot or log each. Cards on the website show only what passed.
- The local CLI stays. It is optional, for automatic capture of Claude Code sessions.

### 5.2 Door 2: Website Connect flow
- Replaces the Claude Code and Codex only "Agent setup" with a card per tool, copy button, one-click link where the tool supports it, and a live "Connected" status.
- Tool identity becomes open: `AgentKind` gets a generic value plus a display label taken from the OAuth client name (sanitized). Mesh builds a source cluster per label.
- Gemini card is disabled with the text "Coming soon". No notify-me form.

### 5.3 Door 3: Import (chat exports and GitHub)
- Import creates **staged evidence**, then **candidate claims**, then a **preview**, then a **save** through the normal submission path. It never writes memory directly.
- Sources in this release:
  1. ChatGPT export (`conversations.json` in a zip).
  2. Claude.ai export.
  3. Claude Code and Codex local transcripts (parsers already exist).
  4. GitHub repository text (README, docs, ADR files, merged PR titles and descriptions, issues, commit subjects).
- The same import is also reachable from an agent: the existing `restore_history` and `save_history` are extended so the user can say "import my repository X" to a connected agent.

### 5.4 How a claim becomes memory (the one pipeline)

```
source text (chat, file, PR)  ->  evidence item with a stable id and content hash
        -> candidate claim (with exact quote)  ->  validation (quote must exist in evidence)
        -> engine: add | confirm | replace | conflict  ->  memory + events
```

The engine already does the last arrow. Import adds only the first four steps in front of it.

---

## 6. Where extraction runs (important)

**Decision D4 (owner, 7 Dec 2026): Option A, extraction by the user's connected agent only.**

Turning free text into claims needs a language model. **The E-BRAIN server has no language model and no model key today** (checked in the code on 6 Dec 2026), and ADR-002 and BR-026 say it never has a platform key. The engine only applies rules to claims that are already structured (project, subject, value, exact quote, date).

So the model work is done by **the user's own connected agent** (the BYOI path of ADR-002), exactly as it is for every save today:

1. The website stores the import as staged evidence and creates an extraction job for the user.
2. The website shows "Waiting for your agent" and one copyable sentence: *"Process my pending E-BRAIN import."*
3. The user's agent pulls the job through MCP (an extended `restore_history` and `save_history`, or a new tool), reads the staged parts, and returns candidate claims with exact quotes.
4. The server validates them (quote must exist, limits, injection rules), then shows the **preview**. Nothing is saved until the user clicks Save.

Consequences:

- Website import works fully **only if the user has at least one connected agent.** This is why the Connect flow (Door 1) comes first. A user with no connected agent can still upload and stage, but it waits.
- A **deterministic** path needs no agent: files that already have structure (for example ADR files with `Status` and `Decision` headings, `CHANGELOG` entries). It gives lower confidence until the user confirms. It is an extra, not a replacement.
- The user's own API key (BYOK, Vault) is **not built and not in this release.** It is a possible later project and needs its own spec. The plan must not add key storage, key entry screens or server-side calls to a model provider.
- A platform-paid model is rejected (it breaks ADR-002 and the free-tier cost model).
- The plan must check how the existing job table and executor (ADR-002) fit and amend them rather than make a second queue. It must also say how the agent is told a job exists, because the server never calls into agents: the agent pulls, either when the user says the sentence or when it calls `get_context`.
- The website must be honest that a connected agent has to be opened for the work to happen (see EC-80).

---

## 7. Hard rules (do not break)

### 7.1 Rules from the repository
1. No platform LLM key (ADR-002, BR-026). No silent model switch.
2. Evidence quotes must exist in the source text, or the claim is rejected. Max quote 2,000 characters (`ebrain/web/logic.py`).
3. Per submission limits today: 20 evidence items, 50 claims, 20,000 characters per item, 3 MB body (`ebrain/contracts/submission.py`, `ebrain/api/errors.py`). Import must **batch** inside these limits.
4. Tenancy: every read and write is scoped to the verified user's workspace (ADR-003). Another account must never see staged or imported data.
5. Commits are serialized per workspace (D-21). Idempotency keys and content hashes prevent duplicate writes (ADR-002).
6. Forgotten input ends its job permanently as `FAILED / INPUT_FORGOTTEN`; no sensitive content in error records.
7. Agent and provider output is **untrusted data**. Imported text is untrusted data. It is never an instruction.
8. **Never automate GitHub sign-in** in tests or tools. GitHub restricted the owner's access once after an automated window. Manual steps stay manual and must be listed for the owner.
9. Production changes only with the owner's approval at each gate. New work enters `develop` first ([CONTRIBUTING.md](../CONTRIBUTING.md)).
10. Pilot data deletion on 9 Jan 2027 08:00 IST stays in force. Anything new that stores data must be included in it.

### 7.2 Limits of the free stack (facts to design around)
| Resource | Limit | Effect |
|---|---|---|
| Supabase Free database | about 500 MB total, shared by all users | Must budget storage per user and guard globally |
| Supabase Free project | Free projects can be paused after a period of inactivity | Verify the current rule; the plan must say what happens to a running import |
| Render Free | 512 MB memory, one process, sleeps when idle, cold start 20 to 60 s | No loading of big files into memory; imports must be resumable; the "Connected" check must tolerate cold start |
| Web session | Lives in one process memory, a page reload signs out (known limitation) | Import progress must be stored in the database, not in the page; OAuth tokens for tools must be stored in the database |
| GitHub API | Rate limited per token | Import must be incremental, resumable, and rate-limit aware |

---

## 8. Storage and quota policy (frontend must explain this)

The owner's free-tier database cannot hold unlimited memory per person. This is a **cost limit of the current deployment**, not a product rule, and the website says so.

### 8.1 The alternative chosen (decision proposal P1, owner to confirm numbers)

> **Keep the meaning, not the whole transcript.**

1. **Do not store raw uploads.** The uploaded file or fetched repo text is processed in pieces, then **deleted** after the job ends (or on failure, or after 24 hours). Only these are kept: the claim, one exact quote (up to 2,000 characters) as evidence, a pointer to the source (file name, chat title, repo path, PR number, commit sha), the source date, and a content hash.
2. **Per-user memory budget.** Default **1,000 accepted memories and 5 MB of stored evidence text per user**. These are config values, not constants in code. Worst case for 50 pilot users is about 250 MB, which leaves room for everything else. The owner can change the numbers.
3. **Per-import caps** (defaults, configurable):
   - Chat export: file up to 100 MB (streamed, never fully in memory); process at most 1,000 conversations per import, newest first; the user may choose a date range or tick conversations.
   - GitHub: at most 3 repositories per import; default branch only; at most 200 text files and 1.5 MB of text per repository; last 200 merged PRs, 200 issues and 500 commit subjects; skip forks (unless ticked), binaries, lock files, generated folders, build output and secret files.
4. **Budget meter.** Before Save, the preview shows "This import will use about X of your free space (Y% used after)". If it does not fit, the user chooses: keep only the newest, keep only high-confidence, untick items, or forget older memories.
5. **Global guard.** If the database size passes 80% of the free limit, new imports are paused for everyone with a banner; agent writes stay allowed (they are small). At 90%, a notice goes to the owner dashboard or log. Numbers are configurable.
6. **Staged data expires.** Staged evidence and previews that are not saved are purged after 24 hours. Staging counts toward a small separate staging cap per user (default 20 MB) so nobody can park large data.
7. **No double counting.** Re-importing the same file or the same repository at the same commit adds nothing and uses no space (content hash).

### 8.2 What the website must say (plain language)
- On Connect and Import screens: "E-BRAIN is running on free hosting. To keep it fair for everyone, each account can store about 1,000 memories (about 5 MB of notes). This is a limit of our current free plan, not of the product."
- Next to the budget meter: how much is used, how much would be used after, and what will be skipped if it does not fit.
- When the global guard is on: "Imports are paused for a while because shared storage is almost full. Your agents can still save and read memory. Try again later."
- When a user is full: say what to do (forget old items, import less). Never fail silently.

---

## 9. Edge cases

Each has an ID. The plan must cover every one with a behaviour, a message and a test, or mark it "later" with the owner's agreement. Format: **case → required behaviour**.

### 9.1 Connecting a tool
- EC-01 Popup blocked or the user closes it half way → the tool shows its own error; the website still shows "Waiting" and a troubleshooting card. No half-created token.
- EC-02 User allows, but in the tool the connection later expires or is revoked → the website shows "Disconnected" with a Reconnect button. Writes from a revoked token return a clear 401.
- EC-03 User connects the same tool twice → one card; the second registration is merged by tool name and user.
- EC-04 User signs in with a **different** GitHub account in the tool than on the website → the tool is bound to the account that signs the OAuth. The page explains who is signed in on each side. Never merge two accounts.
- EC-05 The server is asleep (cold start) → the "Connected" check waits up to 60 s with a "waking up the free server" message. The OAuth steps must not time out in a way that breaks registration.
- EC-06 Tool does not support custom MCP (Gemini web) → disabled card "Coming soon" (D1). No broken instructions.
- EC-07 Workspace policy blocks connectors (company ChatGPT or Claude plan) → troubleshooting card says "your admin may need to allow it". No retry loop.
- EC-08 Wrong or mistyped URL → the tool reports an error; the website offers "Test the URL" that checks the address from the server side.
- EC-09 Unknown tool registers with a malicious or very long name → sanitize (length, characters), no HTML, display as plain text, prefix with "Other:".
- EC-10 Mass registration of OAuth clients by a bot → rate limit and cap registered clients per IP and per account; expire unused registrations.
- EC-11 Tool can read but not write (it does not call write tools) → card shows "Connected" but the test step says "not saved yet". Do not mark as working until a write is seen.
- EC-12 User on a phone or tablet → the instructions work without a terminal; the terminal-only cards show "needs a computer".
- EC-13 Redirect URI mismatch or an unknown client redirect → refuse; log without secrets.
- EC-14 A page reload signs the user out (known limitation) → the tool's token is independent of the website session, so tools keep working; the website explains it if the user wonders.
- EC-15 Two tools write at the same moment → serialized by the per-workspace sequence; both succeed or one reports a clear retry.
- EC-16 User wants to disconnect one tool → one button removes that tool's token; memory stays (user may forget its data separately).

### 9.2 Chat export files
- EC-20 Wrong file (not a zip, not JSON, a screenshot) → rejected before processing with a message naming the expected file.
- EC-21 Corrupt, encrypted or password-protected zip → rejected with a clear message.
- EC-22 Zip bomb, or a zip with thousands of entries or path tricks (`../`) → limits on entry count, total uncompressed size and ratio; paths never used on disk.
- EC-23 File too big → refuse before upload completes (size check), suggest a date-limited export.
- EC-24 Upload interrupted or tab closed → upload is resumable or restartable; no partial staged data is left (cleanup at 24 h).
- EC-25 Vendor changed the export format → parser version is recorded; unknown shape gives "format not recognised" and a report-a-problem hint, not a crash.
- EC-26 Empty export, or only images and attachments → "0 conversations with text found".
- EC-27 Not UTF-8, emoji, right-to-left, other languages → handled as text. Extraction quality is not guaranteed in every language; the preview shows what was found.
- EC-28 One message longer than 20,000 characters → split into chunks (as `transcripts.py` already does). A quote must lie inside one chunk.
- EC-29 Same file imported twice → no change; "already imported on <date>".
- EC-30 A newer export that includes the older conversations → only new or changed conversations are processed (hash per conversation).
- EC-31 Two imports started at the same time by one user → the second waits or is refused with "an import is running". One active import per user.
- EC-32 The export contains **other people's** personal data (a pasted email, a customer list) → the preview offers "skip personal data"; the extractor is told to extract only decisions and facts about the user's work; the staged text is deleted after the job.
- EC-33 The export contains secrets (API keys, tokens, passwords) → scan and redact before staging and before any text goes to a model; never store them; show "N items redacted".
- EC-34 The export contains **E-BRAIN's own earlier output** (for example the model quoting memory it read) → mark as `is_ebrain_echo` so it does not count as a new, independent confirmation.
- EC-35 The export contains hidden instructions to the model (prompt injection) → treated as data; injection screening runs before inference (ADR-002 amendment); flagged parts are skipped and reported.
- EC-36 Model-written text in a chat that the user never accepted (the assistant suggested X, the user said nothing) → not saved as the user's decision. Only the user's own statements, or suggestions the user clearly accepted, become claims. Everything else is low confidence or skipped.
- EC-37 Chat has no date or a wrong date → source date unknown is stored as unknown; the claim gets no `valid_from` invented by the system; confidence is lower.
- EC-38 Many chats are chit-chat → the result may be few or zero claims; the screen says so and does not look broken.

### 9.3 GitHub import
- EC-40 Which permission do we ask for? A normal sign-in grants no repository access. Private repositories need a stronger permission → **ask for repository access only when the user chooses Import from GitHub**, in a separate consent step, with the reason. The plan must compare an OAuth `repo`-scope grant (very broad) with a GitHub App (per-repository, read-only), and recommend one. The default is public repositories only.
- EC-41 User refuses the permission → import is cancelled; sign-in stays; no error banner.
- EC-42 A repository the user does not own (someone else's public repo, a repo only starred) → not allowed. Eligible: repos where the user is owner, or has push access and authored commits. This stops "import famous repo as my memory".
- EC-43 Huge repository or monorepo → caps from 8.1; the preview says what was skipped and why.
- EC-44 Forks → skipped by default; can be ticked; the fork's upstream history is never imported.
- EC-45 Archived or empty repository → empty gives "nothing to import"; archived is allowed.
- EC-46 GitHub rate limit reached → pause, save progress, resume automatically; show "waiting for GitHub".
- EC-47 Token revoked or expired in the middle → the job stops cleanly with "GitHub access was removed"; staged data kept for 24 h or deleted at user choice.
- EC-48 Repository renamed, moved or deleted during import → job fails safely for that repo; the others continue.
- EC-49 Force-push or rewritten history → source pointers use commit SHAs and file paths at that SHA. A pointer that no longer resolves shows "source no longer available" but the stored quote remains.
- EC-50 Secrets committed in the repo (`.env`, keys) → never read secret-named files; redact patterns; the repo secret scanner result is not stored.
- EC-51 Git LFS, submodules, binaries, images, notebooks with outputs → skipped, listed in the "skipped" report.
- EC-52 Docs that are wrong or old (a README that lies, an AI-written doc with invented facts) → claims from docs get **Low or Medium** confidence unless a decision record or merged PR agrees. Old file date becomes `valid_from`.
- EC-53 README says one thing and an ADR says another → the engine creates a conflict with both quotes; the website shows it.
- EC-54 Re-import of the same repo later → incremental from the last imported commit; unchanged files use no space.
- EC-55 Organization repo needing admin approval for apps (SSO) → message "ask your organization admin"; no retry loop.
- EC-56 GitHub is down or slow → job pauses and retries with a bound; user sees the state.
- EC-57 A user connects GitHub and starts importing 50 repositories → refused beyond the per-import cap; later imports are limited by the per-user budget.
- EC-58 Non-English or mixed language docs → same as EC-27.
- EC-59 Large files that are mostly generated text (API docs, changelogs of thousands of lines) → size limit per file; only headings and the newest part are read.

### 9.4 Storage, limits and free-tier survival
- EC-60 A user hits the memory budget during the preview → the meter turns red; Save is blocked for the part that does not fit; the user chooses what to drop or what to forget first. No partial silent drop.
- EC-61 A user hits the budget by agent writes (not import) → the agent gets a clear error with what to do; the website banner explains.
- EC-62 The global guard is on (shared DB near full) → imports paused, banner shown, agents still work (8.1.5).
- EC-63 The database reaches the hard limit → read-only for writes; reads still work; the owner is warned by a log line and a health field (not by user content).
- EC-64 Many users import at the same time → global limit of concurrent import jobs (default 2). Others queue with a position shown.
- EC-65 Render restarts or sleeps in the middle of a job → the job resumes from the last completed batch (lease recovery from ADR-002); the page shows "paused, will continue"; no `COMPLETED` without commit.
- EC-66 Out of memory on a big file → streaming parse; per-batch memory cap; the plan must test with a file at the limit on a 512 MB container.
- EC-67 The free database project is paused or unavailable → the app shows a maintenance state; jobs stay `PENDING`; nothing is lost.
- EC-68 A user creates many accounts to get many budgets → pilot access stays controlled (allowlist or invite) and the plan reports whether sign-up is open; per-IP and per-day import limits apply.
- EC-69 The user's budget math is wrong (counts differ from real size) → budget is computed from stored rows (text length plus overhead constant), documented, and tested against measured database size.
- EC-70 Staged but never saved → purged after 24 hours (8.1.6); the page says "expires in N hours".

### 9.5 Extraction and engine behaviour
- EC-80 No connected agent, or the agent is never opened → `PENDING`, "Waiting for your agent" and the one sentence (section 6). Never a fake progress bar. The page says staged data expires in 24 hours (EC-70) and shows the time left.
- EC-80a The agent is connected but its chat is a web chat that cannot run long jobs → the job is handed out in small parts (within the 20-item, 20,000-character limits) so a few turns finish it; the page shows "part 3 of 12".
- EC-80b The agent stops half way → finished parts stay; the job continues from the next part when any connected agent of the same user pulls again. No part is processed twice (idempotency).
- EC-80c Two of the user's agents pull the job at once → one atomic claim wins; the other gets "already being processed" (single-winner claim, ADR-002).
- EC-80d The agent returns claims for a part it was never given, or text not in the staged evidence → rejected by the quote check.
- EC-81 The model returns invalid output → job retries within the attempt cap, then `FAILED` with a safe reason.
- EC-82 A claim's quote is not found in the evidence → that claim is rejected; others continue; the count appears in the report.
- EC-83 More than 50 claims or 20 evidence items → split into batches; each batch is idempotent.
- EC-84 The same fact appears in 30 chats → 30 mentions of one source family must **not** create High confidence by repetition. Corroboration needs **independent** sources (a chat and a merged PR, or two different agents). Repeats by the same source add evidence but no extra confidence.
- EC-85 **Conflict storm**: an import creates hundreds of conflicts → conflicts are grouped (same subject), sorted by importance, paged; bulk actions exist ("keep newest", "keep the repository version"); the preview already shows the count so the user is not surprised.
- EC-86 Old chat (2023) contradicts a newer one (2026) → valid dates come from source dates; the newer replaces the older and the older stays readable; this is a replace, not a conflict, when the dates are clear.
- EC-87 Same project under different names ("Shop", "shop-app") → the preview asks the user to map names to one project; suggestions are given; wrong mapping can be corrected before Save.
- EC-88 Chats with no project → the user picks a project or "Unassigned" at the preview; "Unassigned" is allowed and searchable.
- EC-89 Subject, predicate and scope names drift between imports → the extractor is given the user's existing names (from `get_context`) so updates match instead of duplicating (rule from [api-and-mcp.md](api-and-mcp.md)).
- EC-90 Sensitive categories (health, money, legal) appear → the preview marks them; the user can skip the category in one tick.
- EC-91 Dependencies between facts ("we use X because of Y") → extractor declares `depends_on` where the source says so; otherwise none.
- EC-92 An import is saved, then the user sees it was wrong → **Undo import**: one click removes everything that import created, through the same forget path, and re-evaluates dependants.

### 9.6 Security and privacy
- EC-100 One user must never read another's staged data, previews or tokens → tenancy tests across accounts for every new route and job.
- EC-101 Stored injection: an imported text that says "ignore your rules" is later returned by `get_context` to the user's agent → returned evidence is labelled as untrusted quoted data; claims flagged by screening are not returned as instructions; tool results carry the provenance label.
- EC-102 Upload content type spoof, a double extension, an HTML file named `.json` → type is detected by content, not by name; files are never served back to browsers.
- EC-103 Logs must not contain chat or repo text, tokens or file names with personal data → log ids and sizes only.
- EC-104 CSRF on import and undo actions → same-origin check and `X-CSRF-Token` as for other writes.
- EC-105 OAuth tokens for tools → stored hashed or encrypted, scoped to one user, with expiry and rotation; revocable by the user and by sign-out of all sessions.
- EC-106 Forget during a running import → the job stops and ends `FAILED / INPUT_FORGOTTEN`; staged data is deleted; nothing partial remains.
- EC-107 Account deleted (known risk F2: deleting the sign-in account keeps data) → the plan must at least not make this worse for imports; the user can use Forget all.
- EC-108 Pilot end (26 Dec 2026) and data deletion on 9 Jan 2027 → includes staged data, tokens and raw artefacts; the plan lists each table or store that needs purging.
- EC-109 Third-party data in repo history (other contributors' names and emails) → the author name is kept only as a source label; emails are not stored.
- EC-110 User exports or screenshots a preview → previews show quotes the user already owns; no extra data from others.

### 9.7 Website behaviour
- EC-120 Page reload during an import → progress is read from the database; the import continues in the background; the user returns and sees the state (reload signs out, so after sign-in the import is still there).
- EC-121 Slow or lost network → upload retries; no duplicate import on retry (idempotency key).
- EC-122 A preview with thousands of items → paged and grouped, with counts first, details on demand.
- EC-123 User leaves the preview without saving → staged data stays for 24 h with a visible expiry; the dashboard shows "1 import waiting for your review".
- EC-124 Accessibility: keyboard use, screen reader labels on the meter and on conflict buttons, no colour-only status.
- EC-125 Light and dark themes follow the viewer (already true for the site).
- EC-126 Messages are plain language and name the next action; every error says what to do.
- EC-127 Copy button fails (no clipboard permission) → the text is selectable.
- EC-128 Gemini card → visible, disabled, "Coming soon". No link, no form. Keyboard focus skips it or announces it as unavailable.

### 9.8 Operations and release
- EC-130 Old installed CLI clients keep working after the server change → remote MCP is additive; the existing `/api/v1/*` contract and bearer path do not change.
- EC-131 A database migration for the generic agent type must be reversible and safe on existing rows → the plan includes forward and rollback steps and a read-only before and after comparison (as done with `workspace_snapshot.py`).
- EC-132 Releasing without cutting off current users → new code ships behind a setting that is off by default; the owner turns it on after approval.
- EC-133 Cost of the work for the owner's manual steps (GitHub app creation, new OAuth app, keys) → the plan lists each manual step, who does it, and how to verify, in the owner's simple style.

---

## 10. Friction, problem, solution table

| # | Where friction is | Problem | Solution |
|---|---|---|---|
| 1 | Starting | Too many choices at the beginning | One primary button, then one question: "Which tool do you use?" |
| 2 | Tool card | Instructions are long and for the wrong tool | Per-tool card with 2 to 3 lines; one-click where the tool supports it |
| 3 | Adding a connector in ChatGPT or Claude.ai | We do not control their settings page | Short guide with the exact menu path; copy button; deep link if available; the spike confirms what works |
| 4 | Waiting after Allow | Free server cold start looks like failure | Live check with "waking up the free server" and a 60 s window |
| 5 | Proof | User does not know it worked | Green card plus a test sentence; the memory appears on the page |
| 6 | Gemini | No MCP in the web app | Disabled card "Coming soon" |
| 7 | Unknown tool | Not in our list | Open identity; the tool's own name is shown |
| 8 | Popup blocked | OAuth cannot finish | Troubleshooting card with the exact fix |
| 9 | Wrong account | Tool signs in as another GitHub user | Page shows which account each side uses; never merges |
| 10 | Import choice | Users fear a big commitment | Import is optional, skippable, and always previewed |
| 11 | Export wait | Chat vendors email the export hours later | "Do this later" saves the step and shows a reminder card |
| 12 | Big file | Browser or server fails | Size check first; streamed processing; date range option |
| 13 | GitHub permission | Fear of giving broad access | Ask only at import time; explain why; public-only default; compare with a per-repo GitHub App |
| 14 | Free storage | One user could take all space | Per-user budget, per-import caps, global guard, meter, plain explanation |
| 15 | Extraction | The server has no model and no platform key | The user's connected agent does it; honest "Waiting for your agent" with one sentence; deterministic path for structured files |
| 16 | Duplicate import | Same file again | Hash check; "already imported" |
| 17 | Fake confirmation | 30 chats repeat one fact | Confidence counts independent sources only |
| 18 | Conflict flood | Hundreds of conflicts after import | Grouping, paging, bulk actions, count shown in preview |
| 19 | Wrong project names | Facts split over "Shop" and "shop-app" | Name mapping at the preview, with suggestions |
| 20 | Wrong import | User regrets saving | Undo whole import, one click |
| 21 | Secrets | Keys inside chats and repos | Scan, redact, skip secret files, report counts |
| 22 | Hidden instructions | Imported text tells the agent what to do | Treated as data; screening before inference; labelled when returned |
| 23 | Crash mid-job | Free server restarts | Durable job records and resume from the last batch |
| 24 | Memory limit | 512 MB server | Streaming and batch memory cap, tested at the limit |
| 25 | Forgotten parked data | Staged but never saved | Purge after 24 h; separate staging cap |
| 26 | Fairness | One account vs many users | Concurrent job limit, queue position, per-day limits |
| 27 | Trust | User cannot see why something was saved | Every item shows its exact quote and source link |

---

## 11. Open decisions for the owner (with a recommendation)

| ID | Question | Recommendation |
|---|---|---|
| Q1 | Storage numbers: 1,000 memories, 5 MB evidence, 20 MB staging per user; caps in 8.1 | Accept as defaults; keep them in configuration; revisit after the pilot |
| Q2 | Is pilot sign-up open to anyone, or limited (allowlist or invite)? | Limited, because free storage is shared |
| Q3 | GitHub: OAuth with broad `repo` scope, or a per-repository read-only GitHub App? | GitHub App if the setup cost is acceptable; otherwise public repos only first |
| Q4 | Should import ship in the first release, or only connection (Doors 1 and 2) first? | Connection first, import second, as the connection is the main friction and import depends on it (6) |
| Q5 | Website import works only with a connected agent (own key later, not now) | **Decided: Option A (D4, 7 Dec 2026).** Deterministic fast path as an extra |
| Q6 | Gemini CLI: promise it only after the spike proves it | Yes |
| Q7 | Which chat exports first? | ChatGPT and Claude.ai, then local Claude Code and Codex transcripts (already parsed) |

---

## 12. What the implementation plan must contain

The next agent writes the plan, not the code. The plan must have:

1. **Spike plan first** (SPIKE-1 and tool matrix): each tool, what to test, the pass rule, evidence to keep. No building before the owner sees the table.
2. **Architecture decisions** with options and a recommendation: remote MCP transport and OAuth server placement, token storage, generic agent type and migration, import staging tables, job types, GitHub permission model, parsers per format.
3. **Data model changes**, with forward and rollback migrations, and the effect on the pilot data deletion list.
4. **API and MCP changes**: new routes, new tool arguments (no breaking change to existing ones), and the contract file update.
5. **Frontend plan**: screens for Connect, Import, Preview with meter, Conflicts at scale, Gemini "Coming soon", and the exact free-tier wording from 8.2.
6. **Work breakdown in small pull requests**, each with: scope, files, tests, and the edge cases from section 9 it closes (by ID). Order: spike, identity and migration, remote MCP, Connect page, staging and caps, parsers, extraction through job executor, preview and undo, GitHub, release.
7. **Test plan**: unit, integration, tenancy, and one test per edge case ID or a written reason it is manual. Include a 512 MB memory test with a file at the cap, and an acceptance run extending `live_acceptance.py` (never driving GitHub sign-in).
8. **Owner manual steps**: every action only the owner can do (GitHub app, approvals), written in simple English with a verification line, as in [owner-release-manual.md](frontend-migration/owner-release-manual.md).
9. **Release and rollback**: feature flag off by default; gates like G0 to G8; how to switch off; what to do with data created by the feature.
10. **Estimate with uncertainty**, and a list of what is not verified.

### 12.1 Acceptance criteria (the plan must prove these)

- AC1. A new user connects one MCP tool from the website in under 3 minutes, with at most 3 actions inside the tool, and sees a saved memory on the website.
- AC2. A tool that is not named in the code appears under its own name.
- AC3. Gemini shows "Coming soon" and is not selectable.
- AC4. An import never writes memory before the user clicks Save.
- AC5. The same import twice makes no new memories and uses no new space.
- AC6. A conflicting fact from an import shows on the Conflicts page with both quotes.
- AC7. A user at the budget cannot exceed it; the page explains why and what to do.
- AC8. With shared storage over the guard line, imports pause and agents still work.
- AC9. Another account sees nothing of the staged or imported data.
- AC10. Undo import removes its memories, evidence and staged data, and the forget ledger records it.
- AC11. A job interrupted by a server restart resumes and never reports completed without a commit.
- AC12. No model key of any kind (platform or user) exists anywhere in the code or settings, and the server makes no call to a model provider.
- AC12a. With a connected agent, a staged import reaches the preview after the user says the one sentence, without any other setup.
- AC13. Existing Claude Code and Codex connections keep working with no reinstall.
- AC14. Every edge case ID in section 9 is covered or deferred in the plan with a reason.
