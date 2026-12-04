# E-BRAIN — Product Requirements Document (PRD)

**Status:** Rev 8 — incorporates the approved decisions D-01…D-57 and SCR-001…023 (3 Dec 2026). **This PRD is the full product vision. The 5 Dec 2026 delivery is the reduced deadline MVP of [SCR-024](scr/SCR-024-deadline-mvp.md) (D-58…D-67); its release gates are not claimed for that delivery.** Rev 8 applies SCR-023 from SPIKE-2, which remains open (the account-state mechanism is approved for testing only). Rev 6 applied Round 1 corrections; Rev 7 resolves R2-01…R2-05, including the owner's final approval of SCR-022 Option A with strict disclosure limits. **Foundation gate: PASS in specification; runtime behavior and all six spikes remain unverified.** See [canonical audit](foundation-audit.md). · **Date:** 3 Dec 2026 · **Production deadline:** 5 Dec 2026, 08:00 IST
**Inputs:** `00-brief.md`, `adr/ADR-001-stack.md`, page specs P01–P14, `ebrain-original-edge-cases.md` (E1–E3, Final Boss "FB", Wildcard "W"), `acceptance-scenarios.md` (case mapping, FB adaptation, EX-01…73), `scr/`, `foundation-audit.md`.
WHAT and WHY only. Detailed scenarios live in the two scenario files; this PRD references them instead of repeating them.

# Part A — Summary (simple English)

**Problem.** AI coding agents forget when you switch between them. Normal memory tools return old, wrong, duplicated or contradicted notes as if they were current. E-BRAIN is a shared memory that is honest about **time** (what was true when, and when we learned it), **proof** (where each fact came from, how sure we are) and **dependencies** (what must be re-checked when a fact changes). It keeps personal and company knowledge apart.

**User.** A developer using several AI coding agents on existing projects.

**Journeys.**
1. Sign in with GitHub (or Google).
2. Install the CLI and attach an existing repo with a preview and consent.
3. Turn on capture for a project. The user's own AI does the AI work, and E-BRAIN checks it before anything becomes "accepted". That AI is either their own API key, if they added one, or otherwise their own agent.
4. Changes are resolved without losing history.
5. Switch between Claude Code and Codex in either direction without re-explaining.
6. Ask for evidence.
7. Share or forget.
8. (MVP 2) Explore the 3D map.

**Ships by 5 Dec 08:00 IST (hard gates):**
- MVP 1: adoption (CLI, import/export, sync), agent integrations (Claude Code, Codex, Claude Web, ChatGPT Web), and the memory engine (conflict, time, provenance, confidence, self-healing, deterministic replay). It includes 13 pages (01–08, 10–14) and a Demo Org.
- MVP 2: the Page 09 3D Memory Mesh. The 2D map stays locked.

**Honesty rules.**
- Nothing is invented. Unknown means "Unknown" and missing means "Missing".
- Uncertain or disputed facts are never accepted truth.
- An agent echoing E-BRAIN is not new proof.
- Records are never edited. Only an authorized Forget or the pilot deadline removes content.
- Links never grant access.
- E-BRAIN has no AI key of its own, and its cloud runs no AI or embedding model.

**Connected ≠ running ≠ done.**
- *Connected:* the agent has a valid login.
- *Active runtime:* one of the user's own AI sources that can work right now. It is either:
  - the user's own API key (BYOK), which goes first when it is set and works even when every agent is closed, or
  - the user's agent, running now (BYOI).
- *Intelligence job:* AI work that waits until one of the submitter's own active runtimes does it.

Installing E-BRAIN's tools never gives E-BRAIN the agent's AI or chat history.

---

# Part B — Normative

## B0. Conventions
- Tags:
  - `MVP1`/`MVP2` = release; `P01`…`P14` = page.
  - `[SPIKE-n]` = unverified until spike *n* (B8) has real evidence.
  - Case IDs (`E1-1`, `FB`, `W-1`, `EX-01`) refer to the scenario files. When an AC names a case, the expected outcomes written there are the pass criteria.
- **Connected agent:** a verified, unrevoked, scoped credential. Says nothing about running.
- **Active runtime (execution source, SCR-008):** an eligible source owned by the job's submitter. It is either:
  - **BYOK**: a configured, capability-probed and healthy provider key, stored in Vault or held only for the session. It is evaluated first.
  - **BYOI**: a connected agent of the submitter that is bound to the job's project and is making authenticated calls now.
- **Execution source:** the recorded origin of an inference result. It records:
  - the kind (BYOK or BYOI),
  - the provider or agent,
  - the model where it is reported,
  - the connection or key reference (never the secret),
  - the time.
- **Intelligence job states:**
  - `PENDING` (reason: `queued` or `waiting for active runtime — action required`)
  - `RUNNING` (exactly one claimant)
  - `COMPLETED` (validated and committed)
  - `FAILED` (safe reason)
  - If the claimant is lost, nothing partial is committed. The job returns to `PENDING` while it is still eligible for retry; otherwise it becomes `FAILED` (SCR-011).
  - If the job's input is forgotten, the job terminates permanently as `FAILED` with reason `INPUT_FORGOTTEN`. It is never re-queued, and the error record holds no sensitive content (SCR-011).
  - A **purge job** (FR-038) is deterministic maintenance work. It is never `FAILED`: it stays `PENDING` or `RUNNING` until it is `COMPLETED` (SCR-017).
- **Dispatched job vs in-session proposal (SCR-019):** a *dispatched* intelligence job is one E-BRAIN creates and hands to an execution source (BR-026). An *in-session proposal* is submitted on the user's own agent's initiative under capture consent (FR-049); it is not a dispatched job (BR-047).
- **Project manager and sealed project (SCR-015, SCR-020):** a manager is an Org Owner or Admin holding Read+Write on the project. An Org project that a membership removal or demotion leaves without a manager is *Sealed* until an explicit recovery (BR-040).
- **Application data vs managed-auth metadata (SCR-019):** *application data* is anything E-BRAIN stores in its own tables or keys. *Managed-auth metadata* is the account record the auth provider creates at sign-in (BR-045).
- **Claim statuses:**
  - Accepted.
  - Proposal.
  - Rejected (not a conflict).
  - Quarantined (held out of truth; never answered).
  - Disputed (both sides shown).
  - Needs review (shown as "Stale / Needs review", with a reason).
  - Historical (true for a closed interval).
  - Retracted (an erroneous belief, never a past world state).
  - Pending.
  - Display values: `Unknown` and `Unavailable`.
- **Time:**
  - Valid time (world) and known time (committed) are independent.
  - Intervals are start-inclusive and end-exclusive.
  - UTC is stored internally.
  - A date-only query means **00:00 in the explicitly displayed timezone**; precise timestamps are supported.
  - Fixtures keep their specified UTC clocks.

## B1. Functional requirements

### Identity and permissions
- **FR-001** (MVP1·P01·SPIKE-2) Sign-in is through managed auth: **GitHub OAuth primary, Google OAuth verified fallback** (offered as the second option). Identity verification is never disabled. Sign-up is open until pilot shutdown (BR-046). An expired session goes to P01. The retention notice (FR-050) is shown before first use.
  - AC: Given a new GitHub or Google user, when sign-in completes, then they see the notice, acknowledge its current version and only then reach P02 (BR-045). Given no acknowledgment, then no application data is provisioned. Given an unverified identity, then sign-in is refused and nothing is created. Given an expired session on a deep link, then P01 follows, and after sign-in the target opens only if still authorized.
  - AC (sign-in binding, SCR-023): Sign-in uses PKCE whose authorization state and verifier are bound to the starting browser and usable once. A callback copied to another browser establishes no session (EX-67). Only GitHub or Google OAuth sign-ins are accepted (EX-69).
  - AC (live session, SCR-023): Every web request verifies the token and confirms with the auth server that the session is still active; a signed-out, revoked, removed or disabled account is refused, and so is a request whose session cannot be confirmed (EX-68).
  - AC (account state, SCR-023): An account carrying an identity not marked verified is denied on every surface; nothing is deleted automatically, and access returns only through the audited recovery process of SCR-023 (EX-71, EX-73).
- **FR-002** (MVP1·P02) A Personal workspace is created automatically on first sign-in. Any user can create an Org and becomes its Owner.
  - AC: Given first sign-in, then exactly one Personal workspace exists. Given Org X is created, then the creator is its only Owner and X holds no Personal data.
  - AC (first use, SCR-022): Given a bootstrapped user with no project, P02 offers explicit Create Organization without an active project, and Create project for their selected Personal workspace. An Org Owner/Admin can create its first project there too; a Member cannot. No default project is silently created. Continue stays disabled until a granted, unsealed project is selected; a Member without grants sees an empty state. Creation stops at pilot shutdown (EX-64).
  - AC (creation replay, SCR-022): Given the creator later loses membership, replaying the original Organization creation returns the same not-found response as an unknown resource, creates nothing and never restores membership (EX-65).
- **FR-003** (MVP1·P02) Workspace and project selection lists only granted items. "My Work" is a filtered Org view, not a workspace. Invitations addressed to the user are shown separately (BR-050).
  - AC: Given a grant on Refunds only, then Finance is not listed by name. Given Personal is selected, then no Org record appears.
- **FR-004** (MVP1·P13·P02) Owners and Admins **invite members by verified account identifier** (GitHub login or provider-verified email), set roles (Owner/Admin/Member), create projects, and grant per-project Read or Read+Write. Membership starts only when the invited user accepts, with the invitation code and a fresh sign-in that proves control of the invited identifier. No email is sent (BR-050).
  - AC (invitations): Given any well-formed identifier, whether it has an account, has none, is unverified or already belongs to a member, then the response and the pending list are identical, no account or placeholder is created and no email is sent (EX-32). Given the invitee signs in and accepts, then membership starts; declining, cancelling and expiry add nobody (EX-54). Given a matching identifier without the code, or an old sign-in, then nobody joins; joining grants no project access (EX-61). Given too many invitations, then they are rate limited. Given a stale grant edit, then the save is rejected (no lost update). Given Write is removed, then writes fail and Ask still works.
  - AC (project creation): Given an Owner or Admin creates a project, then they receive Read+Write in the same transaction; a Member's attempt is refused; a retried request creates one project (EX-23).
  - AC (roles): Given an Owner changes a role, then only the role changes and no knowledge access is granted; an Admin's attempt is refused; a stale version is rejected (EX-24). Given the change or removal would leave no Owner, then it is rejected and nothing changes (EX-25, BR-004).
  - AC (project managers): Given a grant change would remove a project's last manager, then it is rejected (EX-26). Given a membership removal or demotion, including one's own, does so, then it succeeds, is written to the immutable audit record, access ends at once and the project is Sealed, with nothing disclosed about hidden projects (EX-27, EX-28). Given a Sealed project, then it reopens only by an explicit recovery acceptance on one of the two routes of BR-040 (EX-29). Given an Admin manager, then they can grant or raise an Owner's access but cannot reduce or revoke it (EX-30).
  - AC (designation revision, SCR-022): Given a designation changes after it was displayed, an acceptance or decline against the old grant version is rejected with no mutation; the holder must refresh and decide on the current version (EX-63).
- **FR-005** (MVP1·all) Permission is re-checked on every page, link, refresh, back, CLI and MCP call. A scope switch or revocation clears the old data.
  - AC: Given a grant is revoked, when the page is refreshed, then all data from that scope disappears and the user returns to P02.

### Adoption, import/export, sync
- **FR-006** (MVP1·CLI·SPIKE-2) One-command install from GitHub Releases. `login` uses a device code that the user approves on P08 while signed in, choosing the workspace and project scope (D-20). It links the same identity with a scoped, expiring, revocable credential. Each agent connection gets its own credential (A-014).
  - AC: Given a clean machine, then install + login show the same identity as P08. Given the credential is revoked, then the next call asks the user to log in again. `ebrain login` shows the retention notice and requires acknowledgment before it starts authorization (BR-045). Before approving, the signed-in user sees the requesting agent, connection label and scope from a rate-limited inspection of the code; an unknown or expired code shows nothing (EX-44).
- **FR-007** (MVP1·CLI·P08) Repo attach:
  - Scope: README, docs, Git metadata and consented transcripts only. Never source-code bodies.
  - Limits: ≤ 5 MB per file, ≤ 500 files per attach.
  - A preview comes first, secrets are filtered, and agent configs are preserved.
  - Approved imports are split into **≤ 20 MB batches** under one manifest. Consent, progress and idempotency are kept. Scope is never expanded automatically.
  - AC: Given `.env`, `src/app.py`, README and a 6 MB doc, then the preview shows import / secret-skipped / excluded / too-large respectively, and nothing is imported before approval. Given a 45 MB approved import, then ≥ 3 batches run under one manifest, and a rerun after interruption resumes with no duplicates. Nothing outside the manifest is processed.
- **FR-008** (MVP1·CLI·P08·P14) Portable export and import with preview and consent. Org export is for **Owner/Admin with a project grant**; Personal export is for its owner.
  - AC: Given an Admin exports 20 claims and imports them into an empty project, then the same claims and sources appear, with their original valid time, original known time and provenance preserved as labelled imported history, and local known time equal to the import (BR-032, EX-49). A Member's Org export is refused. Bundles never contain secrets, keys or forgotten content.
  - Bundle import belongs to this requirement. It needs Read+Write on the destination project, a preview and consent. An Organization-origin bundle imports only into an Organization project and a Personal-origin bundle only into the Personal workspace; a cross-kind or undeclared bundle is explicitly rejected (BR-041, EX-40).
  - A bundle is untrusted input. Its declared type and its claims of source, time and identity establish no authorization, trusted provenance or historical authenticity. Unsupported or unverifiable bundles are rejected whole (BR-041, EX-62).
  - After pilot shutdown, agent connections and with them CLI export are revoked; authorized website export (P08, P14) stays available until deletion and is release-gated (BR-046, EX-52).
- **FR-009** (MVP1·CLI) Incremental, idempotent sync.
  - AC: Given 1 new commit and 1 changed doc, then exactly 2 items are processed and no duplicates are created (EX-02).
- **FR-010** (MVP1·P03·P08·CLI) Connection state (Disconnected/Connecting/Connected/Failed) and **runtime activity** (active now / last active) are separate fields, together with scope and Revoke.
  - AC: Given Codex connected but not running, then the screen shows "Connected · not active" and the job shows "waiting for active runtime". A configure click alone never yields Connected. A Failed connection shows a safe reason code, never free text. After Revoke, calls fail and committed memory stays.

### Agents and continuity
- **FR-011** (MVP1·P08·SPIKE-1) **Claude Code** gets scoped tools: get context, get evidence, submit, claim and complete jobs. Capture is per-project opt-in (FR-049).
  - AC: Given a connection to project P, then only P's Accepted knowledge is returned, with statuses. Given capture is off, then nothing is stored. A submission outside the bound scope is rejected (EX-01).
- **FR-012** (MVP1·P08·SPIKE-1) **Codex** has the same capabilities as FR-011.
  - AC: Given Codex connected to P, then only P's Accepted knowledge is returned. Given capture is off, then no Codex content is stored.
- **FR-013** (MVP1·P08·SPIKE-1) **Claude Web** uses a connector where the plan or admin allows one. Otherwise it uses a portable context pack plus transcript import. The limitation is stated.
  - AC: Given an ineligible plan, then the limitation is shown and both fallbacks work end to end. Given an eligible plan, then the connector returns scoped context.
- **FR-014** (MVP1·P08·SPIKE-1) **ChatGPT Web** behaves as in FR-013.
  - AC: Same pass criteria as FR-013, run on ChatGPT Web. Web history is never read without an explicit export or paste.
- **FR-015** (MVP1·P07·P08) Generic transcript import (.md/.txt/.json/.jsonl) for other agents, with its own receipt.
  - AC: Given a Cursor transcript, then a receipt and job are created, labelled "import only". An unsupported file is rejected with no job. A pasted E-BRAIN context pack is not new evidence (EX-09).
- **FR-016** (MVP1·P07·P08) **Bidirectional continuity.**
  - AC: Given Claude Code commits "unique constraint chosen; Redis rejected", then Codex retrieves both with their statuses and the source session. Given Codex commits "token expiry 30→15 min (prod)", then Claude Code gets 15 as Accepted and 30 as Historical, citing Codex. Given Codex reverses a Claude Code decision, then both agents retrieve the same resolved state (EX-10).

### Intelligence
- **FR-017** (MVP1·SPIKE-3) **Adaptive Intelligence Execution** (SCR-008).
  - Every inference operation that E-BRAIN dispatches goes through one executor. In-session proposals follow BR-047. The order is:
    1. the submitter's BYOK, if it is configured, healthy and capable;
    2. otherwise the submitter's BYOI agents;
    3. otherwise PENDING.
  - No provider is hard-coded. All output is validated as untrusted. The execution source is recorded.
  - AC: Given no E-BRAIN key and no BYOK, then agent extraction commits and records BYOI as its source. Given BYOK configured and all agents closed, then the job completes via BYOK (EX-15). Malformed, out-of-scope or fabricated-excerpt output is rejected with nothing committed (EX-05). E2-7 passes.
- **FR-018** (MVP1·P05·P06·P12·SPIKE-3) Website inference becomes a scoped job.
  - **Only one** eligible execution source can claim it.
  - Only sources **owned by the submitter** are eligible (D-18). Grants are re-checked at claim and at commit.
  - AC:
    - The job goes PENDING→RUNNING→COMPLETED, and results show only after commit.
    - A claim race has exactly one winner (EX-04).
    - A lost claimant returns the job to PENDING (EX-03).
    - A runtime for another project cannot claim it.
    - Another user's runtime or key cannot claim it (EX-16).
- **FR-019** (MVP1·P08·SPIKE-3) **Optional BYOK** (D-25, D-26).
  - Storage: the user chooses session-only, or encrypted storage in Supabase Vault. The key is write-only on every surface and can be rotated or deleted at any time.
  - Providers: a provider-neutral adapter. MVP covers Anthropic, OpenAI and generic OpenAI-compatible. A capability probe runs before any job is assigned.
  - Stored keys process the user's jobs while agents are offline (D-28).
  - BYOK is never required, and no platform key exists.
  - AC:
    - The key never appears in logs, exports, memory, agents, other users' views or API responses.
    - A failed probe means no job is assigned to that key.
    - A deleted or revoked key stops at once. Its in-flight job returns to PENDING or FAILED with a safe reason (EX-17).
    - A session-only key stops at sign-out.
    - Over cap means a safe failure.
    - A custom endpoint that breaks the outbound policy is refused and never receives the key (BR-042, EX-41).
    - Pilot shutdown purges stored keys and invalidates session-only keys (BR-046, EX-52).
- **FR-020** (MVP1·P03·P05·P12) With no eligible execution source, input is kept as `PENDING — waiting for active runtime — action required`. The pending notice tells the user how to make one available: start a connected agent, or add a key.
  - AC: Given no runtime and no BYOK, then nothing is accepted and no platform model runs. Deterministic operations (Ask, history, evidence, conflict rules on stored claims, replay) still work.

### Memory engine
- **FR-021** (MVP1·P07) Sessions are independent, **never-edited** records with agent, author, submitter, time, project, repo/branch and content. Removal only via FR-038 or FR-050.
  - AC: Two sessions supporting fact F both stay viewable. Hook + import of one session gives 1 record (EX-02). A crash keeps the last checkpoint, marked incomplete. A submission to an unbound project, repo or branch is rejected; Unclassified never bypasses project permissions (EX-01, SCR-012).
- **FR-022** (MVP1·SPIKE-3) Extraction produces facts, decisions, tasks, relations and uncertainty, each linked to its excerpt. Plans are kept separate from completed actions.
  - AC: Redis proposed and rejected → Rejected decision (not a conflict). FB S5 is stored as a plan. Injection-flagged content is blocked before extraction and yields no assertion (E2-7, BR-031, EX-48).
- **FR-023** (MVP1·P05) Add Memory takes text, a required source, context, an optional effective date and an optional correction target. It returns a receipt and a job.
  - AC: A double submit creates 1 job and shows PENDING. Upload date ≠ effective date. A relative date is resolved against the source time, or left blank (EX-07). The submitted source reference, context, effective date and correction target are preserved unchanged while the job is pending, across restarts (EX-33).
- **FR-024** (MVP1·P06) Sources show lineage (independent / derived / retracted). **Retraction requires Owner/Admin with write and a reason**. It re-evaluates dependents and keeps past belief.
  - AC: E2-6 runs A and B pass. A Member retraction is refused. The typed reason is stored as authorized, purgeable content, separate from the safe reason code (EX-33). Retraction continues during pilot shutdown (BR-046, EX-52).
- **FR-054** (MVP1·P06) **Document upload and event record.** A user with Read+Write uploads a document (.md/.txt, ≤ 5 MB) or records an event (source reference, text, event time, context, optional effective date). Each creates one evidence item and one job with a durable receipt. Secret filtering, Forget exclusions and injection screening apply. Portable bundle import is FR-008.
  - AC: Given a Read-only user, then upload and event entry are refused. Given an unsupported or oversize file, then no job is created. Given a double submit, then one job exists. Given an event record with an effective date, then date, context and source reference are preserved while pending. Given content matching a Forget exclusion, then nothing is stored (EX-50).
- **FR-025** (MVP1·P10) Conflict resolution compares claims on alias-resolved subject, scope and time. Outcomes: accept, replace, modify, corroborate, coexist, quarantine, reject or disputed, each with a reason. Uncertain claims are never Accepted.
  - AC: E1-1, E1-5, E1-6, E2-1, E2-2 (both fixtures), E2-3, E3-2, E3-5 run A and E3-7 pass. Production vs staging values coexist.
- **FR-026** (MVP1·P04·P07·P10·P11) Provenance (sources, sessions, agent, **author vs submitter**, and the **execution source** of any inference, per SCR-008). Confidence is **High/Medium/Low/Unknown** with an evidence-backed explanation. It comes from a deterministic, versioned rule set covering trust, independent corroboration, age/decay, contradiction and retraction. The rule set is finalized in the **memory-engine slice spec before implementation**. Original numeric fixtures (e.g. E1-6, E2-5) are **CI regression requirements under the original fixture policy, not production thresholds**.
  - AC: The same evidence and clocks give the same band and explanation, including after a restart. E2-4: echoes add nothing. E2-5: aged evidence → Needs review. No basis → "Unknown", with no number.
- **FR-027** (MVP1·P04·P11) Bitemporal queries with Valid at and Known at. Clocks never edit data.
  - AC: E1-1, E1-2, E1-3, E1-4, E3-4 and the FB clock queries return exactly the specified values at their fixture clocks, including after a restart.
- **FR-028** (MVP1·P10–P12) **Self-healing.** Transitive dependents of a replaced, retracted, disputed or forgotten claim become Needs review and are re-evaluated. The **outcome** is recorded: re-confirmed / closed or changed / still Needs review with a reason. Cycles terminate. Nothing is called "broken" without evidence.
  - AC: E1-7, E3-3 and FB S6 / W-1 pass. Wheel and cron are re-confirmed on surviving evidence, and the S4 echo is excluded. In a cycle A→B→A, each claim is evaluated once per change. From the moment the change commits until the outcome is recorded, no transitive dependent is returned as Accepted (EX-47).
  - AC (disclosure, SCR-022): Pending dependency reevaluation has the same generic Needs review status and Reevaluation pending reason for visible and hidden triggering changes. No restricted metadata or triggering-event timestamp is returned; stale dependent knowledge is never Accepted current truth (EX-66).
- **FR-029** (MVP1·P03·P09·P13) Automatic organization uses stored records only, with no hard-coded categories. Unclear items go to Unclassified.
  - Groups are computed deterministically.
  - Readable group names may be proposed by an intelligence job and are validated. Without a runtime, groups show neutral names (D-24).
  - AC: Different domains give different clusters with real counts. Same-named entities in different workspaces are never merged.
- **FR-030** (MVP1·P12) Durable, idempotent jobs (B0 states), with attempts, safe errors and links to committed results.
  - AC: A restart mid-job gives PENDING or FAILED, never COMPLETED. Links are disabled until commit. A result arriving after revoke or forget is discarded (EX-06). After an eligible terminal failure, explicit reprocessing creates a new job over the same evidence; ineligible inputs are refused (BR-048, EX-46).
- **FR-052** (MVP1·backend/CI) **Deterministic replay.** Current and historical state is rebuilt from ordered stored evidence without inference. This is verified through backend functionality and a **CI regression harness**. No replay admin UI.
  - AC: The harness runs E1–E3, FB, W-1 and W-3 twice and after a restart, with identical canonical output each time. No LLM calls are made and no duplicate events are created. A preview or dry run leaves live state unchanged. A commit after a concurrent change raises a revision conflict, and a failed commit leaves no partial state. A forget, then a replay at a pre-forget cutoff, does not resurrect content.
  - AC: A user-level replay preview or commit needs the authority of the change it belongs to, and its output and diff contain only what the caller may read; a workspace-wide rebuild is a maintenance operation (BR-049, EX-51). Claim and entity identities stay the same after their founding event is forgotten (EX-38). Stored summaries and review outputs are replayed, never re-inferred (EX-34).

### Retrieval and evidence
- **FR-031** (MVP1·P04) Ask: scoped answers with statuses, a context prompt when ambiguous, Valid/Known clocks, a pending warning, and a partial-retrieval notice.
  - The gated baseline is deterministic **PostgreSQL full-text search + stored aliases + scope/time/status filters**. It needs no inference (SCR-009).
  - AC: E3-1 passes with no embedding source available (EX-18). A partial search says "may be incomplete". The answer states its retrieval mode (Keyword / Hybrid).
- **FR-053** (MVP1·**non-gating**·P04·CLI·SPIKE-6) **Hybrid semantic retrieval with user-owned embeddings** (SCR-009).
  - Vectors are stored in pgvector as a derived index. They are produced only by:
    - the user's local CLI runtime (fastembed + all-MiniLM-L6-v2), or
    - the user's authorized embedding-capable API.
  - E-BRAIN's cloud never runs embedding inference.
  - Each workspace pins one embedding profile.
  - Vectors only re-rank candidates that have already been filtered by permission.
  - Missing embeddings never block anything. Pending embeddings are backfilled when a source becomes available.
  - AC:
    - Agent Ask with the local runtime returns hybrid results within scope.
    - A vector from another profile is excluded and re-embedded (EX-19).
    - A forget removes the vectors (EX-20).
    - No cloud embedding call is made (EX-21).
    - A crafted vector never surfaces out-of-scope data (EX-21).
- **FR-032** (MVP1→MVP2·P04·agents·P06/07/11·P09) **Evidence on Demand** returns an answer-time snapshot with supporting / opposing / missing evidence, labelled summaries, and a verification link. In MVP 1 the link opens P06/P07/P11; in MVP 2 it opens the P09 Evidence View.
  - AC: The duplicate-applications request from Codex lists E001–E005 with what each proves and production deployment as Missing. The link opens the same records. As-answered and current are shown separately. A viewer who may not read all contributing content gets no stored question or summary and no count of hidden items (BR-043, EX-37).
- **FR-033** (MVP1·all) Links grant no access. Forgotten, revoked or restricted records show "Unavailable".
  - AC: E3-6 and the FB privacy assertions (`acceptance-scenarios.md` §2) pass on every surface.
- **FR-034** (MVP1·agents) Context and evidence are separate capabilities.
  - AC: Context output is labelled as an answer. Every evidence item cites a stored record ID.

### Pages and shared behavior (MVP 1)
- **FR-035** (P03) Home shows scoped recent items, jobs, connection and runtime activity, a real graph preview, and page links. Manual start is possible without agents.
  - AC: An empty workspace shows an honest empty state with no invented totals.
- **FR-036** (P07) Sessions page with Summary / Facts / Pending tabs. Opening it never summarizes.
  - AC: A processing session shows "Summary pending" and no generated text. A committed summary is a stored record with its provenance, labelled "Summary", never counted as evidence, and removed when any of its inputs is forgotten (EX-34).
- **FR-037** (P08) Agent Bridge has cards for Claude Code, Codex, Claude Web, ChatGPT Web and Other (import only), each with consent, setup, Verify, Import and Revoke.
  - AC: Denied consent starts nothing, and the rest of the app works.
- **FR-038** (P14) **Share:** a sanitized copy with its own preview and confirmation, even when an agent prepared it, in the directions and with the authority of BR-041. **Forget:**
  - preview, then an irreversible confirm that re-checks authority and the preview revision;
  - at confirmation, an atomic block of all affected authoritative and derived content on every retrieval surface;
  - a durable purge job, tracked until completed, that removes sessions, extracts, summaries, reviews, reasons, quotes, echoes, indexes (including vectors) and caches;
  - record the target and its keyed exclusion fingerprints in the content-free forget ledger, mirrored outside the backups (D-32);
  - a content-free audit stub;
  - the whole episode is purged if selective removal is unsafe;
  - accepted for Sealed projects too, and reported fully completed only when deletion evidence exists: purge done, verification passed **and** ledger mirror confirmed (BR-051).

  Authority is per BR-003.
  - AC: E3-5 run B and W-3 pass. A destination revoked during preview blocks the share. A share requested by an agent copies nothing without P14 confirmation. A stale Forget or Share preview is rejected (EX-36). Right after confirm, before the purge runs, no surface returns the content (EX-36). A changed version or longer transcript containing forgotten content is not stored (EX-35). The Share matrix passes (EX-40). Forget on a Sealed project by its authority holder is processed, stays pending while a dependency is unavailable and shows no record content (EX-55). A request lodged without that authority deletes nothing and is never reported complete (EX-56). An Owner without a grant may approve a verified lodged request blind; unauthorized, stale or guessed approvals do nothing; with no grant holder only the restricted compliance process applies (BR-052, EX-57…EX-59).
- **FR-039** (P10–P12) Conflicts, History and Jobs pages for FR-025/027/028/030. No "pick winner"; users resolve by adding evidence.
  - AC: New evidence updates the same conflict record after processing.
- **FR-040** (all) Shared shell with loading, empty, error+Retry, disabled and offline states. Retry and refresh never repeat a write.
  - AC: A failed call shows a safe error and Retry with no fake data. A waking service shows a status, and the retry creates no duplicate (EX-11).
- **FR-049** (P08·CLI) **Automatic processing with a validated commit after explicit per-project capture consent**, which can be revoked.
  - While the agent is running, its skill submits extraction proposals at checkpoints.
  - At session end, a hook uploads the transcript and creates a job. An eligible source of the submitter claims that job later (D-17). The extraction job covers only the transcript segments that no accepted checkpoint covered; the summary job covers the whole session (BR-047).
  - AC: Given consent, a session end creates a job without prompts, and validated claims become Accepted. Disputed or below-threshold claims are never Accepted. After revocation, capture stops and committed knowledge stays. Checkpoints, the final transcript and re-imports of one session add no corroboration (EX-45). A grant downgrade to Read turns consent off (EX-43).
- **FR-050** (P01·P14) **Pilot retention.**
  - The pilot ends **26 Dec 2026 08:00 IST**.
  - Data is deleted at **9 Jan 2027 08:00 IST**.
  - This is disclosed before first use, export is available until deletion, and backups follow BR-033.
  - The notice is shown in website, CLI and agent onboarding, and its current version is acknowledged before application data is provisioned or anything is captured (BR-045). Behaviour between pilot end and deletion is BR-046.
  - Stored provider keys are purged at pilot shutdown. Website export stays available until deletion; content of a Sealed project can be exported only after recovery.
  - Deletion includes the pilot's managed-auth accounts. External GitHub or Google accounts are not touched, and no claim is made about them.
  - AC: Without acknowledgment of the current version, no application data is provisioned and nothing is captured (EX-42). At pilot end the controlled shutdown of BR-046 runs: new provisioning, capture and processing are refused and connection credentials are revoked, while viewing, export, Forget, retraction and retention work (EX-52). After the deletion time, live data and pilot auth accounts are gone and a receipt remains (EX-53). A restore follows BR-044 before data is served.
- **FR-051** (Demo Org) A **separate synthetic Demo Organization**, filled through the real pipeline with the FB, E1–E3 and W worlds. No hardcoded answers. It is isolated, and it is the only place for destructive tests.
  - AC: FB query results come from committed pipeline records, and no answer string is in code or config. No Demo record appears in a real workspace.

### MVP 2 — Page 09 (hard gate)
- **FR-041** (SPIKE-4) A 3D monochrome Mesh with 4 fixed levels of automatic content, 8 permanent controls and contextual Focus Mode.
  - AC: Level 1 shows real-count clusters with auto-rotate on. A cluster click opens Level 2 without hiding the other clusters. "+N more" opens the rest.
- **FR-042** Lines: grouping and relationships are drawn differently. Lines between closed groups are bundled with a count; open items show exact endpoints. A click shows meaning and source. No decorative lines, no double counting.
  - AC: 2 real links show one "2 links" line, then 2 exact lines when opened. With no stored relation, there is no line.
- **FR-043** Find covers search, jump, filters, history, evidence and prefilled actions. Nothing is auto-submitted and there are no fake results.
  - AC: "Correct this memory" opens P05 prefilled and unsubmitted. Nonsense shows "No result".
- **FR-044** The Inspector answers 4 questions, with confidence or Unknown, and has page links.
  - AC: The historical view disables Correct. An absent conflict shows an empty state.
- **FR-045** Evidence View: deep link with the same question, time and records; As answered / Current; supporting / opposing / missing; proves / does not prove. Focus Mode dims to 90% and blurs, with no data or permission change.
  - AC: PR #480 shows "proves merge; not production". Reset restores the linked highlight.
- **FR-046** Read-only historical rewind with separate knowledge, session and structure histories.
  - AC: The FB clock queries show the specified values. Correct is disabled, and forgotten records never appear.
- **FR-047** Organization review by an authorized editor: Accept, Rename, Move, Merge, Split (each with preview and confirm), Pin, Dismiss. All of it is kept in history.
  - AC: A pinned group is not moved. A merge loses or duplicates nothing. A merged group being viewed is followed, or the parent is shown.
- **FR-048** The Structured Map is locked ("Coming soon" + "Go back"). States: empty, pending, loading, error, denied, unavailable.
  - AC: Go back keeps the selection. A new account shows no placeholder dots.

## B2. Non-functional requirements
- **NFR-001** Isolation: zero exposure outside grants across UI, CLI, MCP, links, counts, aliases, edges, errors, diffs, summaries, search and exports, except the explicitly bounded deletion-request and reliability-status disclosures of BR-019. The reliability exception permits only the generic status/reason of an already-authorized memory and its narrow indirect transition-timing inference, never restricted metadata or triggering-event timestamps (BR-017, D-51). All other isolation requirements remain unchanged. Parameterized tests on every endpoint and tool, plus E3-6, EX-66 and RG-2.
- **NFR-002** ≥ 15 concurrent users across ≥ 2 Orgs on the deployed free stack, 10-minute mixed load. No leak, no loss, ≤ 1% errors, p95 ≤ 2× NFR-003. Approved; **unverified until measured** [SPIKE-5].
- **NFR-003** Warm, ≤ 5,000 claims per workspace: Ask/evidence p95 ≤ 3 s, navigation ≤ 2 s, P09 Level 1 ≤ 5 s, wake from sleep ≤ 60 s with a status. Approved; **unverified until measured**.
- **NFR-004** INR 0 pilot hosting on the ADR-001 free tiers. No automatic paid upgrade.
- **NFR-005** HTTPS. Verified tokens, and a session confirmed live with the auth server (SCR-023). Scoped, expiring, revocable CLI/MCP credentials. No unauthenticated remote MCP. No privileged DB credentials in clients. Rate limits.
- **NFR-006** Secrets are excluded before storage and never logged, exported or forwarded. BYOK keys are either:
  - session-only, or
  - encrypted in Supabase Vault, write-only, decrypted only in the backend at call time, and purged at pilot shutdown (BR-046; amends D-25), at the latest at retention.
- **NFR-007** Committed data survives restarts and redeploys. A restore drill is run on isolated data. Backup behavior follows BR-033 [SPIKE-5].
- **NFR-008** No duplicates from resubmission, re-import, re-sync, hook + import, retry or refresh.
- **NFR-009** Every displayed claim, edge, count and evidence item maps to a stored record, checked automatically.
- **NFR-010** Structured logs with request IDs (no PII or secrets), error tracking, uptime checks.
- **NFR-011** Keyboard, labels and contrast. P09 status is shown by text or shape, not color alone.
- **NFR-012** Zero → connected + attached in ≤ 10 minutes (target, unverified).
- **NFR-013** BYOK token, time and request caps, plus bounded job leases and capped attempts, all enforced server-side. Local and BYOK embedding workloads are bounded; exact limits are set in the retrieval slice spec (SCR-011).
- **NFR-014** Untrusted input is data, never instructions (E2-7). Content flagged as injection never reaches inference (BR-031). Detection of every possible injection is not promised.
- **NFR-015** CLI on Windows 11, macOS and Linux with Python 3.12 (A-015). The local embedding runtime is an optional install extra; the base CLI works without it [SPIKE-6].
- **NFR-016** MVP 1 + MVP 2 in production via CI by **5 Dec 2026 08:00 IST**, with staging smoke and one rehearsed rollback.
- **NFR-017** Reproducibility: recomputation uses stored evidence only, with no new inference. Results are identical across reruns and restarts (verified by FR-052).

## B3. Business rules
- **BR-001** Personal and Org are fully isolated. The only crossing is a separately confirmed Share (BR-021).
- **BR-002** "My Work" is a filtered Org view. Personal content is never auto-shared.
- **BR-003** Role × action matrix (D-03, D-12):

| Action | Owner | Admin | Member R+W | Member R |
|---|---|---|---|---|
| Read, Ask, evidence | if granted | if granted | yes | yes |
| Add, upload, import, enable capture | if granted write | if granted write | yes | no |
| Retract source | if granted write | if granted write | no | no |
| Review organization (FR-047) | if granted write | if granted write | yes | no |
| **Forget Org project content** | **if granted on that project** | no | no | no |
| Invite members (BR-050), grants, projects | yes; a project's grants only if granted write on it (BR-037) | yes (invite Members only; not Owners, except granting or raising an Owner's access); a project's grants only if granted write on it (BR-037) | no | no |
| Remove member (BR-039) | any member | Members only | no | no |
| Promote/demote Owner or Admin | yes | no | no | no |
| Accept recovery of a Sealed project (BR-040) | if holding Read+Write on it, or its accepted designee | if holding Read+Write on it, or its accepted designee | no | no |
| Lodge a Forget request on a Sealed project (BR-051) | if granted | if granted | yes | yes |
| Approve a lodged Forget request without a grant (BR-052; deletion authority only) | yes | no | no | no |
| Share Org project → Org project (BR-041) | with write on source and destination | with write on source and destination | no | no |
| Share Org → Personal | no | no | no | no |
| Share Personal → Org project (the Personal owner; BR-041) | if granted write on destination | if granted write on destination | yes (destination write) | no |
| Replay preview/commit of a retraction (BR-049) | as Retract source | as Retract source | no | no |
| Export Org project | if granted | if granted | no | no |
| Personal workspace (incl. Forget) | its owner only; no Org role | | | |

- **BR-004** An Org always keeps ≥ 1 Owner.
- **BR-005** Titles, roles and AI groups grant no knowledge access. Only project grants do, and grant changes are recorded.
- **BR-006** Revocation takes effect immediately on every surface and every credential. Removing a project grant permanently revokes that user's credentials bound to the project; granting again needs a fresh authorization. A downgrade from Read+Write to Read turns capture consent off, and a later upgrade does not turn it back on (SCR-019). A banned or deleted account keeps no usable agent connection, automatically and without relying on operator action; an account carrying an unverified identity is denied and its connections are revoked; a call whose required account state cannot be verified is refused (D-55, D-56, SCR-023; EX-72).
- **BR-007** Nothing is imported without preview and consent. Connected is not consent to capture.
- **BR-008** Secrets are excluded before storage and never shown back.
- **BR-009** Conflict outcomes come from the deterministic rules. The UI never picks a winner.
- **BR-010** Equal standing for the same subject, scope and time → Disputed.
- **BR-011** A different environment, scope or time → coexist. Rejected ≠ conflict. Stale ≠ false.
- **BR-012** Replacement closes and keeps the old interval.
- **BR-013** Derived or echoed sources, **including E-BRAIN's own output**, are not independent corroboration.
- **BR-014** Confidence comes only from the approved rules, otherwise "Unknown". Merged ≠ deployed. "Done" ≠ verified. Plan ≠ action.
- **BR-015** Upload date ≠ effective date. An unknown effective date stays blank.
- **BR-016** Pending, Quarantined, Disputed and Needs review claims are never returned as Accepted.
- **BR-017** Dependents are re-evaluated and the outcome is recorded. Only evidence-backed dependencies count. Every transitive dependent becomes Needs review in the same transaction as the change, so none is served as Accepted while re-evaluation is pending (SCR-019).
  - **Approved public presentation (D-51, SCR-022 Option A):** an already-authorized memory shows only generic `Needs review` status and `Reevaluation pending` reason for pending dependency reevaluation, identically for visible and hidden triggers. The owner accepts narrow indirect timing inference from that reliability-status transition. No restricted project names, IDs, records, counts, edges, evidence, explanations or diffs, or triggering-event timestamps, are disclosed. Internal cause clocks/sequences are not returned as status metadata. There is no hidden-specific `Unavailable` marker. Existing memory content remains subject to its grants and is never served as Accepted current truth while stale. This is the sole reliability-status exception; it changes no other privacy or tenant-isolation requirement (EX-66).
- **BR-018** Evidence traces to records. Summaries are labelled. Missing stays Missing. Opposing evidence is shown. Answer-time snapshots are kept.
- **BR-019** Links never grant access. Restricted or forgotten content is never shown, not even blurred or as a count. Errors and removal results disclose no hidden project's existence, identity, counts or relationships (SCR-015). Invitations never reveal whether an identifier has an account (BR-050). Two narrow disclosures are permitted: an Organization Owner receives verified deletion requests and so learns that one exists (BR-052); and a viewer may observe the generic reliability status/reason of an already-authorized memory and infer the narrow indirect transition timing under BR-017 (D-51, SCR-022). The latter exposes no restricted metadata or triggering-event timestamps, uses identical presentation for visible and hidden triggers, and grants no knowledge access.
- **BR-020** Forget is irreversible. It blocks retrieval from confirmation onward and overrides every historical cutoff. Exported copies cannot be recalled, and the user is told so. Forgotten content never reappears automatically through sync, import, replay or restore; intentional reintroduction requires a separate, explicit, authorized decision (SCR-012). To enforce this, later versions of an excluded origin, excluded sessions, and incoming content matching keyed content or segment fingerprints are not stored; MVP 1 has no reintroduction path. Detection of paraphrased or transformed information is not guaranteed, and the Forget preview says so (SCR-017).
- **BR-021** A Share needs its own confirmation on P14 and the authority in BR-041, re-checked at confirm against the previewed revision. It makes a sanitized copy with no live link.
- **BR-022** Retraction ≠ deletion. The belief becomes Retracted and dependents are recomputed from surviving eligible evidence. Quarantined claims are never promoted, and the pre-retraction view is kept.
- **BR-023** Historical views are read-only.
- **BR-024** Sessions and evidence are never edited in place.
- **BR-025** Organization groups knowledge but never invents it. Unclear items go to Unclassified. Pinned groups stay.
- **BR-026** No platform LLM and no cloud-side embedding inference: E-BRAIN does not host or fund LLM or embedding inference. Backend requests to external providers using the user's own BYOK credentials are permitted (SCR-011). No reuse of agent tokens. No silent model switch. The execution order of every dispatched job is fixed and recorded: BYOK, then BYOI, then PENDING (SCR-008; in-session proposals: BR-047).
- **BR-027** Data-changing actions from Find, Inspector or links need user confirmation. Agent writes need capture consent.
- **BR-028** Refresh, retry, back and reopen never repeat a write.
- **BR-029** A credential is bound to one user and an explicit scope.
- **BR-030** Records are append-only. **Only an authorized Forget or retention deletion removes content**; it leaves a content-free stub and triggers FR-028.
- **BR-031** Commit gate: weak, unverified, ambiguous or disputed claims cannot become Accepted on their own. Content flagged as injection is blocked before extraction: it reaches no inference step and yields no assertion; it is kept as flagged data with a content-free audit record (SCR-019).
- **BR-032** Temporal semantics are as in B0. Late or out-of-order data never changes past known-time answers. Repeated values stay as separate intervals. Overrides expire automatically. Imported records keep their original valid time, original known time and provenance as **imported history**: read-only, labelled as reported by the bundle and not verified here. **Local known time** is the local import; local known-time answers never show imported knowledge earlier than that (SCR-019).
- **BR-033** Retention: delete at 9 Jan 2027 08:00 IST, including pilot managed-auth accounts. **Target** ≤ 7-day backup retention after deletion, **subject to verification** (no unsupported guarantee is promised). Every restore re-applies permanent forget exclusions and deletions before serving (BR-044).
- **BR-034** Connected ≠ active ≠ done. Only an eligible execution source owned by the submitter runs a job. COMPLETED only after a validated commit.
- **BR-035** Destructive verification runs only on isolated synthetic data (Demo Org or fixtures).
- **BR-036** Demo and regression data are synthetic, labelled and go through the real pipeline. Recorded extraction is never proof of a live integration.
- **BR-037** A new project gives its creator an explicit Read+Write grant in the same transaction. An Owner or Admin manages a project's grants only while holding Read+Write on it. An Admin manager may grant a verified Owner access, or raise it, but never reduce or revoke an Owner's grant (SCR-015). Projects are listed only to grant holders on every surface, Owners and Admins included; there is no self-grant path to an ungranted project (SCR-013).
- **BR-038** A project keeps ≥ 1 manager (an Org Owner or Admin with Read+Write on it). A **grant change** that would remove the last manager is rejected until an authorized transfer is made; the rejection names no project and gives no count (SCR-013). **Explicit exception (SCR-015, SCR-020):** a membership removal or role demotion, including a self-removal or self-demotion that BR-003 permits (BR-004 still protects the last Owner), is never rejected for this reason; a project it leaves without a manager is Sealed (BR-040). Manager privileges are never transferred silently.
- **BR-039** An Owner may remove any member; an Admin may remove Members only (subject to BR-004). Removal ends the user's grants and revokes their agent connections in that Organization at once; their Personal workspace and other Organizations are unaffected (SCR-013). The result is the same whatever projects the removed person managed (SCR-015). Every removal, demotion and resulting sealing is written to the immutable audit record (SCR-020).
- **BR-040 Sealed project and recovery (SCR-015, SCR-020).** A membership removal or demotion, including one's own, that leaves an Org project without a manager Seals it. While Sealed, normal project operations are blocked: reading, Ask, evidence, writing, capture, import, inference, retraction, export, share and grant changes; links are Unavailable; connections bound to it are revoked and capture consent is off; pending jobs wait unclaimed. **Forget is not blocked** (BR-051). Only existing grant holders see it, marked Sealed. No grant or manager privilege is created or transferred automatically, and the project stays Sealed, even if someone later becomes eligible, until an eligible person **explicitly accepts recovery**:
  - **Route A, promotion:** a current member who already holds Read+Write on it is made Owner or Admin by an Owner, then accepts recovery. Their content access does not change.
  - **Route B, recovery designee:** an Owner or Admin holding a grant on it, flagged by a manager before the sealing and having explicitly accepted that designation, accepts recovery. If that grant is Read, it becomes Read+Write only when the manager's designation explicitly authorized that change **and** the designee separately accepts it while recovering; without both, recovery is refused. Nothing else is granted.
  - A designation by itself gives no access or authority. Recovery never creates a grant, never opens a project the person held no grant on, revives no connection and turns on no capture. Every designation, acceptance, decline, promotion, recovery attempt and recovery is audited. With neither route the project stays Sealed until retention deletion. There is no Owner self-grant.
  - Designation acceptance and decline are bound to the existing grant version shown to its holder; stale decisions are rejected atomically. A changed authorization needs a fresh acceptance of its new version (SCR-022, EX-63).
- **BR-041 Share authority (SCR-018).** Checked at preview and again at confirm, with a sanitized preview and explicit confirmation on P14:
  - Personal → Organization project: the Personal owner, holding Read+Write on the destination.
  - Organization project → Organization project (same or another Organization): an Owner or Admin of the source Organization holding Read+Write on both projects.
  - Every other direction, including Organization → Personal, is not permitted in MVP 1.
  - A Sealed project is neither source nor destination. Share never bypasses export limits, Forget exclusions or tenant isolation.
  - Bundles import only into the same workspace kind they came from. A cross-kind or undeclared bundle is explicitly rejected before preview with a safe reason; nothing is stored and the refusal is audited. No Personal → Personal sharing and no cross-kind import are intentional scope limitations (SCR-020).
  - **Bundles are untrusted (SCR-021).** The declared kind can only cause a rejection; it never authorizes anything. Declared sources, authors, trust, clocks and independence are claims: they are shown as unverified, never establish provenance or historical authenticity, and never add corroboration, since all records of one import share one local root. An unknown format or version, a missing declaration, a failed schema, size or reference check, or a claim without its quoted evidence rejects the whole bundle. Authority to import comes only from Read+Write on the destination.
- **BR-042 Outbound provider requests (SCR-018).** A custom provider endpoint must be an HTTPS URL on port 443 with a DNS host name and no credentials, query or fragment. Every resolved address must be publicly routable: loopback, private, link-local, unique-local, shared, multicast, reserved and internal-infrastructure destinations are refused. The connection uses the validated address, with TLS verified against the host name, so DNS rebinding cannot redirect it. Redirects are disabled. A key is sent only to the endpoint it was approved for; changing the endpoint needs the key again and a new probe. Timeouts and response sizes are bounded, and raw provider response bodies never appear in errors or logs. Until these protections are demonstrated on the deployed stack, the generic adapter accepts only operator allow-listed endpoints.
- **BR-043 Snapshot visibility (SCR-017).** A snapshot opens only for a viewer granted its project. Its stored question, summary and missing-evidence descriptions are shown only while the viewer may read all contributing content. Otherwise they are withheld, hidden items are omitted and one generic Unavailable notice is shown, with no count, role, position or total of hidden items.
- **BR-044 Restore fails closed (SCR-017).** Before restored data is served: forgets and access reductions made after the backup point are re-applied from trustworthy surviving records; every restored agent credential is revoked; every restored BYOK key is invalidated; pending device authorizations and web sessions are discarded; restored pending invitations are cancelled. If current authorization or deletion state cannot be established safely, restored data stays unavailable.
- **BR-045 Notice and acknowledgment (SCR-019).** The current retention notice version is shown and acknowledged on P01 before application data is first provisioned, in `ebrain login`, when approving a device code or enabling capture on P08, and in agent onboarding before capture. Signing in creates necessary managed-auth metadata, which the notice discloses. A new version must be acknowledged before further capture.
- **BR-046 Pilot shutdown (SCR-019, SCR-020).** At 26 Dec 2026 08:00 IST: new pilot accounts (including new sign-ups at the auth provider), Organizations, projects, agent connections and member invitations or acceptances are disabled; every agent connection credential is revoked, pending device authorizations are discarded and pending invitations are cancelled; stored BYOK keys are purged, session-only keys are invalidated and no new key is accepted; capture consent turns off; new capture, ingestion (add, upload, import, sync, share, organization review) and processing (inference dispatch and claim, BYOK, embeddings) stop, and pending inference jobs end `FAILED` (`PILOT_ENDED`). Until deletion, these continue: authorized website viewing and export; Forget; source retraction; deletion and retention obligations; and the privacy and compliance operations they need (deterministic re-evaluation and purge jobs, access reductions, grants on existing projects among existing members, sealed-project recovery, audit, ledger mirroring and restore safety). Website export, viewing and Forget stay available to those authorized; CLI export ends with the revoked credentials. Pilot data and pilot managed-auth accounts are deleted at 9 Jan 2027 08:00 IST. The lifecycle of each kind of data is in `03-data-model.md` §11.
- **BR-047 Capture paths and independence (SCR-019).** An in-session proposal (D-17) uses the user's own agent under that connection's capture consent, is recorded as BYOI (agent-initiated) and passes the same validation and commit gate; it is not routed through the dispatch order. All checkpoints, transcripts, resumed uploads, re-imports and echoes of one session share one independence root. Separately obtained, verified evidence with its own origin, ingested through its own authorized path, keeps its own root.
- **BR-048 Reprocessing (SCR-019).** After `FAILED` with `ATTEMPTS_EXHAUSTED`, `CAP_EXCEEDED`, `PROVIDER_ERROR` or `VALIDATION_REJECTED`, the original submitter, currently holding Read+Write, may explicitly request reprocessing. It creates a new linked job over the same evidence, follows BYOK → BYOI → PENDING, is idempotent and is bounded per input. Forgotten, retracted, injection-blocked, revoked or Sealed inputs are never eligible, and nothing is reprocessed after pilot end.
- **BR-049 Replay authority (SCR-019).** A user-level replay preview or commit exists only for an authorized change in a project (retraction: BR-003), with the same authority and the expected revision, and returns only what the caller may read. Rebuilding a workspace's derived data is a maintenance operation with content-free receipts.
- **BR-050 Invitations without account discovery (SCR-020).** An Owner invites with any role, an Admin Members only, by GitHub login or email. The response, the pending list and the processing are the same whether the identifier has an account, has none, is unverified, already belongs to a member or has declined: the invite path performs no account lookup. No email is sent and no account or placeholder is created. Exact matching happens internally, only when a signed-in, bootstrapped user lists invitations addressed to their own verified identifiers, as returned by the auth server for that user's own token (SCR-023). Membership starts only on the invitee's explicit acceptance, which tells the inviting Organization who accepted; the invitee is told so first. An invitation shows its addressee the Organization name, the role and the sender's display name: a disclosure the inviter chooses to make. A decline is not visible to the inviter, and further invitations from that Organization are not shown to the invitee until the declined one expires. A repeated invitation with the same role returns the same pending record with a new acceptance code, and the earlier code stops working. Invitations expire and are cancelled when the sender loses the authority to send them. A removal voids invitations then pending for that person, without changing what inviters see; sending the invitation again afterwards is a new offer. Invitations are rate limited and capped. Acceptance verifies control of the identifier: a sign-in recent enough for the purpose whose provider-verified identity, the one used at that sign-in, matches, and a one-time acceptance code that only the inviter receives and passes on. A GitHub username is a changeable label, not an identity: membership binds to the account, and a username or mailbox that changed hands cannot accept without the code. Joining never grants project access. Invitation metadata is minimal (keyed hash and masked hint of the identifier, hashed code, role, sender, state, times), reachable only through the invitation operations, cleared after closure and deleted at retention.
- **BR-051 Forget requests and completion (SCR-017, SCR-020).** Sealing never blocks Forget. An authorized Forget (BR-003) on a Sealed project is accepted, blocks the affected content atomically and runs through the durable purge workflow; its preview shows identifiers, kinds, dates and counts for the chosen target, never record content, and nothing else about the project opens. A grant holder of a Sealed project without Forget authority may lodge a request: it is recorded durably, stays pending, deletes nothing, and is shown to the project's managers, to a person holding Forget authority once there is one, and, without any project detail, to Organization Owners for approval (BR-052). Any Forget stays pending while something it needs is unavailable. It is reported complete only when deletion evidence exists: the purge is done, a verification pass finds no content for any ledger record, and the external ledger mirror is confirmed. Completion does not claim that backup copies are already gone (BR-033). Retention deletion of a still-pending request is not reported as a completed Forget.
- **BR-052 Deletion authority for Sealed projects (SCR-021).**
  - **Verified lodged request:** a signed-in current grant holder names specific sources, sessions or evidence items of that project (their own submissions, listed to them as identifiers, kinds and dates, or identifiers they already hold). The server confirms the grant and that every record belongs to that project, and stores the exact target with a revision. Any other identifier is refused like an unknown one.
  - **Owner approval without access:** any current Owner of the Organization may approve it without a grant. This authorizes deletion only. The Owner sees an opaque reference, the lodging time and the revision: no project name, content, evidence, people, counts or other metadata, and cannot search, browse or supply identifiers. Approval is an explicit irreversible confirmation of that reference at that revision. If the target or revision changed, or the requester neither holds a grant nor authored or submitted every targeted record, nothing happens.
  - **Compliance fallback:** only when a Sealed project has no grant holder. The requester confirms from a signed-in session of the account that authored or submitted the records; a restricted, audited maintenance process runs the request. The system alone selects the target: records that account authored or submitted in such projects of the named Organization. The operator chooses nothing, reads and browses no content, and sees a reference and a state.
  - **Execution:** valid authorization blocks the affected content at once and runs the purge through a narrowly privileged, audited maintenance path; completion follows BR-051.
  - **Unresolved:** if authority cannot be established, nothing is deleted, no success is reported and retention applies.
  - **Limitations:** approval is blind; a requester must be able to name the records; the fallback cannot reach mentions in records the requester neither authored nor submitted, or serve people without an account.

## B4. Assumptions
**Confirmed:**
- A-002 (D-05).
- A-004 (D-07; unverified until measured).
- A-007 (ADR-001).
- A-011 (D-10 → FR-051).
- A-001 is **closed** by D-11: a Google fallback covers users without GitHub.

**Unverified, pending spikes:** A-003 (SPIKE-5), A-005 and A-006 (SPIKE-1), A-008 (SPIKE-3).

**Confirmed by the owner at the Stage 1.2 kickoff (3 Dec 2026):**

| ID | Decision |
|---|---|
| A-009 | Pilot targets: 50 registered users, 15 concurrent users, ≤ 5,000 claims per workspace. These are **unverified** until measured (SPIKE-5). |
| A-010 | Content is English only. Timestamps are stored in UTC; IST is the default display (D-15). |
| A-012 | Unsaved drafts are not restored in MVP. |
| A-013 | Git metadata comes from a local Git repository only. GitHub API import is out of scope. GitHub OAuth sign-in stays. |
| A-014 | One account can hold several agent connections. Each has its own scoped, independently revocable credential. |
| A-015 | CLI targets are Windows 11, macOS and Linux with Python 3.12, subject to compatibility verification. |

No assumptions remain open.

## B5. Out of scope and deferred
- **Out of scope:**
  - Billing; Kubernetes, microservices and multi-region.
  - Live agents beyond the four.
  - Automatic watching of web chats.
  - Source-code ingestion; unconsented ingestion; automatic expansion of import scope.
  - A functional 2D map.
  - A platform LLM key.
  - SSO, SAML and SCIM; email invites.
  - Mobile apps.
  - "Pick winner"; cancelling or retrying a pending or running job. (Page/API request Retry per FR-040 is in scope and never repeats a write; SCR-011. Explicit reprocessing after an eligible terminal failure is in scope, BR-048.)
  - Intentional scope limitations (D-46): sharing between Personal projects; importing a bundle into the other workspace kind.
  - Signing or authenticating bundles (D-50). Deletion of third-party mentions through the compliance fallback (BR-052).
  - Share from an Organization to Personal (BR-041). Reintroducing forgotten content (BR-020).
  - Recall of exported copies and forensic deletion guarantees.
  - Per-record audiences (FB S5 uses a restricted project).
  - A replay admin UI.
  - Load guarantees beyond 15 users.
- **Deferred by owner (SCR-007):** W-2 counterfactual trust simulation, until after 5 Dec.
- **Non-gating:** the LLM baseline comparison, run if time permits.

## B6. Decision log (2–3 Dec 2026)
| ID | Decision |
|---|---|
| D-01 | RG-1…8 approved. Both continuity directions are tested. Destructive tests on isolated data. |
| D-02 / D-11 | GitHub OAuth primary; Google OAuth (managed auth) verified fallback. Verification is never disabled. |
| D-03 / D-12 | Roles and explicit grants. Retraction and Org export Owner/Admin. Org Forget Owner + project grant. Personal Forget by its owner. |
| D-04 | Automatic processing and validated commit after capture consent. Uncertain or disputed never Accepted. Share confirmed separately. |
| D-05 | Session-only BYOK (Anthropic, OpenAI). Agent first. No platform key. *Superseded 3 Dec 2026 by D-23/D-25/D-26 (SCR-008); "No platform key" stands.* |
| D-06 / D-14 | Docs, Git metadata and transcripts. 5 MB / 500 files. ≤ 20 MB batches with manifest, consent, progress and idempotency. |
| D-07 | Targets approved, unverified until measured. |
| D-08 / D-13 / D-16 | Pilot ends 26 Dec 2026 08:00 IST; deletion 9 Jan 2027 08:00 IST. Target ≤ 7-day backup retention, subject to verification. |
| D-09 | H/M/L/Unknown. Rules finalized in the memory-engine slice spec. Fixtures are regression only. |
| D-10 | Synthetic Demo Org through the real pipeline. |
| D-15 | A date-only query = 00:00 in the displayed timezone. UTC internally. Fixtures keep UTC. |
| SCR-007 | Replay, retraction, restoration, forget, restart and determinism are mandatory MVP 1 (FR-052, CI harness, no UI). P09 rewind stays MVP 2. W-2 deferred. Baseline non-gating. |

**Stage 1.2 owner decisions (3 Dec 2026):**

| ID | Decision |
|---|---|
| D-17 | Capture: the agent skill submits extraction proposals in-session at checkpoints. The session-end hook uploads the transcript and creates a job for a later eligible source (FR-049). |
| D-18 | Only the **submitter's own** eligible sources may claim the submitter's inference jobs (FR-018). |
| D-19 | Both agent transports call the same services. The local stdio bridge is built first; remote HTTPS MCP is promoted only if SPIKE-1 passes. |
| D-20 | CLI login: a device code approved on P08 with a scope choice, producing a per-connection credential (FR-006). |
| D-21 | One authoritative ordered event sequence per workspace. |
| D-22 | Claim projections update in the same transaction as the event. Transitive re-evaluation and organization run as durable deterministic jobs. |
| D-23 | **Adaptive Intelligence Execution**: BYOK (primary when configured), then BYOI (default), then PENDING. Execution source recorded. SCR-008. |
| D-24 | Groups are deterministic from stored records. Optional agent-proposed labels are validated. Neutral names when no runtime is available; unclear items go to Unclassified (FR-029). |
| D-25 | BYOK keys: Supabase Vault encryption, write-only, rotate or delete at any time, purged at retention. Session-only stays an option. *Amended by D-49: purged or invalidated at pilot shutdown.* |
| D-26 | Provider-neutral adapter with a capability probe. MVP adapters: Anthropic, OpenAI and generic OpenAI-compatible. |
| D-27 | User-owned embedding compute: an FTS baseline plus pgvector. Embeddings come only from the local CLI or the user's API; no cloud embedding inference. SCR-009. |
| D-28 | The BYOK worker runs inside the Render API process. A submission wakes it; a startup recovery sweep runs on wake. |
| D-29 | Local embedding runtime: fastembed + all-MiniLM-L6-v2 (384-d, CPU), an optional CLI extra, pinned per workspace. |
| D-30 | Gated: executor, BYOI, Vault BYOK with 3 adapters, execution-source provenance, FTS retrieval. **Non-gating:** local embeddings + pgvector (FR-053). |
| D-31 | A mandatory authorization and scoped data-access layer, plus PostgreSQL RLS as defense in depth. Client-supplied tenant or project IDs are never trusted. |
| D-32 | A content-free forget/deletion ledger, mirrored outside the backups. Every restore re-applies it before serving. |

**Stage 1.5 owner decisions (3 Dec 2026, API contract):**

| ID | Decision |
|---|---|
| D-33 | Creator Read+Write grant on project creation; grant management needs Read+Write on the project; granted-only project visibility on every surface; no self-grant bypass; last-project-manager protection with transfer first (BR-037, BR-038; SCR-013). |
| D-34 | Member removal: Owner removes anyone, Admin removes Members only; removal ends that Organization's grants and connections only (BR-039; SCR-013). |
| D-35 | A persistent idempotency record for creation operations, scoped by principal, operation and scope, with a request fingerprint, written atomically, replayed under current authorization, retention bounded (SCR-014). |
| D-36 | Slice scope: S01 identity and tenancy; S02 agent connections (device authorization, scoped credentials, capture consent, verification, revocation). Names ≤ 100 characters, connection labels ≤ 80. Other provisional contract values are finalized in their slice specs (SCR-013). |

**Stage 1.6 owner decisions (3 Dec 2026, audit corrections):**

| ID | Decision |
|---|---|
| D-37 | Membership removal or demotion is never blocked by hidden-project management; access ends at once; a project without a manager is Sealed with explicit recovery only; an Admin manager may grant a verified Owner (SCR-015). |
| D-38 | Operation-to-execution-context matrix with narrow audited privileged paths and no RLS bypass; missing storage for summaries, reviews, submission metadata, retraction reasons and contract fields; narrow identifier lookup; pilot auth accounts in retention (SCR-016). |
| D-39 | Layered keyed Forget exclusions; atomic block and durable purge; preview revalidation; snapshot visibility; completion only after ledger mirror; fail-closed restore; stable identity seeds (SCR-017). Feasibility stays with SPIKE-5. |
| D-40 | Explicit Share authority; no Organization → Personal share in MVP; mandatory outbound endpoint protection for custom BYOK endpoints (SCR-018). |
| D-41 | Notice acknowledgment on all onboarding surfaces; credential and consent lifecycle; device inspection; in-session proposals vs dispatched jobs; reprocessing; transitive Needs review; injection block before extraction; import clocks; pilot-end behaviour (SCR-019). |

**Stage 1.6 review decisions (3 Dec 2026, SCR-020):**

| ID | Decision |
|---|---|
| D-42 | Removal and demotion, self included, never fail for manager reasons; seal; immutable audit; documented recovery; no silent privilege transfer. |
| D-43 | Sealing never blocks Forget; authorized durable workflow; pending while dependencies are missing; no completion without deletion evidence. One open contradiction (SCR-020). |
| D-44 | Recovery designee on an existing eligible grant, with explicit acceptance, no automatic content access, full audit; promotion of a Read+Write member is the other route. |
| D-45 | Controlled pilot shutdown: provisioning, capture and processing disabled, connection credentials revoked; Forget, retraction, deletion, retention, privacy and compliance continue. |
| D-46 | No Personal → Personal sharing; same-kind bundle import only, cross-kind explicitly rejected; intentional scope limitations. |
| D-47 | No account discovery: generic invitation responses, rate limits and abuse protection, internal exact matching. |

**Stage 1.6 final decisions (3 Dec 2026, SCR-021):**

| ID | Decision |
|---|---|
| D-48 | Blind Owner approval of verified lodged Forget requests on Sealed projects; restricted compliance fallback when no grant holder remains; limitations recorded (BR-052). |
| D-49 | Invitations stop at shutdown; grant management among existing members continues; recovery write access needs authorization at designation and acceptance at recovery; self-demotion follows BR-003 and BR-004; lodged requests approved; BYOK credentials purged at shutdown; website export, viewing and Forget preserved. |
| D-50 | Invitation acceptance verifies control of the identifier; bundles are untrusted and unverifiable import paths are rejected; no new signing infrastructure. |

**Stage 1.6 close-out decision (3 Dec 2026, SCR-022):**

| ID | Decision |
|---|---|
| D-51 | Final owner approval of SCR-022 Option A explicitly supersedes the earlier strict-zero-disclosure selection. BR-017/019 permit only generic Needs review / Reevaluation pending for already-authorized memory, identical for visible/hidden triggers, with accepted narrow indirect status-transition timing inference; restricted metadata and triggering-event timestamps remain prohibited, and stale dependents are never Accepted current truth. R2-02…R2-05 corrections and consolidation are also authorized. All 30 findings are resolved in specification; the foundation gate is PASS within the targeted scope. [Foundation audit](foundation-audit.md) is the sole active audit record; complete originals remain in Git history. |

**Stage 2 decisions (3 Dec 2026, SCR-023, from SPIKE-2):**

| ID | Decision |
|---|---|
| D-52 | Verified identity information comes from the auth server using the authenticated user's own token. No privilege on the auth schema is introduced. Replaces the privileged identity read of SCR-016/020. |
| D-53 | Sign-in uses PKCE with browser-bound, single-use authorization state and verifier. A callback copied to another browser establishes no session. |
| D-54 | A verified JWT signature does not show an active session; session liveness is confirmed separately. |
| D-55 | Application access is denied to any account carrying an unverified identity. Recovery is secure, audited and never deletes legitimate user data automatically. Provider-side protection of the confirmation message is tested as an additional measure if supported. |
| D-56 | Banned or deleted accounts retain no usable agent connection, not relying on manual operator action alone; fail closed when required account state cannot be verified. The mechanism is under test (D-57, SCR-023 Q3). |
| D-57 | A narrowly scoped database trigger for account-state synchronization and automatic credential revocation is approved for testing, not yet accepted. No broad auth-schema privilege for the runtime backend; unverifiable state denies. |

**Deadline MVP decisions (3 Dec 2026, SCR-024):** D-58 scope (MUST list incl. minimal 3D Mesh, stretch P1…P4, Coming Soon previews) · D-59 GitHub-only, exactly one verified GitHub identity · D-60 one Personal workspace per user · D-61 agent-driven extraction, structured web form, synchronous processing · D-62 CLI's own Supabase session replaces device code · D-63 local stdio MCP · D-64 single Render service · D-65 private GitHub repository and pushes · D-66 synthetic-only demo fallback · D-67 SCR-023 triggers not built. Full text in SCR-024.

**Memory Mesh V2 decisions (4 Dec 2026, [SCR-025](scr/SCR-025-memory-mesh-v2.md)):** D-68 Mesh-only freeze 22:00 · D-69 Mesh V2 scope · D-70 Shared centre · D-71 genuine data and labelled synthetic dataset · D-72 renderer subject to prototype approval · D-73 order of work · D-74 local-first as future direction.

## B7. Release gates (approved)
All must pass in production by 5 Dec 08:00 IST with real evidence. Destructive steps run on isolated data.
1. RG-1: CI deploy to production; rollback rehearsed; INR 0 spent.
2. RG-2: two real users; isolation and revocation (incl. E3-6) pass with zero leaks.
3. RG-3: clean-machine install, login, attach, preview/consent import, and re-sync with no duplicates.
4. RG-4: real **Claude Code → Codex and Codex → Claude Code** round trips, with no E-BRAIN key.
5. RG-5: Claude Web and ChatGPT Web connector or fallback round trip; the limitation is shown.
6. RG-6: Demo Org conflict demo: history, Disputed, coexist, re-evaluated dependent, Valid/Known.
7. RG-7: agent evidence opens the P09 Evidence View; a forwarded link is denied to a non-member.
8. RG-8: every gated FR AC passes (incl. the FR-052 harness over E1–E3, FB, W-1 and W-3); the 15-user load passes. FR-053 is non-gating (D-30); its result is recorded but does not block release.

## B8. Technical spikes (Stage 2 — all pending, none executed)
| Spike | Question | Success criteria | Fallback |
|---|---|---|---|
| SPIKE-1 | Can Claude Code and Codex call E-BRAIN over authenticated HTTPS MCP, and are web connectors available? | Real round trips in both directions; expiry and revoke work; connector eligibility recorded per plan | Local stdio bridge with scoped credentials; web context pack + transcript import |
| SPIKE-2 | Do GitHub and Google OAuth work in the Streamlit web app, with the same identity on the CLI and MCP? | Both providers sign in; the CLI login maps to the same user; tokens are verified and sessions confirmed live; signed-out, revoked, disabled and invalid credentials are refused; the auth server returns a signed-in user's own verified GitHub login and email for their own token to match invitations, with no database privilege on the auth schema; a callback copied to another browser establishes no session; account linking and unverified identities behave as FR-001 requires (SCR-023); new sign-ups can be disabled at pilot shutdown, and a fresh sign-in yields the user's current provider identity (SCR-020, SCR-021, SCR-023); all shown hosted with the real providers | Google-only if the GitHub flow fails (D-11); no unverified path |
| SPIKE-3 | Can the submitter's active agent claim and complete a job with no platform key, and can a Vault-stored BYOK key run jobs with every agent offline? | Extraction commits; one winner per claim race; lease return; no-runtime state; another user cannot claim; Vault works on the free plan; the capability probe works for all 3 adapters; execution source recorded; latency recorded; the outbound endpoint protections of BR-042 are demonstrated; stored keys can be purged and session keys invalidated at shutdown | BYOK path; session-only key if Vault is unavailable (owner decision); generic adapter limited to allow-listed endpoints (BR-042); honest PENDING state |
| SPIKE-4 | Can the 3D component handle click, zoom and evidence deep links on an authorized payload? | Interactions and deep link work with ≥ 5,000 records summarized | Simplified 3D cluster view with the same controls (owner approval needed) |
| SPIKE-5 | Does the free stack deploy, roll back, carry 15 users and back up/restore? Where does the mirrored forget ledger live? | All five verified with evidence; a restore drill re-applies the ledger and access reductions, revokes credentials and keys, and shows how current state is established (BR-044); forced RLS and privileged functions, including the maintenance deletion path, work under the pooler; pilot auth accounts can be deleted | Document limits; restored data stays unavailable if state cannot be established; any paid option needs owner approval |
| SPIKE-6 | Does fastembed + all-MiniLM-L6-v2 install and run on Windows 11, macOS and Linux with Python 3.12, and is pgvector available on Supabase Free? | Install size, RAM, CPU and batch time recorded; vectors match the workspace profile; hybrid Ask within scope | FTS-only retrieval (FR-031); FR-053 is non-gating |

## B9. Traceability and risks
- **Mandatory coverage:**
  - Install and adoption: FR-006–009.
  - Agents and continuity: FR-011–016.
  - Web limits and fallback: FR-013–015.
  - Multi-user and isolation: FR-001–005, BR-001–006, BR-017/019, BR-037–041, BR-050, NFR-001, NFR-005 (EX-22…EX-32, EX-40, EX-43, EX-54, EX-60…EX-73). EX-66 specifies the owner's bounded reliability-status exception; runtime privacy tests remain unrun.
  - Capture and organization: FR-021, FR-022, FR-029, FR-049, FR-054, BR-045–048 (EX-42, EX-45, EX-46, EX-50, EX-52).
  - Conflict, time, provenance, confidence, self-healing, replay: FR-024–028, FR-052, BR-009–017, BR-022, BR-030–032, BR-049 (EX-33, EX-34, EX-38, EX-47…EX-49, EX-51).
  - Evidence: FR-032–034, FR-045, BR-043 (EX-37).
  - Forget, retention and restore: FR-038, FR-050, BR-020, BR-033, BR-044, BR-046, BR-051, BR-052 (EX-35, EX-36, EX-39, EX-52, EX-53, EX-55…EX-59).
  - Adaptive intelligence (BYOK/BYOI): FR-017–020, BR-026, BR-034, BR-042 (SCR-008).
  - Retrieval and embeddings: FR-031, FR-053 (SCR-009).
- **Pages:**
  - P01 FR-001 · P02 FR-002/003/004 · P03 FR-035 · P04 FR-031.
  - P05 FR-023 · P06 FR-024/054 · P07 FR-036 · P08 FR-037.
  - P10–12 FR-039 · P13 FR-004 · P14 FR-038 · P09 FR-041–048.
- **Original cases and EX-01…73:** full mapping in `acceptance-scenarios.md` §1 and §3.
- **Risks:**
  - About 3 days for 54 FRs. All are gated except FR-053. SCR-015…022 add work against the unchanged target of 5 Dec 08:00 IST. Foundation PASS is specification-only; it does not certify release readiness or any unrun spike.
  - The D-09 rules must be written first.
  - All 6 spikes are unverified.
  - SCR-008/009 add scope on 3 Dec. FR-053 is non-gating so that it cannot block release.
  - Free-tier backup capability is unknown.

  Slips are reported against RG-1…8. Nothing is dropped silently.
