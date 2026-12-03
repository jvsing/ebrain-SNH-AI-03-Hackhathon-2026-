# SCR-011: Owner clarifications made when ADR-002…004 were accepted
Raised by: agent (Stage 1.2 ADR review)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
Drafting ADR-002…004 surfaced wording gaps in approved texts. None of them blocks the work.
1. **Lost lease.** PRD B0 and `02-architecture.md` §4 always return the job to `PENDING`. FR-019, EX-17 and §9 allow `PENDING` or `FAILED`.
2. **Forgotten input.** §4 returns a job whose input was forgotten to `PENDING`, which would re-queue forgotten content (BR-020).
3. **Retry.** FR-040 offers a Retry for a failed call, while PRD B5 excludes manual job retry.
4. **Embedding bounds.** NFR-013 bounds only local embedding batches. BYOK embedding work is not mentioned.
5. **Inference hosting.** "No cloud-side embedding inference" (BR-026) and "its cloud runs no LLM or embedding inference" (§4) could be read as forbidding backend calls to the user's own BYOK provider, which SCR-008/009 allow.
6. **ADR-001.** Superseded text is annotated inline, but it still reads as current at a glance.

## Options (with consequences)
- A: Leave the texts as they are, and let the ADRs and slice specs resolve the gaps. The approved specs would keep contradicting each other.
- B (recommended): Make narrow wording corrections, with no change in scope.

## Recommendation
Option B.

## Decision (owner, 3 Dec 2026)
1. A lost lease returns the job to `PENDING` only while it is still eligible for retry (attempts remain). Otherwise the job becomes `FAILED`.
2. A job whose input is forgotten terminates permanently as `FAILED` with reason `INPUT_FORGOTTEN`. It is never re-queued, and the error record holds no sensitive content.
3. Page/API request Retry is allowed and never repeats a write (BR-028). Manual processing-job retry stays out of scope.
4. Both local and BYOK embedding workloads are bounded. Exact limits belong to the retrieval slice spec.
5. E-BRAIN does not host or fund LLM or embedding inference. The backend may send requests to external providers using the user's own BYOK credentials.
6. Superseded ADR-001 decisions are clearly marked, with references to their replacements.
7. BYOK embedding execution details (executor job or capped direct call) are deferred to the retrieval slice spec.
8. The pending-spike register lists all six spikes, including SPIKE-4 (Page 09 visualization).

## Docs updated in PR:
- `docs/01-prd.md`: B0 job states, NFR-013, BR-026, B5.
- `docs/02-architecture.md`: §4 (execution order, job execution boundary), §9 (failure table).
- `docs/adr/ADR-001-stack.md`: superseded markers, inference-hosting wording, spike register, ADR references.
- `docs/adr/ADR-002…004`: accepted, with these clarifications included.
