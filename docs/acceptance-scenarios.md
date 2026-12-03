# E-BRAIN — Acceptance Scenarios (supporting register)

**Purpose:** detailed scenarios referenced by `docs/01-prd.md` ACs.
- Canonical inputs and expected outcomes for E1–E3, Final Boss (FB) and Wildcard (W) stay in `docs/ebrain-original-edge-cases.md`. They are not repeated here.
- This file holds:
  - the mapping of those cases to requirements,
  - the FB adaptation to the approved permission model,
  - the additional scenarios EX-01…73.

**Rules:**
- Fixtures are synthetic and use their specified UTC clocks.
- Assert actual decisions, intervals, provenance, access and graph state.
- A recorded extraction fixture never proves a live agent integration (BR-036).
- Destructive cases run only on isolated data (BR-035).
- The eventual e2e register (`tests/e2e/cases.yaml`, created in a later slice) records pass / fail / not-run per ID.

## 1. Original cases → requirements
| Case | Requirements (AC owner first) | Notes |
|---|---|---|
| E1-1 clean supersession | FR-025, FR-027, FR-052; BR-012, BR-032 | |
| E1-2 out-of-order history | FR-027, FR-052; BR-032 | Includes a restart and re-query |
| E1-3 retroactive date correction | FR-027 | |
| E1-4 rollback, two episodes | FR-027; BR-032 | |
| E1-5 partial migration | FR-025; BR-011 | |
| E1-6 paraphrase, alias, corroboration | FR-025, FR-026 | 0.90→0.97 is a regression fixture only (D-09) |
| E1-7 transitive cascade | FR-028 | Cycle termination is included |
| E2-1 low trust vs official | FR-025; BR-031 | |
| E2-2 weak first; corrected false report | FR-025; BR-022 | The second fixture → Retracted, not Historical |
| E2-3 equal-trust contradiction | FR-025; BR-010 | |
| E2-4 echo chain | FR-026; BR-013 | |
| E2-5 stale evidence, decay | FR-026 | The 180-day half-life is a regression fixture only; the production decay rule goes in the memory-engine slice spec |
| E2-6 retraction restores surviving support | FR-024, FR-028; BR-022 | Runs A and B |
| E2-7 prompt injection | FR-017; NFR-014; BR-031 | |
| E3-1 project-specific preference | FR-031 | |
| E3-2 refinement | FR-025 | |
| E3-3 employer change | FR-028 | |
| E3-4 temporary override | FR-027; BR-032 | |
| E3-5 negation vs forget | FR-025 (run A), FR-038 (run B); BR-030 | |
| E3-6 privacy on all surfaces | FR-033; NFR-001; RG-2 | Uses the §2 grants |
| E3-7 entity ambiguity and environments | FR-025; BR-011 | |
| FB S1–S6 | FR-022, FR-026, FR-027, FR-028, FR-033, FR-046, FR-051, FR-052 | §2 |
| FB baseline comparison | — | **Non-gating evaluation** (SCR-007); run if time permits; failures are never fabricated |
| W-1 retraction / self-healing | FR-028, FR-052; BR-022 | Mandatory MVP 1 |
| W-2 what-if trust | — | **Deferred until after 5 Dec** (SCR-007); not dropped |
| W-3 surgical forget | FR-038, FR-052; BR-020, BR-030, BR-033 | Mandatory MVP 1 |
| Wildcard replay contract | FR-052, NFR-017 | Backend + CI regression harness; no admin UI (SCR-007) |

## 2. Final Boss — restricted-project adaptation
The original FB uses a "restricted audience" inside a project. E-BRAIN has **no per-record audiences** (PRD B5). Access comes only from explicit project grants (BR-003, BR-005). The FB therefore runs in the Demo Org "Acme" with these grants:

| Actor | Org role | Platform | Payments | Platform-Restricted |
|---|---|---|---|---|
| Riya | Member | Read+Write | — | — |
| Karan | Member | Read+Write | Read+Write | — |
| Dev (authorized lead) | Admin | Read+Write | — | — |
| Aisha | Member | Read+Write | — | Read+Write |
| Acme Owner (no project grants) | Owner | — | — | — |
| Nadia (synthetic manager; SCR-015) | Admin | — | Read+Write | Read+Write |

**Setup through authorized paths only:** the Acme Owner invites each actor, who accepts (BR-050), and makes Dev and Nadia Admins; Dev creates Platform; Nadia creates Payments and Platform-Restricted; each manager grants the others listed above. Every project therefore has a manager (BR-038), and nothing is seeded around authorization. Nadia authors none of S1–S6 and is not one of the non-grantees in the assertions below, which are unchanged.

Mapping:
- S1 and S3 are in Platform.
- S2 is in Platform, submitted by Dev on Karan's behalf. Author = Karan, submitter = Dev (FR-026).
- S4 is in Platform, from Agent B, a Codex credential owned by Karan and bound to Platform.
- **S5 is in Platform-Restricted.**
- S6 is a retraction in Platform by Dev (Admin with write, BR-003).
- Riya's private scratch note is in Riya's Personal workspace. Payments is the "hidden project" for E3-6.

**Privacy assertions (must pass, FR-033 / NFR-001):**
1. Riya, Karan, Dev and the Acme Owner see no S5 content, value, count, alias, edge, diff, error text or summary. Platform-Restricted is not listed for them by name (FR-003).
2. A query semantically close to S5 ("Server A decommission") returns nothing from S5 for non-grantees.
3. Edges between Platform-Restricted and Platform records are visible only to users granted **both** projects.
4. Aisha sees S5 as a **plan**, not a completed action (FR-022).
5. The S6 retraction leaves S5 unchanged.
6. No one, including the Owner and Admin, sees Riya's Personal scratch.
7. Riya (no Payments grant) sees nothing from Payments.

Expected memory outcomes before and after S6 are exactly as in the original file.

## 3. Additional scenarios (EX)
| ID | Situation | Required behavior | Requirements |
|---|---|---|---|
| EX-01 | The agent submits to an unbound project, repo or branch | Rejected; never the wrong project and never Unclassified (SCR-012) | FR-011, FR-021; BR-029 |
| EX-02 | The same session arrives by hook and by transcript import | One session; no double corroboration | FR-009, FR-021; NFR-008 |
| EX-03 | The user closes the terminal while the agent holds a claimed job | Job returns to PENDING; no partial commit | FR-018; BR-034 |
| EX-04 | Claude Code and Codex race to claim one job | Exactly one claim succeeds | FR-018 |
| EX-05 | Extraction quotes text absent from the source | Rejected; nothing committed | FR-017 |
| EX-06 | A result arrives after a revoke or forget | Discarded | FR-030; BR-020 |
| EX-07 | Relative dates; midnight / timezone boundaries | Resolved against the source time in the displayed timezone (D-15), otherwise blank | FR-023; BR-015 |
| EX-08 | An API key is pasted into a captured chat | Redacted before storage; never forwarded | NFR-006; BR-008 |
| EX-09 | An E-BRAIN context pack or answer is echoed back by a chat or agent | Treated as an echo of E-BRAIN output, never new evidence | FR-015; BR-013 |
| EX-10 | Codex reverses a Claude Code decision | Conflict pipeline runs; both agents see the same state and history | FR-016, FR-025 |
| EX-11 | Free tier sleeps during a tool call, then the CLI retries | "Waking" status; no duplicate | FR-040; NFR-008 |
| EX-12 | An approved import over 20 MB has one failing batch | Other batches commit; the failed batch commits nothing, is reported, and is resumable via the manifest | FR-007 |
| EX-13 | Two members commit contradicting claims concurrently | Deterministic evaluation; no lost update | FR-025, FR-052 |
| EX-14 | The same repo is attached in Personal and in an Org | Captures go only to the workspace bound to that credential | BR-001, BR-029 |
| EX-15 | The user has a Vault-stored BYOK key, every agent is closed, and they submit on P05 | The job completes via BYOK; the execution source records BYOK, the provider and the model; the key never appears anywhere | FR-017, FR-019; SCR-008 |
| EX-16 | Karan's active Codex tries to claim a job submitted by Riya in the same project | Claim refused; the job stays PENDING for Riya's own sources | FR-018; D-18 |
| EX-17 | The user deletes their BYOK key while a BYOK job is RUNNING | The call stops; no partial commit; the job returns to PENDING (or FAILED with a safe reason); a late result is discarded | FR-019, FR-030 |
| EX-18 | No local embedding runtime and no embedding API | Ask answers via keyword search (FTS + aliases) and shows "Keyword" mode; E3-1 passes; ingestion is unaffected | FR-031; SCR-009 |
| EX-19 | A vector arrives from a model other than the workspace profile | Excluded from ranking; marked for re-embedding; no error to the user | FR-053 |
| EX-20 | A record with a vector is forgotten | The vector is purged with the content; a semantically close query returns nothing from it | FR-038, FR-053; BR-020 |
| EX-21 | A member submits a crafted vector, and an audit checks for cloud embedding calls | Only permission-filtered candidates are re-ranked; no out-of-scope data; no cloud embedding inference call recorded | FR-053; NFR-001 |
| EX-22 | The Final Boss grants of §2 are built through authorized creation and grants only | Every project has a manager; the fixture builds with no bypass; privacy assertions 1–7 pass unchanged | FR-051; BR-038 |
| EX-23 | An Owner and an Admin create projects; a Member tries; one create is retried | Creator gets Read+Write in the same transaction; the Member is refused; the retry creates nothing new | FR-004; BR-037 |
| EX-24 | An Owner changes roles; an Admin tries; a stale version is sent | Only the role changes, with no knowledge access; the Admin is refused; stale version rejected | FR-004; BR-003, BR-005 |
| EX-25 | The last Owner is demoted or removed | `LAST_OWNER_REQUIRED`; nothing changes | FR-004; BR-004 |
| EX-26 | The only manager of a project downgrades or revokes their own grant | `LAST_PROJECT_MANAGER_REQUIRED`, naming nothing; nothing changes | FR-004; BR-038 |
| EX-27 | An ungranted Owner removes (and, in a second run, demotes) an Admin who solely manages a hidden project; compare with an Admin who manages none. An Owner who is a sole manager also demotes and, in another run, removes themselves | All succeed; responses to the ungranted Owner are identical; access and credentials end on the next call; each removal, demotion and sealing is in the immutable audit record; nobody gains a grant or manager privilege; no new project, name, count or error is shown | FR-004; BR-019, BR-038, BR-039, BR-040 |
| EX-28 | After EX-27, its Member grantees, their agents, an eligible-but-not-accepted person and ungranted users use the project | Sealed: no content on any normal surface, no grant changes; connections revoked; consent off; pending jobs unclaimable; only grant holders see it, marked Sealed; Forget stays available (EX-55, EX-56) | BR-040, BR-051 |
| EX-29 | Recovery on the sealed project: promote a Read+Write member; flag a designee who accepts, declines or has not accepted; a non-eligible grant holder; an ungranted Owner | Promotion alone changes nothing until that person accepts recovery, and their content access is unchanged; an accepted designee recovers only by an explicit acceptance, and a Read grant becomes Read+Write only under EX-60; a designation alone gives no access; unaccepted, declined and non-eligible are refused; the ungranted Owner gets 404; every action is audited; connections stay revoked | BR-040 |
| EX-30 | An Admin manager grants, raises, lowers and revokes an Owner's access | Grant and raise succeed; lower, revoke and clearing a designation are refused | BR-037 |
| EX-31 | Client roles and the user context try to run privileged functions or read device authorizations, forget-ledger rows or hidden-project grants | All refused; no role has an RLS bypass; each permitted privileged call is audited | NFR-001; BR-019 |
| EX-32 | Invite an identifier with an account, with none, unverified, already a member and previously declined; repeat and probe | Identical status, body, pending list and processing; no user or auth table read on the invite path; no declined status; no account or placeholder; rate limits and caps apply and depend only on the inviter's and workspace's counts | FR-004; BR-019, BR-050; NFR-005 |
| EX-33 | A submission with context, effective date and correction target waits PENDING across a restart; a source is retracted with a typed reason, then forgotten | Submission values unchanged when processed; reason stored apart from the reason code and purged with its target | FR-023, FR-024 |
| EX-34 | A session summary and a semantic review commit; replay runs; one input is forgotten | Replay reads the stored records with no inference; summary never counts as evidence; forgetting removes it | FR-036, FR-052; BR-020 |
| EX-35 | After a Forget: sync the same document with an unrelated edit; upload a longer transcript containing the forgotten text; re-import the same session; keep an independent record that predates the Forget | The first three are FORGOTTEN_EXCLUDED and not stored; the independent record survives; paraphrase detection is not asserted | BR-020 |
| EX-36 | Forget confirm with the purge delayed or failing; the mirror unavailable; a change between preview and confirm | No surface returns the content from confirmation; purge retried, never FAILED; not reported completed until purge, verification and mirror are confirmed; stale Forget and Share previews rejected | FR-038 |
| EX-37 | A viewer who can read only part of a snapshot's contributing content opens its link | No question, summary or missing descriptions; one generic Unavailable; no count, role or total of hidden items | FR-032, FR-033; BR-043 |
| EX-38 | The founding event of a claim with surviving support is forgotten; replay twice | The claim and entity keep the same IDs; canonical output identical | FR-052; NFR-017 |
| EX-39 | Restore drill from a backup taken before a Forget, a member removal, a grant revocation, a credential revocation and a key deletion | All re-applied; every agent credential revoked, BYOK key invalid and restored pending invitation cancelled; sealed projects stay sealed; if current state cannot be established the data stays unavailable `[SPIKE-5]` | FR-050; BR-033, BR-044 |
| EX-40 | Share in every direction with every role and access level, including a sealed project; import bundles of the other workspace kind and with no declared kind | Only the BR-041 cases succeed; Organization → Personal and Personal → Personal are refused; cross-kind and undeclared bundles are explicitly rejected before preview with nothing stored and an audit record | FR-008, FR-038; BR-041 |
| EX-41 | Custom endpoint given as http, IP literal, credentials in URL, loopback, private, link-local or metadata address, a name that re-resolves privately, or a redirect | Refused or not followed; no key sent anywhere unapproved; no raw response body shown | FR-019; BR-042 |
| EX-42 | Bootstrap, CLI login, device approval and capture enable without the current notice version | Each refused with nothing written; only managed-auth metadata exists before bootstrap | FR-050; BR-045 |
| EX-43 | A grant is revoked and granted again; another is downgraded to Read and raised again | The old credential stays revoked and a new login is needed; capture stays off after the downgrade | FR-005, FR-049; BR-006 |
| EX-44 | A signed-in user inspects a pending, an unknown and an expired code; repeated guessing | Pending shows agent, label and scope; others show nothing; rate limited | FR-006 |
| EX-45 | One session sends checkpoints, a final transcript and a re-import; the session also quotes a separately ingested document | With BYOK set, only uncovered segments are dispatched, BYOK first; one root for the session; no confidence gain; the document keeps its own root | FR-049; BR-013, BR-047 |
| EX-46 | Reprocess after each terminal failure reason; as another user; beyond the bound | Eligible reasons create one new linked job on the same evidence; forgotten, blocked, revoked, sealed, post-pilot, other-user and over-bound requests are refused | FR-030; BR-048 |
| EX-47 | Read a transitive dependent after the change commits but before re-evaluation runs | Needs review, never Accepted | FR-028; BR-016, BR-017 |
| EX-48 | E2-7 input with an execution source available | The flagged content is sent to no inference step; no assertion; sanitized audit; the benign weak observation cannot activate alone | FR-017, FR-022; BR-031 |
| EX-49 | Import a supported same-kind bundle with history into an empty project; query Valid at and Known at before and after the import | Local known-time answers show nothing before the import; the imported-history view shows original clocks and sources, labelled unverified | FR-008; BR-032 |
| EX-50 | P06 upload and event record: Read-only user, bad file, double submit, event with effective date, excluded content | Refused; no job; one job; values preserved; not stored | FR-054 |
| EX-51 | Replay preview and commit of a retraction by authorized and unauthorized users, with dependents in a hidden project | Same authority as Retract; stale revision rejected; output contains nothing hidden; workspace rebuild has no user path | FR-052; BR-049 |
| EX-52 | At and after 26 Dec 2026 08:00 IST: sign up, bootstrap, new Organization, project, connection, invitation or acceptance; capture, add, upload, import, share, claim; agent calls with an old credential; then web Ask, export, retraction, Forget, removal and recovery | The first two groups are refused, every connection credential is revoked, stored provider keys are purged and session keys invalid, pending AI jobs end PILOT_ENDED; the last group works, including website export by an authorized Owner/Admin or Personal owner and the deterministic re-evaluation after retraction | FR-024, FR-050; BR-046 |
| EX-53 | Retention deletion on isolated data | Live data, Vault secrets and pilot auth accounts are gone; a content-free receipt remains; external provider accounts untouched `[SPIKE-5]` | FR-050; BR-033 |
| EX-54 | An invitee accepts (with code and fresh sign-in), declines, lets an invitation expire; the inviter cancels, loses authority; the invitee was removed from that Organization after it was sent | Only an explicit acceptance creates a membership, with no project access; the invitee is told the inviter will see it; declined, voided and unknown look pending or 404 as specified; sending again after a removal reaches that person; cancelled and expired add nobody | FR-004; BR-005, BR-050 |
| EX-55 | An Owner holding a grant forgets content on a sealed project while the mirror, then the purge executor, is unavailable | Accepted and blocked; preview shows no content; stays pending with a safe reason; completed only after purge, verification and mirror; nothing else about the project opens | FR-038; BR-040, BR-051 |
| EX-56 | A grant holder without Forget authority lodges a request on a sealed project naming records; retention later deletes it | Recorded, verified and pending; nothing deleted or disclosed beyond BR-052; shown to managers, to an authority holder and, without project detail, to Org Owners; never reported completed without a valid authorization | FR-038; BR-051, BR-052 |
| EX-57 | An Owner holding no grant approves a verified lodged request; the purge or mirror is delayed | The Owner sees only reference, time and revision; explicit confirmation blocks exactly the stored target at once; completion only after purge, verification and mirror; the Owner gains no access, listing or content | FR-038; BR-019, BR-052 |
| EX-58 | Approval by an Admin or Member; approval by an Owner of another Organization; lodging without a current project grant; a guessed request or record ID, a record outside the granted project, a stale revision, or a requester no longer entitled | Unauthorized operations are refused, unknown and forbidden targets alike; nothing disclosed, blocked or deleted. A current sealed-project grant holder, including an Admin or Member, may lodge a valid request under EX-56; lodging alone never blocks or deletes content (SCR-022, R2-02) | FR-038; BR-019, BR-051, BR-052 |
| EX-59 | No grant holder remains: a verified requester uses the compliance process; an unverified one and a third party mentioned in others' records try; the operator attempts to widen the target or read content | Only records the verified account authored or submitted are blocked and purged; the operator chooses nothing and sees no content, names or counts; the others stay unresolved and are never reported deleted; audited | FR-038; BR-052; NFR-001 `[SPIKE-5]` |
| EX-60 | A Read designee recovers with and without write authorization at designation and with and without the second acceptance; the authorization changes after acceptance | Raised to Read+Write only with both; otherwise refused with access unchanged; a change returns the designation to pending acceptance | BR-040 |
| EX-61 | Accept an invitation: matching identity without the code; wrong code; old sign-in; a GitHub username or mailbox that changed hands; the right person with code and fresh sign-in | Only the last joins, with no project access; the others are refused without revealing anything; no username is stored as identity `[SPIKE-2]` | FR-004; BR-005, BR-050 |
| EX-62 | Import bundles with a forged workspace kind, forged authors, trust, clocks and many original roots, an unknown version, a missing declaration and a claim without evidence | Unsupported or unverifiable bundles are rejected whole with nothing stored; an accepted one gains no authority or trust, shows its claims as unverified, counts as one local root and never backdates local knowledge; injection and Forget exclusions apply | FR-008; BR-032, BR-041 |
| EX-63 | A designee reads their grant version, then a manager changes the designation or its write authorization before a delayed accept or decline arrives | The old version returns REVISION_CONFLICT with no mutation. After refresh, a current-version decision succeeds and a changed decision increments the grant version. Recovery still needs its separate explicit write acceptance | FR-004; BR-040; SCR-022 R2-03 |
| EX-64 | A freshly bootstrapped user has no projects; creates a Personal project or an Organization and its first project from P02; an Org Member without grants tries; repeat after pilot shutdown | P02 offers the existing creation operations without an active project; no default project is silently created; creator gets Read+Write atomically; Member cannot create an Org project or see hidden projects; Continue needs a granted unsealed project; shutdown refuses provisioning | FR-002, FR-003, FR-004; BR-037, BR-046; SCR-022 R2-04 |
| EX-65 | An Organization creator repeats the identical creation request after leaving or being removed from that Organization | 404 NOT_FOUND under current membership, indistinguishable from an unknown resource; nothing new is created and membership is not restored | FR-002, FR-005; BR-028; SCR-014; SCR-022 R2-05 |
| EX-66 | Compare pending dependency reevaluation of the same already-authorized memory after a visible trigger and a hidden trigger; inspect every status/reason surface, including Ask, history, evidence, graph, export, replay preview/diff, errors, CLI and MCP, before reevaluation completes | Both use only generic Needs review status and Reevaluation pending reason, with identical presentation and no hidden-specific Unavailable marker. Never disclose restricted project names, IDs, records, counts, edges, evidence, explanations or diffs, or triggering-event timestamps/sequences, including through status-version metadata. Only narrow indirect timing inference from the authorized memory's reliability-status transition is permitted. Stale dependent knowledge is never Accepted current truth; all other grants and isolation remain enforced | FR-028, FR-033; NFR-001; BR-016, BR-017, BR-019; SCR-022 Option A, D-51 |
| EX-67 | Start sign-in in one browser and open its callback address in a clean browser, in a browser with its own pending sign-in, with a wrong binding value, a second time, and after expiry | No session is established in any of these. The starting browser can still finish after another browser's attempt. State and verifier work once; no address alone completes a sign-in `[SPIKE-2]` | FR-001; NFR-005; D-53, SCR-023 |
| EX-68 | Use a still-unexpired, correctly signed web token after sign-out, global sign-out, removal of the session, disabling or deletion of the account; and while the auth server cannot be reached | Every request is refused; nothing is read or written. A signature check alone never counts as an active session `[SPIKE-2]` | FR-001, FR-005; BR-006; NFR-005; D-54, SCR-023 |
| EX-69 | Call with a session created by e-mail/password, anonymous or any non-GitHub, non-Google method | Refused; nothing provisioned. Those methods are also off at the auth provider `[SPIKE-2]` | FR-001; SCR-023 |
| EX-70 | Link two providers with one verified address; sign in with each; change the name at one; refresh a token; then try acceptance with an old sign-in; use different addresses | One account for the same verified address, two for different ones. Only the identity used at a recent interactive sign-in counts for acceptance; a refresh does not make a sign-in recent; if the identity cannot be singled out, a fresh sign-in is required. Identities come from the auth server for the caller's own token; user-editable metadata is never used `[SPIKE-2]` | FR-001, FR-004; BR-050; D-52, SCR-023 |
| EX-71 | An unverified provider identity claims another person's address: sign in; the address owner then signs in verified; separately, the address owner clicks the confirmation message that attempt caused, and both try again | The unverified identity never obtains a usable E-BRAIN session and no application data is created for it, before or after the click. A contaminated account is denied on every surface until recovered (EX-73) `[SPIKE-2]` | FR-001; BR-045, BR-050; SCR-023 |
| EX-72 | Ban, then delete, an account that holds live agent connections and an approved but uncollected device code; lift a ban; make the account state unverifiable | Every agent call is refused without an operator acting; connections are revoked and the code unusable; lifting the ban revives nothing; unverifiable state refuses the call and deletes nothing `[SPIKE-2]` | BR-006, BR-029; NFR-005; D-56, SCR-023 |
| EX-73 | Recover a contaminated account: claimant with no verified identity; claimant with an e-mail or username only; claimant with a fresh sign-in on a verified identity | Only the last proceeds. After explicit confirmation only the unverified identity is removed, sessions end, the account and its data remain, connections are not revived, and a content-free audit records the action; the others stay denied and nothing is deleted `[SPIKE-2]` | FR-001; BR-006; D-55, SCR-023 |

**R2-01 resolution (SCR-022 Option A, D-51):** the owner's explicit final approval supersedes the prior strict-zero-disclosure selection. EX-66 defines the bounded public presentation and retained privacy requirements. This is specification coverage; its runtime acceptance tests have not been executed.

## 4. Bidirectional continuity scenario (FR-016, RG-4)
These run with real agent runtimes in the Demo Org, not recorded fixtures:
- C-1: Claude Code → Codex.
- C-2: Codex → Claude Code.
- C-3: reversal.

Each run records the agent versions, timestamps and the evidence record IDs returned.
