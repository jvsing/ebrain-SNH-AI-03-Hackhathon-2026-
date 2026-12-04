"""Memory Mesh page: fetches the stored graph, grouped by source, and hands it to the mesh component.

Component interface: `ebrain.web.mesh.render_mesh(payload: dict, *, height: int = 640)`. It returns the query
of an evidence link clicked in the mesh (`{name: [values]}`) or None, and this page navigates.
Without the component or the endpoint the page says so; it never draws a substitute.
"""

import importlib
import logging
from collections.abc import Callable
from typing import Any

import streamlit as st

from ebrain.contracts.graph import GraphNode, GraphPayload, NodeKind
from ebrain.web import logic
from ebrain.web.ui.common import Context, header, load, notice, plain

HEIGHT = 640
NODE_LIMIT = 1000  # the server's maximum: about 250 to 300 memories with their evidence
log = logging.getLogger(__name__)


def mesh_renderer() -> Callable[..., Any] | None:
    try:
        module = importlib.import_module("ebrain.web.mesh")
    except ImportError:
        return None
    renderer = getattr(module, "render_mesh", None)
    return renderer if callable(renderer) else None


def render(ctx: Context) -> None:
    st.set_page_config(layout="wide")  # this page only: the stage needs the width
    header("Memory Mesh", read_only=True)
    renderer = mesh_renderer()
    if renderer is None:
        notice("empty", "**Not available yet.** The 3D Memory Mesh component is not part of this build.")
        return
    graph = load(
        lambda: ctx.api.graph(grouping="source", include_evidence=True, limit=NODE_LIMIT), "mesh", "Loading the graph…"
    )
    if graph is None:
        return
    if not graph.nodes:
        notice("empty", "Nothing is stored yet, so there is no mesh to draw.")
        st.page_link(ctx.pages["add"], label="Add Memory")
        _refresh()
        return
    if graph.synthetic:
        notice("info", "**Synthetic demonstration data.**")
    if graph.truncated:
        shown = sum(node.kind is NodeKind.MEMORY for node in graph.nodes)
        notice("warning", f"Showing {shown} of {shown + graph.omitted_memories} memories: **not everything is shown.**")
    plain(f"Knowledge revision {graph.revision} · generated {logic.fmt_time(graph.generated_at)}")
    clicked = None
    try:
        clicked = renderer(graph.model_dump(mode="json"), height=HEIGHT)
    except Exception as error:  # the component is separate code; its failure must not take the page down
        log.error("the mesh component failed: %s", type(error).__name__)  # the type only: no memory content
        notice("error", "The Memory Mesh could not be drawn.")
    if clicked:
        _follow(ctx, clicked)
    _open_record(ctx, graph)
    _refresh()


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
