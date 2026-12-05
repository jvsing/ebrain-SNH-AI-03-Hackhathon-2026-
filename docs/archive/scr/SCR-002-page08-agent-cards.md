# SCR-002: Page 08 Agent Bridge — agent set and connected vs active display
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- `page08_agent_bridge.md` lists Claude Code, Cursor, Hermes Agent and OpenClaw cards.
- The brief and the owner decision require Claude Code, Codex, Claude Web and ChatGPT Web, and exclude extra agents. Other agents get generic transcript import only (PRD FR-013–015, FR-037).
- Page 08 shows one "State" field. PRD FR-010 / BR-034 require connection state and runtime activity (active now / last active) as separate fields, so "Connected" is never read as "processing will happen".
- Capture consent becomes per project and revocable, followed by automatic processing (FR-049, D-04).

## Options (with consequences)
1. Replace the cards with Claude Code, Codex, Claude Web, ChatGPT Web and "Other agent (import only)". Add a runtime-activity field and a per-project capture consent toggle. Web cards state plan/admin limits and fallbacks.
2. Keep the old cards. That contradicts the brief and the owner decision.

## Recommendation
Option 1.

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026).

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/ebrain_all_pages_except_page9_mvp1/page08_agent_bridge.md`, `docs/ebrain_all_pages_except_page9_mvp1/page03_workspace_home.md` (connection vs runtime), `docs/ebrain_all_pages_except_page9_mvp1/page07_sessions_memories.md` (captured vs imported), `docs/ebrain_page9_mvp2/ebrain_page9_mvp2.md` §0/§8 (agent set). Note: Page 07 had no 'Connected' label; only its session-isolation wording changed.
