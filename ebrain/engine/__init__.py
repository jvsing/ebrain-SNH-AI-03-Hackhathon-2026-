"""The memory engine (S02): a pure, deterministic library behind ebrain.contracts.engine.

No database, network, wall clock or model call. Rule set "mvp-1".
"""

from .apply import apply_changes
from .engine import Engine
from .errors import ForgetTargetNotFound, RevisionConflict
from .query import Ranked, contexts_needed, in_scope, rank_memories
from .rules import RULE_SET_VERSION

__all__ = [
    "RULE_SET_VERSION",
    "Engine",
    "ForgetTargetNotFound",
    "Ranked",
    "RevisionConflict",
    "apply_changes",
    "contexts_needed",
    "in_scope",
    "rank_memories",
]
