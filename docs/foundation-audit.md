# MemoryMesh — canonical foundation audit

## 1. Executive summary and final foundation gate verdict

**Foundation gate: PASS in specification — all 30 findings resolved; zero Critical and zero Medium issues remain within the targeted scope.** The owner's explicit final approval of [SCR-022] Option A (D-51) supersedes the earlier strict-zero-disclosure selection. Only the generic reliability status/reason of an already-authorized memory and its narrow indirect transition-timing inference are permitted; restricted metadata and triggering-event timestamps remain prohibited. This is foundation readiness for Stage 2, not runtime security, feasibility or release certification.

E-BRAIN is the persistent, evidence-backed, conflict-aware memory product in the [brief][Brief]. The production target remains **5 Dec 2026, 08:00 IST**, on a zero-cost pilot. No application implementation or technical spike has started. Approved specifications describe required behavior; they do not prove that the free stack, integrations or security controls work.

| Checkpoint | Result |
|---|---|
| Round 1 at `6694d4b` | FAIL: 13 Critical + 12 Medium findings, F-01…F-25 |
| Round 2 at `2f53150632e60138e2ca77da44a58873e5c2fa14` | All 25 originals resolved in specification; FAIL on 2 newly discovered Critical + 3 Medium findings |
| Targeted historical verification | Complete original report confirmed all 25 resolutions; no missed unresolved original finding; all five Round 2 findings remained valid. This was not a third audit round |
| Final corrections through [SCR-022] | R2-01…R2-05 resolved in specification; final owner-approved Option A and EX-66 close the remaining privacy contradiction |

This is the **only active foundation audit document**. [PRD], [architecture][Architecture], [data model][DM], [UX] and [OpenAPI][API] remain authoritative for requirements, behavior and contracts. Later approved SCRs supersede explicitly replaced historical decisions. Evidence below names requirement IDs, data-model sections, operation IDs and acceptance scenarios; follow those references rather than treating this summary as a parallel specification. Complete original reports and the prior resolution matrix are recoverable from Git (§7).

## 2. Round 1 — all 25 findings

**All rows below are resolved in specification.** Associated runtime demonstrations remain unrun. The counts and original severities are preserved; fixes need not match the original auditor's illustrative recommendation when a later owner-approved SCR chose another safe behavior.

| ID | Severity | Concise original problem | Specification resolution | Associated SCR / decisions | Authoritative evidence |
|---|---|---|---|---|---|
| F-01 | Critical | Final Boss Payments and Platform-Restricted had no authorized manager | Synthetic Admin Nadia creates/manages both; original privacy assertions remain unchanged | [SCR-015]; D-37, D-47 | [Scenarios][AS] §2 and EX-22 |
| F-02 | Critical | A sole-manager Admin could become irremovable | Authorized removal/demotion proceeds, including permitted self-actions; managerless projects seal and connections revoke; recovery is explicit and audited | [SCR-015], [SCR-020], [SCR-021]; D-37, D-42, D-44, D-49 | [PRD] BR-038…040; [DM] §§3–4; [API] `removeMember`, `changeMemberRole`, `recoverSealedProject`; EX-27…29 |
| F-03 | Critical | An Admin manager could not grant an Owner, obstructing Forget and transfer | Admin managers may grant/raise Owner access, never lower/revoke it | [SCR-015]; D-37 | [PRD] BR-003/037; [API] `setProjectGrant`; EX-30 |
| F-04 | Critical | Last-manager rejection on membership actions disclosed hidden-project relationships | Membership removal/demotion never rejects for manager reasons and returns no hidden-project signal; last-manager rejection remains only for a manager's own grant change | [SCR-015], [SCR-020]; D-37, D-42 | [PRD] BR-019/038/039; [API] member and grant operations; EX-26/27 |
| F-05 | Critical | RLS contexts could not run pre-auth, hidden-project revocation, job sweep or cross-workspace Share; control policies missing | User, engine, maintenance and narrowly privileged contexts have an operation matrix and control policies; no client path or general RLS bypass | [SCR-016], [SCR-020], [SCR-021]; D-38, D-43, D-47, D-48 | [DM] §4; [ADR-003]; EX-31; SPIKE-2/5 pending |
| F-06 | Critical | Summaries and semantic reviews lacked authoritative storage and replay events | `inference_record` and inputs store accepted outputs/provenance; replay reads them, never re-infers; Forget removes them | [SCR-016]; D-38 | [DM] §§1, 5–6, 11; [PRD] FR-036/052; P07; EX-34 |
| F-07 | Critical | Pending submissions lost context/effective date/correction target; retraction text had no home | Immutable submission metadata is saved before processing; purgeable `retraction_note` is separate from safe event codes | [SCR-016]; D-38 | [DM] §§1, 5, 11; [PRD] FR-023/024/054; P05/P06; EX-33 |
| F-08 | Critical | Editing another line or embedding forgotten text in a longer transcript bypassed content-only exclusions | Keyed origin, session, content and segment exclusions cover all ingest paths and later source versions; no MVP reintroduction path | [SCR-012], [SCR-017]; D-39 | [PRD] BR-020; [DM] §§9, 11; P14; EX-35; transformation-detection limit in §4 |
| F-09 | Critical | Forget did not atomically block derived text; purge executor and preview revision checks missing | Confirm checks authority/revision and blocks all affected content atomically; durable PURGE retries until purge, verification and mirror evidence exist; Share confirms check both revisions | [SCR-017], [SCR-020], [SCR-021]; D-39, D-43, D-48 | [DM] §§7, 9, 11; [PRD] FR-038/BR-051; P14; EX-36/55…59 |
| F-10 | Critical | Snapshot questions/summaries and per-item Unavailable rows leaked hidden content/counts | Stored text requires access to every contributor; hidden items omitted with one generic Unavailable and no hidden count, role, position or total | [SCR-017]; D-39 | [PRD] BR-043; [DM] §9; [UX] C-09; P04/P09; EX-37 |
| F-11 | Critical | Undefined Share authority allowed bypassing Org export/Forget restrictions | Explicit role/access/direction rules, sanitized preview and separate confirmation; Org→Personal prohibited; same-kind bundle restrictions retained | [SCR-018], [SCR-020], [SCR-021]; D-40, D-46, D-50 | [PRD] BR-003/021/041; [DM] §9; P14; EX-40/62 |
| F-12 | Critical | Restore could revive revoked access/credentials/keys and unmirrored Forget | Completion requires mirror; restore invalidates credentials, keys, sessions, device codes and pending invitations, reapplies reductions/deletions and stays unavailable without completeness proof | [SCR-017], [SCR-020]; D-39, D-43, D-47 | [PRD] BR-044; [DM] §11; EX-39; SPIKE-5 pending |
| F-13 | Critical | Open sign-up plus unrestricted custom BYOK endpoints allowed SSRF | HTTPS/public-address checks, validated-address connection pinning, no redirects, endpoint-bound keys and bounded responses/time; generic adapter allow-listed until deployed tests demonstrate safety | [SCR-018], [SCR-021]; D-40, D-49 | [PRD] BR-042; [Architecture] §4; [DM] §8; P08; EX-41; SPIKE-3 pending |
| F-14 | Medium | A valid auth session did not prove P01 notice acknowledgment; CLI/agent notice unspecified | Explicit version acknowledgment gates application bootstrap, CLI authorization, device approval and capture; website/agent onboarding show the notice | [SCR-019]; D-41 | [PRD] BR-045; [API] `getRetentionNotice`, `bootstrapIdentity`, device/consent operations; P01/P08; EX-42 |
| F-15 | Medium | Grant loss merely suspended credentials; re-grant revived access/consent; Read downgrade kept consent | Grant loss permanently revokes scoped credentials; re-grant needs new authorization; Read downgrade disables consent and upgrade never re-enables it | [SCR-019], [SCR-020], [SCR-021]; D-41, D-45, D-49 | [PRD] BR-006; [DM] §8; [API] grant/consent operations; EX-43 |
| F-16 | Medium | Device approval hid requesting agent/label, enabling phishing | Signed-in rate-limited inspection shows untrusted agent/label/transport/time/scope and warns to approve only a user-started login | [SCR-019]; D-41 | [API] `inspectDeviceAuthorization`, `DeviceRequestInfo`; P08; EX-44 |
| F-17 | Medium | In-session proposals bypassed dispatch order; remaining extraction and session independence undefined | Agent-initiated proposals are the explicit exception; dispatched jobs remain BYOK→BYOI→Pending; final extraction covers uncovered/rejected segments; one session has one root | [SCR-019]; D-41 | [PRD] BR-047/FR-049; [DM] §§5, 7; [ADR-002]; EX-45 |
| F-18 | Medium | Deduplicated evidence could never be processed after terminal failure; over-cap outcome unclear | Original submitter with current write may request bounded new linked jobs for eligible failures; no duplicate evidence or live-job retry; over cap is safe failure | [SCR-019]; D-41 | [PRD] FR-019/BR-048; [DM] §7; P12; EX-46 |
| F-19 | Medium | Transitive dependents stayed Accepted until the worker ran | Commit marks the complete transitive closure Needs review atomically; reevaluation records outcomes and cycles terminate | [SCR-019]; D-41 | [PRD] BR-017/FR-028; [DM] §6; EX-47; related disclosure defect R2-01 resolved below with EX-66 |
| F-20 | Medium | Forgetting a founding event changed surviving claim/entity IDs during replay | Forgotten events retain content-free identity seeds and sequence/event identity | [SCR-017]; D-39 | [DM] §§6, 11; [PRD] FR-052; EX-38 |
| F-21 | Medium | Workspace name, device request metadata and safe connection failure reason absent | Required control fields added to model and contract | [SCR-016]; D-38 | [DM] §1; [API] `Workspace`, `DeviceRequestInfo`, `Connection.failure_reason` |
| F-22 | Medium | Member removal lacked P13 control/acceptance; Revoke ambiguous | Separate Remove member and Revoke project access controls; creation, roles, removal and Owner/manager safeguards have scenarios | [SCR-015], [SCR-020]; D-37, D-42, D-47 | [PRD] FR-004; [UX] P13; [P13]; EX-23…30 |
| F-23 | Medium | Injection-flagged items reached inference despite E2-7 | Screening runs before extraction, summary and review; flagged items yield no assertion; wholly blocked jobs fail safely | [SCR-019]; D-41 | [PRD] BR-031/NFR-014; [DM] §5; P09 labels; E2-7/EX-48 |
| F-24 | Medium | Import could not preserve original clocks/source separately from local commit time | Original clocks/provenance retained as unverified imported history; local known time is import, never backdated; imported history never drives resolution/confidence/replay | [SCR-019], [SCR-021]; D-41, D-50 | [PRD] BR-032; [DM] §5; P11; EX-49/62 |
| F-25 | Medium | Managed-auth deletion and identifier-matching access path unspecified | Pilot auth accounts included in retention; invitations replace account lookup, with privileged matching of only the caller's own verified identities | [SCR-016], [SCR-020], [SCR-021]; D-38, D-47, D-50 | [DM] §§4, 11; [API] invitation operations; EX-32/53/54/61; SPIKE-2/5 pending |

**Historical verification details.** The original F-04 leak concerned an Owner removing/demoting another Admin or Owner; it did not arise from grant edits or Member removal. Per-connection consent already satisfied per-project consent because each connection has exactly one project; withdrawing capture for a whole project means disabling every connection. F-14 also rejected the assumption that a Supabase session proved the website notice was seen. The complete report confirmed the same 25 resolutions and removed Round 2's initial source-availability caveat; it introduced no third audit or new finding.

**Five additional Round 1 coverage gaps, all addressed in specification:** FR-004 creation/role/removal and BR-004/037…039 safeguards → EX-23…30; P06 document/event ownership → FR-054 and EX-50; replay authority → BR-049 and EX-51; pilot-end-to-deletion behavior → BR-046 and EX-52. All 21 E1–E3 cases, Final Boss and its seven privacy assertions, W-1/W-3 and the replay contract remain mandatory. W-2 is explicitly deferred beyond 5 Dec; baseline comparison is non-gating. [Scenarios][AS] and [original cases][Cases] retain their full inputs/outcomes; this audit does not replace them.

## 3. Round 2 — five findings

| ID | Severity | Finding | Final disposition and resolution | Evidence |
|---|---|---|---|---|
| R2-01 | Critical | `Needs review / Unavailable` for a hidden triggering change can disclose a dependency or activity timing despite zero disclosure | **Resolved in specification by final owner decision D-51, [SCR-022] Option A.** Already-authorized memory has only generic Needs review / Reevaluation pending, identical for visible and hidden triggers. The owner accepts narrow indirect transition-timing inference; restricted metadata and triggering-event timestamps remain prohibited. Stale dependents are never Accepted current truth; all other privacy/isolation requirements remain | [PRD] NFR-001 and BR-017/019; [DM] §§4–6; [UX] §6; [ADR-003]; P04/P09/P11; EX-66 |
| R2-02 | Critical | EX-58 refused Admin/Member lodging that BR-051/052 and EX-56 allow | **Resolved in specification, [SCR-022].** Refusal applies to unauthorized approval/lodging; a current grant holder, including Admin/Member, may lodge valid targets. Lodging alone blocks/deletes nothing | [Scenarios][AS] EX-56/58; [PRD] BR-051/052 |
| R2-03 | Medium | An unversioned delayed designation decision could accept or clear a replacement designation | **Resolved in specification, [SCR-022].** Project returns the caller's grant version; acceptance/decline requires it, checks atomically under the workspace lock and rejects stale decisions without mutation. Recovery's separate write acceptance remains required | [API] `Project.caller_grant_version`, `DesignationResponseRequest.expected_version`, `respondToRecoveryDesignation`; [DM] §4; [P02]; EX-63 |
| R2-04 | Medium | First use required a project before reaching the documented creation UI | **Resolved in specification, [SCR-022].** P02 exposes existing Create Organization and authorized Create project actions without an active project; no silent default project. Personal owner/Org Owner/Admin receive only existing authority; Continue needs a granted unsealed project; provisioning stops at shutdown | [PRD] FR-002/004; [UX] §1/P02; [P02]; [P13]; EX-64 |
| R2-05 | Medium | `createOrganization` lacked the required 404 on creation replay after membership loss | **Resolved in specification, [SCR-022].** Contract declares NotFound; replay uses current membership, creates nothing and never restores access | [API] `createOrganization` 404; [PRD] FR-002; EX-65; [SCR-014] |

No fresh independent audit is claimed for these corrections. They are targeted close-out checks against the existing 30 findings. The earlier Option B choice temporarily left R2-01 open; the owner's subsequent explicit Option A approval supersedes it. The resolution rests on that bounded policy decision and reconciled specifications, not on a renamed reason or an unrun spike.

## 4. Final approved security and privacy exceptions

These are narrow approved rules and recorded limits, not general access bypasses. **Final D-51 approves only the reliability-status exception below and supersedes the earlier Option B hold.** Full authorities stay in [PRD] BR-003 and the cited SCRs.

| Rule / limitation | Approved boundary and decision references |
|---|---|
| Generic reliability status and narrow indirect timing | Only an already-authorized memory pending dependency reevaluation shows `Needs review` status and `Reevaluation pending` reason, identically for visible/hidden triggers. The owner accepts narrow indirect timing inference from the reliability-status transition. Never disclose restricted project names, IDs, records, counts, edges, evidence, explanations or diffs, or triggering-event timestamps; internal cause clocks/sequences are not exposed through status-version metadata. No hidden-specific Unavailable marker. Stale dependent knowledge is never Accepted current truth. All other privacy and tenant-isolation requirements remain. D-51, final [SCR-022] Option A; EX-66 |
| Membership action versus last-manager protection | Removal/demotion may seal a project instead of rejecting the action, including permitted self-actions. Last-Owner protection remains. No project information, grant or manager privilege is transferred to the actor; audit is immutable until retention. D-37/42, [SCR-015]/[SCR-020] |
| Admin-to-Owner grants and recovery | Admin managers may add/raise Owner access, never reduce/revoke it or clear its designation. A designation creates no access. Recovery uses an existing grant and explicit acceptance; Read→Write additionally needs the manager's prior authorization and a separate recovery acceptance, with version-bound designation decisions. No connection/consent revival. D-37/44/49/51, [SCR-015]/[SCR-020]/[SCR-021]/[SCR-022] |
| Blind Owner deletion approval | An Org Owner without a project grant may approve only a verified lodged request's exact target/revision, with explicit irreversible confirmation. Permitted disclosure is opaque request reference, lodging time and revision; no project name, content, evidence, people, counts, browsing or guessed identifiers. Requester entitlement is rechecked. Approval blocks immediately; completion needs purge, verification and mirror. D-43/48, [SCR-020]/[SCR-021] |
| Restricted compliance deletion | Only with no grant holder: a signed-in author/submitter confirms, the system selects their records in qualifying sealed projects of the named Org, and the operator sees only reference/state and chooses nothing. No general content access. It cannot remove mentions in others' records or serve people without an account; unestablished authority remains unresolved. D-48, [SCR-021] |
| Sealed-project privacy and deletion limits | Normal reads, retraction, export, sharing, grants and inference stay blocked. Forget remains available; its authorized preview exposes only chosen-target IDs/kinds/dates/counts, not content. Other grant holders may lodge requests. Blind approvers cannot judge target appropriateness; requesters must name records; absent approval/authority, content may remain until retention. Sealed content exports only after recovery. D-43/48/49, [SCR-020]/[SCR-021] |
| Snapshot unavailability | Stored question/summary/missing descriptions need all contributing access; otherwise hide those fields and hidden items, use one generic Unavailable, never hidden counts/roles/positions/totals. This separate snapshot rule grants no cause metadata through the reliability-status exception. D-39, [SCR-017], BR-043 |
| Invitations and necessary auth metadata | Invite creation reads no account table and gives no account signal. The inviter chooses to disclose Org name/role/sender to its addressee; acceptance explicitly discloses joining to the Org. Fresh matching provider identity plus the inviter-delivered one-time code are required; whoever gains both can accept. Membership binds to account ID and grants no project access. Necessary managed-auth metadata precedes notice acknowledgment; application data does not. D-41/47/50, [SCR-019]/[SCR-020]/[SCR-021] |
| Sharing, bundles and surviving copies | Personal→Org and authorized Org→Org copies only; no Org→Personal, Personal→Personal or cross-kind/undeclared bundle import. Sanitized Share needs separate confirmation and current authority/revisions. Independent destination copies and exported copies cannot be recalled by origin Forget outside the requester's authority. Relabelled external bundles cannot be detected; declarations grant no authorization/trust/authenticity, and one import has one unverified root. No signing infrastructure. D-39/40/46/50, [SCR-017]/[SCR-018]/[SCR-020]/[SCR-021] |
| Forget, restore and retention guarantees | Exclusions are keyed and restricted; arbitrary paraphrase/translation/transformation or forensic deletion is not guaranteed. Independent preexisting records outside the closure survive; authorized same-project matches may be added explicitly. Purge stays pending through unavailable dependencies; completion does not mean backups are gone. Restores stay unavailable if the mirror and surviving records cannot prove current deletion/access state. Backup residue target ≤7 days is unverified. D-32/39/43/48, [SCR-017]/[SCR-020]/[SCR-021]; [DM] §11 |

**Lifecycle and scope decisions retained:** pilot ends **26 Dec 2026 08:00 IST**; live data and pilot managed-auth accounts delete **9 Jan 2027 08:00 IST**, with a content-free retention receipt. External GitHub/Google accounts are untouched. At shutdown, provisioning/invitations/capture/ingestion/inference stop, connections revoke, device codes/invitations discard and provider keys purge/invalidate; authorized website viewing/export, retraction, Forget, required deterministic privacy work, access reductions/grant management among existing members and sealed recovery continue. CLI export ends with credentials; website export is retained and release-gated. See BR-033/045/046 and [DM] §11; D-41/45/49, [SCR-019]/[SCR-020]/[SCR-021].

**Other approved constraints:** dispatched inference is submitter-owned BYOK→BYOI→Pending; in-session proposals are the explicit validated exception, not extra independent evidence. No platform key, hosted model, reused subscription token or silent model switch. Over cap fails safely; only bounded eligible terminal reprocessing is allowed. Confidence production rules remain a memory-engine slice prerequisite; original numeric confidence fixtures are regression policy, not production thresholds. All gated FRs and both MVPs remain required; FR-053 embeddings are non-gating, W-2 is deferred, baseline comparison non-gating. D-09/17/18/23/30/41 and [SCR-007]/[SCR-008]/[SCR-009]/[SCR-019].

## 5. Validation results

**Historical Round 2 static validation:** 54 FRs, 17 NFRs, 52 BRs, 39 logical tables; 32 unique S01/S02 operations (23/9); 482 local OpenAPI reference occurrences; 60 component schemas checked against JSON Schema's metaschema; 271 request/response plus 2 parameter-example placements validated; no errors. All FRs had acceptance text, all 21 original case IDs and EX-01…62 were present. These were independently checked, not accepted from the prior agent's claims. Review covered the playbook and all 48 then-existing `docs/` files: core specs, OpenAPI, four ADRs, SCR-001…021, matrix, both scenario registers, 13 MVP 1 pages and MVP 2 P09.

**Close-out targeted static validation (3 Dec 2026):** the same 54/17/52 requirements, 39 logical tables and 32 operations remain; EX-63…66 bring additional scenarios to **66**. YAML parsed using an already-installed parser; **488 local reference occurrences**, **60 component schemas**, **273 request/response + 2 parameter-example placements** passed with no errors. Operation IDs, path parameters, traceability fields and Problem HTTP statuses matched. Five schema probes checked missing/invalid designation versions, valid accept/decline payloads, and a Project missing the caller's grant version. The designation conflict response and Organization-creation 404 were checked. Targeted R2-01 verification reconciled the final owner-approved status/reason, identical presentation, prohibited cause metadata/timestamps and non-Accepted stale state across the affected specifications and EX-66. These are artifact checks; no authorization/concurrency or runtime privacy behavior was executed.

**Consolidation completeness verified before standalone removal and rechecked for final close-out:** all 25 original IDs/severities and five Round 2 IDs/severities match the committed originals; all 30 are resolved in specification. All eight requested sections, the five untabled coverage gaps, D-37…D-51 decision/SCR references, material limits and six spike mappings are retained. Local document links and section anchors resolve; no active link points to a retired audit file. Archived report blobs match the original file bytes (see §7); all 22 SCRs and four ADRs remain. Only this canonical audit remains active. Staged line endings are normalized and `git diff --cached --check` passes.

**Not verified:** no application/runtime tests, CI implementation gates, integrations, credential behavior, SSRF enforcement, concurrency, replay, purge, restore, deletion, load, deployed costs or technical feasibility were executed or certified. Original regression worlds and EX scenarios are specification coverage, not passing tests. All six spikes are pending and do not invalidate the specification-only foundation PASS.

## 6. Remaining technical uncertainties — six pending spikes

The definitive success criteria and fallbacks remain in [PRD] B8 and the relevant ADRs. Every row is **PENDING / NOT RUN**.

| Spike | Unknowns and required evidence | Approved fallback / boundary |
|---|---|---|
| SPIKE-1 | Authenticated Claude Code/Codex round trips in both directions, expiry/revoke, MCP/OAuth discovery and client capability; web-connector eligibility per plan | Stdio bridge first; remote MCP only after proof. Web context pack plus explicit transcript import. Recorded extraction never proves a live integration |
| SPIKE-2 | GitHub/Google sign-in through Streamlit; same CLI/MCP identity; verified tokens; own current provider identity on fresh sign-in and privileged own-identity matching; disabling new auth sign-up | Verified Google-only fallback if GitHub fails; no unverified identity path. Forced-RLS/privileged-function behavior overlaps SPIKE-5 |
| SPIKE-3 | Submitter-only claim/complete, single-winner races, leases, no-runtime state; Vault on Free, three adapter probes, source provenance, latency, endpoint/SSRF enforcement, shutdown key purge/invalidation | Honest Pending; session-only BYOK fallback per [ADR-002]/B8. Generic adapter accepts only operator allow-listed endpoints until protections are demonstrated; fixed vendor adapters remain gated |
| SPIKE-4 | Authorized Page 09 3D payload and ≥5,000-record summarized interaction: click, zoom, evidence links, level/count/status rendering | Simplified 3D view needs explicit owner approval after evidence. No silent downgrade; Page 09 is an MVP 2 hard gate and 2D stays locked |
| SPIKE-5 | Free-stack deploy/rollback, staging constraints, cold starts, 15-user mixed load and latency; backup capability/residue, external mirror location/durability/completeness, restore drill; forced RLS/pooler/privileged functions; auth-account deletion and restricted maintenance deletion | Document limits; no paid substitution/upgrade without approval. Restore stays unavailable if current access/deletion state cannot be established. No free-tier guarantee is asserted |
| SPIKE-6 | Optional fastembed/MiniLM on Windows 11/macOS/Linux Python 3.12: install size, RAM/CPU/batch time; pgvector availability, profile compatibility, scoped hybrid ranking and vector deletion | FTS + aliases + scope/time/status filters remain the gated baseline. Missing vectors block nothing; FR-053 is non-gating |

R2-01's policy contradiction was resolved by the owner's explicit bounded decision, not assigned to a spike. Later implementation tests must verify EX-66; a technical experiment cannot authorize a broader disclosure exception.

## 7. Final repository and foundation status

- Repository: `memorymesh`; branch: `main`. Both independent audits checked their expected HEAD and clean working tree before/after. Round 2 base was `2f53150632e60138e2ca77da44a58873e5c2fa14`; the subsequently supplied Round 1 file was initially untracked, then preserved before removal.
- Archive commit: **`3044e8da4a15d31331ee48be65700a0078d8c05e`**. Round 1 original blob: `349acb774ed6c62b12bd2bde5305e00e76a47f68`; complete Round 2 plus historical verification blob: `5f0afc1075546a742041392b888492bf2938b6c8`. Blob identities and file bytes were verified before standalone removal. The prior resolution matrix is preserved at the Round 2 base commit.
- The Stage 1.6 close-out commit introducing this file contains [SCR-022], all five targeted corrections including final Option A, reference updates and standalone removals. Its identity is obtained with `git log -1 --format=%H -- docs/foundation-audit.md`; no self-referential commit hash is embedded here.
- Exactly one active foundation audit document: this file. All **22 SCRs and four ADRs** remain. The close-out branch `docs/stage-1.6-close-out` is retained and locally fast-forward merged into `main`. No implementation, spike, dependency addition, reset, branch deletion, history rewrite or push is part of this close-out.
- Foundation status: **25/25 original findings and 5/5 Round 2 findings resolved in specification; zero Critical or Medium issues remaining within the targeted scope; PASS.** The release target and RG-1…RG-8 are unchanged and unverified.

Retrieve full historical originals without recreating active audit files:

```powershell
git show '3044e8da4a15d31331ee48be65700a0078d8c05e:docs/foundation-audit-round-1 (1).md'
git show 3044e8da4a15d31331ee48be65700a0078d8c05e:docs/foundation-audit-round-2.md
git show 2f53150632e60138e2ca77da44a58873e5c2fa14:docs/stage-1.6-audit-resolution.md
```

## 8. Readiness for Stage 2

**Ready to enter Stage 2.** All 30 existing findings are resolved in specification and the foundation gate is PASS within the targeted scope. The final explicit Option A approval reconciles NFR-001/BR-017/019, engine/UI output and EX-66; it authorizes only the bounded reliability-status exception stated in §4. No broader exception or new architecture is implied.

Two independent audit rounds are complete; historical verification, corrections and consolidation do not constitute a third round. With the foundation gate passed, proceed through the [playbook]'s Stage 2: bounded throwaway work on `spike/*`, never merged, with Question / Result / Decision / Evidence / Date recorded in the appropriate ADR. Application feature work still waits for the required gates, walking skeleton and contract-first slice process. No Stage 2 work was executed here.

[Brief]: 00-brief.md
[PRD]: 01-prd.md
[Architecture]: 02-architecture.md
[DM]: 03-data-model.md
[UX]: 04-ux.md
[API]: contracts/openapi.yaml
[AS]: acceptance-scenarios.md
[Cases]: ebrain-original-edge-cases.md
[P02]: ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md
[P13]: ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md
[ADR-002]: adr/ADR-002-job-execution.md
[ADR-003]: adr/ADR-003-tenancy-and-permissions.md
[SCR-007]: scr/SCR-007-original-wildcard-scope.md
[SCR-008]: scr/SCR-008-adaptive-intelligence-execution.md
[SCR-009]: scr/SCR-009-user-owned-embeddings-hybrid-retrieval.md
[SCR-012]: scr/SCR-012-data-model-scope-and-forget-exclusions.md
[SCR-014]: scr/SCR-014-idempotency-record.md
[SCR-015]: scr/SCR-015-project-sealing-removal-and-owner-grants.md
[SCR-016]: scr/SCR-016-data-model-completeness-and-execution-contexts.md
[SCR-017]: scr/SCR-017-forget-snapshot-and-restore-safety.md
[SCR-018]: scr/SCR-018-share-authorization-and-outbound-endpoint-security.md
[SCR-019]: scr/SCR-019-onboarding-lifecycle-and-behaviour-clarifications.md
[SCR-020]: scr/SCR-020-stage-1.6-review-decisions.md
[SCR-021]: scr/SCR-021-final-owner-decisions-and-close-out.md
[SCR-022]: scr/SCR-022-foundation-close-out-and-audit-consolidation.md
[playbook]: ../saas_agentic_build-playbook/playbook.md
