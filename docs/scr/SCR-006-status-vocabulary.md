# SCR-006: One status vocabulary across Pages 05, 09, 10, 12
Raised by: agent (Stage 1.1 PRD revision)     Task: none (Stage 1)     Status: Approved (Option 1) — applied 2 Dec 2026

## What conflicts or is unclear
- Page 10 and the original edge cases use **quarantined** (a weak claim held out of truth). The Page 09 label table (Accepted, Proposal, Rejected, Disputed, Stale/Needs review, Historical, Pending) has no such label.
- The original cases (E2-2, FB S6) require a corrected false report to be recorded distinctly from a past world state. No page has a claim label for this. PRD B0 adds **Retracted** for claims. Page 06 already uses "retracted" for sources.
- The original cases use STALE. Page 09 merges it into "Stale / Needs review". The PRD keeps that single label, with a reason (dependency changed / evidence aged).
- Page 12 job states lack the reason "waiting for active runtime — action required" (BR-034, FR-020). The Page 05 receipt shows only PENDING.

## Options (with consequences)
1. Adopt the PRD B0 vocabulary on all pages: add Quarantined and Retracted to the Page 09 §7 table and Page 10, and add the PENDING reason to Pages 05 and 12.
2. Map Quarantined onto "Needs review". That loses the "never accepted" vs "was accepted" distinction the original cases test. Not recommended.

## Recommendation
Option 1.

## Decision (human fills):
Owner approved Option 1 (2 Dec 2026).

## Docs updated in PR:
Applied (specification-only change, 2 Dec 2026): `docs/ebrain_page9_mvp2/ebrain_page9_mvp2.md` §7 (labels; D-15 example fix), `docs/ebrain_all_pages_except_page9_mvp1/page10_conflicts.md`, `docs/ebrain_all_pages_except_page9_mvp1/page05_add_memory.md`, `docs/ebrain_all_pages_except_page9_mvp1/page12_processing_jobs.md`, `docs/01-prd.md` B0.
