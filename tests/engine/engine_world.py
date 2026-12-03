"""Shared harness of the engine tests: fixed UTC clocks, sequential identifiers, recorded submissions.

All data is synthetic. The recorded candidates are regression fixtures; they prove nothing about a live agent.
Every applied change is checked against the invariants that persistence relies on.
"""

from datetime import UTC, datetime
from itertools import count
from uuid import UUID

from ebrain.contracts.engine import ChangeSet, Clocks, MemoryAt, WorkspaceState
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ClaimLayer, ClaimStatus, ForgetTargetKind, RelationType
from ebrain.engine import Engine, apply_changes, intervals

KEY = bytes(range(32))


def day(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def evidence(ref: str, content: str, kind: str = "DOCUMENT", **extra: object) -> dict:
    return {"ref": ref, "source_kind": kind, "source_label": f"SYNTHETIC {kind.lower()}", "content": content, **extra}


def claim(subject: str, predicate: str, value: str, ref: str = "e", **extra: object) -> dict:
    return {"subject": subject, "predicate": predicate, "value": value, "evidence_ref": ref, **extra}


def depends(subject: str, predicate: str, **scope: str) -> dict:
    return {"subject": subject, "predicate": predicate, "scope": scope}


class World:
    def __init__(self) -> None:
        self.engine = Engine()
        self.state = WorkspaceState()
        self._ids = count(1)
        self._sessions = count(1)

    def new_id(self) -> UUID:
        return UUID(int=next(self._ids))

    def submission(
        self,
        items: list[dict],
        candidates: list[dict],
        session: str | None = None,
        project: str = "general",
        agent: str = "DEMO",
        **extra: object,
    ) -> Submission:
        number = next(self._sessions)
        content = {item["ref"]: item["content"] for item in items}
        filled = [{**c, "excerpt": c.get("excerpt", content.get(c["evidence_ref"]))} for c in candidates]
        return Submission.model_validate(
            {
                "session": {
                    "agent_kind": agent,
                    "external_session_id": session or f"synthetic-{number}",
                    "project": project,
                },
                "evidence": items,
                "candidates": filled,
                "idempotency_key": f"synthetic-key-{number}",
                **extra,
            }
        )

    def submit(self, at: str, items: list[dict], candidates: list[dict], **extra: object) -> ChangeSet:
        changes = self.engine.submit(
            self.state,
            self.submission(items, candidates, **extra),
            known_at=day(at),
            new_id=self.new_id,
            fingerprint_key=KEY,
        )
        self.apply(changes)
        return changes

    def say(self, at: str, content: str, *candidates: dict, kind: str = "DOCUMENT", **extra: object) -> ChangeSet:
        """One evidence item named 'e' with its candidates."""
        item = {k: extra.pop(k) for k in ("declared_trust", "origin_ref", "is_ebrain_echo") if k in extra}
        if "derived_from" in extra:
            item["derived_from_evidence_id"] = str(extra.pop("derived_from"))
        return self.submit(at, [evidence("e", content, kind, **item)], list(candidates), **extra)

    def forget(self, kind: ForgetTargetKind, target: UUID, at: str) -> ChangeSet:
        plan = self.engine.plan_forget(self.state, kind, target)
        changes = self.engine.forget(self.state, plan, known_at=day(at), new_id=self.new_id, fingerprint_key=KEY)
        self.apply(changes)
        return changes

    def apply(self, changes: ChangeSet) -> None:
        self.state = apply_changes(self.state, changes)
        check_invariants(self.state)

    def at(
        self, valid: str, known: str | None = None, evaluated: str | None = None, project: str | None = None
    ) -> tuple[MemoryAt, ...]:
        known = known or valid
        return self.engine.memories_at(self.state, Clocks(day(valid), day(known), day(evaluated or known)), project)

    def values(
        self,
        valid: str,
        known: str | None = None,
        evaluated: str | None = None,
        project: str | None = None,
        status: ClaimStatus | None = ClaimStatus.ACCEPTED,
        subject: str | None = None,
        predicate: str | None = None,
    ) -> list[str]:
        return sorted(
            m.claim.value
            for m in self.at(valid, known, evaluated, project)
            if (status is None or m.status is status)
            and (subject is None or m.claim.subject_norm == subject)
            and (predicate is None or m.claim.predicate == predicate)
        )

    def memory(self, memories: tuple[MemoryAt, ...], value: str) -> MemoryAt:
        found = [m for m in memories if m.claim.value == value]
        assert len(found) == 1, [(m.claim.value, m.status) for m in memories]
        return found[0]

    def claims(self, value: str | None = None) -> list:
        return [c for c in self.state.claims if not c.forgotten_at and (value is None or c.value == value)]

    def relations(self, kind: RelationType) -> list[tuple[str, str]]:
        names = {c.id: c.value for c in self.state.claims}
        return sorted(
            (names[r.from_claim_id], names[r.to_claim_id])
            for r in self.state.relations
            if r.type is kind and r.ended_seq is None
        )

    def current(self, claim_id: UUID) -> list:
        rows = [v for v in self.state.versions if v.claim_id == claim_id and v.known_to is None]
        return sorted(rows, key=lambda v: intervals.span(v.valid_from, v.valid_to))

    def versions_everywhere(self, value: str) -> set[ClaimStatus]:
        ids = {c.id for c in self.state.claims if c.value == value}
        return {v.status for v in self.state.versions if v.claim_id in ids}


def decisions(changes: ChangeSet) -> list[tuple[str, str]]:
    return [(d.action.value, d.reason_code) for d in changes.decisions if d.candidate_index is not None]


def notices(changes: ChangeSet) -> list[str]:
    return sorted(n.code for n in changes.notices)


def check_invariants(state: WorkspaceState) -> None:
    ids = [r.id for r in (*state.sessions, *state.evidence, *state.assertions, *state.claims, *state.versions)]
    assert len(ids) == len(set(ids)), "duplicate record id"
    pairs = [(s.claim_id, s.assertion_id) for s in state.supports]
    assert len(pairs) == len(set(pairs)), "duplicate support"
    claims = {c.id: c for c in state.claims}
    assert all(s.claim_id in claims for s in state.supports)
    assert all(r.from_claim_id in claims and r.to_claim_id in claims for r in state.relations)
    open_rows = [v for v in state.versions if v.known_to is None]
    for v in open_rows:
        assert not claims[v.claim_id].forgotten_at, "forgotten claim keeps an open version"
        assert v.valid_from is None or v.valid_to is None or v.valid_from < v.valid_to
    for i, first in enumerate(open_rows):
        for second in open_rows[i + 1 :]:
            a, b = claims[first.claim_id], claims[second.claim_id]
            overlap = intervals.intersect(
                [intervals.span(first.valid_from, first.valid_to)],
                [intervals.span(second.valid_from, second.valid_to)],
            )
            if a.id == b.id:
                assert not overlap, "one claim has overlapping current versions"
            elif (
                a.slot_key == b.slot_key
                and a.layer is b.layer is ClaimLayer.BASE
                and first.status is second.status is ClaimStatus.ACCEPTED
                and not a.value.startswith("not ")
                and not b.value.startswith("not ")
            ):
                assert not overlap, f"two accepted values at once: {a.value} / {b.value}"
