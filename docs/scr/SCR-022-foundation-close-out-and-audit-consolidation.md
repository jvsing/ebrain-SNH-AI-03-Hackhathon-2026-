# SCR-022: Round 2 corrections and foundation audit consolidation
Raised by: agent, following the owner's Stage 1.6 close-out instruction     Task: foundation close-out     Status: Owner approved Option A on 3 Dec 2026, explicitly superseding the earlier Option B selection; all five corrections and consolidation authorized
Date: 3 Dec 2026

## What conflicts or is unclear

The second independent audit found two Critical and three Medium specification defects. Targeted historical verification against the complete original Round 1 report confirmed all F-01…F-25 were resolved in specification and left R2-01…R2-05 unchanged. This is correction and consolidation after the two planned audit rounds, not a third audit.

| Finding | Severity | Defect | Narrow correction |
|---|---|---|---|
| R2-01 | Critical | A hidden triggering change produces a distinct `Needs review / Unavailable` response despite the no-hints isolation rule | Resolved by explicit owner approval of the narrow derived-status exception below; identical generic presentation for every pending dependency reevaluation |
| R2-02 | Critical | EX-58 refuses Admin/Member lodging that BR-051/052 and EX-56 permit | Refuse their approval attempts; permit lodging by a current grant holder naming valid records |
| R2-03 | Medium | A delayed designation acceptance can accept a changed designation | Return the caller's grant version, require it on accept/decline, and reject stale decisions atomically |
| R2-04 | Medium | P02 needs a project before Continue but offers no first-use Organization/project creation path | Add P02 entry points to the existing creation operations, with their current permissions and shutdown rules |
| R2-05 | Medium | `createOrganization` omits the required lost-access 404 on idempotent replay | Add the existing `NotFound` response and an acceptance scenario |

## Options and recommendation for R2-01

- **A (approved, with the owner's final limits): explicit minimal derived-status disclosure.** A viewer may observe only the generic `Needs review` status and `Reevaluation pending` reason for a memory they are already authorized to read. Visible and hidden triggering changes have identical presentation. The owner accepts the narrow indirect timing inference from that memory's reliability-status transition; this does not authorize any direct triggering-event timestamp or metadata. Never disclose restricted project names, IDs, records, counts, edges, evidence, explanations or diffs, or triggering-event timestamps. Internal event timestamps/sequences used to record a status change are not public cause fields. No hidden-specific `Unavailable` reason or other visibility indicator is returned. Stale dependent knowledge is never served as Accepted current truth. All other privacy and tenant-isolation requirements remain in force.
- **B (historical, superseded): retain an absolute zero-disclosure rule.** The owner initially selected this option, leaving R2-01 open. The later explicit Option A approval supersedes it. Merely renaming `Unavailable` would not have resolved the policy contradiction without that approval.

Recommendation presented: A. The final owner approval adopts A with the limits above. Earlier B is retained only as decision history.

## Decision (owner, 3 Dec 2026; D-51)

The owner's consolidation instruction authorized R2-02…R2-05 and consolidation. The owner first selected B, then explicitly stated **"I explicitly approve SCR-022 Option A for R2-01 as the product owner"** and that it supersedes the previous strict-zero-disclosure selection. The final approval is the bounded rule above: public status/reason are identical for visible and hidden triggers; only indirect status-transition timing inference is accepted; direct trigger timestamps and all restricted metadata remain prohibited; stale dependents are never Accepted current truth. This is an explicit owner policy decision, not an agent-selected exception. It resolves R2-01 in specification. Targeted close-out verification covers all 30 existing findings; the final foundation gate is **PASS in specification**, with zero Critical or Medium issues remaining in that scope. Runtime behavior and all six spikes remain unverified. No third broad audit or implementation is authorized.

1. **R2-02:** current sealed-project grant holders, including Admins and Members, may lodge a verified request. They cannot approve it without the BR-052 Owner authority. Lodging alone blocks or deletes nothing.
2. **R2-03:** `Project.caller_grant_version` is the current version of the caller's existing grant. `DesignationResponseRequest.expected_version` is required. Under the existing workspace lock, a mismatch returns 409 `REVISION_CONFLICT` with no mutation. An authorization change returns the designation to pending acceptance; a stale accept or decline never applies to its replacement. A changed decision increments the grant version; repeating the current decision with the current version is a no-op, including decline of an absent flag. Acceptance still needs a flag and current Owner/Admin eligibility. Recovery still separately requires the explicit write acceptance of BR-040.
3. **R2-04:** on P02, a bootstrapped user may create an Organization without selecting a project; its creator becomes Owner. Create project is available to the selected Personal workspace's owner or the selected Organization's Owner/Admin, including with zero projects. Creation is explicit, does not auto-provision a default project, uses the existing idempotency rules, and assigns the creator Read+Write atomically. A Member without a grant sees an honest empty state and waits for a grant. Continue stays disabled until an authorized unsealed project is selected. Provisioning stops at pilot shutdown.
4. **R2-05:** identical creation replay re-reads the Organization through current membership. Lost membership returns the same 404 as an unknown resource and creates nothing; replay never restores membership.

## Consolidation and history

- `docs/foundation-audit.md` becomes the sole active foundation audit document, with the eight sections the owner requested. It preserves all 30 findings, the historical verification, decision/SCR/evidence references, accepted limitations, validation evidence and all six pending spikes.
- Before standalone removal, commit the original Round 1 report unchanged and the complete Round 2 conversation report with its historical verification. The prior resolution matrix is already preserved at commit `2f53150632e60138e2ca77da44a58873e5c2fa14`.
- Verify all original IDs, severities, coverage gaps and decisions are represented, then remove standalone audit reports and the old resolution matrix, update active references, and include consolidation in the Stage 1.6 close-out commit. Keep all SCRs and ADRs. Do not rewrite historical commits.

## Validation and limits

Re-run static requirement/scenario/table counts, YAML parsing, local references, schema/example checks, and targeted schema probes for stale designation request fields. Check the creation 404, the corrected lodging scenario, first-use states, all local document links, archival blob identity and sole-active-audit status. These checks verify specification artifacts only. No implementation, runtime security test, deployment, technical spike or new dependency is authorized by this SCR.

## Docs updated

PRD, architecture, data model, global UX, OpenAPI, acceptance scenarios, ADR-003, P02/P04/P09/P11/P13, SCR-020/021 audit references, and the canonical foundation audit. The exact final list is recorded by the close-out commit. Targeted static validation covers 54 FRs, 17 NFRs, 52 BRs, 39 logical tables, 32 operations, 488 local references, 60 component schemas, 273 body plus 2 parameter-example placements and five schema probes; EX-63…66 bring the scenario count to 66. EX-66 reconciles the approved public presentation, forbids cause metadata/timestamps and keeps stale dependents out of current Accepted truth. No runtime or spike result is claimed.
