# Original Round 2 audit and targeted historical verification

Historical conversation reports at base commit `2f53150632e60138e2ca77da44a58873e5c2fa14`, reproduced in full below. Their findings and verdicts precede SCR-022. This file is committed for historical preservation before consolidation; the active record will be `docs/foundation-audit.md`.

## Original independent Round 2 report

**Foundation gate: FAIL — 2 newly discovered Critical findings and 3 Medium findings.**

Repository checks passed before and after the audit: repository `memorymesh`, branch `main`, HEAD `2f53150632e60138e2ca77da44a58873e5c2fa14`, clean working tree. No files were created, edited or deleted.

## A. Previous finding verification

The full Round 1 audit report is absent from the repository and tracked history inspected. Concrete descriptions of all 25 findings survive in SCR-015 through SCR-019 and the resolution matrix. The verification below covers those descriptions; omitted details from the original report cannot be verified.

**Resolved means resolved in specification, without claiming implementation or feasibility verification.**

Evidence labels: **PRD** = `docs/01-prd.md`; **DM** = `docs/03-data-model.md`; **API** = `docs/contracts/openapi.yaml`; **AS** = `docs/acceptance-scenarios.md`.

| Finding ID | Status | Evidence from current file and line | Remaining concern |
|---|---|---|---|
| F-01 | Resolved | Authorized managers added to Final Boss fixtures: [AS:58](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/acceptance-scenarios.md:58), [AS:60](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/acceptance-scenarios.md:60). | — |
| F-02 | Resolved | Removal/demotion proceeds and seals projects: [PRD:364](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:364), [API:842](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:842). | — |
| F-03 | Resolved | Admin manager may grant or raise Owner access: [PRD:363](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:363), [API:916](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:916). | — |
| F-04 | Resolved | Membership changes have uniform outcomes without hidden-project errors: [API:800](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:800), [API:843](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:843). | Separate disclosure issue R2-01 below. |
| F-05 | Resolved | Four execution contexts, operation matrix and control policies: [DM:160](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:160), [DM:171](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:171), [DM:206](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:206). | SPIKE-2/5 pending. |
| F-06 | Resolved | Authoritative summaries/reviews and replay inputs exist: [DM:31](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:31), [DM:248](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:248). | — |
| F-07 | Resolved | Submission metadata and purgeable retraction reasons stored: [DM:29](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:29), [DM:33](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:33), [DM:246](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:246). | — |
| F-08 | Resolved | Every ingest path checks layered exclusions; origin identity blocks later versions: [DM:307](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:307), [DM:389](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:389). | Transformation-detection limits are explicitly disclosed. |
| F-09 | Resolved | Revision validation, atomic blocking, retrieval exclusion and durable purge defined: [DM:358](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:358), [DM:363](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:363), [DM:291](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:291). | New request-authorization contradiction R2-02. |
| F-10 | Resolved | Stored text withheld and hidden snapshot items omitted without counts: [PRD:378](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:378), [DM:310](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:310). | — |
| F-11 | Resolved | Explicit Share role/access/direction matrix: [PRD:323](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:323), [PRD:370](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:370). | Approved sharing/import limitations preserved. |
| F-12 | Resolved | Restore revokes credentials/keys, reapplies reductions and fails closed without completeness proof: [DM:398](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:398), [DM:404](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:404). | SPIKE-5 pending. |
| F-13 | Resolved | Public-address validation, connection pinning, disabled redirects and endpoint-bound keys: [PRD:377](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:377), [DM:301](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:301). | Deployment demonstration pending SPIKE-3. |
| F-14 | Resolved | Notice acknowledgment covers website, CLI and agent onboarding: [PRD:380](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:380), [API:101](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:101). | — |
| F-15 | Resolved | Grant removal permanently revokes credentials; downgrade disables consent: [DM:295](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:295), [API:971](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:971). | — |
| F-16 | Resolved | Authenticated inspection shows untrusted request details and warning before approval: [API:1089](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:1089), [API:2172](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:2172). | — |
| F-17 | Resolved | Agent-initiated proposals distinguished from dispatched jobs; session roots and uncovered extraction defined: [PRD:382](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:382), [DM:288](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:288). | — |
| F-18 | Resolved | Explicit bounded reprocessing after eligible terminal failures: [PRD:383](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:383), [DM:289](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:289). | — |
| F-19 | Resolved | Every transitive dependent is invalidated atomically before reevaluation: [DM:268](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:268), [AS:130](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/acceptance-scenarios.md:130). | Disclosure semantics remain defective: R2-01. |
| F-20 | Resolved | Forgotten founding events retain content-free identity seeds: [DM:266](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:266), [DM:379](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:379). | — |
| F-21 | Resolved | Workspace name, connection failure reason and device metadata added: [DM:17](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:17), [DM:24](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:24), [DM:25](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:25). | — |
| F-22 | Resolved | Removal acceptance and explicit P13 control exist: [PRD:105](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:105), [P13:51](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md:51). | — |
| F-23 | Resolved | Injection-flagged material is blocked before every inference step: [PRD:357](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:357), [DM:245](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:245). | Detection effectiveness remains unverified. |
| F-24 | Resolved | Imported clocks/provenance preserved separately; local knowledge never backdated: [DM:247](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:247), [P11:55](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/ebrain_all_pages_except_page9_mvp1/page11_memory_history.md:55). | — |
| F-25 | Resolved | Own-identity invitation matching and managed-auth deletion defined: [DM:180](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:180), [DM:334](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:334). | SPIKE-2/5 pending. |

## B. Current findings

Critical classifications follow the supplied rubric, including contradictory specifications.

| ID | Severity | Exact file and line | Problem | Smallest necessary fix |
|---|---|---|---|---|
| R2-01 | **Critical** | [DM:227](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/03-data-model.md:227); [PRD:285](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:285); [UX:293](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/04-ux.md:293) | A visible dependent receives `Needs review / Unavailable` specifically when its triggering change is in an inaccessible project. This can reveal an unreadable dependency or hidden-change timing while visible inputs remain unchanged. The zero-exposure rules authorize no such disclosure; their stated exception concerns deletion requests. | Reconcile these requirements through an SCR: define precisely what public staleness signal is permitted, remove hidden-cause-specific reasons, and add a privacy scenario comparing visible and hidden triggering changes. Preserve the prohibition on serving stale dependents as Accepted. |
| R2-02 | **Critical** | [AS:141](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/acceptance-scenarios.md:141) versus [AS:139](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/acceptance-scenarios.md:139) and [PRD:388](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:388) | EX-58 requires refusing “approval **or lodging** by an Admin or Member.” BR-051/052 and EX-56 expressly permit current grant holders without Forget authority to lodge requests. Acceptance tests would encode conflicting authorization rules. | Restrict the Admin/Member refusal to **approval**. State separately that lodging succeeds for an entitled grant holder naming valid project records and fails without that entitlement. |
| R2-03 | Medium | [API:2019](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:2019); [API:1794](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:1794); [API:929](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:929) | Recovery-designation acceptance carries only `ACCEPT/DECLINE`, and the designee’s Project response exposes no designation/grant revision. If a manager changes the designation after it was displayed, a delayed acceptance can accept the replacement designation, defeating the required renewed acceptance. | Expose the designation’s revision to its holder; require it on acceptance/decline; reject stale decisions atomically with `REVISION_CONFLICT`. Add the delayed-acceptance scenario. |
| R2-04 | Medium | [API:195](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:195); [UX:19](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/04-ux.md:19); [UX:31](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/04-ux.md:31); [P13:50](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md:50) | Bootstrap creates a Personal workspace without a project. Continue requires a project, while project creation is documented on Organization-only P13 inside the workspace shell. P02 also lacks an Organization-creation action. The first-use UI route for the already approved creation capabilities is undefined. | Specify P02 entry points for the existing `createOrganization` and authorized `createProject` operations before Continue. Define the zero-project state and its acceptance scenario. |
| R2-05 | Medium | [API:91](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:91); [API:427](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/contracts/openapi.yaml:427) | The global idempotency rule requires 404 when access to the originally created resource has been lost. `createOrganization` declares no 404 response. This case occurs when its creator subsequently leaves or is removed and replays the creation request. | Add the existing `NotFound` response to `createOrganization` and cover replay after membership loss. |

**“Needs review / Unavailable” assessment:** it conceals names and counts, but does not by itself establish non-disclosure. A status transition can still expose a hidden cause. Merely renaming the reason does not resolve that policy contradiction; the permitted derived-status disclosure must be explicit.

## C. Final gate report

| Item | Result |
|---|---|
| Original findings resolved | **25**, against their preserved descriptions: 13 Critical and 12 Medium |
| Original findings unresolved | **0** within that documented scope |
| Historical verification limitation | Full original audit wording and any omitted subfindings unavailable |
| Newly discovered Critical findings | **2** |
| Newly discovered Medium findings | **3** |
| Foundation gate | **FAIL** |
| Readiness for Stage 2 | Foundation corrections required before transition |

**Documents reviewed:** the playbook and all **48 files under `docs/`**: 00–04, OpenAPI, ADR-001–004, SCR-001–021, the located resolution matrix, both scenario registers, all 13 MVP 1 page specifications and MVP 2 Page 09.

**Validation actually performed:**

- Verified repository identity, branch, exact HEAD and clean tree before and after.
- Independently counted **54 FRs, 17 NFRs, 52 business rules and 39 logical tables**; requirement definitions are unique and contiguous, and every FR has acceptance text.
- Parsed OpenAPI; confirmed **32 unique operations: 23 S01 and 9 S02**.
- Resolved **482 reference occurrences**, checked path-parameter declarations and validated **60 component schemas** against JSON Schema’s metaschema.
- Validated **271 request/response example placements plus 2 parameter-example placements** against their schemas, with no validation errors.
- Confirmed all **21 original edge-case IDs**, Final Boss coverage, **62 additional scenarios**, and mandatory W-1, W-3 and replay-contract coverage.

**Specification coverage gaps:** the five findings above require correction and corresponding acceptance coverage. W-2’s deferral and the baseline comparison’s non-gating status are explicit approved decisions, not audit failures. The documented blind-approval and compliance limitations were likewise treated as approved constraints.

**Smallest mandatory correction set:** resolve R2-01 through R2-05 using the SCR protocol, aligning the affected policy, contract, navigation and acceptance text.

All six technical spikes remain pending. Their pending status did **not** cause this failure. No runtime security, integration behavior, load capacity, backup restoration or technical feasibility was verified.

## Original targeted historical verification result

**Verdict unchanged: FAIL — 2 Critical and 3 Medium Round 2 findings remain valid.**

I read the complete [original report](<C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/foundation-audit-round-1 (1).md:1>) alongside the resolution matrix. The unsuffixed filename is absent.

- **All 25 original findings remain resolved in specification.** The earlier limitation about unavailable original finding details can now be removed.
- **No additional unresolved original defect was missed.** The report separately identifies five coverage gaps outside its findings table: FR-004 actions, Owner/manager protections, P06 ingestion ownership, replay authorization and post-pilot behavior. These are now covered by EX-23–30, FR-054/EX-50, BR-049/EX-51 and BR-046/EX-52. [Original gaps](<C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/foundation-audit-round-1 (1).md:70>)
- **Historical nuances confirmed:** F-04 explicitly excludes grant edits and Member removals from its leakage concern; per-connection consent was already considered sufficient. F-18 also required an explicit over-cap outcome, now specified as safe failure. [Original clarification](<C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/foundation-audit-round-1 (1).md:37>), [current requirement](C:/Users/jaiva/OneDrive/Desktop/memorymesh/docs/01-prd.md:169)
- The original recommended fixes were proposals, so the subsequently approved sealing and invitation solutions are valid resolutions.

Nothing in the complete report invalidates R2-01 through R2-05. Pending spikes remain feasibility work, not the reason for the gate failure.

Read-only verification completed; nothing modified and no spikes executed.
