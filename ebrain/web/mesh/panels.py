"""Browser data of the Mesh Find and detail panels (docs/archive/memory-mesh-v2.md sections 3.4 to 3.6 and 4.4).

Pure functions: contract views in, plain JSON values out. Every text is a stored field, the person's own
question and scope, or one of the fixed messages below. Nothing is explained, summarised or guessed here.
Links are passed on as offered; the component hardens them like every other link.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from ebrain.contracts import views as v
from ebrain.contracts.graph import GraphPayload, NodeKind
from ebrain.contracts.vocabulary import SupportRole
from ebrain.web import logic

MAX_QUOTES = 3

BAD_SEARCH_TEXT = "That search could not be run."
SEARCH_UNAVAILABLE_TEXT = "Search is unavailable. Try again."
CHANGED_TEXT = "Your memory changed since this search. Search again."
GONE_TEXT = "Part of what answered this is no longer available."
NO_RECORD_TEXT = "This record is not available."


@dataclass(frozen=True)
class Found:
    """What a page may remember of one find between runs: no quote, label or value (section 3.5)."""

    request: v.AskRequest
    snapshot_id: UUID
    answer_ids: tuple[UUID, ...]
    needs_context: tuple[str, ...]  # project and scope names to choose from
    unknown: bool


def remember(request: v.AskRequest, result: v.AskResult) -> Found | None:
    """None when the answer has no stored snapshot: there is then nothing that could be shown with quotes."""
    if result.snapshot_id is None:
        return None
    return Found(
        request=request,
        snapshot_id=result.snapshot_id,
        answer_ids=tuple(memory.memory_id for memory in result.answers),
        needs_context=tuple(result.needs_context),
        unknown=result.unknown,
    )


def _asked(request: v.AskRequest) -> dict[str, Any]:
    return {"question": request.question, "project": request.project, "scope": dict(request.scope)}


def find_message(seq: int, message: str, request: v.AskRequest | None = None) -> dict[str, Any]:
    """A find that shows only a message. A rejected request is not repeated back, so it passes none."""
    return {"seq": seq, **(_asked(request) if request else {}), "message": message}


def find_data(seq: int, found: Found, snapshot: v.Snapshot, graph: GraphPayload) -> dict[str, Any]:
    """The answer as stored in its snapshot, marked with what the graph in view holds.

    A snapshot that is no longer whole, or is not this find's, gives the message alone: never a part of it.
    """
    stored = _stored_answers(snapshot)
    if (
        snapshot.unavailable
        or snapshot.snapshot_id != found.snapshot_id
        or any(memory_id not in stored for memory_id in found.answer_ids)
    ):
        return find_message(seq, GONE_TEXT, found.request)
    in_view = {node.memory_id for node in graph.nodes if node.kind is NodeKind.MEMORY}
    return {
        "seq": seq,
        **_asked(found.request),
        "unknown": found.unknown,
        "needs_context": list(found.needs_context),
        "answers": [_answer(*stored[memory_id], memory_id in in_view) for memory_id in found.answer_ids],
        "evidence_path": f"/?snapshot={found.snapshot_id}",
        "message": None,
    }


def _stored_answers(snapshot: v.Snapshot) -> dict[UUID, tuple[v.MemorySummary, list[v.EvidenceView]]]:
    """Each memory item of a snapshot with the evidence items that follow it."""
    found: dict[UUID, tuple[v.MemorySummary, list[v.EvidenceView]]] = {}
    evidence: list[v.EvidenceView] | None = None
    for item in snapshot.items:
        if item.memory is not None:
            evidence = []
            found[item.memory.memory_id] = (item.memory, evidence)
        elif item.evidence is not None and evidence is not None:
            evidence.append(item.evidence)
    return found


def _title(memory: v.MemorySummary) -> str:
    return f"{memory.subject} · {memory.predicate}: {memory.value}"


def _open_path(memory_id: UUID) -> str:
    return f"/?memory={memory_id}"


def _answer(memory: v.MemorySummary, evidence: Sequence[v.EvidenceView], in_view: bool) -> dict[str, Any]:
    supporting_first = sorted(evidence, key=lambda item: item.role is not SupportRole.SUPPORTS)
    return {
        "memory_id": str(memory.memory_id),
        "title": _title(memory),
        "status": memory.status.value,
        "confidence": memory.confidence.value,
        "stale": memory.stale,
        "context": f"{memory.project} · {logic.fmt_scope(memory.scope)}" if memory.scope else memory.project,
        "in_view": in_view,
        "open_path": _open_path(memory.memory_id),
        "quotes": [_quote(item) for item in supporting_first[:MAX_QUOTES]],
    }


def _quote(item: v.EvidenceView) -> dict[str, Any]:
    return {
        "excerpt": item.excerpt,
        "source_label": item.source_label,
        "source": item.agent_label or logic.words(item.agent_kind.value),
        "observed_at": logic.fmt_time(item.observed_at),
        "role": item.role.value,
    }


def detail_message(seq: int, memory_id: UUID) -> dict[str, Any]:
    """Unknown, foreign and forgotten records all read the same."""
    return {"seq": seq, "memory_id": str(memory_id), "message": NO_RECORD_TEXT}


def detail_data(seq: int, detail: v.MemoryDetail) -> dict[str, Any]:
    """One memory with its history, evidence and relations, in the order the server gave them."""
    memory = detail.memory
    return {
        "seq": seq,
        "memory_id": str(memory.memory_id),
        "title": _title(memory),
        "status": memory.status.value,
        "confidence": memory.confidence.value,
        "stale": memory.stale,
        "in_effect": memory.in_effect,
        "explanation": memory.explanation,
        "project": memory.project,
        "scope": logic.fmt_scope(memory.scope),
        "valid": logic.fmt_range(memory.valid_from, memory.valid_to),
        "versions": [_version(item) for item in detail.versions],
        "evidence": [_evidence(item) for item in detail.evidence],
        "relations": [
            {
                "type": relation.type.value,
                "direction": relation.direction,
                "memory_id": str(relation.memory_id),
                "label": relation.label,
                "status": relation.status.value,
            }
            for relation in detail.relations
        ],
        "open_path": _open_path(memory.memory_id),
        "message": None,
    }


def _version(item: v.MemoryVersionView) -> dict[str, Any]:
    return {
        "status": item.status.value,
        "confidence": item.confidence.value,
        "valid": logic.fmt_range(item.valid_from, item.valid_to),
        "known": f"{logic.fmt_time(item.known_from)} → {logic.fmt_time(item.known_to, 'still known')}",
        "explanation": item.explanation,
    }


def _evidence(item: v.EvidenceView) -> dict[str, Any]:
    return {
        "evidence_id": str(item.evidence_id),  # names the evidence node of the graph
        "excerpt": item.excerpt,
        "source_label": item.source_label,
        "source_kind": logic.words(item.source_kind.value),
        "agent": item.agent_label or logic.words(item.agent_kind.value),
        "trust": logic.words(item.trust_class.value),
        "observed_at": logic.fmt_time(item.observed_at),
        "role": item.role.value,
        "independent": item.independent,
        "echo": item.is_ebrain_echo,
    }
