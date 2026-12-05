# 03 — Data architecture

Physical source: `ebrain/db/migrations/versions/0002_mvp_memory.py` (16 tables) and `ebrain/db/migrations/versions/0001_skeleton.py`. The diagram below is logical, not an exhaustive physical schema.

```mermaid
erDiagram
  USER_PROFILE ||--o| WORKSPACE : owns_personal
  WORKSPACE ||--o| MEMORY_SESSION : contains
  WORKSPACE ||--o| ASSERTION : contains
  MEMORY_SESSION ||--o| EVIDENCE_ITEM : source_of
  EVIDENCE_ITEM ||--o| ASSERTION : supports
  ASSERTION ||--o| CLAIM : expresses
  CLAIM ||--o| CLAIM_VERSION : versioned_by
  CLAIM ||--o| CLAIM_SUPPORT : backed_by
  CLAIM ||--o| CLAIM_RELATION : relates_to
  WORKSPACE ||--o| MEMORY_EVENT : ordered_log
  WORKSPACE ||--o| SUBMISSION_RECEIPT : idempotency
  EVIDENCE_SNAPSHOT ||--o| EVIDENCE_SNAPSHOT_ITEM : contains
  FORGET_OPERATION ||--o| FORGET_EXCLUSION : keyed_by
  SUBMISSION_RECEIPT ||--o| AUDIT_EVENT : audited_by
```

Physical tables: `user_profile`, `workspace`, `memory_session`, `evidence_item`, `assertion`, `memory_event`, `claim`, `claim_version`, `claim_support`, `claim_relation`, `submission_receipt`, `evidence_snapshot`, `evidence_snapshot_item`, `forget_operation`, `forget_exclusion`, `audit_event`.

## Questions the model answers

| Concept | Where it lives | Notes |
|---|---|---|
| Tenant and scope | `workspace`, `user_profile`; project is a memory label | RLS policy `own_rows` is enabled **and forced** on every table (`0002_mvp_memory.py:280-292`); `ebrain_app` is a non-superuser role that cannot bypass RLS (`ebrain/db/access.py:85-88`) |
| Evidence | `memory_session` → `evidence_item` | Append-only source; excerpt must exist in the cited evidence |
| Memory version | `claim_version` | What was believed at each version; relations in `claim_relation` |
| Decision history | `memory_event`, `audit_event` | One monotonic sequence per workspace; `event_head_seq` on `workspace` |
| Confidence | Claim/support records | Derived from independent sources and trust class by rule set `mvp-1` |
| Valid time | Claim/version intervals | When the fact was true in the world; half-open `[start, end)` in `engine/intervals.py` |
| Known time | Event commit time | When E-BRAIN learned it; independent of valid time |
| Derived projections | Computed by `ebrain/engine/query.py:27-118` | **No stored projection table**; status, staleness and overrides are derived at query time from authoritative records |

## Indexing

- Retrieval is keyword matching done by the engine in memory (`ebrain/engine/query.py`). The schema also has a generated `claim.search` column with a GIN index, which the code does not query yet.
- pgvector, embedding profiles and semantic re-ranking are **planned**: no extension, column or dependency exists in this build (`docs/known-limitations.md` V1; `docs/archive/02-architecture.md` §7).

## Forget and the immutable-history trade-off

Forget operates in two layers (`ebrain/engine/forget.py:42-278`, `ebrain/api/service.py:319-363`):

1. A `forget_operation` blocks affected content atomically and writes content-free `forget_exclusion` entries keyed by HMAC fingerprints.
2. A purge removes content and quotes; replay at any cutoff skips forgotten IDs while keeping identity seeds.

The trade-off: authoritative history is append-only and replayable, but meaningful deletion must still remove content. The code resolves this with keyed exclusion stubs rather than rewriting events. Limitations: the ledger mirror/store and free-plan backup residue are unverified (`docs/archive/02-architecture.md` §5, SPIKE-5); deleting an auth account does not delete its E-BRAIN data (`docs/known-limitations.md` F2).
