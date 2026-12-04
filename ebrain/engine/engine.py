"""The MemoryEngine implementation: a pure library with injected clocks and identifiers."""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from ebrain.contracts.engine import ChangeSet, Clocks, ForgetPlan, MemoryAt, WorkspaceState
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ForgetTargetKind

from . import forget as forgetting
from . import query, rules
from . import submit as submitting


class Engine:
    rule_set_version: str = rules.RULE_SET_VERSION

    def submit(
        self,
        state: WorkspaceState,
        submission: Submission,
        *,
        known_at: datetime,
        new_id: Callable[[], UUID],
        fingerprint_key: bytes,
    ) -> ChangeSet:
        """A dry run returns decisions and notices only, so there is nothing that could be stored."""
        return submitting.submit(state, submission, known_at=known_at, new_id=new_id, fingerprint_key=fingerprint_key)

    def plan_forget(self, state: WorkspaceState, kind: ForgetTargetKind, target_id: UUID) -> ForgetPlan:
        return forgetting.plan_forget(state, kind, target_id)

    def forget(
        self,
        state: WorkspaceState,
        plan: ForgetPlan,
        *,
        known_at: datetime,
        new_id: Callable[[], UUID],
        fingerprint_key: bytes,
    ) -> ChangeSet:
        return forgetting.forget(state, plan, known_at=known_at, new_id=new_id, fingerprint_key=fingerprint_key)

    def memories_at(self, state: WorkspaceState, clocks: Clocks, project: str | None = None) -> tuple[MemoryAt, ...]:
        return query.memories_at(state, clocks, project)
