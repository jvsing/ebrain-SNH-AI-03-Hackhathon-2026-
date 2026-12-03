# E-BRAIN — Acceptance Scenarios (supporting register)

**Purpose:** detailed scenarios referenced by `docs/01-prd.md` ACs.
- Canonical inputs and expected outcomes for E1–E3, Final Boss (FB) and Wildcard (W) stay in `docs/ebrain-original-edge-cases.md`. They are not repeated here.
- This file holds:
  - the mapping of those cases to requirements,
  - the FB adaptation to the approved permission model,
  - the additional scenarios EX-01…21.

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

## 4. Bidirectional continuity scenario (FR-016, RG-4)
These run with real agent runtimes in the Demo Org, not recorded fixtures:
- C-1: Claude Code → Codex.
- C-2: Codex → Claude Code.
- C-3: reversal.

Each run records the agent versions, timestamps and the evidence record IDs returned.
