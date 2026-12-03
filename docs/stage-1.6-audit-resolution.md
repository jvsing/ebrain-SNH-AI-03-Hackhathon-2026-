# Stage 1.6 — Audit round 1 resolution matrix
Date: 3 Dec 2026 · Branch: `docs/stage-1.6-audit-fixes` · Base: `6694d4b` · Status: owner approved 3 Dec 2026 with review decisions D-42…D-47 (SCR-020) and final decisions D-48…D-50 (SCR-021). Audit round 2 has not been run and waits for explicit authorization.

Round 1 reported 13 Critical (F-01…F-13) and 12 Medium (F-14…F-25) findings. "Resolved in specification" means the documents now state one behaviour. Nothing is implemented and no spike has been run.

| ID | Severity | Finding | SCR | Review | Status | Changed text |
|---|---|---|---|---|---|---|
| F-01 | Critical | Final Boss projects had no manager | SCR-015 | D-47 | Resolved in specification | [Scenarios:58](acceptance-scenarios.md#L58) · [Scenarios:60](acceptance-scenarios.md#L60) · [Scenarios:105](acceptance-scenarios.md#L105) |
| F-02 | Critical | Sole-manager Admin could not be removed | SCR-015 | D-42, D-44, D-49 | Resolved in specification | [PRD:364](01-prd.md#L364) · [PRD:366](01-prd.md#L366) · [Data model:119](03-data-model.md#L119) · [OpenAPI:836](contracts/openapi.yaml#L836) · [OpenAPI:616](contracts/openapi.yaml#L616) · [P13:57](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md#L57) · [Scenarios:110](acceptance-scenarios.md#L110) |
| F-03 | Critical | Admin manager could not grant an Owner | SCR-015 | — | Resolved in specification | [PRD:363](01-prd.md#L363) · [PRD:317](01-prd.md#L317) · [OpenAPI:916](contracts/openapi.yaml#L916) · [Scenarios:113](acceptance-scenarios.md#L113) |
| F-04 | Critical | Last-manager error leaked hidden projects | SCR-015 | D-42 | Resolved in specification | [PRD:345](01-prd.md#L345) · [OpenAPI:52](contracts/openapi.yaml#L52) · [OpenAPI:800](contracts/openapi.yaml#L800) · [OpenAPI:1553](contracts/openapi.yaml#L1553) · [Scenarios:110](acceptance-scenarios.md#L110) |
| F-05 | Critical | RLS contexts could not run required operations | SCR-016 | D-43, D-47, D-48 | Resolved in specification; behaviour unverified (SPIKE-2/5) | [Data model:160](03-data-model.md#L160) · [Data model:171](03-data-model.md#L171) · [Data model:206](03-data-model.md#L206) · [ADR-003:80](adr/ADR-003-tenancy-and-permissions.md#L80) · [Scenarios:114](acceptance-scenarios.md#L114) |
| F-06 | Critical | No storage for summaries and reviews | SCR-016 | — | Resolved in specification | [Data model:31](03-data-model.md#L31) · [Data model:248](03-data-model.md#L248) · [Data model:265](03-data-model.md#L265) · [Data model:369](03-data-model.md#L369) · [P07:56](ebrain_all_pages_except_page9_mvp1/page07_sessions_memories.md#L56) · [Scenarios:117](acceptance-scenarios.md#L117) |
| F-07 | Critical | Pending input and retraction reason had no storage | SCR-016 | — | Resolved in specification | [Data model:29](03-data-model.md#L29) · [Data model:33](03-data-model.md#L33) · [Data model:246](03-data-model.md#L246) · [PRD:181](01-prd.md#L181) · [P06:58](ebrain_all_pages_except_page9_mvp1/page06_sources.md#L58) · [Scenarios:116](acceptance-scenarios.md#L116) |
| F-08 | Critical | Changed content could return after Forget | SCR-017 | — | Resolved in specification | [PRD:346](01-prd.md#L346) · [Data model:387](03-data-model.md#L387) · [Data model:307](03-data-model.md#L307) · [Scenarios:118](acceptance-scenarios.md#L118) |
| F-09 | Critical | Forget block, purge executor, preview revision | SCR-017 | D-43, D-48 | Resolved in specification | [Data model:358](03-data-model.md#L358) · [Data model:363](03-data-model.md#L363) · [Data model:291](03-data-model.md#L291) · [Data model:394](03-data-model.md#L394) · [Data model:308](03-data-model.md#L308) · [P14:59](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md#L59) · [Scenarios:119](acceptance-scenarios.md#L119) |
| F-10 | Critical | Snapshot text and hidden-item counts | SCR-017 | — | Resolved in specification | [PRD:378](01-prd.md#L378) · [Data model:310](03-data-model.md#L310) · [UX:202](04-ux.md#L202) · [P04:60](ebrain_all_pages_except_page9_mvp1/page04_ask_memory.md#L60) · [P09:404](ebrain_page9_mvp2/ebrain_page9_mvp2.md#L404) · [Scenarios:120](acceptance-scenarios.md#L120) |
| F-11 | Critical | Share authorization undefined | SCR-018 | D-46, D-50 | Resolved in specification | [PRD:323](01-prd.md#L323) · [PRD:370](01-prd.md#L370) · [P14:57](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md#L57) · [UX:77](04-ux.md#L77) · [Scenarios:123](acceptance-scenarios.md#L123) |
| F-12 | Critical | Restore revived access, keys, unmirrored Forget | SCR-017 | D-43, D-47 | Resolved in specification; feasibility unverified (SPIKE-5) | [PRD:379](01-prd.md#L379) · [Data model:396](03-data-model.md#L396) · [Data model:398](03-data-model.md#L398) · [Scenarios:122](acceptance-scenarios.md#L122) |
| F-13 | Critical | SSRF through custom provider endpoint | SCR-018 | D-49 | Resolved in specification; demonstration pending (SPIKE-3) | [PRD:377](01-prd.md#L377) · [Data model:301](03-data-model.md#L301) · [Architecture:292](02-architecture.md#L292) · [P08:70](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md#L70) · [Scenarios:124](acceptance-scenarios.md#L124) |
| F-14 | Medium | Retention notice on CLI and agent onboarding | SCR-019 | — | Resolved in specification | [PRD:380](01-prd.md#L380) · [OpenAPI:168](contracts/openapi.yaml#L168) · [OpenAPI:101](contracts/openapi.yaml#L101) · [P01:49](ebrain_all_pages_except_page9_mvp1/page01_sign_in.md#L49) · [P08:67](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md#L67) · [Scenarios:125](acceptance-scenarios.md#L125) |
| F-15 | Medium | Grant loss only suspended credentials | SCR-019 | D-45, D-49 | Resolved in specification | [PRD:332](01-prd.md#L332) · [Data model:295](03-data-model.md#L295) · [OpenAPI:72](contracts/openapi.yaml#L72) · [OpenAPI:971](contracts/openapi.yaml#L971) · [Scenarios:126](acceptance-scenarios.md#L126) |
| F-16 | Medium | Device code approved blind | SCR-019 | — | Resolved in specification | [OpenAPI:1089](contracts/openapi.yaml#L1089) · [OpenAPI:2172](contracts/openapi.yaml#L2172) · [P08:66](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md#L66) · [Scenarios:127](acceptance-scenarios.md#L127) |
| F-17 | Medium | In-session proposals vs dispatch; corroboration | SCR-019 | — | Resolved in specification | [PRD:382](01-prd.md#L382) · [Data model:243](03-data-model.md#L243) · [Data model:288](03-data-model.md#L288) · [ADR-002:15](adr/ADR-002-job-execution.md#L15) · [Scenarios:128](acceptance-scenarios.md#L128) |
| F-18 | Medium | Terminal failures could never be reprocessed | SCR-019 | — | Resolved in specification | [PRD:383](01-prd.md#L383) · [Data model:289](03-data-model.md#L289) · [P12:50](ebrain_all_pages_except_page9_mvp1/page12_processing_jobs.md#L50) · [ADR-002:37](adr/ADR-002-job-execution.md#L37) · [Scenarios:129](acceptance-scenarios.md#L129) |
| F-19 | Medium | Transitive dependents served as Accepted | SCR-019 | — | Resolved in specification | [PRD:343](01-prd.md#L343) · [Data model:268](03-data-model.md#L268) · [Scenarios:130](acceptance-scenarios.md#L130) |
| F-20 | Medium | Identity lost when founding event forgotten | SCR-017 | — | Resolved in specification | [Data model:266](03-data-model.md#L266) · [Data model:379](03-data-model.md#L379) · [Scenarios:121](acceptance-scenarios.md#L121) |
| F-21 | Medium | Contract fields missing in data model | SCR-016 | — | Resolved in specification | [Data model:17](03-data-model.md#L17) · [Data model:25](03-data-model.md#L25) · [Data model:24](03-data-model.md#L24) · [OpenAPI:2118](contracts/openapi.yaml#L2118) |
| F-22 | Medium | Member removal had no control or acceptance | SCR-015 | D-42, D-47 | Resolved in specification | [PRD:105](01-prd.md#L105) · [P13:32](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md#L32) · [P13:51](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md#L51) · [UX:76](04-ux.md#L76) · [Scenarios:106](acceptance-scenarios.md#L106) |
| F-23 | Medium | E2-7 needs block before extraction | SCR-019 | — | Resolved in specification | [PRD:357](01-prd.md#L357) · [Data model:245](03-data-model.md#L245) · [Architecture:420](02-architecture.md#L420) · [P09:228](ebrain_page9_mvp2/ebrain_page9_mvp2.md#L228) · [Scenarios:131](acceptance-scenarios.md#L131) |
| F-24 | Medium | Import could not keep original clocks | SCR-019 | D-50 | Resolved in specification | [PRD:358](01-prd.md#L358) · [Data model:247](03-data-model.md#L247) · [P11:55](ebrain_all_pages_except_page9_mvp1/page11_memory_history.md#L55) · [Scenarios:132](acceptance-scenarios.md#L132) |
| F-25 | Medium | Auth accounts retention; identifier lookup | SCR-016 | D-47, D-50 | Resolved in specification; behaviour unverified (SPIKE-2/5) | [Data model:334](03-data-model.md#L334) · [Data model:180](03-data-model.md#L180) · [OpenAPI:720](contracts/openapi.yaml#L720) · [PRD:261](01-prd.md#L261) · [Scenarios:115](acceptance-scenarios.md#L115) · [Scenarios:137](acceptance-scenarios.md#L137) · [Scenarios:136](acceptance-scenarios.md#L136) |

## Added acceptance coverage

| Gap | Scenarios |
|---|---|
| FR-004: creation, roles, removal | [EX-23](acceptance-scenarios.md#L106) · [EX-24](acceptance-scenarios.md#L107) · [EX-27](acceptance-scenarios.md#L110) |
| BR-004 last Owner | [EX-25](acceptance-scenarios.md#L108) |
| BR-037…BR-039 project management | [EX-26](acceptance-scenarios.md#L109) · [EX-27](acceptance-scenarios.md#L110) · [EX-30](acceptance-scenarios.md#L113) |
| P06 upload and event record (FR-054); bundle import (FR-008) | [EX-50](acceptance-scenarios.md#L133) · [EX-49](acceptance-scenarios.md#L132) |
| Replay preview and commit authority (BR-049) | [EX-51](acceptance-scenarios.md#L134) |
| Pilot end to deletion (BR-046) | [EX-52](acceptance-scenarios.md#L135) · [EX-53](acceptance-scenarios.md#L136) |
| Invitations, sealed Forget and lodged requests (review) | [EX-54](acceptance-scenarios.md#L137) · [EX-55](acceptance-scenarios.md#L138) · [EX-56](acceptance-scenarios.md#L139) |
| Blind approval, unauthorized requests, safe deletion (final) | [EX-57](acceptance-scenarios.md#L140) · [EX-58](acceptance-scenarios.md#L141) · [EX-59](acceptance-scenarios.md#L142) |
| Recovery write authorization, invitation control, untrusted bundles (final) | [EX-60](acceptance-scenarios.md#L143) · [EX-61](acceptance-scenarios.md#L144) · [EX-62](acceptance-scenarios.md#L145) |

## Review decisions

| Decision | Subject | Verdict | As applied |
|---|---|---|---|
| D-42 | Removal and demotion | Approved with safeguards | Self-actions included; immutable insert-only audit; documented recovery; no unseal or privilege transfer without explicit acceptance |
| D-43 | Forget on sealed projects | Earlier interpretation rejected | Forget accepted on sealed projects; content-free preview; lodged requests stay pending; completion needs purge, verification and mirror |
| D-44 | Recovery designee | Approved with conditions | Flag on an existing Owner/Admin grant; explicit acceptance of designation and of recovery; no access from the flag; every action audited; promotion route documented |
| D-45 | Pilot shutdown | Approved with clarification | Provisioning, capture and processing disabled; credentials revoked; retraction and Forget continue; data lifecycle table |
| D-46 | Personal sharing and bundle import | Approved | No Personal → Personal share; cross-kind and undeclared bundles explicitly rejected; recorded as intentional scope limitations |
| D-47 | Account enumeration | Revised | Direct member add replaced by invitation and acceptance; no account lookup on the invite path; generic responses; limits |

## Decision trace: review pass

Compared between snapshots taken before and after that pass.

| Decision | Files changed because of it |
|---|---|
| D-42 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [OpenAPI](contracts/openapi.yaml) · [Architecture](02-architecture.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [Scenarios](acceptance-scenarios.md) · [SCR-015](scr/SCR-015-project-sealing-removal-and-owner-grants.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |
| D-43 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [OpenAPI](contracts/openapi.yaml) · [Architecture](02-architecture.md) · [ADR-002](adr/ADR-002-job-execution.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P12](ebrain_all_pages_except_page9_mvp1/page12_processing_jobs.md) · [P14](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md) · [Scenarios](acceptance-scenarios.md) · [SCR-015](scr/SCR-015-project-sealing-removal-and-owner-grants.md) · [SCR-017](scr/SCR-017-forget-snapshot-and-restore-safety.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |
| D-44 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [OpenAPI](contracts/openapi.yaml) · [Architecture](02-architecture.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [Scenarios](acceptance-scenarios.md) · [SCR-015](scr/SCR-015-project-sealing-removal-and-owner-grants.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |
| D-45 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [OpenAPI](contracts/openapi.yaml) · [Architecture](02-architecture.md) · [ADR-002](adr/ADR-002-job-execution.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [UX](04-ux.md) · [P01](ebrain_all_pages_except_page9_mvp1/page01_sign_in.md) · [P06](ebrain_all_pages_except_page9_mvp1/page06_sources.md) · [P08](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md) · [P12](ebrain_all_pages_except_page9_mvp1/page12_processing_jobs.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [P14](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md) · [Scenarios](acceptance-scenarios.md) · [SCR-019](scr/SCR-019-onboarding-lifecycle-and-behaviour-clarifications.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |
| D-46 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [P08](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md) · [Scenarios](acceptance-scenarios.md) · [SCR-018](scr/SCR-018-share-authorization-and-outbound-endpoint-security.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |
| D-47 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [OpenAPI](contracts/openapi.yaml) · [Architecture](02-architecture.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [Scenarios](acceptance-scenarios.md) · [SCR-016](scr/SCR-016-data-model-completeness-and-execution-contexts.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) |

Distinct files changed, excluding this matrix: 21.

## Final owner decisions

| Decision | Subject | Verdict | As applied |
|---|---|---|---|
| D-48 | Sealed-project Forget | Resolves the open contradiction | Blind Owner approval of verified lodged requests; restricted compliance fallback; limitations recorded (BR-052) |
| D-49 | Remaining choices | Confirmed and tightened | Recovery write access authorized at designation and accepted at recovery; BYOK credentials purged at shutdown; website export preserved; self-demotion per role matrix |
| D-50 | Invitations and bundles | Added | Acceptance needs a fresh matching sign-in and a one-time code; bundles untrusted and unverifiable ones rejected; no signing |

## Decision trace: close-out pass

SCR-015 to SCR-019 changed only their status lines.

| Decision | Files changed because of it |
|---|---|
| D-48 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [Architecture](02-architecture.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [OpenAPI](contracts/openapi.yaml) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [P14](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md) · [Scenarios](acceptance-scenarios.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) · [SCR-021](scr/SCR-021-final-owner-decisions-and-close-out.md) |
| D-49 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [Architecture](02-architecture.md) · [ADR-001](adr/ADR-001-stack.md) · [ADR-002](adr/ADR-002-job-execution.md) · [ADR-003](adr/ADR-003-tenancy-and-permissions.md) · [OpenAPI](contracts/openapi.yaml) · [UX](04-ux.md) · [P01](ebrain_all_pages_except_page9_mvp1/page01_sign_in.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P08](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [P14](ebrain_all_pages_except_page9_mvp1/page14_privacy_sharing.md) · [Scenarios](acceptance-scenarios.md) · [SCR-020](scr/SCR-020-stage-1.6-review-decisions.md) · [SCR-021](scr/SCR-021-final-owner-decisions-and-close-out.md) |
| D-50 | [PRD](01-prd.md) · [Data model](03-data-model.md) · [Architecture](02-architecture.md) · [OpenAPI](contracts/openapi.yaml) · [UX](04-ux.md) · [P02](ebrain_all_pages_except_page9_mvp1/page02_choose_workspace.md) · [P08](ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md) · [P11](ebrain_all_pages_except_page9_mvp1/page11_memory_history.md) · [P13](ebrain_all_pages_except_page9_mvp1/page13_organization_settings.md) · [Scenarios](acceptance-scenarios.md) · [SCR-021](scr/SCR-021-final-owner-decisions-and-close-out.md) |

Distinct files changed, excluding this matrix: 22.

## Open items

The SCR-020 contradiction on sealed-project Forget is resolved by [SCR-021](scr/SCR-021-final-owner-decisions-and-close-out.md), with recorded limitations. Technical feasibility stays with the pending spikes.
