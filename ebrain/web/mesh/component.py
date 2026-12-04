"""Server side of the Memory Mesh: validate the payload, harden the links, mount a client-side component.

The mount is a Streamlit custom component (`st.components.v2`): no iframe, the graph travels as component
data (never concatenated into HTML or script), and the vendored library is served inline, so the browser
makes no third-party request. All layout and rendering happens in the browser.
"""

import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import streamlit as st

from ebrain.contracts.graph import GraphPayload

_HERE = Path(__file__).parent
VENDOR_JS = _HERE / "vendor" / "3d-force-graph.min.js"
APP_JS = _HERE / "frontend" / "mesh.js"
APP_CSS = _HERE / "frontend" / "mesh.css"

COMPONENT_NAME = "ebrain_memory_mesh"
MIN_HEIGHT, MAX_HEIGHT = 360, 1600
_MAX_PATH = 2048
_RESERVED_QUERY_KEYS = frozenset({"embed", "embed_options"})  # Streamlit refuses to set these

EMPTY_TEXT = (
    "The Memory Mesh is empty: this view holds no stored records yet. "
    "Nodes and lines appear only after real memories are saved."
)
SYNTHETIC_TEXT = "SYNTHETIC DEMONSTRATION DATA"
TRUNCATED_TEXT = "Truncated: not every stored record is shown in this view."


def safe_open_path(path: str | None) -> str | None:
    """Return the path only when a browser can resolve it to nothing but the same origin."""
    if not path or len(path) > _MAX_PATH:
        return None
    if not path.startswith("/") or path.startswith("//"):
        return None
    # Browsers read "\" as "/" and silently drop tabs and newlines, either of which can form "//host".
    if "\\" in path or any(char <= " " or char == "\x7f" for char in path):
        return None
    return path


def view_model(graph: GraphPayload) -> dict[str, Any]:
    """What the browser receives. `generated_at` is dropped so an unchanged graph yields an identical message:
    Streamlit then does not resend it and the camera is not reset on every rerun."""
    view = graph.model_dump(mode="json", exclude={"generated_at"})
    for node in view["nodes"]:
        raw = node["open_path"]
        node["open_path"] = safe_open_path(raw)
        node["open_path_rejected"] = raw is not None and node["open_path"] is None
    return view


def in_app_query(target: object, view: dict[str, Any]) -> dict[str, list[str]] | None:
    """Query parameters of a root-page evidence link, for the host page to follow inside its Streamlit session.

    The browser's value is not trusted: it must be one of the links this graph actually offered.
    """
    if not isinstance(target, str) or target not in {node["open_path"] for node in view["nodes"]}:
        return None
    parts = urlsplit(target)
    if parts.path != "/" or parts.fragment or not parts.query:
        return None
    query = parse_qs(parts.query, keep_blank_values=True)
    if not query or _RESERVED_QUERY_KEYS & {key.lower() for key in query}:
        return None
    return query


@cache
def component_js() -> str:
    library = VENDOR_JS.read_text(encoding="utf-8")
    # The vendored file is a UMD build: hiding AMD and CommonJS names makes it assign globalThis.ForceGraph3D.
    shim = "{\nconst define = undefined, module = undefined, exports = undefined;\n"
    return f"{shim}{library}\n;}}\n{APP_JS.read_text(encoding='utf-8')}"


@cache
def _component() -> Callable[..., Any]:
    return st.components.v2.component(COMPONENT_NAME, js=component_js(), css=APP_CSS.read_text(encoding="utf-8"))


def render_mesh(payload: dict[str, Any], *, height: int = 640) -> dict[str, list[str]] | None:
    """Draw the Memory Mesh for a graph payload. Raises `pydantic.ValidationError` on an invalid payload.

    One mesh per page. A plain click on an evidence link never loads a new document, which would end the
    Streamlit session: for a link of the form `/?...` its query is returned, for that one run, and the host
    page navigates. Any other link is only said to be unopenable here. The component itself changes nothing.
    """
    graph = GraphPayload.model_validate(payload)
    if not graph.nodes:
        if graph.synthetic:
            st.markdown(f"**{SYNTHETIC_TEXT}**")
        st.info(EMPTY_TEXT)
        if graph.truncated:
            st.caption(TRUNCATED_TEXT)
        return None

    view = view_model(graph)
    result = _component()(
        key=COMPONENT_NAME,
        # A string, so Streamlit passes it through untouched instead of guessing at tables inside it.
        data={"graph": json.dumps(view), "height": max(MIN_HEIGHT, min(height, MAX_HEIGHT))},
        width="stretch",
        height="content",
        on_navigate_change=lambda: None,
    )
    return in_app_query(getattr(result, "navigate", None), view)
