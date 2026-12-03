# E-BRAIN — Product Brief
**Status:** Core scope approved; stack approved in ADR-001; owner decisions recorded in `docs/01-prd.md` B6 (SCR-004, 2 Dec 2026; SCR-008/009, 3 Dec 2026) | **Release deadline:** 5 Dec 2026, 08:00 IST

## Exact problem statemnt
MemoryMesh: Conflict-Aware Long-Term AI Memory
Problem Statement
AI agents increasingly maintain memories about users, organizations, tasks, and environments.

But conventional memory systems generally treat memory as:

Store
→
Retrieve
→
Generate

Real-world memory is much harder.

Information becomes:

Outdated
Contradictory
Duplicated
Context-dependent
Partially reliable
Temporally invalid
Challenge
Build an AI memory system capable of determining whether a new piece of information should replace, modify, coexist with, or reject an existing memory.

The system should maintain:

Temporal validity
Source provenance
Confidence
Contradictions
Context
Dependency relationships
Example
Memory 1:
“Server A uses Python 3.10.”

Later:
“Server A migrated to Python 3.12.”

The system shouldn't simply append another memory.

It should understand:

Python 3.10
→
historically valid

Python 3.12
→
currently valid

Expected Output
Memory graph
Contradiction engine
Temporal reasoning system
Provenance tracker
Context-aware retrieval
Demonstration involving intentionally conflicting information

## Problem & persona
Developers lose context when switching AI agents, and conventional memory systems retain outdated, conflicting or unreliable knowledge without reliably distinguishing current facts from history. E-BRAIN provides portable, evidence-backed, conflict-aware memory across agents, without mixing private and organizational knowledge.
**Primary persona:** A developer using multiple AI coding agents on existing projects.

## Core journey (7 steps)
1. Open the hosted website, sign in and select/create an authorized workspace.
2. Install the E-BRAIN bridge, authenticate and connect supported agents.
3. Attach an existing repository; preview and approve selected documents, Git metadata and supported past sessions for import.
4. Work in a connected agent (website optional); use its existing authorized runtime to extract facts, decisions, tasks and relationships from permitted session evidence.
5. Resolve incoming facts (accept, replace, modify, corroborate, coexist or reject); preserve provenance, time, confidence and dependencies; reevaluate affected claims.
6. Switch agents; retrieve current scoped context and request evidence; use supported E-BRAIN actions from the agent or website.
7. Verify evidence/history in the website; in MVP 2 explore it through the 3D Knowledge Map.

## MVP cut — three capabilities
1. **MVP 1 — Adoption and portability:** GitHub-distributed CLI/installation, account linking, project attachment, consent-based import/export, connection health and revocation; Claude Code and Codex terminal integrations; Claude web connector and ChatGPT web connector where entitled, otherwise explicit export/import and portable context handoff.
2. **MVP 1 — Shared, isolated intelligence:** Multiple users, personal and organization workspaces, membership/project grants, session capture/retrieval, conflict decisions, temporal history, provenance, confidence and dependency reevaluation. Deliver 13 functional Streamlit pages (01–08 and 10–14); evidence links open authorized textual records before Page 09 is released. Agents use scoped MCP tools for approved website operations. All inference that E-BRAIN dispatches goes through one Adaptive Intelligence Execution path (SCR-008; agent-initiated in-session proposals are validated submissions, SCR-019): the user's own configured API key (BYOK) is primary when set and also works while agents are offline; otherwise the user's own connected agents (BYOI) are the default; otherwise work stays pending. Semantic search uses user-owned embedding compute (local CLI model or the user's own API) with keyword search always available (SCR-009).
3. **MVP 2 — Evidence visualization:** Page 09 monochrome 3D Memory Mesh with four levels, discoverable authorized memories, dynamic clusters/nodes/edges, cross-category links, rotation/zoom/isolation and evidence-focused deep links. Structured 2D map remains Locked — Coming Soon.

**Success metric:** 100% of the 8 release acceptance gates RG-1…RG-8 (defined in `docs/01-prd.md` B7) pass, with real deployed evidence, not simulated integration claims.

## Constraints / exclusions
Public HTTPS website for invited or registered reviewers; private memory, authenticated APIs, tenant isolation, explicit import consent, no secret ingestion, durable storage, no fabricated evidence. Python, FastAPI, LangGraph, Streamlit and Supabase PostgreSQL/Auth are approved in ADR-001. Target zero paid hosting for a 2–3 week pilot and verify 15 concurrent users. E-BRAIN supplies no LLM API key and runs no inference or embedding model on its cloud; users bring their own intelligence (BYOI: connected agents) or optionally their own key (BYOK, never required). If a fresh inference task has no available authorized runtime, preserve input and show pending/action required; do not fabricate results. No billing, Kubernetes, extra agents, broad automatic web-chat surveillance, unrestricted repository ingestion, or 2D graph in this release. Full enterprise hardening and broad-scale guarantees are not implied by a working demo.
