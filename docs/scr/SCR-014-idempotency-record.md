# SCR-014: Persistent idempotency record for creation operations (Stage 1.5 API contract)
Raised by: agent (Stage 1.5 API contract)     Task: none (Stage 1)     Status: Owner approved — applied 3 Dec 2026

## What conflicts or is unclear
BR-028 and NFR-008 require that a retry never repeats a write. The contract's `createOrganization` and `createProject` have no natural key, so they take an `Idempotency-Key` header. The accepted data model (`03-data-model.md`) stores idempotency keys for manifests, events and jobs, but has no column or table for workspace or project creation. Without one, a retry after a lost response could create a second Organization or project.

## Options (with consequences)
- A: Remove the header and accept duplicates on retry. This breaks BR-028 and NFR-008.
- B: Make project names unique per workspace as a natural key. This is a new business rule, and it does not cover Organization creation.
- C (chosen): A minimal persistent idempotency record, written atomically with the created resource.

## Decision (owner, 3 Dec 2026; D-35)
1. A new control table, `idempotency_record`, covers creation operations without a natural key (S01: `createOrganization`, `createProject`).
2. **Isolation.** A key is unique within (principal, operation, scope). The scope is the workspace for project creation, and the principal alone for Organization creation.
3. **Fingerprint.** The record stores a hash of the canonical request. Reusing the same key with a different payload returns 409 `IDEMPOTENCY_KEY_REUSED`, and nothing is written.
4. **Atomicity.** The record and the resource are created in one transaction. A repeated identical request returns the original resource and creates nothing.
5. **Current authorization on replay.** The record stores only the resource reference and status, never a response body or content. A replay re-reads the resource through the caller's current authorization. If access was lost, the result is 404, as for any ungranted resource.
6. **Bounded retention.** Records expire and are cleared continuously. The exact duration belongs to the S01 slice spec. All records are deleted at retention deletion (FR-050).
7. The `Idempotency-Key` header stays required on these operations.

## Docs updated in PR
- `docs/03-data-model.md`: status line; table count 34 → 35; `idempotency_record` entity row; §3 uniqueness; §11 retention; §13 table introduction (identity slice).
- `docs/01-prd.md`: B6 decision D-35.
- `docs/contracts/openapi.yaml`: `Idempotency-Key` semantics.
