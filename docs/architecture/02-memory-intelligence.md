# 02 — Memory intelligence architecture

## Conventional memory vs E-BRAIN

```mermaid
flowchart LR
  A[Incoming information] --> B[Store memory]
  B --> C[Retrieve memory]
  C --> D[Generate response]

  E[Incoming information] --> F[Identify existing knowledge]
  F --> G[Detect contradictions]
  G --> H[Evaluate evidence &amp; trust]
  H --> I[Resolve conflict]
  I --> J[Preserve temporal history]
  J --> K[Retrieve verified memory]
```

This is a conceptual contrast with simple store-and-retrieve memory, not a claim that every competing product lacks conflict handling.

## The five resolution operations (verified in the shipped rule set `mvp-1`)

| Operation | Responsibility | Implementation evidence |
|---|---|---|
| REPLACE | Supersede outdated information; old value becomes HISTORICAL with its valid interval closed | `ebrain/engine/submit.py:319-402`, `engine/commit.py:195-323`; live conflict walkthrough in `docs/archive/progress-history.md` §5 T3 |
| MODIFY | Update part of an existing memory; more specific knowledge refines the earlier claim | `normalize.slot_key`, `projection.project_slot`, explanation `REFINED` in `engine/rules.py:57-101` |
| COEXIST | Keep both facts when context or time differs (`DIFFERENT_CONTEXT`, `TEMPORARY_OVERRIDE`) | `engine/rules.py`; `TemporalKind.OVERRIDE` in `ebrain/contracts/vocabulary.py:45-48` |
| REJECT | Stop invalid, echoed, secret-bearing or insufficiently trusted input from becoming accepted knowledge | `engine/screening.py:75-99`, `engine/submit.py:475-489`, `engine/rules.py:96-100` |
| CORROBORATE | Add independent support and lift confidence without inventing a new fact | `SOURCE_TRUST`, `TRUST_LEVEL`, `CONFIDENCE_BASIS` in `engine/rules.py:14-46` |

Quarantine and Dispute are holding states, not wins: equal-standing sources stay Disputed — **E-BRAIN does not pick a winner** (`docs/reviewer-notes.md` §3).

## Decision inputs

```mermaid
flowchart LR
  S[Submission + existing claim] --> T[Source trust class]
  S --> C[Confidence from independent support]
  S --> E[Evidence: excerpt must exist]
  S --> V[Valid time: when it was true]
  S --> N[Known time: when E-BRAIN learned it]
  T --> R[Versioned rules mvp-1]
  C --> R
  E --> R
  V --> R
  N --> R
  R --> D[Resolution + reason code]
  D --> CS[ChangeSet: dry run]
  CS --> CM[Atomic commit: events + derived state]
```

Rule constants live in `ebrain/engine/rules.py`: `RULE_SET_VERSION = "mvp-1"`, `SOURCE_TRUST`, `TRUST_LEVEL`, `STALE_AFTER` (180 days), `COPY_MIN_CHARS` (40), `DECAYED`, and fixed `EXPLANATIONS` sentences. Explanations deliberately contain no submitted content, so they stay safe after a Forget.

## Temporal reasoning

- **Valid time** = when the fact was true in the world. **Known time** = when E-BRAIN learned it. They are independent (`docs/archive/02-architecture.md` §6).
- Intervals are half-open `[start, end)` with unbounded sentinels; `union`, `subtract`, `intersect` are implemented in `ebrain/engine/intervals.py:1-48`.
- A replacement closes the old interval (`…, T2`) and keeps it as HISTORICAL; history at 1 Jun 2026 was checked live (`docs/archive/progress-history.md` §5 T3 item 6).
- Overrides win only inside their stated valid range (`TemporalKind.OVERRIDE`).

## Self-healing

1. A correction or retraction is committed as an event (`EventType.ASSERTION_ADDED`, `REEVALUATED`, `FORGOTTEN`).
2. `commit._heal` and `dependents_of_slots` mark dependent claims `NEEDS_REVIEW` (`ebrain/engine/commit.py:195-323`).
3. Re-evaluation outcomes are recorded: `REEVAL_RECONFIRMED`, `REEVAL_CHANGED`, `REEVAL_STILL_NEEDS_REVIEW` (`engine/rules.py:53-55`).
4. Old values remain available as history rather than being silently overwritten.

Limit: dependencies exist only when an agent declares `depends_on`; the bridge instructions do not currently ask for it (`docs/known-limitations.md` M4). A replay harness and declared dependencies on assertions remain planned.

## How the engine actually decides (the mechanism behind the five operations)

```mermaid
flowchart TD
  A[Incoming memory + existing claims] --> B[Claim matching: identity.resolve_subject, normalize.slot_key, alias + scope]
  B --> C[Conflict detection: same slot, differing value, overlap of valid intervals]
  C --> D[Evaluation: SOURCE_TRUST / TRUST_LEVEL, independent roots, confidence, valid + known clocks]
  D --> E[Versioned deterministic rules mvp-1: _classify in engine/submit.py]
  E --> F1[REPLACE] & F2[MODIFY] & F3[COEXIST] & F4[REJECT] & F5[CORROBORATE]
  F1 --> G[ChangeSet: reason code + explanation]
  F2 --> G
  F3 --> G
  F4 --> G
  F5 --> G
  G --> H[commit.finalize: event, claim versions, relations]
  H --> I[Dependent claims found via depends_on edges → Needs review → re-evaluated]
```

- **Matching:** `identity.resolve_subject`, `normalize.slot_key`, `Book.project` / `projection.project_slot` (`ebrain/engine/submit.py:319-402`). Ambiguous subject or context is held, not guessed (`AMBIGUOUS_SUBJECT`, `AMBIGUOUS_CONTEXT`).
- **Conflict detection:** same slot with a different normalized value and overlapping half-open intervals; negation, correction, override and different-context cases are classified separately in `_classify` (`submit.py:246-307`).
- **Confidence:** source kind maps to trust class (`SOURCE_TRUST`), trust levels are ordered (`TRUST_LEVEL`), independent support raises the band, and age decays it at query time (`DECAYED`, `STALE_AFTER`). A verbatim copy of at least `COPY_MIN_CHARS` shares the original independence root.
- **Operation choice:** the rule set decides; `ChangeHint` from the submitter is only a hint and never forces an outcome (`BR-009`, `contracts/vocabulary.py:50-56`). Equal-standing disagreement becomes Disputed; insufficient trust becomes Quarantined or Rejected.
- **Simultaneous updates:** a submission idempotency key plus receipt replay deduplicates retries; one workspace event sequence serializes commits; a stale revision raises a revision conflict rather than a lost update (`ebrain/api/service.py:117-143`, `db/store.py:240-284`).
- **Dependents:** found from declared `depends_on` edges only. Undeclared dependents are not healed automatically (`known-limitations.md` M4).

## Provenance and proof

- Every candidate is tied to an excerpt and an execution source; an E-BRAIN echo is never an independent root (`BR-013`).
- `Engine.submit()` is a dry run returning decisions and notices only (`ebrain/engine/engine.py:19-29`); `commit.finalize` performs the durable change.
- Reason codes and fixed explanation sentences make a decision auditable without revealing submitted content.
- Evidence on Demand snapshots supporting, opposing and missing records with IDs; a forwarded link re-checks the viewer's grants (`ebrain/api/service.py:198-209,285-306`).

Measured on 4 Dec 2026 at `60918a4`: 84/84 live acceptance checks (including conflicts, history, evidence, Forget), 26/26 tenant-isolation checks, 511 local tests, live median 0.28 s per acceptance request.
