# SCR-019: Onboarding, credential lifecycle, processing behaviour and coverage (Stage 1.6 audit, Group E)
Raised by: agent (Stage 1.6 foundation audit, F-14…F-19, F-23, F-24 and coverage gaps)     Task: none (Stage 1)     Status: Owner approved 3 Dec 2026 (SCR-021), as amended by SCR-020 and SCR-021

## What conflicts or is unclear
- **F-14** retention notice not required in CLI or agent onboarding. **F-15** grant loss only suspended credentials. **F-16** device codes were approved blind.
- **F-17** in-session proposals vs the BYOK-first executor. **F-18** terminal failures left evidence unprocessable. **F-19** transitive dependents could be served as Accepted.
- **F-23** E2-7 requires blocking before extraction. **F-24** bundle import could not keep original clocks.
- Coverage: FR-004/BR-004/BR-037…039, P06 upload and imports, replay authority, behaviour between pilot end and deletion.

## Options (with consequences)
- A: Leave these to slice specs. Slices would decide differently.
- B (chosen): Record the owner decisions below.

## Recommendation
Option B.

## Decision (owner, 3 Dec 2026; D-41)
1. Show the retention notice in website, CLI and agent onboarding. Require versioned acknowledgment before first application-data provisioning or capture. Distinguish necessary managed-auth metadata from application data.
2. Removing a project grant permanently revokes the associated scoped credentials; re-granting requires fresh authorization.
3. A READ_WRITE → READ downgrade disables capture consent.
4. Add authenticated, rate-limited device-code request inspection before approval, showing the requesting agent and scope.
5. User-agent-initiated in-session proposals are distinct from E-BRAIN-dispatched intelligence jobs. Dispatched jobs keep BYOK first.
6. Define the remaining end-of-session processing. Checkpoints and transcript echoes never count as independent corroboration; genuinely independent verified evidence roots are preserved.
7. Allow explicit, bounded reprocessing of existing evidence after eligible terminal failures, creating a new authorized job without duplicating evidence. Forgotten, revoked or prohibited inputs stay ineligible.
8. Stale transitive dependencies are never returned as Accepted current truth while re-evaluation is pending.
9. Injection-flagged content is blocked before extraction; E2-7 is preserved.
10. Imported original valid time, known time and provenance are preserved separately from local ingestion time. Local knowledge is never backdated. Imported historical views and local known-time views are distinguished.
11. Add coverage for FR-004 and BR-004, BR-037…BR-039; P06 document upload and bundle/event import ownership; authorized replay preview and commit with permission-filtered outputs (workspace-wide rebuild is a trusted maintenance operation).
12. The pilot ends 26 Dec 2026. Until deletion, allow authorized viewing, export and Forget, and stop new capture, ingestion and inference processing. Delete pilot data on the approved deletion date.

## Applied interpretations (agent; reviewed in SCR-020)
**Review outcome:** 1 **replaced** by the controlled pilot shutdown: retraction continues and connection credentials are revoked (D-45).

1. After pilot end, source retraction and organization review also stop (they write new memory). New accounts, Organizations, projects and agent connections are not provisioned. Sign-in, access reductions, grants needed to view, export or Forget, and sealed-project recovery continue.
2. Reprocessing is requested by the original submitter holding READ_WRITE, after `ATTEMPTS_EXHAUSTED`, `CAP_EXCEEDED`, `PROVIDER_ERROR` or `VALIDATION_REJECTED`. This replaces SCR-011 decision 3 only for this case; cancel and retry of a live job stay out of scope.
3. A user-level replay preview or commit is always attached to a specific authorized change (retraction), with the same authority as that change.
4. `403 SCOPE_NOT_AUTHORIZED` is removed from the contract: losing access now revokes the credential, so the next call returns `401 REAUTHENTICATION_REQUIRED`.

## Docs updated
- `docs/00-brief.md`; `docs/01-prd.md`: B0, FR-001, FR-006, FR-008, FR-010, FR-017, FR-022, FR-028, FR-030, FR-049, FR-050, FR-052, FR-054, NFR-014, BR-006, BR-017, BR-026, BR-031, BR-032, BR-045…BR-049, B5, B6 (D-41), B9.
- `docs/02-architecture.md` §§3, 4, 6, 9; `docs/adr/ADR-002-job-execution.md`.
- `docs/03-data-model.md`: §§5–9, 11.
- `docs/contracts/openapi.yaml`: retention notice, bootstrap, device inspection and approval, consent, grant loss.
- P01, P05, P06, P08, P11, P12; `docs/04-ux.md`; `docs/acceptance-scenarios.md` EX-42…EX-52.
