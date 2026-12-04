"""Server side of the Memory Mesh: validate the payload, harden the links, mount a client-side component.

The mount is a Streamlit custom component (`st.components.v2`): no iframe, the graph travels as component
data (never concatenated into HTML or script), and our own two scripts are served inline, so the browser
makes no third-party request. All layout and rendering happens in the browser.
"""

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import cache, partial
from pathlib import Path
from typing import Any, Literal
from urllib.parse import parse_qs, urlsplit

import streamlit as st
from pydantic import ValidationError

from ebrain.contracts import views as v
from ebrain.contracts.graph import GraphPayload
from ebrain.web import logic

_HERE = Path(__file__).parent
SCENE_JS = _HERE / "frontend" / "scene.js"
APP_JS = _HERE / "frontend" / "mesh.js"
APP_CSS = _HERE / "frontend" / "mesh.css"

COMPONENT_NAME = "ebrain_memory_mesh"
EVENT_KEY = "mesh_event"
TRIGGERS = ("find", "open", "close")  # what the browser may ask of the page, besides following a link
_FIND_KEYS = frozenset({"question", "project", "scope"})
MIN_HEIGHT, MAX_HEIGHT = 360, 1600
_MAX_PATH = 2048
_RESERVED_QUERY_KEYS = frozenset({"embed", "embed_options"})  # Streamlit refuses to set these

EMPTY_TEXT = (
    "The Memory Mesh is empty: this view holds no stored records yet. "
    "Nodes and lines appear only after real memories are saved."
)
SYNTHETIC_TEXT = "SYNTHETIC DEMONSTRATION DATA"
TRUNCATED_TEXT = "Truncated: not every stored record is shown in this view."


@dataclass(frozen=True)
class MeshEvent:
    """One request of the browser, with its shape checked. Whether it may be answered is the API's decision."""

    kind: Literal["find", "open", "close", "invalid"]
    value: object  # find: views.AskRequest; open: UUID; close: "find" | "detail"; invalid: "find" | "open"


def parse_event(name: str, value: object) -> MeshEvent | None:
    """Shape only. A rejected find or open is reported as invalid; anything else unknown is dropped."""
    if name == "find":
        if isinstance(value, Mapping) and set(value) == _FIND_KEYS:
            try:
                request = v.AskRequest.model_validate(dict(value))
                (request.project or "").encode()  # a lone surrogate passes the model but can never be sent
            except (ValidationError, UnicodeError):
                pass
            else:
                return MeshEvent("find", request)
        return MeshEvent("invalid", "find")
    if name == "open":
        memory_id = logic.parse_uuid(value) if isinstance(value, str) else None
        return MeshEvent("open", memory_id) if memory_id and str(memory_id) == value else MeshEvent("invalid", "open")
    if name == "close" and value in ("find", "detail"):
        return MeshEvent("close", value)
    return None


def take_event() -> MeshEvent | None:
    """The browser's request that has not been handled yet, which this call removes."""
    event = st.session_state.pop(EVENT_KEY, None)
    return event if isinstance(event, MeshEvent) else None


def _triggered(name: str) -> None:
    """Runs before the page: Streamlit offers a fired trigger's value under the component's key."""
    state = st.session_state.get(COMPONENT_NAME)
    event = parse_event(name, state.get(name) if isinstance(state, Mapping) else None)
    if event is not None:
        st.session_state[EVENT_KEY] = event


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


def find_view(find: dict[str, Any]) -> dict[str, Any]:
    """Find data with its links hardened like the graph's. A rejected link becomes null."""
    view = dict(find)
    if "evidence_path" in view:
        view["evidence_path"] = safe_open_path(view["evidence_path"])
    if "answers" in view:
        view["answers"] = [{**answer, "open_path": safe_open_path(answer["open_path"])} for answer in view["answers"]]
    return view


def detail_view(detail: dict[str, Any]) -> dict[str, Any]:
    """Detail data with its link hardened."""
    view = dict(detail)
    if "open_path" in view:
        view["open_path"] = safe_open_path(view["open_path"])
    return view


def offered_links(find: dict[str, Any] | None, detail: dict[str, Any] | None) -> list[str]:
    """The links of hardened find and detail data."""
    links: list[str | None] = []
    if find:
        links.append(find.get("evidence_path"))
        links += [answer["open_path"] for answer in find.get("answers", [])]
    if detail:
        links.append(detail.get("open_path"))
    return [link for link in links if link]


def in_app_query(target: object, view: dict[str, Any], also: Iterable[str] = ()) -> dict[str, list[str]] | None:
    """Query parameters of a root-page evidence link, for the host page to follow inside its Streamlit session.

    The browser's value is not trusted: it must be one of the links offered now, in the graph or in `also`.
    """
    offered = {node["open_path"] for node in view["nodes"]} | set(also)
    if not isinstance(target, str) or target not in offered:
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
    """The scene (drawing) followed by the component (controls), as one module."""
    return f"{SCENE_JS.read_text(encoding='utf-8')}\n{APP_JS.read_text(encoding='utf-8')}"


@cache
def _component() -> Callable[..., Any]:
    return st.components.v2.component(COMPONENT_NAME, js=component_js(), css=APP_CSS.read_text(encoding="utf-8"))


def render_mesh(
    payload: dict[str, Any],
    *,
    height: int = 640,
    find: dict[str, Any] | None = None,
    detail: dict[str, Any] | None = None,
) -> dict[str, list[str]] | None:
    """Draw the Memory Mesh for a graph payload. Raises `pydantic.ValidationError` on an invalid payload.

    One mesh per page. `find` and `detail` are the objects `panels` builds; the browser gets them beside the
    graph. A plain click on an evidence link never loads a new document, which would end the Streamlit session:
    for a link of the form `/?...` that is offered now, its query is returned, for that one run, and the host
    page navigates. Any other link is only said to be unopenable here. What the browser asks for besides that
    is left for `take_event`. The component itself changes nothing and reads no record.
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
    found = find_view(find) if find is not None else None
    shown = detail_view(detail) if detail is not None else None
    result = _component()(
        key=COMPONENT_NAME,
        # Strings, so Streamlit passes them through untouched instead of guessing at tables inside them.
        data={
            "graph": json.dumps(view),
            "height": max(MIN_HEIGHT, min(height, MAX_HEIGHT)),
            "find": None if found is None else json.dumps(found),
            "detail": None if shown is None else json.dumps(shown),
        },
        width="stretch",
        height="content",
        on_navigate_change=lambda: None,
        **{f"on_{name}_change": partial(_triggered, name) for name in TRIGGERS},
    )
    return in_app_query(getattr(result, "navigate", None), view, offered_links(found, shown))
