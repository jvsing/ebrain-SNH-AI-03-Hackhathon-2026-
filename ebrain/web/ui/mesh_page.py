"""Memory Mesh page: fetches the stored graph and hands it to the mesh component (another slice).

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
log = logging.getLogger(__name__)


def mesh_renderer() -> Callable[..., Any] | None:
    try:
        module = importlib.import_module("ebrain.web.mesh")
    except ImportError:
        return None
    renderer = getattr(module, "render_mesh", None)
    return renderer if callable(renderer) else None


def render(ctx: Context) -> None:
    header("Memory Mesh", read_only=True)
    renderer = mesh_renderer()
    if renderer is None:
        notice("empty", "**Not available yet.** The 3D Memory Mesh component is not part of this build.")
        return
    project = st.text_input("Project label filter (optional)", key="mesh_project", max_chars=200)
    evidence = st.checkbox("Include evidence and sessions", key="mesh_evidence")
    st.button("Refresh", key="mesh_refresh")
    graph = load(lambda: ctx.api.graph(project.strip() or None, evidence), "mesh", "Loading the graph…")
    if graph is None:
        return
    if not graph.nodes:
        notice("empty", "Nothing is stored yet, so there is no mesh to draw.")
        st.page_link(ctx.pages["add"], label="Add Memory")
        return
    if graph.synthetic:
        notice("info", "**Synthetic demonstration data.**")
    if graph.truncated:
        notice("warning", "The graph is cut off at the server's limit: **not everything is shown.**")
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


def _follow(ctx: Context, query: dict[str, list[str]]) -> None:
    """Opens a clicked evidence link inside this session. Only a record ID is taken from it."""
    target = logic.target_from({name: values[-1] for name, values in query.items()})
    if target is None:
        notice("error", "That link does not name a record that can be opened here.")
    else:
        ctx.go("evidence", **{target.kind: str(target.id)})


def _open_record(ctx: Context, graph: GraphPayload) -> None:
    """Opens a record without using the canvas (keyboard use, or no WebGL)."""
    nodes: list[GraphNode] = [n for n in graph.nodes if n.kind is NodeKind.MEMORY and n.memory_id]
    if not nodes:
        return
    st.subheader("Open a memory record")
    chosen = st.selectbox(
        "Memory",
        range(len(nodes)),
        index=None,
        key="mesh_node",
        format_func=lambda i: " ".join(nodes[i].label.split())[:80] or "(no label)",
    )
    if chosen is None or chosen >= len(nodes):
        return
    node = nodes[chosen]
    if node.status is not None:
        st.markdown(logic.status_label(node.status, node.stale))
    plain(node.label)
    if st.button("Open record and evidence", key="mesh_open"):
        ctx.go("evidence", memory=str(node.memory_id))
