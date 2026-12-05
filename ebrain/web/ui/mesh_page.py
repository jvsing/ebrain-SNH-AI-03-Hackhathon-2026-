"""Memory Mesh page: fetches the stored graph, grouped by source, and hands it to the mesh component.

Component interface (`ebrain.web.mesh`): `render_mesh(payload, *, height, find, detail)` returns the query of an
evidence link clicked in the mesh (`{name: [values]}`) or None, and this page navigates. `take_event()` hands
over a search, an opened memory or a close that the browser asked for. Without the component or the endpoint the
page says so; it never draws a substitute.

Every run fetches again: no memory content is cached. Between runs the session keeps only what asking again
needs: ids, the person's own question and scope, the context names to choose from, and counters. A state that a
run retires is removed only after its message has been handed to the component, so a run that another one
interrupts loses neither a search nor its outcome.
"""

from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass, field, replace
from types import ModuleType
from typing import TYPE_CHECKING, Any
from uuid import UUID

import streamlit as st

from ebrain.contracts import views as v
from ebrain.contracts.graph import GraphNode, GraphPayload, NodeKind
from ebrain.web import logic
from ebrain.web.client import Kind, Outcome
from ebrain.web.ui.common import Context, failure, header, load, notice, plain

if TYPE_CHECKING:
    from ebrain.web.mesh.panels import Found

HEIGHT = 640
NODE_LIMIT = 1000  # the server's maximum: about 250 to 300 memories with their evidence
MAX_PINS = 10
FIND_KEY = "mesh_find"
OPEN_KEY = "mesh_open"
SEQ_KEY = "mesh_seq"
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Find:
    """The current search. It holds no quote, label or value."""

    seq: int
    request: v.AskRequest
    found: Found | None = None  # None until Ask has answered
    revision: int | None = None  # of the graph it was first shown with


@dataclass(frozen=True)
class Opened:
    """The memory the browser has selected."""

    seq: int
    memory_id: UUID


@dataclass
class _Turn:
    """What this run hands the browser besides the graph, and the state to remove once it has."""

    find: dict[str, Any] | None = None
    detail: dict[str, Any] | None = None
    retired: set[str] = field(default_factory=set)


def mesh_module() -> ModuleType | None:
    try:
        return importlib.import_module("ebrain.web.mesh")
    except ImportError:
        return None


def render(ctx: Context) -> None:
    st.set_page_config(layout="wide")  # this page only: the stage needs the width
    header("Memory Mesh", read_only=True)
    module = mesh_module()
    renderer = getattr(module, "render_mesh", None)
    if not callable(renderer):
        notice("empty", "**Not available yet.** The 3D Memory Mesh component is not part of this build.")
        return
    turn = _Turn()
    _take(module, turn)  # before anything is fetched, so that one run is enough
    _ask(ctx, turn)
    graph = load(lambda: _fetch(ctx, _pins()), "mesh", "Loading the graph…")
    if graph is None:
        return
    if not graph.nodes:
        _forget_state(FIND_KEY, OPEN_KEY)  # nothing is stored, so nothing can be found or opened
        notice("empty", "Nothing is stored yet, so there is no mesh to draw.")
        st.page_link(ctx.pages["agents"], label="Connect your coding agent")
        _refresh()
        return
    answer = _stored_answer(ctx, graph, turn)
    record = _opened_record(ctx, turn)
    graph = _with_related(ctx, graph, record)
    if answer:
        _show_answer(*answer, graph, turn)
    if graph.synthetic:
        notice("info", "**Synthetic demonstration data.**")
    if graph.truncated:
        shown = sum(node.kind is NodeKind.MEMORY for node in graph.nodes)
        notice("warning", f"Showing {shown} of {shown + graph.omitted_memories} memories: **not everything is shown.**")
    plain(f"Knowledge revision {graph.revision} · generated {logic.fmt_time(graph.generated_at)}")
    clicked = None
    try:
        clicked = renderer(graph.model_dump(mode="json"), height=HEIGHT, find=turn.find, detail=turn.detail)
    except Exception as error:  # the component is separate code; its failure must not take the page down
        log.error("the mesh component failed: %s", type(error).__name__)  # the type only: no memory content
        notice("error", "The Memory Mesh could not be drawn.")
    _forget_state(*turn.retired)
    if clicked:
        _follow(ctx, clicked)
    _open_record(ctx, graph)
    _refresh()


def _next_seq() -> int:
    """Makes two outcomes of the same kind differ, so the browser sees each of them."""
    seq = int(st.session_state.get(SEQ_KEY, 0)) + 1
    st.session_state[SEQ_KEY] = seq
    return seq


def _forget_state(*keys: str) -> None:
    for key in keys:
        st.session_state.pop(key, None)


def _session_over[T](outcome: Outcome[T]) -> None:
    """A refused session ends here, as on every page."""
    if outcome.kind in (Kind.SIGNED_OUT, Kind.NOT_ELIGIBLE):
        failure(outcome, "mesh")


def _take(module: ModuleType | None, turn: _Turn) -> None:
    """Writes what the browser asked for into the session. Nothing is asked or fetched here."""
    take = getattr(module, "take_event", None)
    event = take() if callable(take) else None
    if event is None:
        return
    if event.kind == "close":
        _forget_state(FIND_KEY if event.value == "find" else OPEN_KEY)
    elif event.kind == "find":
        st.session_state[FIND_KEY] = Find(_next_seq(), event.value)
    elif event.kind == "open":
        st.session_state[OPEN_KEY] = Opened(_next_seq(), event.value)
    elif event.value == "find":  # a search that failed the shape check; a bad "open" is simply not answered
        from ebrain.web.mesh import panels

        _forget_state(FIND_KEY)
        turn.find = panels.find_message(_next_seq(), panels.BAD_SEARCH_TEXT)


def _drop_find(turn: _Turn, current: Find, message: str) -> None:
    from ebrain.web.mesh import panels

    turn.find = panels.find_message(_next_seq(), message, current.request)
    turn.retired.add(FIND_KEY)


def _ask(ctx: Context, turn: _Turn) -> None:
    """Asks a search that has no answer yet. Until it has one, a later run asks again."""
    current: Find | None = st.session_state.get(FIND_KEY)
    if current is None or current.found is not None:
        return
    from ebrain.web.mesh import panels

    outcome = ctx.api.ask(current.request)
    found = panels.remember(current.request, outcome.value) if outcome.ok and outcome.value else None
    if found is None:
        _session_over(outcome)
        _drop_find(turn, current, panels.SEARCH_UNAVAILABLE_TEXT)
    else:
        st.session_state[FIND_KEY] = replace(current, found=found)


def _pins() -> list[UUID]:
    """The open memory first, then the answers of the current search."""
    opened: Opened | None = st.session_state.get(OPEN_KEY)
    current: Find | None = st.session_state.get(FIND_KEY)
    wanted = [opened.memory_id] if opened else []
    if current and current.found:
        wanted += current.found.answer_ids
    return list(dict.fromkeys(wanted))[:MAX_PINS]


def _fetch(ctx: Context, pins: list[UUID]) -> Outcome[GraphPayload]:
    return ctx.api.graph(grouping="source", include_evidence=True, limit=NODE_LIMIT, pins=pins)


def _stored_answer(ctx: Context, graph: GraphPayload, turn: _Turn) -> tuple[Find, v.Snapshot] | None:
    """The current search with its snapshot, read again now. A search that memory has moved past is dropped."""
    current: Find | None = st.session_state.get(FIND_KEY)
    if current is None or current.found is None or FIND_KEY in turn.retired:
        return None
    from ebrain.web.mesh import panels

    if current.revision is None:
        current = replace(current, revision=graph.revision)
        st.session_state[FIND_KEY] = current
    elif current.revision != graph.revision:
        _drop_find(turn, current, panels.CHANGED_TEXT)
        return None
    assert current.found is not None
    outcome = ctx.api.evidence(current.found.snapshot_id)
    if outcome.ok and outcome.value and not outcome.value.unavailable:
        return current, outcome.value
    _session_over(outcome)
    gone = outcome.ok or outcome.kind is Kind.NOT_FOUND
    _drop_find(turn, current, panels.GONE_TEXT if gone else panels.SEARCH_UNAVAILABLE_TEXT)
    return None


def _show_answer(current: Find, snapshot: v.Snapshot, graph: GraphPayload, turn: _Turn) -> None:
    from ebrain.web.mesh import panels

    assert current.found is not None
    data = panels.find_data(current.seq, current.found, snapshot, graph)
    if "answers" in data:
        turn.find = data
    else:  # the snapshot no longer holds every answer
        _drop_find(turn, current, panels.GONE_TEXT)


def _opened_record(ctx: Context, turn: _Turn) -> v.MemoryDetail | None:
    """The selected memory, read under the caller's own rights: that read is what authorizes showing it."""
    opened: Opened | None = st.session_state.get(OPEN_KEY)
    if opened is None:
        return None
    from ebrain.web.mesh import panels

    outcome = ctx.api.memory(opened.memory_id)
    if outcome.ok and outcome.value:
        turn.detail = panels.detail_data(opened.seq, outcome.value)
        return outcome.value
    _session_over(outcome)
    if outcome.kind is Kind.NOT_FOUND:  # unknown, foreign and forgotten read the same
        turn.detail = panels.detail_message(_next_seq(), opened.memory_id)
        turn.retired.add(OPEN_KEY)
    return None  # any other failure: no detail this time, and the next run tries again


def _with_related(ctx: Context, graph: GraphPayload, record: v.MemoryDetail | None) -> GraphPayload:
    """In a cut-off view the memories related to the open one are pinned too, as far as the pins reach."""
    if record is None or not graph.truncated:
        return graph
    shown = {node.memory_id for node in graph.nodes if node.kind is NodeKind.MEMORY}
    related = [relation.memory_id for relation in record.relations]
    if shown.issuperset(related):
        return graph
    outcome = _fetch(ctx, list(dict.fromkeys([*_pins(), *related]))[:MAX_PINS])
    # Only a view of the same revision replaces the one the rest of this run was checked against.
    if outcome.ok and outcome.value and outcome.value.revision == graph.revision:
        return outcome.value
    return graph


def _refresh() -> None:
    st.button("Refresh", key="mesh_refresh")  # a click reruns the page, which fetches the graph again


def _follow(ctx: Context, query: dict[str, list[str]]) -> None:
    """Opens a clicked evidence link inside this session. Only a record ID is taken from it."""
    target = logic.target_from({name: values[-1] for name, values in query.items()})
    if target is None:
        notice("error", "That link does not name a record that can be opened here.")
    else:
        ctx.go("evidence", **{target.kind: str(target.id)})


def _open_record(ctx: Context, graph: GraphPayload) -> None:
    """Opens a record without using the canvas (keyboard use, or a browser that cannot draw it)."""
    nodes: list[GraphNode] = [n for n in graph.nodes if n.kind is NodeKind.MEMORY and n.memory_id]
    if not nodes:
        return
    with st.expander("Open a record without the canvas"):
        chosen = st.selectbox(
            "Memory",
            range(len(nodes)),
            index=None,
            key="mesh_node",
            format_func=lambda i: " ".join(_title(nodes[i]).split())[:80] or "(no label)",
        )
        if chosen is None or chosen >= len(nodes):
            return
        node = nodes[chosen]
        if node.status is not None:
            st.markdown(logic.status_label(node.status, node.stale))
        plain(_title(node))
        if st.button("Open record and evidence", key="mesh_open_record"):
            ctx.go("evidence", memory=str(node.memory_id))


def _title(node: GraphNode) -> str:
    return f"{node.subject} · {node.label}" if node.subject else node.label
