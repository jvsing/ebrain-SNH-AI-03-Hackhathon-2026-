# E-BRAIN — Before G4: Final UX Refinement

**Purpose:** Owner-approved product brief for Claude to turn into an execution-ready `docs/frontend-migration/before_g4/plan.md`. A fresh Codex agent with no previous project context will implement the complete approved scope in one PR. Claude must plan only, not implement, merge or deploy.

## 0. Baseline and scope

- Reported production commit: `9cb09b6` (PR #25). Streamlit remains at `/`; React at `/new/`. Verify current Git state and actual routes without modifying production.
- G0–G3 completed. G4 read-only production checks (27/27) and all 17 owner-reported browser checks passed on the existing build. Pause G4 closure and its pending synthetic write test until this UX refinement is implemented, approved and verified. Do not erase existing test evidence or treat it as proof of the revised UI.
- Read `PROGRESS.md`, migration decisions and plan, release evidence, owner manual, existing React routes/components/styles, auth entry points, API contracts and relevant tests. Locate exact files in the plan; do not guess paths or tool names.
- Scope: sign-in presentation, light-first application theme, information architecture within existing pages, conflict/decision presentation and progressive disclosure. Preserve backend intelligence, API and MCP contracts, CLI/installers, existing authorization, data, privacy and rollback. No new paid services, hosted inference, mobile optimization or unrelated features. Windows desktop is the tested target; macOS remains unverified end to end.

## 1. Task A — Professional sign-in experience

References: `before_g4_references/01-current-sign-in.png`, `02-sign-in-layout-reference.png`, `03-ebrain-logo-reference.png`.

- Replace the current text-heavy login screen with an original E-BRAIN desktop split layout inspired by the supplied Claude sign-in screenshot (layout inspiration only, not a clone).
- Left: E-BRAIN branding using the supplied logo instead of Claude's mark; a short product headline (suggestion: **Your knowledge. Across every agent.**), supporting line, and a single prominent **Sign in with GitHub** action. Keep GitHub as the only offered sign-in method. Do not introduce Google, Apple, email or desktop download buttons.
- Right: a large rounded video panel in place of the reference photograph. Owner will supply the video URL later: **VIDEO_URL = PENDING_OWNER_INPUT**. Do not fabricate the URL, fetch unrelated stock media or commit a large asset without approval. Specify integration, loading/error fallback and asset replacement in the plan. Prefer lightweight, privacy-conscious delivery; muted playback, appropriate controls/pause and reduced-motion support. Do not block sign-in on video availability.
- Preserve the pilot notice prominently before consent/sign-in, not hidden solely inside an accordion. Current pilot ends 26 Dec 2026, 08:00 IST; deletion date 9 Jan 2027, 08:00 IST. Preserve authoritative current notice wording, acknowledgments, privacy warnings and applicable no-export limitation. Keep honest cold-start, session-expiry and platform limitations; do not claim persistence through restarts unless verified. System status and supplementary technical details can fold away. Maintain readable notice text without dominating the page.
- Preserve existing OAuth/PKCE, cookies, callback/deep-link restoration, signed-out/error states, authorization and notice versioning. Identify whether the signed-out entry is shared between React and Streamlit, and plan the smallest safe presentation change that covers `/new/` and the future React root without breaking fallback.
- Use the provided logo as the visual reference; obtain/prepare a clean web-ready transparent asset without stretching or altering the mark. Use dark login styling to complement the reference, subject to accessible contrast.

**Acceptance:** Real GitHub sign-in, refresh, sign-out, consent and record deep links still work; signed-out screen visually matches the split composition, notice remains readable, and missing/broken video never prevents login. No invented supported sign-in providers.

## 2. Task B — Invert the application theme

Reference: `before_g4_references/04-current-home.png`.

Owner wants the opposite of the current all-black workspace: a predominantly WHITE application shell with BLACK emphasis cards.

| Element | Required appearance |
| --- | --- |
| Main page background | White / near-white |
| Sidebar, navigation and surrounding canvas | White, subtle neutral borders |
| Page titles and normal text | Near-black with muted gray secondary text |
| Explore your memory / Knowledge Map hero | Black surface, white text; visible monochrome graph illustration |
| Add Memory and Ask Memory cards | Black surfaces, white text, subdued borders; locked states and copyable prompts preserved |
| Other record pages | Light surfaces, restrained monochrome hierarchy, readable text and consistent spacing |
| 3D Mesh viewport | Preserve the approved renderer and its dark visualization; surrounding panels follow the light shell |

Use reusable design tokens, typography and components. Keep an intentionally restrained black/white/gray aesthetic, minimal borders and no unnecessary gradients or ornamental widgets. Use compact status indicators only where meaningful. Preserve existing optional dark mode if compatible; the light workspace is the primary requested appearance (document any theme preference decision). Do not alter working navigation, onboarding or the locked Add/Ask behavior.

**Acceptance:** A desktop screenshot clearly shows a white shell and dark hero/Add/Ask cards. All text, controls, focus states and icons remain legible. No styling leaks into the Mesh renderer. Consistent appearance across existing pages.

## 3. Task C — Make all pages understandable; Conflicts is the showcase

Reference: `before_g4_references/05-current-conflicts.png`.

The current Conflicts screen repeats raw metadata, confidence, scope, internal codes and verbose explanations in both columns. The user cannot quickly tell what happened, why it matters or how the engine responded. Fix the presentation, not the reasoning engine.

### 3.1 Information hierarchy and progressive disclosure

- Start each page/tab with a short plain-English purpose and a small accessible **How it works** information control. Explain what the page does, how to use it and what its results mean. No large recurring instruction walls.
- Apply a consistent pattern across Home, Connect, Mesh, Activity/Sources, Conflicts, History, Evidence, contextual Add/Forget and other existing screens. Show essential context immediately; reveal technical details through expandable panels, clear buttons and contextual tooltips.
- Use existing information, not fabricated explanations. Keep all evidence, timestamps, source trust, confidence, scope, IDs, reason codes and provenance accessible on demand. Never hide warnings or irreversible-action consequences behind optional disclosure.

### 3.2 Conflicts: explain WHAT, WHY, HOW

Design a compact conflict overview with the subject/property, human-readable status, project/context and the two competing values. Show what is known at a glance. Example from the supplied screen: Payments queue region — `ap-south-1` versus `eu-west-1`.

Suggested presentation (derive actual wording and state from the engine):

- **What happened?** Two sources disagree about the same queue's region.
- **Why is it unresolved?** Both sources have equal standing; neither has sufficient evidence to win.
- **What happens next?** New qualifying evidence can change the result. The product does not arbitrarily pick a winner.

Display actual side-by-side values, source/trust summary and a concise reason. Provide expandable evidence for each side, timeline/history and technical decision details. Keep existing evidence links and **Add evidence** workflow. Clearly show unknown scope/time as unknown, not a fabricated value. Preserve legitimate disputed, quarantined, historical, accepted and needs-review distinctions. No manual winner-selection control or unapproved resolution action.

### 3.3 Explain the contradiction engine's decisions

Inventory the actual action enums, statuses, hints and reason codes in the current engine/API. Plan a reusable plain-language decision component for actual recorded outcomes across Conflicts, History, Evidence and submission previews. Keep actions distinct from record statuses and input hints.

| Owner terminology | Suggested user-facing explanation (verify actual semantics) |
| --- | --- |
| REPLACE | New evidence establishes a replacement; the previous value remains in history. |
| MODIFY | Existing knowledge is refined or updated according to the engine's rules. |
| COEXIST | Values can both remain valid in their applicable contexts. |
| REJECT | A proposed claim did not meet the acceptance rules. |
| CORROBORATE | Additional qualifying evidence supports existing knowledge. |

Include ACCEPT, DISPUTE, QUARANTINE, dependency/Needs review, and any other actual outcomes where relevant. Use backend-returned reasons and provenance to explain **why** each decision happened, what changed, and which evidence supports it. Display the original technical code under Details. Do not show all action types as clickable buttons, imply unsupported manual overrides or present a decision absent from the actual record. If an outcome is not currently exposed, document the limitation instead of fabricating it or changing the backend in this UX-only PR.

**Acceptance:** A first-time desktop user can understand a conflict and its next step without expanding technical details, and can inspect both quotes and the real engine reason when desired. A replacement, corroboration and other supported outcomes have consistent explanations wherever actually available. No raw jargon dominates the default view, no evidence is lost, no change to engine decisions.

## 4. Claude's planning deliverable

Create `docs/frontend-migration/before_g4/plan.md` and a short fresh-agent startup prompt. Store the owner decisions and the five supplied reference images (or stable approved repository-relative reference paths) alongside the plan; retain the pending video input explicitly. Do not commit private screenshots containing real user data or large videos; use these supplied design references only after checking their contents. The plan must stand on its own without this chat.

For each of A, B and C provide: exact relevant file paths, current behavior, target component/layout and UI states, implementation steps, actual API fields/actions used, acceptance tests, edge cases and definition of done. Include a compact page inventory and decision-label mapping, desktop visual specifications (tokens/layout/spacing/typography), dependency-aware tasks, screenshot review checkpoints, and one-PR integration instructions. Ask only essential unresolved product questions; the missing video link must not block unrelated planning. Record decisions/assumptions separately in the existing decision record. No implementation by Claude.

## 5. Fresh Codex execution and release boundaries

- Branch from verified latest `origin/main`; preserve unrelated work. Implement all three approved UX tasks in one focused PR. No backend logic, database schema, authentication behavior, API/MCP contract or renderer rewrite. No new paid dependencies. Preserve Streamlit fallback and React `/new/` routing.
- Test real UI states against representative synthetic data; capture before/after desktop screenshots (e.g. 1280×800 and 1440×900). Check accessibility, keyboard interaction, reduced motion, media failure, disclosure states, actual decision labels, evidence navigation and dark/light contrast. Run targeted browser tests and consolidated applicable regression, frontend build/type/lint/contract and packaging checks. Report exact results and unverified items.
- Do not claim old G4 browser results prove the changed UI. Re-run affected local and live tests at the appropriate gates, including sign-in, refresh, notice, deep links, privacy, Home, Connect, Conflicts, History, Evidence and Mesh. Keep all existing data and credentials safe.
- Open one PR with green CI. No merge, deployment, Render changes or production writes/Forget without separate owner approval and a newly approved deployment window (the previous cutoff has passed). Do not touch existing production merely to inspect screenshots.
- Update `PROGRESS.md`, release evidence, decision log and owner manual. After approved deployment and affected G4 checks, finish the previously pending synthetic acceptance and ID comparison. Then proceed to G5–G8 under their existing approval gates. Final handoff must distinguish implementation completion from production verification.
